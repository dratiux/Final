"""Canonical final verdict runner — non-overridable Critical security blocker.

This is the single authoritative finalization step (see SKILL.md Phase 5):
validate the complete findings set (via validate_findings.py), validate the
Security Gate attestation, then compute the verdict. Its JSON output is the
verdict of record; no prose decision may replace it.

Hard rule: a *confirmed Critical security finding* always forces NOT READY
(exit 2), under every valid catalog profile and regardless of
severity/classification overrides, OVERRIDES.md entries, or policy
settings. An unknown --profile is rejected here (exit 3) via the canonical
catalog in profile_resolution.py — never silently replaced with Default.
Invalid or ambiguous input fails closed with exit 3 and never produces a
READY verdict.

Security classification integrity
---------------------------------
A finding is security-related only when its metadata agrees. Security
signals: FC-SEC- ID prefix, classification "Security Vulnerability",
category or gate identifying Security. Non-security signals: any of those
fields present with a non-security value. For Critical findings:

* security signals only            -> blocker (if Confirmed) / candidate
* non-security signals only        -> non-security Critical
* both kinds present (contradiction) -> integrity error, exit 3
* no usable security metadata      -> integrity error, exit 3

Labels are never silently rewritten; ambiguous records are rejected with
the affected IDs. An FC-SEC ID alone does not prove a vulnerability —
status/severity still govern confirmation.

Override integrity
------------------
Findings may carry ``original_severity`` / ``original_classification``
(the values before any upstream override). When present they are validated
and used for blocker detection, so an upstream downgrade that discarded
the originals is detectable only if the originals were preserved here or
passed via --severity-overrides/--classification-overrides files. If
originals were discarded entirely, no final-layer check can detect the
downgrade; that trust boundary is documented in
references/release-engine.md.

Security Gate attestation
-------------------------
A READY verdict (SHIP or WITH WARNINGS) requires attestation JSON proving
the Security Gate executed, e.g.::

    {"gates": [{"name": "security", "result": "pass", "evidence": "run 2026-…"}]}

or ``{"gates_executed": ["security", …]}``. Missing, malformed, skipped, or
contradictory attestation prevents READY (exit 3). Profiles that mark
Security optional additionally require an explicit ``security_exception``
string in the attestation to certify READY without the gate; the exception
is recorded in the output. Attestation proves execution was *declared*;
it does not prove findings were complete.

Usage:
    python3 verdict.py findings.json --proposed "READY TO SHIP" \
        [--profile api] [--gate-attestation attestation.json] \
        [--severity-overrides FILE] [--classification-overrides FILE] \
        [--self-test]

Exit codes: 0 READY TO SHIP, 1 READY WITH WARNINGS, 2 NOT READY,
3 invalid input / integrity failure (fail-closed; never READY). Stdlib only.
"""
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_findings import validate as validate_findings_schema  # noqa: E402
from profile_resolution import PROFILES, canonical_profile  # noqa: E402  (single catalog/resolver)

VERDICTS = {"READY TO SHIP": 0, "READY WITH WARNINGS": 1, "NOT READY": 2}
# Profiles whose catalog entry lists Security under Optional Gates
# (core/certification-profiles.md).
OPTIONAL_SECURITY_PROFILES = {"Library", "CLI", "Open Source", "Internal Tool", "Experimental"}
SECURITY_CATEGORIES = {"security", "sec"}
SEVERITIES = {"Critical", "High", "Medium", "Low", "Informational"}
CLASSIFICATIONS = {"Confirmed Defect", "Security Vulnerability",
                   "Engineering Recommendation", "Architectural Suggestion",
                   "Style Recommendation"}


class VerdictInputError(Exception):
    """Invalid, malformed, contradictory, or incomplete input (fail-closed)."""


