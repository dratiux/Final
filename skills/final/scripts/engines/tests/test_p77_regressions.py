#!/usr/bin/env python3
"""P77 regression suite: trust-boundary remediation for the P76 findings.

Every test is written against the public CLI or the documented library
boundary so the same file runs unchanged on the pre-fix tree (where it must
fail) and on the remediation (where it must pass).

Covered:
  P76-01 caller-written proof is never a trusted PASS
  P76-02 owner authorization is refused when identity cannot be verified
  P76-03 --security-proof requires --target
  P76-04 inconclusive detection cannot select an Optional-Security profile
  P76-05 exception/disposition CLI inputs are explicitly unsupported
  P76-06 malformed findings fail closed (exit 3, no traceback)
  P76-07 relative and space-containing out-dirs resolve
  plus an independent negative attestation test.

Usage:
    python3 test_p77_regressions.py --self-test [test_name]
Exit codes: 0 pass - 1 failure. Stdlib only.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = HERE.parent
REPO = HERE.parents[4]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
VERDICT = ENGINES / "verdict.py"
PROOF = ENGINES / "security_proof.py"
sys.path.insert(0, str(ENGINES))
sys.dont_write_bytecode = True

PROOF_PASS = {"valid": True, "trusted": True, "trust_class": "protected",
              "reasons": [], "run_id": "unit", "manifest_digest": "0" * 64,
              "scan_evidence": {"observations": [], "manifest_digest": "0" * 64,
                                "run_id": "unit", "report_path": None,
                                "report_sha256": None}}


def run(argv, cwd=None, env=None):
    return subprocess.run([str(a) for a in argv], cwd=cwd, env={**ENV, **(env or {})},
                          capture_output=True, text=True, timeout=180)


def out_json(proc):
    try:
        return json.loads(proc.stdout)
    except (TypeError, ValueError):
        return {}


def empty_findings(tmp):
    p = Path(tmp) / "findings.json"
    p.write_text('{"findings": []}', encoding="utf-8")
    return p


def make_repo(tmp, name="repo", credential=False):
    repo = Path(tmp) / name
    repo.mkdir(parents=True)
    body = 'AWS_ACCESS_KEY_ID = "AKIA' + "Z" * 16 + '"\n' if credential else "x = 1\n"
    (repo / "app.py").write_text(body, encoding="utf-8")
    return repo


def scan_proof(tmp, repo):
    out = Path(tmp) / "scan-out"
    proc = run([sys.executable, PROOF, "scan", "--target", repo, "--out-dir", out])
    data = out_json(proc)
    assert proc.returncode == 0 and data.get("proof"), (proc.returncode, proc.stdout, proc.stderr)
    return Path(data["proof"])


# ---------------------------------------------------------------------------
def test_file_proof_never_trusted():
    """P76-01: hashes and a 'trusted' field cannot authenticate a file."""
    import verdict
    try:
        result = verdict.compute_verdict(
            [], proposed="READY TO SHIP", profile="API",
            security_proof_result=PROOF_PASS, proof_authenticated=False)
    except TypeError:
        raise AssertionError(
            "compute_verdict does not implement proof-origin authentication")
    assert result["security_state"] == "UNTRUSTED_EVIDENCE", result
    assert result["verdict"] == "NOT READY", result
    assert result["exit_code"] == 2, result
    authenticated = verdict.compute_verdict(
        [], proposed="READY TO SHIP", profile="API",
        security_proof_result=PROOF_PASS, proof_authenticated=True)
    assert authenticated["security_state"] == "PASS", authenticated


def test_owner_authorization_unsupported():
    """P76-02/P76-05: written approvals cannot authorize a disposition."""
    with tempfile.TemporaryDirectory(prefix="p77_owner_") as td:
        repo = make_repo(td)
        findings = empty_findings(td)
        approval = Path(td) / "approval.json"
        approval.write_text(json.dumps({"approval_id": "APR-P77",
                                        "artifact": "final.approval/1"}),
                            encoding="utf-8")
        disposition = Path(td) / "disposition.json"
        disposition.write_text(json.dumps({"dispositions": []}), encoding="utf-8")
        for flag, value in (("--security-exception-approval", approval),
                            ("--scan-disposition", disposition)):
            proc = run([sys.executable, VERDICT, findings, "--target", repo,
                        "--profile", "API", flag, value])
            data = out_json(proc)
            assert proc.returncode == 3, (flag, proc.returncode, proc.stdout)
            assert "not supported" in (data.get("error") or ""), (flag, data)


def test_proof_requires_target():
    """P76-03: evidence must be bound to the repository being evaluated."""
    with tempfile.TemporaryDirectory(prefix="p77_target_") as td:
        repo = make_repo(td)
        proof = scan_proof(td, repo)
        findings = empty_findings(td)
        proc = run([sys.executable, VERDICT, findings, "--profile", "API",
                    "--security-proof", proof])
        data = out_json(proc)
        assert proc.returncode == 3, (proc.returncode, proc.stdout)
        assert "--security-proof requires --target" in (data.get("error") or ""), data


def test_inconclusive_optional_profile_refused():
    """P76-04: no evidence cannot justify an Optional-Security profile."""
    import profile_resolution as pr
    with tempfile.TemporaryDirectory(prefix="p77_profile_") as td:
        for profile in sorted(pr.OPTIONAL_SECURITY_PROFILES):
            try:
                pr.resolve_profile_with_evidence(cli=profile, target=td)
            except pr.ProfileResolutionError:
                continue
            raise AssertionError(
                f"Optional-Security profile {profile!r} accepted without evidence")
        resolved = pr.resolve_profile_with_evidence(cli="API", target=td)
        assert resolved["detected_profile"] is None
        assert resolved["security_policy"] == "mandatory"


def test_malformed_findings_fail_closed():
    """P76-06: malformed entries produce exit 3, not a traceback."""
    with tempfile.TemporaryDirectory(prefix="p77_malformed_") as td:
        for payload in ("[1]", '[{"id": "FC-SEC-001"}, null]', '["x"]'):
            path = Path(td) / "bad.json"
            path.write_text(payload, encoding="utf-8")
            proc = run([sys.executable, VERDICT, path])
            assert proc.returncode == 3, (payload, proc.returncode, proc.stdout, proc.stderr)
            assert "Traceback" not in proc.stderr, (payload, proc.stderr)
            assert out_json(proc).get("exit_code") == 3, (payload, proc.stdout)


def test_relative_and_space_out_dirs():
    """P76-07: out-dir resolves before the isolated scanner invocation."""
    with tempfile.TemporaryDirectory(prefix="p77_outdir_") as td:
        repo = make_repo(td)
        findings = empty_findings(td)
        for rel in ("relative-out", "with space/out"):
            proc = run([sys.executable, VERDICT, findings, "--proposed",
                        "READY TO SHIP", "--profile", "API", "--target", repo,
                        "--security-out-dir", rel], cwd=td)
            data = out_json(proc)
            assert "scanner output unparseable" not in json.dumps(data), (rel, data)
            assert proc.returncode == 2, (rel, proc.returncode, proc.stdout, proc.stderr)
            assert data.get("security_state") == "UNTRUSTED_EVIDENCE", (rel, data)


def test_owner_policy_env_not_trusted():
    """P76-02: FINAL_OWNER_POLICY must not define the owner at validation."""
    sys.path.insert(0, str(REPO / "skills/final/scripts"))
    import governance
    approval = governance.build_approval(
        "APR-P77-ENV", "A1", "final.verification",
        [{"path": "release.json", "sha256": "a" * 64}], "owner",
        requested_by="run:agent")
    approval["authentication"] = {
        "mechanism": "local-interactive-tty", "os_user": "attacker",
        "authenticated_at": approval["granted_at"]}
    with tempfile.TemporaryDirectory(prefix="p77_policy_") as td:
        policy = Path(td) / "policy.json"
        policy.write_text(json.dumps({
            "policy": "final.owner-policy/1",
            "authorized_owner": {"local_user": "attacker"}}), encoding="utf-8")
        old = os.environ.get("FINAL_OWNER_POLICY")
        os.environ["FINAL_OWNER_POLICY"] = str(policy)
        try:
            errors = governance.validate_approval(approval)
        finally:
            if old is None:
                os.environ.pop("FINAL_OWNER_POLICY", None)
            else:
                os.environ["FINAL_OWNER_POLICY"] = old
    assert any("authorized owner" in e for e in errors), errors


def test_negative_attestation_without_proof():
    """Independent negative: a hand-written 'security pass' attestation."""
    with tempfile.TemporaryDirectory(prefix="p77_neg_") as td:
        findings = empty_findings(td)
        attest = Path(td) / "attest.json"
        attest.write_text(json.dumps(
            {"gates": [{"name": "security", "result": "pass"}]}), encoding="utf-8")
        proc = run([sys.executable, VERDICT, findings, "--proposed",
                    "READY TO SHIP", "--gate-attestation", attest])
        data = out_json(proc)
        assert proc.returncode == 3, (proc.returncode, proc.stdout)
        assert data.get("verdict") is None, data
        print(f"  negative: hand attestation blocked (exit {proc.returncode})")


TESTS = [
    ("file_proof_never_trusted", test_file_proof_never_trusted),
    ("owner_authorization_unsupported", test_owner_authorization_unsupported),
    ("proof_requires_target", test_proof_requires_target),
    ("inconclusive_optional_profile_refused", test_inconclusive_optional_profile_refused),
    ("malformed_findings_fail_closed", test_malformed_findings_fail_closed),
    ("relative_and_space_out_dirs", test_relative_and_space_out_dirs),
    ("owner_policy_env_not_trusted", test_owner_policy_env_not_trusted),
    ("negative_attestation_without_proof", test_negative_attestation_without_proof),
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
    print(f"test_p77_regressions self-test OK ({ran} test(s))")


def main(argv):
    if "--self-test" in argv:
        idx = argv.index("--self-test")
        selected = argv[idx + 1] if idx + 1 < len(argv) else None
        self_test(selected)
        return 0
    print("usage: test_p77_regressions.py --self-test [test_name]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
