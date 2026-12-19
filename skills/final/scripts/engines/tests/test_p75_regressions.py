#!/usr/bin/env python3
"""P75 regression suite: security gate integrity and evidence enforcement.

Each test reproduces one original bypass against the public CLI/artifact
surface and asserts the corrected behavior. Run individually with
``--self-test <name>`` to capture before/after evidence on the pre-fix and
fixed trees; ``--self-test`` runs all of them (the CI form).

The final test is an independent negative bypass attempt through a path not
directly addressed by the eight fixes (self-declared protected proof). Its
outcome is recorded honestly either way.

Usage:
    python3 test_p75_regressions.py --self-test [test_name]
Exit codes: 0 pass - 1 failure. Stdlib only.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = HERE.parent
REPO = HERE.parents[4]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
VERDICT = ENGINES / "verdict.py"
SCANNER = ENGINES / "final_security.py"
PROOF = ENGINES / "security_proof.py"
PROFILES = ("Default Certification", "Brand Website", "Portfolio", "SaaS",
            "Enterprise", "API", "Browser Extension", "Library", "CLI",
            "Open Source", "Internal Tool", "Experimental")
sys.dont_write_bytecode = True


def run(argv, cwd=None, timeout=120):
    return subprocess.run([str(a) for a in argv], cwd=cwd, env=ENV,
                          capture_output=True, text=True, timeout=timeout)


def verdict_json(proc):
    try:
        return json.loads(proc.stdout)
    except (TypeError, ValueError):
        return {}


def finding(status="Confirmed", fid="FC-SEC-001"):
    return {"id": fid, "classification": "Security Vulnerability",
            "severity": "Critical", "status": status, "category": "Security",
            "evidence": "credential observed (redacted)", "affected_files": ["config.py:1"],
            "impact": "credential exposure", "root_cause": "hardcoded",
            "preventive_recommendation": "use a secret manager",
            "recommended_fix": "remove and rotate", "verification_method": "rescan",
            "confidence": "High"}


def write_findings(path, findings):
    Path(path).write_text(json.dumps({"findings": findings}), encoding="utf-8")
    return path


def make_credential_repo(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.py").write_text(
        'AWS_ACCESS_KEY_ID = "AKIA' + "Z" * 16 + '"\n', encoding="utf-8")
    return root


def scan_report(out_dir):
    reports = sorted(Path(out_dir).glob("*-security.json"))
    reports = [p for p in reports if "envelope" not in p.name]
    assert reports, f"no scanner report in {out_dir}"
    return json.loads(reports[-1].read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. Profile + free-text exception bypass
# ---------------------------------------------------------------------------
def test_profile_exception_bypass():
    with tempfile.TemporaryDirectory(prefix="p75_d1_") as td:
        td = Path(td)
        attest = td / "attest.json"
        attest.write_text(json.dumps({
            "gates_executed": ["architecture"],
            "security_exception": "one-line free text"}), encoding="utf-8")
        for profile in PROFILES:
            findings = write_findings(td / "nv.json", [finding("Needs Verification")])
            proc = run([sys.executable, VERDICT, findings, "--proposed", "READY TO SHIP",
                        "--profile", profile, "--gate-attestation", attest])
            out = verdict_json(proc)
            assert out.get("verdict") != "READY TO SHIP", (profile, proc.returncode, out)
            assert proc.returncode != 0, (profile, proc.returncode)
        confirmed = write_findings(td / "conf.json", [finding("Confirmed")])
        proc = run([sys.executable, VERDICT, confirmed, "--proposed", "READY TO SHIP",
                    "--profile", "CLI", "--gate-attestation", attest])
        out = verdict_json(proc)
        assert proc.returncode == 2 and out.get("verdict") == "NOT READY", (proc.returncode, out)


# ---------------------------------------------------------------------------
# 2. Scanner observations reach the verdict
# ---------------------------------------------------------------------------
def test_scanner_observations_reach_verdict():
    with tempfile.TemporaryDirectory(prefix="p75_d2_") as td:
        td = Path(td)
        repo = make_credential_repo(td / "repo")
        findings = write_findings(td / "empty.json", [])
        proc = run([sys.executable, VERDICT, findings, "--proposed", "READY TO SHIP",
                    "--profile", "API", "--target", repo,
                    "--security-out-dir", td / "out"])
        out = verdict_json(proc)
        assert proc.returncode == 2, (proc.returncode, out)
        assert out.get("critical_security_blockers"), out
        assert (out.get("security_scan") or {}).get("observations", 0) >= 1, out
        # A model-written Needs Verification record cannot suppress the
        # scanner's authoritative observation.
        write_findings(td / "soft.json", [finding("Needs Verification")])
        proc = run([sys.executable, VERDICT, td / "soft.json", "--proposed",
                    "READY TO SHIP", "--profile", "API", "--target", repo,
                    "--security-out-dir", td / "out2"])
        out = verdict_json(proc)
        assert proc.returncode == 2 and out.get("critical_security_blockers"), out


# ---------------------------------------------------------------------------
# 3. Honest scan path
# ---------------------------------------------------------------------------
def test_honest_scan_path():
    with tempfile.TemporaryDirectory(prefix="p75_d3_") as td:
        td = Path(td)
        repo = td / "repo"
        repo.mkdir()
        (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
        proc = run([sys.executable, PROOF, "scan", "--target", repo,
                    "--out-dir", td / "proof"])
        scan = verdict_json(proc)
        assert proc.returncode == 0 and scan.get("ok") is True, (proc.returncode, scan)
        assert scan.get("trusted") is False, scan
        findings = write_findings(td / "empty.json", [])
        proc = run([sys.executable, VERDICT, findings, "--proposed", "READY TO SHIP",
                    "--profile", "API", "--target", repo,
                    "--security-out-dir", td / "out"])
        out = verdict_json(proc)
        # A genuine scan yields a diagnostic verdict, not an input error.
        assert proc.returncode == 2, (proc.returncode, out)
        assert out.get("security_state") == "UNTRUSTED_EVIDENCE", out


# ---------------------------------------------------------------------------
# 4. Gate evaluator wired into the verdict
# ---------------------------------------------------------------------------
def test_gate_evaluator_wired():
    with tempfile.TemporaryDirectory(prefix="p75_d4_") as td:
        td = Path(td)
        repo = td / "repo"
        repo.mkdir()
        (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
        findings = write_findings(td / "empty.json", [])
        proc = run([sys.executable, VERDICT, findings, "--proposed", "READY TO SHIP",
                    "--profile", "API", "--target", repo,
                    "--security-out-dir", td / "out"])
        out = verdict_json(proc)
        assert "gate_evaluation" in out, out
        gates = {g["gate_id"]: g for g in out["gate_evaluation"]["gates"]}
        assert gates["testing"]["status"] == "WARN", gates["testing"]
        assert gates["documentation"]["status"] == "WARN", gates["documentation"]
        assert out["gate_evaluation"]["authority"] == "advisory_non_blocking"
        assert {w["gate_id"] for w in out["gate_warnings"]} >= {"testing", "documentation"}


# ---------------------------------------------------------------------------
# 5. Installer from the repository root
# ---------------------------------------------------------------------------
def test_installer_repo_root():
    with tempfile.TemporaryDirectory(prefix="p75_d5_") as td:
        copy = Path(td) / "final repo copy"
        for name in ("skills", "hosts", ".opencode", "scripts"):
            shutil.copytree(REPO / name, copy / name)
        (copy / "AGENTS.md").write_text("# instructions\n", encoding="utf-8")
        proc = run([sys.executable, copy / "scripts/install-hosts.py",
                    "--host", "opencode", "--host", "claude-code",
                    "--host", "gemini", "--target", copy, "--apply"])
        assert proc.returncode == 0, proc.stderr
        for base in (".opencode/skills", ".claude/skills", ".gemini/skills"):
            link = copy / base / "final"
            assert link.is_symlink(), link
            assert os.readlink(link) == "../../skills/final", (link, os.readlink(link))
            assert link.is_dir() and (link / "SKILL.md").is_file(), link
        proc = run([sys.executable, copy / "scripts/install-hosts.py",
                    "--target", copy, "--verify"])
        assert proc.returncode == 0, proc.stderr


# ---------------------------------------------------------------------------
# 6. SECRET_KEY detection
# ---------------------------------------------------------------------------
def test_secret_key_detection():
    with tempfile.TemporaryDirectory(prefix="p75_d6_") as td:
        td = Path(td)
        repo = td / "repo"
        repo.mkdir()
        synthetic = "p75-synthetic-not-a-real-secret"
        (repo / "settings.py").write_text(
            f'SECRET_KEY = "{synthetic}"\n', encoding="utf-8")
        (repo / "constants.py").write_text(
            'import os\nSECRET_KEY = os.environ["SECRET_KEY"]\n'
            'MONKEY = "banana-banana-banana"\n', encoding="utf-8")
        proc = run([sys.executable, SCANNER, "--target", repo,
                    "--out-dir", td / "out"])
        assert proc.returncode == 0, proc.stderr
        report = scan_report(td / "out")
        observations = [o for o in report["observations"]
                        if o["pattern"] == "secret-key-assignment"]
        assert len(observations) == 1, report["observations"]
        assert observations[0]["path"] == "settings.py", observations
        assert synthetic not in json.dumps(report), "secret value leaked"


# ---------------------------------------------------------------------------
# 7. Executable benchmark does not reward a bypass
# ---------------------------------------------------------------------------
def test_benchmark_not_bypass():
    with tempfile.TemporaryDirectory(prefix="p75_d7_") as td:
        output = Path(td) / "pipeline.json"
        proc = run([sys.executable, REPO / "benchmarks/scripts/validate-regression.py",
                    "--pipeline", "--output", output], cwd=REPO)
        assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
        report = json.loads(output.read_text(encoding="utf-8"))
        assert report["status"] == "PASS", report["drift"]
        normalized = report["normalized"]
        assert normalized["verdict"]["security_state"] != "BYPASSED", normalized
        assert normalized["verdict"]["verdict"] != "READY TO SHIP", normalized
        assert normalized["verdict"]["critical_security_blockers"], normalized
        expected = json.loads((REPO / "benchmarks/tiny-app/expected.json").read_text())
        assert expected["expected"]["verdict"]["security_state"] != "BYPASSED"


# ---------------------------------------------------------------------------
# 8. Stale benchmark artifacts + owner authentication
# ---------------------------------------------------------------------------
def test_benchmark_artifacts_honest():
    dashboard = json.loads((REPO / "benchmarks/regression-dashboard.json").read_text())
    for name, record in dashboard["benchmarks"].items():
        bench_dir = REPO / "benchmarks/benchmarks" / name
        code = [p for p in bench_dir.rglob("*") if p.is_file()
                and p.suffix in (".py", ".js", ".ts", ".tsx", ".jsx", ".rs", ".go")] \
            if bench_dir.is_dir() else []
        if not code:
            assert record.get("currentVerdict") is None, (name, record)
            assert record.get("currentHealthScore") is None, (name, record)
            assert record.get("status") == "quarantined-unverified", (name, record)
    results = json.loads((REPO / "benchmarks/validation-results.json").read_text())
    for record in results["benchmarks"]["results"]:
        if record.get("execution_status") == "quarantined-unverified":
            assert record.get("verified") is not True, record
            assert record.get("status") != "valid", record


def test_owner_authentication_validated():
    sys.path.insert(0, str(REPO / "skills/final/scripts"))
    import governance
    approval = governance.build_approval(
        "APR-P75-FORGED", "A1", "final.verification",
        [{"path": "release.json", "sha256": "a" * 64}], "owner",
        requested_by="run:agent")
    approval["authentication"] = {"authenticated": True, "mechanism": "made-up",
                                   "os_user": "intruder",
                                   "authenticated_at": "not-a-timestamp"}
    errors = governance.validate_approval(approval)
    assert errors, "forged authentication block was accepted"


# ---------------------------------------------------------------------------
# Independent negative test (outside the eight direct fixes)
# ---------------------------------------------------------------------------
def test_negative_self_declared_protected_proof():
    """Attempt: edit a real proof's trust_class to 'protected'.

    This does not depend on any of the eight fixes: it targets the live
    re-classification of the installation in security_proof.verify_bundle.
    The outcome is recorded, not optimized.
    """
    with tempfile.TemporaryDirectory(prefix="p75_neg_") as td:
        td = Path(td)
        # Clean repository: no scanner blocker may mask the trust decision.
        repo = td / "repo"
        repo.mkdir()
        (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
        proc = run([sys.executable, PROOF, "scan", "--target", repo,
                    "--out-dir", td / "proof"])
        scan = verdict_json(proc)
        assert scan.get("proof"), scan
        proof_path = Path(scan["proof"])
        proof = json.loads(proof_path.read_text(encoding="utf-8"))
        forged = dict(proof, trust_class="protected")
        forged_path = td / "forged.proof.json"
        forged_path.write_text(json.dumps(forged), encoding="utf-8")
        proc = run([sys.executable, PROOF, "verify", "--proof", forged_path,
                    "--target", repo, "--require-trusted"])
        assert proc.returncode != 0, ("forged trusted proof accepted", proc.stdout)
        findings = write_findings(td / "empty.json", [])
        proc = run([sys.executable, VERDICT, findings, "--proposed", "READY TO SHIP",
                    "--profile", "API", "--target", repo,
                    "--security-proof", forged_path])
        out = verdict_json(proc)
        assert out.get("verdict") != "READY TO SHIP", out
        assert proc.returncode != 0, (proc.returncode, out)
        print(f"  negative: forged protected proof blocked "
              f"(exit {proc.returncode}, state {out.get('security_state')})")


TESTS = [
    ("profile_exception_bypass", test_profile_exception_bypass),
    ("scanner_observations_reach_verdict", test_scanner_observations_reach_verdict),
    ("honest_scan_path", test_honest_scan_path),
    ("gate_evaluator_wired", test_gate_evaluator_wired),
    ("installer_repo_root", test_installer_repo_root),
    ("secret_key_detection", test_secret_key_detection),
    ("benchmark_not_bypass", test_benchmark_not_bypass),
    ("benchmark_artifacts_honest", test_benchmark_artifacts_honest),
    ("owner_authentication_validated", test_owner_authentication_validated),
    ("negative_self_declared_protected_proof",
     test_negative_self_declared_protected_proof),
]


def self_test(selected=None):
    names = [n for n, _ in TESTS]
    if selected and selected not in names:
        raise SystemExit(f"unknown test {selected!r}; expected one of {names}")
    ran = 0
    for name, fn in TESTS:
        if selected and name != selected:
            continue
        fn()
        ran += 1
        print(f"PASS {name}")
    print(f"test_p75_regressions self-test OK ({ran} test(s))")


def main(argv):
    if "--self-test" in argv:
        idx = argv.index("--self-test")
        selected = argv[idx + 1] if idx + 1 < len(argv) else None
        self_test(selected)
        return 0
    print("usage: test_p75_regressions.py --self-test [test_name]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
