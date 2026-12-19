"""F-06 regression tests: canonical finalization flow (stdlib only).

Covers verdict.py as library and CLI: every built-in profile, custom and
non-catalog profiles, severity/classification overrides (files and preserved
original_* values), mislabeled and contradictory Critical findings, schema
validation (duplicates, bad values, malformed/empty input), Security Gate
attestation (missing/skipped/contradictory/optional-profile exception),
unconfirmed candidates, non-security Critical findings, and CLI exit codes.
All invalid or ambiguous input must fail closed (exit 3 or NOT READY).

Usage:
    python3 test_security_blocker.py --self-test
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERDICT = HERE.parent / "verdict.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import verdict as v  # noqa: E402

ATTEST = {"gates": [{"name": "security", "result": "pass", "evidence": "run-1"}]}
# Trusted-proof stub at the verdict boundary (real proof generation and
# verification are covered by test_security_proof.py).
PROOF_PASS = {"valid": True, "trusted": True, "trust_class": "protected",
              "reasons": [], "run_id": "test-run",
              "manifest_digest": "0" * 64,
              "scan_evidence": {"observations": [], "manifest_digest": "0" * 64,
                                "run_id": "test-run", "report_path": None,
                                "report_sha256": None}}


def F(fid, severity="Critical", status="Confirmed", category="Security",
      classification="Security Vulnerability", **extra):
    f = {"id": fid, "severity": severity, "status": status,
         "category": category, "classification": classification,
         "evidence": "e", "affected_files": ["a.py"], "impact": "i",
         "root_cause": "r", "preventive_recommendation": "p",
         "recommended_fix": "x", "verification_method": "v", "confidence": "High"}
    f.update(extra)
    return f


def cli(payload, *extra):
    """payload: findings list, or raw file text when wrapped {'raw': ...}."""
    with tempfile.TemporaryDirectory(prefix="finalcode_blocker_") as tmp:
        path = Path(tmp) / "in.json"
        if isinstance(payload, dict) and "raw" in payload:
            path.write_text(payload["raw"], encoding="utf-8")
        else:
            path.write_text(json.dumps({"findings": payload}), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(VERDICT), str(path), *extra],
                              capture_output=True, text=True, env=ENV)
        try:
            out = json.loads(proc.stdout)
        except json.JSONDecodeError:
            out = {}
        return proc.returncode, out, proc.stderr


def attest_file(tmp):
    p = Path(tmp) / "attest.json"
    p.write_text(json.dumps(ATTEST), encoding="utf-8")
    return str(p)


def must_raise(label, fn):
    try:
        fn()
    except v.VerdictInputError:
        return
    raise AssertionError(f"{label} must fail closed (VerdictInputError)")


def self_test():
    sec = F("FC-SEC-001")

    # 1. Every valid catalog profile: blocker forces NOT READY.
    for profile in list(v.PROFILES) + [None]:
        r = v.compute_verdict([sec], proposed="READY TO SHIP", profile=profile,
                              security_proof_result=PROOF_PASS)
        assert (r["verdict"], r["exit_code"]) == ("NOT READY", 2), (profile, r)
    # Unknown/custom profiles are rejected fail-closed (exit 3 at CLI), never
    # silently replaced with Default and never READY.
    for profile in ("custom-mvp", "does-not-exist", "mvp", ""):
        must_raise(f"unknown profile {profile!r}", lambda p=profile: v.compute_verdict(
            [sec], proposed="READY TO SHIP", profile=p, security_proof_result=PROOF_PASS))
    # Case canonicalization matches the resolver.
    r = v.compute_verdict([], proposed="READY TO SHIP", profile="sAaS", security_proof_result=PROOF_PASS,
                          proof_authenticated=True)
    assert r["profile"] == "SaaS" and r["verdict"] == "READY TO SHIP", r

    # 2. Override files cannot downgrade/reclassify a blocker.
    for kw in ({"severity_overrides": {"FC-SEC-001": "Informational"}},
               {"classification_overrides": {"FC-SEC-001": "Style Recommendation"}}):
        r = v.compute_verdict([sec], proposed="READY WITH WARNINGS",
                              security_proof_result=PROOF_PASS, **kw)
        assert r["verdict"] == "NOT READY" and r["bypass_attempts_ignored"], r

    # 3. Preserved originals expose upstream downgrades; discarded originals
    #    cannot be detected (documented trust boundary — see verdict.py).
    down = F("FC-SEC-001", severity="Low", original_severity="Critical")
    r = v.compute_verdict([down], proposed="READY TO SHIP", security_proof_result=PROOF_PASS)
    assert r["verdict"] == "NOT READY" and r["bypass_attempts_ignored"], r

    # 4. Classification integrity: contradictions fail closed, never silently pass.
    bad = [
        F("FC-SEC-001", category="Performance", classification="Confirmed Defect"),
        F("FC-PERF-001", category="Performance"),  # Security Vulnerability class + Performance cat (+ non-SEC id)
        F("FC-PERF-001", category="Performance", classification="Confirmed Defect", gate="Security"),
        F("FC-SEC-001", category="Security", classification="Confirmed Defect"),
    ]
    for b in bad:
        must_raise(f"contradictory {b['id']}", lambda b=b: v.compute_verdict([b], security_proof_result=PROOF_PASS))
    bare = F("FC-SEC-001")
    del bare["category"]
    must_raise("missing category", lambda: v.compute_verdict([bare], security_proof_result=PROOF_PASS))

    # 5. Correctly labeled non-security Critical passes to the policy layer.
    perf = F("FC-PERF-001", category="Performance", classification="Confirmed Defect")
    r = v.compute_verdict([perf], proposed="READY WITH WARNINGS", security_proof_result=PROOF_PASS,
                          proof_authenticated=True)
    assert r["verdict"] == "READY WITH WARNINGS" and r["non_security_critical"], r

    # 6. Multiple blockers named; unconfirmed candidates neither block nor confirm.
    r = v.compute_verdict([sec, F("FC-SEC-002"), F("FC-SEC-003", status="Needs Verification")],
                          proposed="READY TO SHIP", security_proof_result=PROOF_PASS)
    assert r["critical_security_blockers"] == ["FC-SEC-001", "FC-SEC-002"], r
    assert r["unconfirmed_critical_candidates"] == ["FC-SEC-003"]
    for status in ("Needs Verification", "Not Verified"):
        r = v.compute_verdict([F("FC-SEC-010", status=status)],
                              proposed="READY WITH WARNINGS", security_proof_result=PROOF_PASS,
                              proof_authenticated=True)
        assert (r["verdict"], r["exit_code"]) == ("READY WITH WARNINGS", 1), (status, r)

    # 7. Schema validation fail-closed: duplicates, bad enum values, malformed records.
    must_raise("duplicate ids", lambda: v.compute_verdict([sec, dict(sec)], security_proof_result=PROOF_PASS))
    must_raise("lowercase severity", lambda: v.compute_verdict([F("FC-SEC-001", severity="critical")], security_proof_result=PROOF_PASS))
    must_raise("bad status", lambda: v.compute_verdict([F("FC-SEC-001", status="Confirmedd")], security_proof_result=PROOF_PASS))
    must_raise("empty finding", lambda: v.compute_verdict([{}], security_proof_result=PROOF_PASS))
    must_raise("non-list findings", lambda: v.compute_verdict({"findings": []}, security_proof_result=PROOF_PASS))
    must_raise("bad original_severity", lambda: v.compute_verdict(
        [F("FC-SEC-001", severity="Low", original_severity="urgent")], security_proof_result=PROOF_PASS))

    # 8. Attestation: missing/skipped/fail prevent READY; blocker dominates regardless.
    must_raise("no attestation + READY", lambda: v.compute_verdict([], proposed="READY TO SHIP"))
    must_raise("skipped security", lambda: v.compute_verdict(
        [], proposed="READY TO SHIP",
        gate_attestation={"gates": [{"name": "security", "result": "skipped"}]}))
    must_raise("security fail + READY", lambda: v.compute_verdict(
        [], proposed="READY TO SHIP",
        gate_attestation={"gates": [{"name": "security", "result": "fail"}]}))
    must_raise("malformed attestation", lambda: v.compute_verdict(
        [], proposed="READY TO SHIP", gate_attestation={"gates": "security"}))
    r = v.compute_verdict([sec], proposed="READY TO SHIP")  # blocker needs no attestation to block
    assert r["verdict"] == "NOT READY", r

    # 9. Optional-Security profiles: exception required and recorded; never on mandatory profiles.
    for profile in sorted(v.OPTIONAL_SECURITY_PROFILES):
        must_raise(f"{profile} without attestation", lambda p=profile: v.compute_verdict(
            [], proposed="READY TO SHIP", profile=p))
        must_raise(f"{profile} free-text exception", lambda p=profile: v.compute_verdict(
            [], proposed="READY TO SHIP", profile=p,
            gate_attestation={"gates_executed": ["architecture"],
                              "security_exception": "no auth surface"}))
    must_raise("exception on API profile", lambda: v.compute_verdict(
        [], proposed="READY TO SHIP", profile="API",
        gate_attestation={"gates_executed": ["architecture"], "security_exception": "x"}))

    # 10. CLI end-to-end: exit codes, attestation file, override file, fail-closed inputs.
    with tempfile.TemporaryDirectory(prefix="finalcode_blocker_") as tmp:
        attest = attest_file(tmp)
        code, out, _ = cli([sec], "--proposed", "READY TO SHIP", "--gate-attestation", attest)
        assert code == 2 and out["critical_security_blockers"] == ["FC-SEC-001"], (code, out)
        # Caller attestation alone can no longer authorize READY (P21).
        code, out, _ = cli([], "--proposed", "READY TO SHIP", "--gate-attestation", attest)
        assert code == 3 and out["verdict"] is None and "INVALID_EVIDENCE" in out["error"], (code, out)
        code, out, _ = cli([F("FC-SEC-010", status="Needs Verification")],
                           "--proposed", "READY WITH WARNINGS", "--gate-attestation", attest)
        assert code == 3 and out["verdict"] is None, (code, out)
        # Free-text exception carrier is not authorization: fail closed.
        exc_file = Path(tmp) / "exc.json"
        exc_file.write_text(json.dumps(
            {"gates_executed": ["architecture"],
             "security_exception": "no auth surface"}), encoding="utf-8")
        code, out, _ = cli([], "--proposed", "READY TO SHIP", "--profile", "Library",
                           "--gate-attestation", str(exc_file))
        assert code == 3 and out["verdict"] is None, (code, out)
        # No attestation -> READY refused, exit 3.
        code, out, _ = cli([], "--proposed", "READY TO SHIP")
        assert code == 3 and out["verdict"] is None, (code, out)
        # Unknown --profile at finalization -> exit 3, never READY.
        code, out, _ = cli([], "--proposed", "READY TO SHIP", "--profile", "mvp",
                           "--gate-attestation", attest)
        assert code == 3 and out["verdict"] is None and "unknown profile" in out["error"], (code, out)
        code, out, _ = cli([sec], "--proposed", "READY TO SHIP", "--profile", "custom-x",
                           "--gate-attestation", attest)
        assert code == 3 and out["verdict"] is None, (code, out)
        # Mislabeled blocker -> integrity failure exit 3, never READY.
        code, out, _ = cli([F("FC-SEC-001", category="Performance",
                              classification="Confirmed Defect")],
                           "--gate-attestation", attest)
        assert code == 3 and out["verdict"] is None and "FC-SEC-001" in out["error"], (code, out)
        # Empty findings object (no key) -> exit 3.
        code, out, _ = cli({"raw": "{}"}, "--gate-attestation", attest)
        assert code == 3 and out["verdict"] is None, (code, out)
        # Malformed JSON -> exit 3.
        code, out, _ = cli({"raw": "{not json"})
        assert code == 3 and out["verdict"] is None, (code, out)
        # Override file attempt via CLI still blocks with recorded attempt.
        sev = Path(tmp) / "sev.json"
        sev.write_text(json.dumps({"FC-SEC-001": "Low"}), encoding="utf-8")
        code, out, _ = cli([sec], "--proposed", "READY WITH WARNINGS",
                           "--gate-attestation", attest, "--severity-overrides", str(sev))
        assert code == 2 and out["bypass_attempts_ignored"], (code, out)
    # Missing input file -> exit 3.
    proc = subprocess.run([sys.executable, str(VERDICT), "/nonexistent/findings.json"],
                          capture_output=True, text=True, env=ENV)
    assert proc.returncode == 3 and "READY TO SHIP" not in proc.stdout, (proc.returncode, proc.stdout)

    print("test_security_blocker self-test OK (profiles, integrity, attestation, overrides, fail-closed CLI)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_security_blocker.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
