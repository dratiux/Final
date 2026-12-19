"""P21 tests: Security Proof generation/verification, trust classification,
snapshot reconciliation, and PASS/UNTRUSTED/INVALID verdict branches.

Real scans run in temp dirs (Class 0 diagnostic in this environment);
Class 1 positive paths are exercised through classify_installation with an
injected foreign euid (ownership logic unit test) — live privileged
installation is covered separately by install-trusted.py --verify and is
reported as skipped/unverified where no root-owned install exists.

Usage:
    python3 test_security_proof.py --self-test
"""
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import security_proof as sp  # noqa: E402
import verdict as v  # noqa: E402

REPO_ROOT = HERE.parents[4]


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _must_raise(label, fn):
    try:
        fn()
    except v.VerdictInputError:
        return
    raise AssertionError(f"{label} must fail closed")


def _load_installer():
    spec = importlib.util.spec_from_file_location(
        "install_trusted", str(REPO_ROOT / "scripts" / "install-trusted.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="security_proof_"))
    try:
        repo = tmp / "repo"
        repo.mkdir()
        (repo / "app.py").write_text('KEY = "AKIA' + "Z" * 16 + '"\n', encoding="utf-8")
        (repo / "clean.py").write_text("x = 1\n", encoding="utf-8")
        result = sp.run_scan(repo, tmp / "out")
        assert result["valid"] and result["proof_path"], result
        # Trusted PASS requires the caller component inside the protected
        # root; this test copy lives in the repo, so trusted stays False
        # whether the sibling or the protected scanner was resolved.
        assert result["trusted"] is False, result
        assert result["trust_class"] in ("unprotected", "protected"), result
        proof = json.loads(Path(result["proof_path"]).read_text(encoding="utf-8"))
        assert proof["artifact"] == "final.security-proof/1" and proof["version"] == "1"
        assert proof["scanner"]["sha256"] == _sha(
            HERE.parent / "final_security.py")
        # Round-trip verification with T4 binding on the unchanged target.
        ver = sp.verify_bundle(result["proof_path"], target=repo)
        assert ver["valid"] and not ver["trusted"], ver
        # Tamper evidence: modify target -> T4 mismatch; tamper report -> digest fail.
        (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
        ver2 = sp.verify_bundle(result["proof_path"], target=repo)
        assert not ver2["valid"] and any("T4" in r for r in ver2["reasons"]), ver2
        (repo / "app.py").write_text('KEY = "AKIA' + "Z" * 16 + '"\n', encoding="utf-8")
        rep_path = Path(proof["report"]["path"])
        rep_path.write_text(rep_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
        ver3 = sp.verify_bundle(result["proof_path"])
        assert not ver3["valid"], ver3
        # Forged trust escalation cannot manufacture Class 1.
        forged = dict(proof, trust_class="protected")
        fp = tmp / "forged.proof.json"
        fp.write_text(json.dumps(forged), encoding="utf-8")
        assert sp.verify_bundle(fp)["trusted"] is False
        # Empty target: scan runs (diagnostic) but proof is incomplete.
        empty = tmp / "empty"; empty.mkdir()
        r_empty = sp.run_scan(empty, tmp / "out-empty")
        assert r_empty["proof_path"] is not None
        ve = sp.verify_bundle(r_empty["proof_path"])
        assert not ve["valid"] and any("incomplete" in r for r in ve["reasons"]), ve
        # Verdict branches.
        _must_raise("hand attestation READY", lambda: v.compute_verdict(
            [], proposed="READY TO SHIP", profile="API",
            gate_attestation={"gates": [{"name": "security", "result": "pass"}]}))
        trusted = {"valid": True, "trusted": True, "trust_class": "protected",
                   "reasons": [], "run_id": "t1", "manifest_digest": "0" * 64,
                   "scan_evidence": {"observations": [], "manifest_digest": "0" * 64,
                                     "run_id": "t1", "report_path": None,
                                     "report_sha256": None}}
        r = v.compute_verdict([], proposed="READY TO SHIP", profile="API",
                              security_proof_result=trusted,
                              proof_authenticated=True)
        assert (r["verdict"], r["security_state"]) == ("READY TO SHIP", "PASS"), r
        # Free text is not authorization; the owner-authenticated bypass
        # branch is covered by verdict.py + the P75 regression tests.
        _must_raise("free-text bypass", lambda: v.compute_verdict(
            [], proposed="READY TO SHIP", profile="Library",
            gate_attestation={"gates_executed": ["architecture"],
                              "security_exception": "no auth surface"}))
        invalid = {"valid": False, "trusted": False, "trust_class": "unprotected",
                   "reasons": ["forged proof"], "run_id": "bad", "manifest_digest": None}
        _must_raise("invalid proof + bypass (owner-approved fail-closed)", lambda: v.compute_verdict(
            [], proposed="READY TO SHIP", profile="Library",
            security_proof_result=invalid,
            gate_attestation={"security_exception": "no auth surface"}))
        blocker = {"id": "FC-SEC-001", "severity": "Critical", "status": "Confirmed",
                   "category": "Security", "classification": "Security Vulnerability",
                   "evidence": "e", "affected_files": ["a.py"], "impact": "i",
                   "root_cause": "r", "preventive_recommendation": "p",
                   "recommended_fix": "x", "verification_method": "v",
                   "confidence": "High"}
        r = v.compute_verdict([blocker], proposed="READY TO SHIP", profile="Library",
                              gate_attestation={"security_exception": "x"})
        assert (r["verdict"], r["security_state"]) == ("NOT READY", "FAIL"), r
        _must_raise("mandatory missing proof", lambda: v.compute_verdict(
            [], proposed="READY TO SHIP", profile="API"))
        _must_raise("unauthorized bypass", lambda: v.compute_verdict(
            [], proposed="READY TO SHIP", profile="API",
            gate_attestation={"security_exception": "x"}))
        # Trust classification: injected foreign euid + correct digests + tight
        # perms -> protected; same-uid owner or writable bit -> unprotected.
        inst = tmp / "install"
        inst.mkdir()
        meta = _load_installer().build_metadata(REPO_ROOT, sys.executable)
        for name in sp.TCB_FILES:
            src = {"final_security.py": REPO_ROOT / "skills/final/scripts/engines/final_security.py"}.get(
                name, HERE.parent / name)
            shutil.copyfile(src, inst / name)
            os.chmod(inst / name, 0o644)
        for rel in sp.TCB_EXTRAS:
            src = (REPO_ROOT / "skills/final" / rel) if rel.startswith("references/") \
                else (HERE.parent / rel)
            (inst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, inst / rel)
            os.chmod(inst / rel, 0o644)
        (inst / "install-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        # build_metadata digests are over repo sources = identical copied bytes.
        cls_bad, reasons_bad, _ = sp.classify_installation(inst)  # owner == euid here
        assert cls_bad == "unprotected" and any("caller" in r for r in reasons_bad), reasons_bad
        cls_ok, reasons_ok, _ = sp.classify_installation(inst, euid=999999)
        assert cls_ok == "protected" and reasons_ok == [], (cls_ok, reasons_ok)
        tampered = inst / "final_security.py"
        tampered.write_text(tampered.read_text(encoding="utf-8") + "# tamper\n", encoding="utf-8")
        cls_t, reasons_t, _ = sp.classify_installation(inst, euid=999999)
        assert cls_t == "unprotected" and any("digest mismatch" in r for r in reasons_t), reasons_t
        # Installer: unprivileged refusal, dry-run plan, test-mode + rollback logic.
        installer = _load_installer()
        dest = tmp / "protected-root"
        refused = installer.execute_install(REPO_ROOT, dest, euid=1000)
        assert refused["ok"] is False and "root" in refused["error"], refused
        plan = installer.plan_install(REPO_ROOT, dest)
        assert plan and all(isinstance(a, str) for a in plan)
        done = installer.execute_install(REPO_ROOT, dest, euid=1000,
                                         allow_unprivileged_test=True)
        assert done["ok"] and done["test_mode"], done
        again = installer.execute_install(REPO_ROOT, dest, euid=1000,
                                          allow_unprivileged_test=True)
        assert again["ok"] is False and "exists" in again["error"], again
        # Test-mode install is honestly Class 0 when classified.
        cls_inst, _, _ = sp.classify_installation(dest)
        assert cls_inst == "unprotected", cls_inst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("test_security_proof self-test OK (proof bundle, forgery/tamper/T4 rejection, "
          "verdict branches, trust classification, installer refusal/test-mode)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_security_proof.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
