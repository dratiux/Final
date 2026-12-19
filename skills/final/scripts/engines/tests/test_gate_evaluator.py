"""P22 tests: Gate Criteria shadow evaluator (deterministic, stdlib only).

Covers every shadow status, missing/malformed/contradictory evidence,
unknown and missing profile applicability, explicit NOT_APPLICABLE,
case normalization, duplicate/conflicting criteria definitions, stable
repeated output, tampered evidence, attempted trust escalation, shadow
failure isolation from the existing verdict, and preservation of the
existing Confirmed-Critical blocker plus non-zero bypass refusal.

Usage:
    python3 test_gate_evaluator.py --self-test
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import gate_evaluator as ge  # noqa: E402
import verdict as v  # noqa: E402
from profile_resolution import PROFILES  # noqa: E402

ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
TS = "2026-12-18T00:00:00Z"
TRUSTED = {"valid": True, "trusted": True, "trust_class": "protected",
           "reasons": [], "run_id": "t1", "manifest_digest": "0" * 64,
           "scan_evidence": {"observations": [], "manifest_digest": "0" * 64,
                             "run_id": "t1", "report_path": None,
                             "report_sha256": None}}
CRITERIA = ge.load_criteria()


def F(fid, severity="Low", status="Confirmed", category="Testing",
      classification="Confirmed Defect", **extra):
    f = {"id": fid, "severity": severity, "status": status,
         "category": category, "classification": classification,
         "evidence": "e", "affected_files": ["a.py"], "impact": "i",
         "root_cause": "r", "preventive_recommendation": "p",
         "recommended_fix": "x", "verification_method": "v",
         "confidence": "High"}
    f.update(extra)
    return f


def SEC(fid="FC-SEC-001", severity="Critical", status="Confirmed", **extra):
    category = extra.pop("category", "Security")
    classification = extra.pop("classification", "Security Vulnerability")
    return F(fid, severity=severity, status=status, category=category,
             classification=classification, **extra)


def by_gate(artifact):
    return {g["gate_id"]: g for g in artifact["gates"]}


def ev(findings, profile="API", **kw):
    kw.setdefault("evaluated_at", TS)
    return ge.evaluate(findings, profile=profile, criteria=CRITERIA, **kw)


def assert_raises_criteria(fn, label):
    try:
        fn()
    except ge.GateCriteriaError:
        return
    raise AssertionError(f"{label} must raise GateCriteriaError")


def criteria_errors(mutator):
    data = copy.deepcopy(CRITERIA)
    mutator(data)
    return ge.validate_criteria(data)


def run_cli(args, cwd=None):
    proc = subprocess.run([sys.executable, str(HERE.parent / "gate_evaluator.py"), *args],
                          capture_output=True, text=True, env=ENV, cwd=cwd)
    try:
        return proc.returncode, json.loads(proc.stdout)
    except json.JSONDecodeError:
        return proc.returncode, {}


def self_test():
    # --- Shipped criteria: shape, inventory, applicability completeness ---
    assert ge.validate_criteria(CRITERIA) == [], ge.validate_criteria(CRITERIA)
    assert [g["id"] for g in CRITERIA["gates"]] == list(ge.EXPECTED_GATE_IDS)
    assert len(CRITERIA["gates"]) == 13
    for gate in CRITERIA["gates"]:
        assert set(gate["profile_applicability"]) == set(PROFILES), gate["id"]
    assert len(CRITERIA["unresolved_applicability"]) == 26
    unresolved = {(u["profile"], u["gate_id"])
                  for u in CRITERIA["unresolved_applicability"]}
    # ADR-002/D-11: Open Source Accessibility/UI explicitly unresolved.
    assert ("Open Source", "accessibility") in unresolved
    assert ("Open Source", "ui-consistency") in unresolved
    # Conditional Brand Website Type Safety is unresolved, not N/A.
    assert ("Brand Website", "type-safety") in unresolved
    # Security is optional exactly for the five verdict bypass profiles.
    sec_app = next(g for g in CRITERIA["gates"] if g["id"] == "security")
    optional_sec = {p for p, a in sec_app["profile_applicability"].items()
                    if a == "optional"}
    assert optional_sec == set(v.OPTIONAL_SECURITY_PROFILES), optional_sec

    # --- Every status is reachable -------------------------------------
    clean = ev([])
    g = by_gate(clean)
    assert g["testing"]["status"] == "PASS" and g["testing"]["applicability"] == "mandatory"
    assert g["security"]["status"] == "MISSING_EVIDENCE"  # no proof supplied
    assert g["dead-code"]["status"] == "MISSING_EVIDENCE"  # API: unlisted
    assert g["dead-code"]["applicability"] == "unknown"

    trusted = ev([], security_proof_result=TRUSTED)
    assert by_gate(trusted)["security"]["status"] == "PASS"

    warn = ev([F("FC-PERF-001", severity="High", category="Performance")])
    assert by_gate(warn)["performance"]["status"] == "WARN"

    fail = ev([F("FC-PERF-001", severity="Critical", category="Performance")])
    assert by_gate(fail)["performance"]["status"] == "FAIL"
    # Non-security FAIL is shadow-descriptive only: verdict unchanged.
    r = v.compute_verdict(fail["gates"] and [F("FC-PERF-001", severity="Critical",
                                              category="Performance")],
                          proposed="READY WITH WARNINGS", profile="API",
                          security_proof_result=TRUSTED, proof_authenticated=True)
    assert (r["verdict"], r["exit_code"]) == ("READY WITH WARNINGS", 1), r

    na = ev([], profile="Library")
    gna = by_gate(na)
    assert gna["accessibility"]["status"] == "NOT_APPLICABLE"
    assert gna["accessibility"]["applicability"] == "not_applicable"
    assert gna["ui-consistency"]["status"] == "NOT_APPLICABLE"
    # N/A comes from explicit exclusion, even with evidence present/absent.
    na2 = ev([F("FC-A11Y-001", severity="Critical", category="Accessibility")],
             profile="Library")
    assert by_gate(na2)["accessibility"]["status"] == "NOT_APPLICABLE"

    invalid = ev([F("FC-TEST-001", severity="critical")])
    assert by_gate(invalid)["testing"]["status"] == "INVALID_EVIDENCE"

    # --- Missing vs empty evidence --------------------------------------
    missing = ev(None)
    gm = by_gate(missing)
    assert gm["testing"]["status"] == "MISSING_EVIDENCE"
    assert gm["testing"]["evidence_missing"] == ["findings"]
    assert gm["testing"]["evidence_refs"] == []
    assert by_gate(ev([]))["testing"]["status"] == "PASS"  # [] != missing

    # --- Malformed / contradictory evidence ------------------------------
    for bad_findings, label in (
            ("not-a-list", "non-list findings"),
            ([{"id": "FC-TEST-001"}], "schema-incomplete finding"),
            ([F("FC-TEST-001"), F("FC-TEST-001")], "duplicate finding ids"),
            ([F("FC-TEST-001", status="Confirmedd")], "bad status enum")):
        art = ev(bad_findings)
        assert by_gate(art)["testing"]["status"] == "INVALID_EVIDENCE", label
    contradiction = ev([F("FC-TEST-001", gate="Performance",
                         category="Testing")])
    gc = by_gate(contradiction)
    assert gc["testing"]["status"] == "INVALID_EVIDENCE", gc["testing"]
    assert gc["performance"]["status"] == "INVALID_EVIDENCE", gc["performance"]
    sec_contra = ev([SEC(category="Performance",
                         classification="Confirmed Defect")],
                    security_proof_result=TRUSTED)
    assert by_gate(sec_contra)["security"]["status"] == "INVALID_EVIDENCE"
    # Preserved original_severity exposes an upstream downgrade attempt.
    downgraded = ev([SEC(severity="Low", original_severity="Critical")],
                    security_proof_result=TRUSTED)
    assert by_gate(downgraded)["security"]["status"] == "FAIL"
    # Unconfirmed Critical neither FAILs the gate nor blocks the verdict.
    unconf = ev([SEC(status="Needs Verification")], security_proof_result=TRUSTED)
    assert by_gate(unconf)["security"]["status"] == "PASS"
    assert "unconfirmed_findings_present_not_counted" in \
        by_gate(unconf)["security"]["reason_codes"]

    # --- Unknown / missing profile applicability -------------------------
    for profile, expected in (("mvp", "INVALID_EVIDENCE"),
                              (None, "MISSING_EVIDENCE"),
                              (42, "INVALID_EVIDENCE"),
                              ("", "INVALID_EVIDENCE")):
        art = ev([], profile=profile)
        assert all(x["applicability"] == "unknown" for x in art["gates"]), profile
        assert all(x["status"] == expected for x in art["gates"]), (profile, art["summary"])
        assert all(x["status"] not in ("PASS", "NOT_APPLICABLE") for x in art["gates"])
    # Canonical-profile gaps are explicit, per-gate, and never PASS/N/A.
    oss = ev([], profile="Open Source")
    go = by_gate(oss)
    assert go["accessibility"]["applicability"] == "unknown"
    assert go["accessibility"]["status"] == "MISSING_EVIDENCE"
    assert {(u["gate_id"]) for u in oss["unresolved_applicability"]} >= \
        {"accessibility", "ui-consistency", "dead-code"}
    brand = ev([], profile="Brand Website")
    assert by_gate(brand)["type-safety"]["applicability"] == "unknown"
    assert by_gate(brand)["type-safety"]["status"] == "MISSING_EVIDENCE"

    # --- Case normalization (profile, gate, category tokens) -------------
    norm = ev([F("FC-SEC-001", severity="High", category="SECURITY",
                 classification="Security Vulnerability", gate="Security Gate")],
              profile="api", security_proof_result=TRUSTED)
    gn = by_gate(norm)
    assert norm["profile"] == "API"
    assert gn["security"]["status"] == "WARN", gn["security"]
    assert gn["security"]["evidence_refs"] == ["FC-SEC-001"]
    norm2 = ev([F("FC-CODE-001", category="code_quality")], profile="Saas")
    assert by_gate(norm2)["code-quality"]["status"] == "PASS"
    # Severity/status enums are NOT normalized (verdict parity): invalid.
    bad_case = ev([F("FC-TEST-001", severity="CRITICAL")])
    assert by_gate(bad_case)["testing"]["status"] == "INVALID_EVIDENCE"

    # --- Duplicate / conflicting criteria definitions --------------------
    def dup_id(d):
        d["gates"][1]["id"] = d["gates"][0]["id"]
    assert any("duplicate gate id" in e for e in criteria_errors(dup_id))

    def alias_collision(d):
        d["gates"][1]["aliases"].append("Architecture")
    assert any("conflicting gate definition" in e
               for e in criteria_errors(alias_collision))

    def missing_gate(d):
        d["gates"] = d["gates"][:-1]
    assert any("exactly 13" in e for e in criteria_errors(missing_gate))

    def new_blocker(d):
        d["gates"][0]["blocking"] = dict(ge.EXPECTED_BLOCKING)
    assert any("non-security gates must be non-blocking" in e
               for e in criteria_errors(new_blocker))

    def weakened_security(d):
        d["gates"][8]["blocking"] = dict(ge.NON_BLOCKING)
    assert any("existing verdict rule" in e
               for e in criteria_errors(weakened_security))

    def bad_threshold(d):
        d["gates"][0]["warn_at"] = "Critical"
    assert any("warn_at must be strictly below fail_at" in e
               for e in criteria_errors(bad_threshold))

    def matrix_gap(d):
        del d["gates"][0]["profile_applicability"]["API"]
    assert any("canonical profiles" in e for e in criteria_errors(matrix_gap))

    def unresolved_drift(d):
        d["unresolved_applicability"] = d["unresolved_applicability"][:-1]
    assert any("unresolved_applicability must list exactly" in e
               for e in criteria_errors(unresolved_drift))

    def bad_schema(d):
        d["schema_version"] = 2
    assert any("schema_version must be 1" in e for e in criteria_errors(bad_schema))

    def shadow_regression(d):
        d["shadow_only"] = True
    assert any("shadow_only must be false" in e for e in criteria_errors(shadow_regression))

    # Invalid criteria: evaluator raises, fabricates no artifact.
    broken = copy.deepcopy(CRITERIA)
    broken["gates"] = broken["gates"][:-1]
    assert_raises_criteria(
        lambda: ge.evaluate([], profile="API", criteria=broken), "broken criteria")

    # --- Stable output across repeated evaluations -----------------------
    findings = [F("FC-PERF-002", severity="High", category="Performance"),
                F("FC-TEST-001"),
                SEC(severity="Low")]
    first = json.dumps(ev(findings, security_proof_result=TRUSTED), sort_keys=True)
    second = json.dumps(ev(list(reversed(findings)),
                           security_proof_result=TRUSTED), sort_keys=True)
    assert first == second, "repeated/shuffled evaluation must be byte-stable"

    # --- Tampered evidence & attempted trust escalation ------------------
    forged_claims = ev([F("FC-TEST-001", gate_result="FAIL", trusted=True,
                          security_state="PASS")])
    assert by_gate(forged_claims)["testing"]["status"] == "PASS"  # claims ignored
    assert by_gate(forged_claims)["security"]["status"] == "MISSING_EVIDENCE"

    hand = {"gates": [{"name": "security", "result": "pass"}]}
    escalations = (
        ({"valid": True, "trusted": True, "trust_class": "unprotected",
          "reasons": [], "run_id": "x", "manifest_digest": "0" * 64},
         "trusted claim with unprotected class"),
        ({"valid": True, "trusted": True, "trust_class": "protected",
          "reasons": [], "run_id": "x", "manifest_digest": "short"},
         "trusted claim with forged digest"),
        ({"valid": False, "trusted": True, "trust_class": "protected",
          "reasons": [], "run_id": "x", "manifest_digest": "0" * 64},
         "trusted claim without validity"),
        ({"valid": True, "trusted": False, "trust_class": "protected",
          "reasons": [], "run_id": "x", "manifest_digest": "0" * 64},
         "valid but untrusted (Class 0) proof"),
        ({"valid": False, "trusted": False, "trust_class": "unprotected",
          "reasons": ["tampered"], "run_id": "x", "manifest_digest": None},
         "invalid proof"),
        ("hand-attestation", "attestation-shaped proof result"),
        (hand, "hand-written attestation as proof result"),
    )
    for proof_result, label in escalations:
        art = ev([], security_proof_result=proof_result)
        assert by_gate(art)["security"]["status"] == "INVALID_EVIDENCE", label
    # Exception attempts: unauthorized profile, malformed exception.
    assert by_gate(ev([], security_exception="try anyway"))["security"]["status"] \
        == "INVALID_EVIDENCE"
    assert by_gate(ev([], profile="Library",
                     security_exception=""))["security"]["status"] \
        == "INVALID_EVIDENCE"
    # Invalid proof + approved bypass fails closed (never BYPASS->PASS).
    invalid_proof = {"valid": False, "trusted": False,
                     "trust_class": "unprotected", "reasons": ["bad"],
                     "run_id": "x", "manifest_digest": None}
    art = ev([], profile="Library", security_proof_result=invalid_proof,
             security_exception="no auth surface")
    assert by_gate(art)["security"]["status"] == "INVALID_EVIDENCE"
    # An exception is never an authorized bypass: INVALID_EVIDENCE, never PASS/WARN.
    bypass = ev([], profile="Library", security_exception="no auth surface")
    gb = by_gate(bypass)["security"]
    assert gb["status"] == "INVALID_EVIDENCE", gb
    assert "security_exception_not_owner_authorized" in gb["reason_codes"]

    # --- Existing verdict semantics preserved (shadow isolation) ---------
    blocker = SEC()
    for profile in list(PROFILES) + [None]:
        r = v.compute_verdict([blocker], proposed="READY TO SHIP",
                              profile=profile, security_proof_result=TRUSTED)
        assert (r["verdict"], r["exit_code"]) == ("NOT READY", 2), (profile, r)
    assert by_gate(ev([blocker], security_proof_result=TRUSTED))["security"]["status"] == "FAIL"
    # Blocker dominates even an invalid proof, in shadow as in verdict.
    assert by_gate(ev([blocker], security_proof_result=invalid_proof))["security"]["status"] == "FAIL"
    # Trusted PASS and untrusted-proof refusal semantics unchanged.
    r = v.compute_verdict([], proposed="READY TO SHIP", profile="API",
                          security_proof_result=TRUSTED, proof_authenticated=True)
    assert (r["verdict"], r["security_state"], r["exit_code"]) == \
        ("READY TO SHIP", "PASS", 0), r
    try:
        v.compute_verdict([], proposed="READY TO SHIP", profile="Library",
                          security_exception="no auth surface")
        raise AssertionError("free-text bypass must fail closed")
    except v.VerdictInputError:
        pass
    # Advisory artifacts never claim verdict authority.
    for art in (trusted, bypass):
        assert art["shadow"] is False and art["authoritative"] is False
        assert art["authority"] == ge.AUTHORITY
        assert "verdict" not in art

    # The evaluator is in the verdict path: Testing and Documentation warnings
    # appear in the final verdict without changing the verdict or exit code.
    with tempfile.TemporaryDirectory(prefix="gate_wired_") as td:
        wired = v.compute_verdict([], proposed="READY TO SHIP", profile="API",
                                  target=td, security_proof_result=TRUSTED,
                                  proof_authenticated=True)
        assert (wired["verdict"], wired["exit_code"]) == ("READY TO SHIP", 0), wired
        assert {w["gate_id"] for w in wired["gate_warnings"]} >= {"testing", "documentation"}, wired["gate_warnings"]
        assert wired["gate_evaluation"]["authority"] == ge.AUTHORITY
        assert wired["gate_evaluation"]["target"] == str(Path(td).resolve())

    # --- CLI: shadow run, failure isolation, proof re-verification -------
    with tempfile.TemporaryDirectory(prefix="gate_eval_") as tmp:
        tmp = Path(tmp)
        findings_path = tmp / "findings.json"
        findings_path.write_text(json.dumps({"findings": [
            F("FC-PERF-001", severity="High", category="Performance")]}))
        code, out = run_cli([str(findings_path), "--profile", "API",
                             "--evaluated-at", TS])
        assert code == 0 and out["shadow"] is False, (code, out)
        assert by_gate(out)["performance"]["status"] == "WARN"
        assert by_gate(out)["security"]["status"] == "MISSING_EVIDENCE"

        # Missing findings file -> explicit invalid evidence, artifact kept.
        code, out = run_cli([str(tmp / "absent.json"), "--profile", "API",
                             "--evaluated-at", TS])
        assert code == 0 and by_gate(out)["testing"]["status"] \
            == "INVALID_EVIDENCE", (code, out)

        # Tampered criteria -> evaluator fails closed (exit 3, no gates),
        # while the existing verdict on the same findings is unchanged.
        broken_path = tmp / "broken-criteria.json"
        broken_data = copy.deepcopy(CRITERIA)
        broken_data["gates"][0]["blocking"] = dict(ge.EXPECTED_BLOCKING)
        broken_path.write_text(json.dumps(broken_data))
        code, out = run_cli([str(findings_path), "--profile", "API",
                             "--criteria", str(broken_path)])
        assert code == 3 and out.get("ok") is False and "gates" not in out, (code, out)
        blocker_path = tmp / "blocker.json"
        blocker_path.write_text(json.dumps({"findings": [blocker]}))
        proc = subprocess.run([sys.executable, str(HERE.parent / "verdict.py"),
                               str(blocker_path), "--proposed", "READY TO SHIP",
                               "--profile", "API"],
                              capture_output=True, text=True, env=ENV)
        assert proc.returncode == 2, (proc.returncode, proc.stdout)

        # Tampered proof bundle via CLI: re-verified, never trusted.
        proof_path = tmp / "proof.json"
        proof_path.write_text(json.dumps({
            "artifact": "final.security-proof/1", "version": "1",
            "trust_class": "protected"}))
        code, out = run_cli([str(findings_path), "--profile", "API",
                             "--security-proof", str(proof_path),
                             "--evaluated-at", TS])
        assert code == 0, (code, out)
        assert by_gate(out)["security"]["status"] == "INVALID_EVIDENCE"

        # Unknown profile via CLI: explicit artifact, never PASS/N/A.
        code, out = run_cli([str(findings_path), "--profile", "mvp",
                             "--evaluated-at", TS])
        assert code == 0 and all(x["status"] == "INVALID_EVIDENCE"
                                 for x in out["gates"]), (code, out)

    print("test_gate_evaluator self-test OK (all statuses, applicability, "
          "evidence integrity, criteria conflicts, stability, tamper/"
          "escalation, shadow isolation, verdict preservation)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_gate_evaluator.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