def _signals(finding):
    """Return (security_signals, non_security_signals) for one finding."""
    sec, nonsec = set(), set()
    fid = str(finding.get("id") or "")
    if fid.startswith("FC-SEC-"):
        sec.add("id")
    elif fid.startswith("FC-"):
        nonsec.add("id")
    classification = finding.get("classification")
    if classification == "Security Vulnerability":
        sec.add("classification")
    elif classification:
        nonsec.add("classification")
    for field in ("category", "gate"):
        value = finding.get(field)
        if isinstance(value, str) and value.strip():
            (sec if value.strip().lower() in SECURITY_CATEGORIES else nonsec).add(field)
    return sec, nonsec


def validate_inputs(findings, gate_attestation, severity_overrides,
                    classification_overrides):
    """Schema + integrity validation. Raises VerdictInputError (fail-closed)."""
    if not isinstance(findings, list):
        raise VerdictInputError("findings must be a list of finding records")
    errors = list(validate_findings_schema(findings))
    for f in findings:
        if not isinstance(f, dict):
            continue  # schema validator already flags non-dict entries via fields
        for field, allowed in (("original_severity", SEVERITIES),
                               ("original_classification", CLASSIFICATIONS)):
            value = f.get(field)
            if value is not None and value not in allowed:
                errors.append(f"{f.get('id', '?')}: invalid {field} {value!r}")
        if not isinstance(f.get("category"), str):
            errors.append(f"{f.get('id', '?')}: category must be a string")
    for name, overrides in (("severity_overrides", severity_overrides),
                            ("classification_overrides", classification_overrides)):
        if overrides is None:
            continue
        if not isinstance(overrides, dict):
            raise VerdictInputError(f"{name} must be a mapping of finding id to value")
        allowed = SEVERITIES if name == "severity_overrides" else CLASSIFICATIONS
        for fid, value in overrides.items():
            if value not in allowed:
                errors.append(f"{name}: {fid}: invalid value {value!r}")
    # Classification integrity for Critical findings (any status).
    for f in findings:
        if not isinstance(f, dict) or f.get("severity") != "Critical" \
                and f.get("original_severity") != "Critical":
            continue
        sec, nonsec = _signals(f)
        if sec and nonsec:
            errors.append(
                f"{f.get('id', '?')}: contradictory security metadata "
                f"(security: {sorted(sec)}; non-security: {sorted(nonsec)})")
        elif not sec and not nonsec:
            errors.append(f"{f.get('id', '?')}: Critical finding has no usable "
                          "security metadata (id/category/gate/classification)")
    _validate_attestation_shape(gate_attestation)
    if errors:
        raise VerdictInputError("; ".join(errors))


def _security_attestation(gate_attestation):
    """Return (executed: bool, result: str|None, exception: str|None)."""
    if gate_attestation is None:
        return False, None, None
    exception = gate_attestation.get("security_exception")
    if not isinstance(exception, str) or not exception.strip():
        exception = None
    entries = gate_attestation.get("gates")
    if entries is None:
        names = gate_attestation.get("gates_executed") or []
        names = [str(n).strip().lower() for n in names]
        return "security" in names, ("pass" if "security" in names else None), exception
    for entry in entries:
        if isinstance(entry, dict) and str(entry.get("name", "")).strip().lower() == "security":
            result = str(entry.get("result", "")).strip().lower()
            return result not in ("", "skipped", "not_run", "not-run", "skipped".strip()), \
                (result or None), exception
    return False, None, exception


def _validate_attestation_shape(gate_attestation):
    if gate_attestation is None:
        return
    if not isinstance(gate_attestation, dict):
        raise VerdictInputError("gate attestation must be a JSON object")
    gates = gate_attestation.get("gates")
    if gates is not None:
        if not isinstance(gates, list):
            raise VerdictInputError("attestation 'gates' must be a list")
        for entry in gates:
            if not isinstance(entry, dict) or not entry.get("name"):
                raise VerdictInputError("each attestation gate needs a 'name'")
            if str(entry.get("name")).strip().lower() == "security" \
                    and not str(entry.get("result", "")).strip():
                raise VerdictInputError("security attestation needs a 'result'")
    elif "gates_executed" in gate_attestation \
            and not isinstance(gate_attestation["gates_executed"], list):
        raise VerdictInputError("attestation 'gates_executed' must be a list")
    if "security_exception" in gate_attestation \
            and not isinstance(gate_attestation["security_exception"], str):
        raise VerdictInputError("attestation 'security_exception' must be a string")


def _effective(finding, field, original_field):
    original = finding.get(original_field)
    return original if original is not None else finding.get(field)


def classify(findings):
    blockers, candidates, non_security = [], [], []
    for f in findings:
        severity = _effective(f, "severity", "original_severity")
        if severity != "Critical":
            continue
        confirmed = f.get("status") == "Confirmed"
        sec, _ = _signals(f)
        if sec:
            (blockers if confirmed else candidates).append(f.get("id", "?"))
        elif confirmed:
            non_security.append(f.get("id", "?"))
    return blockers, candidates, non_security


def compute_verdict(findings, proposed=None, profile=None,
                    severity_overrides=None, classification_overrides=None,
                    gate_attestation=None):
    """Validate inputs, then compute the authoritative verdict.

    Raises VerdictInputError on any invalid/ambiguous input (fail-closed).
    The profile argument is validated against the canonical catalog via
    profile_resolution.canonical_profile (case-insensitive): unknown or
    non-string profiles are rejected (exit 3 at the CLI), never silently
    replaced with Default; valid names are normalized to catalog spelling.
    """
    if profile is not None:
        canonical = canonical_profile(profile)
        if canonical is None:
            raise VerdictInputError(
                f"unknown profile {profile!r}; must be one of: {', '.join(PROFILES)}")
        profile = canonical
    validate_inputs(findings, gate_attestation, severity_overrides,
                    classification_overrides)
    blockers, candidates, non_security = classify(findings)

    bypass_attempts = []
    by_id = {f.get("id"): f for f in findings}
    for fid in blockers:
        if fid in (severity_overrides or {}):
            bypass_attempts.append(
                f"{fid}: severity override ignored; confirmed Critical "
                "security findings cannot be downgraded")
        if fid in (classification_overrides or {}):
            bypass_attempts.append(
                f"{fid}: classification override ignored; confirmed Critical "
                "security findings cannot be reclassified away")
        original = by_id.get(fid, {})
        if original.get("original_severity") is not None \
                and original.get("original_severity") != original.get("severity"):
            bypass_attempts.append(
                f"{fid}: upstream severity downgrade from "
                f"{original['original_severity']!r} detected via preserved "
                "original_severity; blocker retained")

    executed, sec_result, exception = _security_attestation(gate_attestation)
    limitations = []
    if profile in OPTIONAL_SECURITY_PROFILES and not executed and exception:
        limitations.append(
            f"profile {profile!r} marks Security optional; READY certified "
            f"under documented exception: {exception}")

    reasons = []
    if blockers:
        verdict = "NOT READY"
        reasons.append(
            "Confirmed Critical security finding(s) block release under every "
            f"profile: {', '.join(blockers)}")
    else:
        if proposed in VERDICTS:
            verdict = proposed
        else:
            has_high = any(f.get("status") == "Confirmed" and f.get("severity") == "High"
                           for f in findings)
            verdict = "READY WITH WARNINGS" if has_high else "READY TO SHIP"
        if verdict in ("READY TO SHIP", "READY WITH WARNINGS"):
            if not executed and not exception:
                raise VerdictInputError(
                    "missing Security Gate attestation: a READY verdict "
                    "requires evidence the Security Gate executed")
            if not executed and exception and profile not in OPTIONAL_SECURITY_PROFILES:
                raise VerdictInputError(
                    "security_exception is only honored for profiles that mark "
                    f"Security optional; {profile!r} does not")
            if executed and sec_result == "fail" and verdict != "NOT READY":
                raise VerdictInputError(
                    "contradictory attestation: Security Gate result is 'fail' "
                    "but the proposed verdict is READY")
        reasons.append("no confirmed Critical security blocker present")
    if candidates:
        reasons.append(
            f"unconfirmed Critical security candidate(s) do not block and were "
            f"not treated as confirmed: {', '.join(candidates)}")
    if non_security:
        reasons.append(
            f"non-security Critical finding(s) handled by gate/policy layer: "
            f"{', '.join(non_security)}")
    reasons.extend(bypass_attempts)
    reasons.extend(limitations)

    return {
        "verdict": verdict,
        "exit_code": VERDICTS[verdict],
        "profile": profile,
        "profile_in_catalog": profile in PROFILES if profile else None,
        "security_gate_attested": executed,
        "security_exception": exception if not executed else None,
        "critical_security_blockers": blockers,
        "unconfirmed_critical_candidates": candidates,
        "non_security_critical": non_security,
        "bypass_attempts_ignored": bypass_attempts,
        "limitations": limitations,
        "reasons": reasons,
    }


def _finding(fid, severity, status="Confirmed", category="Security",
             classification="Security Vulnerability", **extra):
    f = {"id": fid, "severity": severity, "status": status,
         "category": category, "classification": classification,
         "evidence": "e", "affected_files": ["a"], "impact": "i",
         "root_cause": "r", "preventive_recommendation": "p",
         "recommended_fix": "x", "verification_method": "v",
         "confidence": "High"}
    f.update(extra)
    return f


ATTEST = {"gates": [{"name": "security", "result": "pass", "evidence": "run-1"}]}


def _must_raise(fn, label):
    try:
        fn()
    except VerdictInputError:
        return
    raise AssertionError(f"{label} must raise VerdictInputError")


def self_test():
    sec = _finding("FC-SEC-001", "Critical")

    for profile in list(PROFILES) + [None]:
        r = compute_verdict([sec], proposed="READY TO SHIP", profile=profile,
                            gate_attestation=ATTEST)
        assert r["verdict"] == "NOT READY" and r["exit_code"] == 2, (profile, r)
    # Unknown profiles fail closed (never silently replaced with Default);
    # case-insensitive spellings canonicalize to the catalog form.
    for bad_profile in ("custom-mvp", "does-not-exist", "mvp", 42):
        _must_raise(lambda p=bad_profile: compute_verdict(
            [sec], proposed="READY TO SHIP", profile=p, gate_attestation=ATTEST),
            f"unknown profile {bad_profile!r}")
    r = compute_verdict([], proposed="READY TO SHIP", profile="api",
                        gate_attestation=ATTEST)
    assert r["profile"] == "API" and r["profile_in_catalog"] is True, r

    r = compute_verdict([sec], severity_overrides={"FC-SEC-001": "Low"})
    assert r["verdict"] == "NOT READY" and r["bypass_attempts_ignored"], r
    r = compute_verdict([sec], classification_overrides={"FC-SEC-001": "Style Recommendation"})
    assert r["verdict"] == "NOT READY" and r["bypass_attempts_ignored"], r

    # Preserved originals expose an upstream downgrade.
    downgraded = _finding("FC-SEC-001", "Low", original_severity="Critical")
    r = compute_verdict([downgraded], proposed="READY TO SHIP", gate_attestation=ATTEST)
    assert r["verdict"] == "NOT READY" and any("original_severity" in b
                                               for b in r["bypass_attempts_ignored"]), r

    # Classification integrity: contradictions and missing metadata fail closed.
    for bad, label in (
            (_finding("FC-SEC-001", "Critical", category="Performance",
                      classification="Confirmed Defect"), "SEC id + Performance"),
            (_finding("FC-PERF-001", "Critical", category="Performance"), "SEC classification + Performance category"),
            (_finding("FC-PERF-001", "Critical", category="Performance",
                      classification="Confirmed Defect", gate="Security"), "Security gate + contradictory labels")):
        _must_raise(lambda b=bad: compute_verdict([b], gate_attestation=ATTEST), label)
    bare = _finding("FC-SEC-001", "Critical")
    del bare["category"], bare["classification"]
    _must_raise(lambda: compute_verdict([bare], gate_attestation=ATTEST), "missing metadata")

    # Unconfirmed candidates neither block nor become confirmed.
    for status in ("Needs Verification", "Not Verified"):
        r = compute_verdict([_finding("FC-SEC-009", "Critical", status=status)],
                            proposed="READY WITH WARNINGS", gate_attestation=ATTEST)
        assert (r["verdict"], r["exit_code"]) == ("READY WITH WARNINGS", 1), r

    # Non-security Critical is not this rule's blocker.
    perf = _finding("FC-PERF-001", "Critical", category="Performance",
                    classification="Confirmed Defect")
    r = compute_verdict([perf], proposed="READY WITH WARNINGS", gate_attestation=ATTEST)
    assert r["verdict"] == "READY WITH WARNINGS" and r["non_security_critical"], r

    # Schema validation: duplicates, bad values, empty/malformed records.
    _must_raise(lambda: compute_verdict([sec, dict(sec)], gate_attestation=ATTEST), "duplicate ids")
    _must_raise(lambda: compute_verdict([_finding("FC-SEC-001", "critical")],
                                        gate_attestation=ATTEST), "lowercase severity")
    _must_raise(lambda: compute_verdict([{}], gate_attestation=ATTEST), "empty finding")
    _must_raise(lambda: compute_verdict("nope", gate_attestation=ATTEST), "non-list input")

    # Attestation: missing/skipped/contradictory prevent READY; optional-profile exception.
    _must_raise(lambda: compute_verdict([], proposed="READY TO SHIP"), "no attestation")
    _must_raise(lambda: compute_verdict([], proposed="READY TO SHIP",
                                        gate_attestation={"gates": []}), "empty attestation")
    _must_raise(lambda: compute_verdict([], proposed="READY TO SHIP",
                                        gate_attestation={"gates": [{"name": "security", "result": "skipped"}]}),
                "skipped security")
    _must_raise(lambda: compute_verdict([], proposed="READY TO SHIP",
                                        gate_attestation={"gates": [{"name": "security", "result": "fail"}]}),
                "fail attestation + READY")
    r = compute_verdict([], proposed="READY TO SHIP", profile="Library",
                        gate_attestation={"gates_executed": ["architecture"],
                                          "security_exception": "static site, no auth surface"})
    assert r["verdict"] == "READY TO SHIP" and r["limitations"], r
    _must_raise(lambda: compute_verdict([], proposed="READY TO SHIP", profile="API",
                                        gate_attestation={"gates_executed": ["architecture"],
                                                          "security_exception": "try anyway"}),
                "exception on mandatory-security profile")

    # Sane defaults with valid attestation.
    assert compute_verdict([], proposed="READY TO SHIP", gate_attestation=ATTEST)["exit_code"] == 0
    assert compute_verdict([], proposed="NOT READY", gate_attestation=ATTEST)["exit_code"] == 2
    print("verdict self-test OK (validation, integrity, attestation, overrides, exit codes)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print("usage: verdict.py findings.json [--proposed VERDICT] [--profile NAME] "
              "[--gate-attestation FILE] [--severity-overrides FILE] "
              "[--classification-overrides FILE] [--self-test]", file=sys.stderr)
        return 3
    try:
        with open(args[0], encoding="utf-8") as fh:
            data = json.load(fh)
        findings = data if isinstance(data, list) else data.get("findings")
        if findings is None:
            raise VerdictInputError("findings file must contain a 'findings' list or a bare list")

        def load_json(flag):
            if flag not in argv:
                return None
            with open(argv[argv.index(flag) + 1], encoding="utf-8") as fh:
                return json.load(fh)

        result = compute_verdict(
            findings,
            proposed=argv[argv.index("--proposed") + 1] if "--proposed" in argv else None,
            profile=argv[argv.index("--profile") + 1] if "--profile" in argv else None,
            severity_overrides=load_json("--severity-overrides"),
            classification_overrides=load_json("--classification-overrides"),
            gate_attestation=load_json("--gate-attestation"),
        )
    except VerdictInputError as exc:
        print(json.dumps({"ok": False, "verdict": None, "exit_code": 3,
                          "error": str(exc)}, indent=2))
        return 3
    except (OSError, json.JSONDecodeError, IndexError) as exc:
        print(json.dumps({"ok": False, "verdict": None, "exit_code": 3,
                          "error": f"cannot compute verdict: {exc}"}, indent=2))
        return 3
    print(json.dumps(result, indent=2))
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
