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

Security evidence and proof authenticity
----------------------------------------
A READY verdict (SHIP or WITH WARNINGS) requires a trusted Security result.
Trust has two separate parts:

* integrity: the proof/report/envelope digests, run binding, manifest,
  scanner digest, pattern set and current-target reconciliation all verify;
* authenticity: the evidence was produced by the protected component
  executing the scan in-process.

Hashes prove integrity and linkage only. A caller-written proof file is
therefore always diagnostic, even when its JSON says ``trust_class:
protected`` and every hash matches. Only ``security_proof.run_scan`` invoked
by this process can yield ``proof_authenticated``. A valid but untrusted
proof produces NOT READY (exit 2, ``UNTRUSTED_EVIDENCE``), never a trusted
PASS. ``--security-proof`` is diagnostic and requires ``--target``.

Caller attestation JSON (``{"gates": [{"name": "security", "result":
"pass"}]}``) is never trusted proof. Missing, malformed, skipped or
contradictory attestation prevents READY (exit 3).

Security exceptions and scanner dispositions are refused: the available owner
mechanism is a local TTY confirmation whose record cannot be verified at
consumption time, so no written approval is accepted as authorization.

Usage:
    python3 verdict.py findings.json --proposed "READY TO SHIP" \
        [--profile api] [--target REPO] [--profile-justification TEXT] \
        [--gate-attestation attestation.json] \
        [--severity-overrides FILE] [--classification-overrides FILE] \
        [--self-test]

Exit codes: 0 READY TO SHIP, 1 READY WITH WARNINGS, 2 NOT READY,
3 invalid input / integrity failure (fail-closed; never READY). Stdlib only.
"""
import json
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_findings import validate as validate_findings_schema  # noqa: E402
from profile_resolution import (  # noqa: E402  (single catalog/resolver)
    OPTIONAL_SECURITY_PROFILES, PROFILE_SECURITY_POLICY, PROFILES,
    ProfileResolutionError, canonical_profile, resolve_profile_with_evidence,
)
import approval_auth  # noqa: E402  (TCB sibling)
import gate_evaluator  # noqa: E402  (TCB sibling; advisory, non-blocking)

VERDICTS = {"READY TO SHIP": 0, "READY WITH WARNINGS": 1, "NOT READY": 2}
SCANNER_ID_RANGE = range(900, 1000)  # reserved FC-SEC-9NN namespace
DEFAULT_FILE_PROOF_MAX_AGE_SECONDS = 86400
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


def _profile_state(profile, target, justification):
    """Resolve the profile and bind it to recorded repository evidence."""
    if target is not None:
        try:
            return resolve_profile_with_evidence(
                cli=profile, target=target, justification=justification)
        except ProfileResolutionError as exc:
            raise VerdictInputError(str(exc)) from None
    if profile is not None:
        canonical = canonical_profile(profile)
        if canonical is None:
            raise VerdictInputError(
                f"unknown profile {profile!r}; must be one of: {', '.join(PROFILES)}")
        return {
            "profile": canonical, "source": "cli",
            "reason": "explicit cli selection (no target supplied for detection)",
            "detected_profile": None, "detection_evidence": [],
            "detection_reason": "no target supplied; detection not attempted",
            "detection_scores": {}, "profile_mismatch": None,
            "profile_justification": None,
            "security_policy": PROFILE_SECURITY_POLICY[canonical]}
    return {
        "profile": None, "source": "default",
        "reason": "no explicit profile and no target for detection",
        "detected_profile": None, "detection_evidence": [],
        "detection_reason": "no target supplied; detection not attempted",
        "detection_scores": {}, "profile_mismatch": None,
        "profile_justification": None, "security_policy": "mandatory"}


def _read_json_file(path, label):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise VerdictInputError(f"{label} unreadable: {exc}") from None


def _validate_observations(observations):
    if not isinstance(observations, list):
        raise VerdictInputError("scanner observations must be a list")
    for obs in observations:
        if not isinstance(obs, dict) \
                or not all(isinstance(obs.get(k), str) and obs.get(k)
                           for k in ("pattern", "path", "line_sha256")) \
                or not isinstance(obs.get("line"), int):
            raise VerdictInputError(f"malformed scanner observation: {obs!r}")
        if len(obs["line_sha256"]) != 64:
            raise VerdictInputError("scanner observation line hash is not sha256")
    return observations


def _inline_scan_evidence(proof_result):
    """In-memory evidence from a scan this component just executed.

    No file is re-read, so a concurrent writer in the output directory cannot
    substitute observations after the scan.
    """
    evidence = proof_result.get("scan_evidence")
    if not isinstance(evidence, dict):
        raise VerdictInputError(
            "authenticated scan result carries no in-memory scan evidence")
    if evidence.get("manifest_digest") != proof_result.get("manifest_digest"):
        raise VerdictInputError("in-memory scan manifest does not match the proof result")
    if evidence.get("run_id") != proof_result.get("run_id"):
        raise VerdictInputError("in-memory scan run_id does not match the proof result")
    observations = _validate_observations(evidence.get("observations"))
    return {"observations": observations,
            "manifest_digest": evidence.get("manifest_digest"),
            "run_id": evidence.get("run_id"),
            "proof_path": None,
            "report_path": evidence.get("report_path"),
            "report_sha256": evidence.get("report_sha256")}


def _scan_evidence(proof_result, proof_path, target, max_age_seconds=None,
                   now=None):
    """Load and validate the scanner report behind a verified proof bundle.

    Provenance/integrity/binding were established by security_proof; here the
    report is re-bound to the verified proof (digests, run id, manifest) and
    every observation is validated before it can enter the finding set.
    """
    if not isinstance(proof_result, dict) or not proof_result.get("valid"):
        raise VerdictInputError("scanner observations require a valid security proof")
    proof = _read_json_file(proof_path, "security proof bundle")
    if proof.get("manifest_digest") != proof_result.get("manifest_digest"):
        raise VerdictInputError("security proof bundle manifest does not match the verified result")
    if proof.get("run_id") != proof_result.get("run_id"):
        raise VerdictInputError("security proof bundle run_id does not match the verified result")
    report_ref = proof.get("report") or {}
    report_path = Path(report_ref.get("path") or "")
    try:
        report_bytes = report_path.read_bytes()
    except OSError as exc:
        raise VerdictInputError(f"scanner report unavailable: {exc}") from None
    import hashlib
    if hashlib.sha256(report_bytes).hexdigest() != report_ref.get("sha256"):
        raise VerdictInputError("scanner report digest does not match the proof")
    try:
        report = json.loads(report_bytes.decode("utf-8"))
    except ValueError as exc:
        raise VerdictInputError(f"scanner report unparseable: {exc}") from None
    if report.get("manifest_digest") != proof.get("manifest_digest"):
        raise VerdictInputError("scanner report manifest does not match the proof")
    if target is not None:
        recorded = (proof.get("target") or {}).get("root")
        if recorded != str(Path(target).resolve()):
            raise VerdictInputError("security proof is bound to another repository")
    observations = _validate_observations(report.get("observations"))
    if max_age_seconds:
        generated = approval_auth.parse_ts(proof.get("generated_at"))
        if generated is None:
            raise VerdictInputError("security proof has no generated_at timestamp")
        current = now or __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc)
        if current - generated > __import__("datetime").timedelta(
                seconds=int(max_age_seconds)):
            raise VerdictInputError(
                f"security proof is stale ({generated} older than "
                f"{max_age_seconds}s policy)")
    return {"observations": observations,
            "manifest_digest": proof.get("manifest_digest"),
            "run_id": proof.get("run_id"),
            "proof_path": str(Path(proof_path).resolve()),
            "report_path": str(report_path.resolve()),
            "report_sha256": report_ref.get("sha256")}


def _observation_findings(observations, existing):
    """Convert scanner observations into authoritative findings.

    Every observation is a Confirmed Critical security finding. There is no
    caller-authorized downgrade: owner identity cannot be verified in this
    architecture, so a disposition that would relax scanner evidence is
    refused rather than trusted. The FC-SEC-9NN namespace is reserved so
    model-written findings can neither occupy nor suppress scanner ids.
    """
    if any(str(f.get("id", "")).startswith("FC-SEC-9") for f in existing
           if isinstance(f, dict)):
        raise VerdictInputError(
            "model-written findings may not use the reserved scanner id "
            "namespace FC-SEC-9NN")
    findings = []
    next_id = SCANNER_ID_RANGE.start
    for obs in sorted(observations, key=lambda o: (o["path"], o["line"],
                                                  o["pattern"])):
        if next_id >= SCANNER_ID_RANGE.stop:
            raise VerdictInputError("too many scanner observations for the reserved id range")
        findings.append({
            "id": f"FC-SEC-{next_id:03d}", "classification": "Security Vulnerability",
            "severity": "Critical", "status": "Confirmed", "category": "Security",
            "evidence": (f"FinalSecurity observation {obs['pattern']} at "
                         f"{obs['path']}:{obs['line']} (line hash {obs['line_sha256']})"),
            "affected_files": [f"{obs['path']}:{obs['line']}"],
            "impact": "Credential-shaped material observed by the deterministic scanner.",
            "root_cause": "Scanner observation integrated into the verdict finding set.",
            "preventive_recommendation": "Remove credential-shaped material from the repository.",
            "recommended_fix": "Remove and rotate the material; re-run the scan.",
            "verification_method": "Re-run the scan; the observation must clear.",
            "confidence": "High",
            "provenance": {"source": "final_security", "pattern": obs["pattern"],
                           "path": obs["path"], "line": obs["line"],
                           "line_sha256": obs["line_sha256"]},
        })
        next_id += 1
    return findings


def compute_verdict(findings, proposed=None, profile=None,
                    severity_overrides=None, classification_overrides=None,
                    gate_attestation=None, security_proof_result=None,
                    security_exception=None, target=None,
                    profile_justification=None, proof_path=None,
                    proof_authenticated=False,
                    scan_evidence_required=False,
                    max_scan_age_seconds=None, now=None):
    """Validate inputs, then compute the authoritative verdict.

    Raises VerdictInputError on any invalid/ambiguous input (fail-closed).
    The profile is validated against the canonical catalog and, when a target
    is supplied, bound to deterministic repository evidence.

    ``security_proof_result`` is only trusted when ``proof_authenticated`` is
    true, which the CLI sets only for a scan executed in-process by this
    component. A caller-supplied proof file is always diagnostic: hashes prove
    integrity, not origin, and this architecture has no key or attestation
    that could authenticate a file written by the caller.

    Security exceptions and scanner dispositions are refused: the available
    owner mechanism (a local TTY confirmation) cannot be verified from a JSON
    record at consumption time, so no fabricated authorization is accepted.
    """
    if security_exception:
        raise VerdictInputError(
            "security exceptions are not supported: owner identity cannot be "
            "verified from a written record in this architecture; remediate "
            "the finding or provide authenticated evidence")
    profile_info = _profile_state(profile, target, profile_justification)
    profile = profile_info["profile"]
    validate_inputs(findings, gate_attestation, severity_overrides,
                    classification_overrides)

    scan_info = None
    if security_proof_result is not None:
        if proof_authenticated:
            if security_proof_result.get("valid"):
                # Consume the evidence of the execution this component just
                # performed; never re-read caller-writable proof files.
                scan_info = _inline_scan_evidence(security_proof_result)
        elif proof_path is not None:
            scan_info = _scan_evidence(security_proof_result, proof_path,
                                       target, max_scan_age_seconds, now)
        elif scan_evidence_required and security_proof_result.get("valid"):
            raise VerdictInputError(
                "a verified security proof requires its bundle to load scanner "
                "observations; a bare result claim is not acceptable")

    if scan_info is not None:
        scan_findings = _observation_findings(scan_info["observations"], findings)
        findings = list(findings) + scan_findings
        # Revalidate the merged set: scanner records go through the same
        # schema/integrity contract as model-written findings.
        validate_inputs(findings, gate_attestation, severity_overrides,
                        classification_overrides)
    candidate = approval_auth.candidate_digest(
        findings, scan_info["manifest_digest"] if scan_info else None, profile)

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

    legacy_executed, legacy_result, legacy_exception = _security_attestation(gate_attestation)
    proof_present = security_proof_result is not None
    proof_valid = bool(proof_present and security_proof_result.get("valid"))
    proof_trusted = bool(proof_present and security_proof_result.get("trusted")
                         and proof_authenticated)
    proof_reasons = "; ".join(security_proof_result.get("reasons") or []) if proof_present else ""
    # A PASS requires authenticated, trusted execution. A proof file supplied
    # by the caller is never authenticated, whatever its fields claim.
    if blockers:
        security_state = "FAIL"
    elif proof_present and not proof_valid:
        security_state = "INVALID_EVIDENCE"
    elif proof_present and proof_valid and proof_trusted:
        security_state = "PASS"
    elif proof_present and proof_valid:
        security_state = "UNTRUSTED_EVIDENCE"
    elif legacy_executed:
        security_state = "INVALID_EVIDENCE"
    else:
        security_state = "MISSING_EVIDENCE"
    executed = security_state == "PASS"
    limitations = []
    if security_state == "UNTRUSTED_EVIDENCE":
        if proof_present and security_proof_result.get("trusted") \
                and not proof_authenticated:
            detail = ("the proof was supplied as a caller-written file; its "
                      "origin is not authenticated (hashes prove integrity only)")
        elif (security_proof_result or {}).get("trust_class") == "protected":
            detail = ("the proof is Class 1 but this verifier runs outside the "
                      "protected installation")
        else:
            detail = "the proof is Class 0 (no protected installation)"
        limitations.append(
            f"security proof is not trusted: {detail}. Diagnostic evidence "
            "cannot authorize READY. A trusted verdict requires the protected "
            "installation to execute the scan itself (scripts/install-trusted.py).")
    if proof_present and not proof_valid:
        limitations.append(f"invalid security proof supplied: {proof_reasons}")
    if legacy_exception:
        limitations.append(
            "attestation security_exception ignored: free text is not owner authorization")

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
            if security_state == "PASS":
                pass  # trusted proof executed and verified in-process
            elif security_state == "UNTRUSTED_EVIDENCE":
                verdict = "NOT READY"
                reasons.append(
                    "security proof is not trusted; it cannot authorize READY")
            elif security_state == "INVALID_EVIDENCE":
                if proof_present and proof_valid:
                    detail = ("untrusted security proof: Class 0 diagnostic "
                              "evidence cannot authorize READY")
                elif proof_present:
                    detail = proof_reasons or "invalid security proof"
                else:
                    detail = "caller attestation is not trusted security proof"
                raise VerdictInputError(f"INVALID_EVIDENCE: {detail}")
            else:
                raise VerdictInputError(
                    "missing trusted security proof: a READY verdict requires "
                    "Security execution by the protected installation")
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

    # Gate evaluation is part of the verdict path now, but only the existing
    # Security blocker rule can change the verdict/exit code. Testing and
    # documentation outcomes are recorded warnings, never silent passes.
    gate_proof = security_proof_result
    if gate_proof is not None and not proof_authenticated:
        gate_proof = dict(gate_proof)
        gate_proof["trusted"] = False
        gate_proof["reasons"] = list(gate_proof.get("reasons") or []) + [
            "proof origin is not authenticated"]
    try:
        gate_evaluation = gate_evaluator.evaluate(
            findings, profile=profile,
            security_proof_result=gate_proof,
            evaluated_at=None, target=target, candidate_digest=candidate,
            findings_digest=approval_auth.sha256_json(findings))
    except gate_evaluator.GateCriteriaError as exc:
        raise VerdictInputError(f"gate criteria invalid: {exc}") from None
    gate_warnings = [
        {"gate_id": gate["gate_id"], "status": gate["status"],
         "reason_codes": gate["reason_codes"]}
        for gate in gate_evaluation["gates"]
        if gate["gate_id"] != "security"
        and gate["status"] in ("WARN", "FAIL")]
    if gate_warnings:
        reasons.append("advisory gate warnings: " + ", ".join(
            f"{w['gate_id']}={w['status']}" for w in gate_warnings))

    return {
        "verdict": verdict,
        "exit_code": VERDICTS[verdict],
        "profile": profile,
        "profile_in_catalog": profile in PROFILES if profile else None,
        "profile_detection": {
            "detected": profile_info["detected_profile"],
            "selected": profile, "source": profile_info["source"],
            "evidence": profile_info["detection_evidence"],
            "scores": profile_info["detection_scores"],
            "reason": profile_info["detection_reason"],
            "mismatch": profile_info["profile_mismatch"],
            "justification": profile_info["profile_justification"],
            "security_policy": profile_info["security_policy"]},
        "security_gate_attested": executed,
        "security_state": security_state,
        "proof_authenticated": bool(proof_authenticated),
        "trust_class": (security_proof_result or {}).get("trust_class"),
        "security_proof_manifest_digest": (security_proof_result or {}).get("manifest_digest"),
        "security_proof_run_id": (security_proof_result or {}).get("run_id"),
        "security_scan": ({"observations": len(scan_info["observations"]),
                           "manifest_digest": scan_info["manifest_digest"],
                           "run_id": scan_info["run_id"],
                           "report_path": scan_info["report_path"],
                           "report_sha256": scan_info["report_sha256"]}
                          if scan_info else None),
        "security_exception": None,
        "critical_security_blockers": blockers,
        "unconfirmed_critical_candidates": candidates,
        "non_security_critical": non_security,
        "bypass_attempts_ignored": bypass_attempts,
        "limitations": limitations,
        "reasons": reasons,
        "gate_evaluation": gate_evaluation,
        "gate_warnings": gate_warnings,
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
# Trusted-proof stub for decision-logic tests (proof generation/verification
# itself is covered by test_security_proof.py; this stub only stands in for a
# security_proof.verify_bundle/run_scan result at the verdict boundary).
PROOF_PASS = {"valid": True, "trusted": True, "trust_class": "protected",
              "reasons": [], "run_id": "test-run",
              "manifest_digest": "0" * 64,
              "scan_evidence": {"observations": [], "manifest_digest": "0" * 64,
                                "run_id": "test-run", "report_path": None,
                                "report_sha256": None}}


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
                            security_proof_result=PROOF_PASS)
        assert r["verdict"] == "NOT READY" and r["exit_code"] == 2, (profile, r)
    # Unknown profiles fail closed (never silently replaced with Default);
    # case-insensitive spellings canonicalize to the catalog form.
    for bad_profile in ("custom-mvp", "does-not-exist", "mvp", 42):
        _must_raise(lambda p=bad_profile: compute_verdict(
            [sec], proposed="READY TO SHIP", profile=p, security_proof_result=PROOF_PASS),
            f"unknown profile {bad_profile!r}")
    r = compute_verdict([], proposed="READY TO SHIP", profile="api",
                        security_proof_result=PROOF_PASS)
    assert r["profile"] == "API" and r["profile_in_catalog"] is True, r

    r = compute_verdict([sec], severity_overrides={"FC-SEC-001": "Low"})
    assert r["verdict"] == "NOT READY" and r["bypass_attempts_ignored"], r
    r = compute_verdict([sec], classification_overrides={"FC-SEC-001": "Style Recommendation"})
    assert r["verdict"] == "NOT READY" and r["bypass_attempts_ignored"], r

    # Preserved originals expose an upstream downgrade.
    downgraded = _finding("FC-SEC-001", "Low", original_severity="Critical")
    r = compute_verdict([downgraded], proposed="READY TO SHIP", security_proof_result=PROOF_PASS)
    assert r["verdict"] == "NOT READY" and any("original_severity" in b
                                               for b in r["bypass_attempts_ignored"]), r

    # Classification integrity: contradictions and missing metadata fail closed.
    for bad, label in (
            (_finding("FC-SEC-001", "Critical", category="Performance",
                      classification="Confirmed Defect"), "SEC id + Performance"),
            (_finding("FC-PERF-001", "Critical", category="Performance"), "SEC classification + Performance category"),
            (_finding("FC-PERF-001", "Critical", category="Performance",
                      classification="Confirmed Defect", gate="Security"), "Security gate + contradictory labels")):
        _must_raise(lambda b=bad: compute_verdict([b], security_proof_result=PROOF_PASS), label)
    bare = _finding("FC-SEC-001", "Critical")
    del bare["category"], bare["classification"]
    _must_raise(lambda: compute_verdict([bare], security_proof_result=PROOF_PASS), "missing metadata")

    # Unconfirmed candidates neither block nor become confirmed.
    for status in ("Needs Verification", "Not Verified"):
        r = compute_verdict([_finding("FC-SEC-009", "Critical", status=status)],
                            proposed="READY WITH WARNINGS", security_proof_result=PROOF_PASS,
                            proof_authenticated=True)
        assert (r["verdict"], r["exit_code"]) == ("READY WITH WARNINGS", 1), r

    # Non-security Critical is not this rule's blocker.
    perf = _finding("FC-PERF-001", "Critical", category="Performance",
                    classification="Confirmed Defect")
    r = compute_verdict([perf], proposed="READY WITH WARNINGS", security_proof_result=PROOF_PASS,
                        proof_authenticated=True)
    assert r["verdict"] == "READY WITH WARNINGS" and r["non_security_critical"], r

    # Schema validation: duplicates, bad values, empty/malformed records.
    _must_raise(lambda: compute_verdict([sec, dict(sec)], security_proof_result=PROOF_PASS), "duplicate ids")
    _must_raise(lambda: compute_verdict([_finding("FC-SEC-001", "critical")],
                                        security_proof_result=PROOF_PASS), "lowercase severity")
    _must_raise(lambda: compute_verdict([{}], security_proof_result=PROOF_PASS), "empty finding")
    _must_raise(lambda: compute_verdict("nope", security_proof_result=PROOF_PASS), "non-list input")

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
    # Free text is never authorization: attestation or CLI.
    _must_raise(lambda: compute_verdict(
        [], proposed="READY TO SHIP", profile="Library",
        gate_attestation={"gates_executed": ["architecture"],
                          "security_exception": "static site, no auth surface"}),
        "free-text attestation exception")
    _must_raise(lambda: compute_verdict(
        [], proposed="READY TO SHIP", profile="Library",
        security_exception="static site, no auth surface"),
        "free-text CLI exception")

    # Caller-supplied proof files can never authorize READY: hashes prove
    # integrity, not origin. Only in-process protected execution is trusted.
    r = compute_verdict([], proposed="READY TO SHIP", profile="API",
                        security_proof_result=PROOF_PASS)
    assert (r["verdict"], r["security_state"]) == ("NOT READY", "UNTRUSTED_EVIDENCE"), r
    assert r["proof_authenticated"] is False, r
    r = compute_verdict([], proposed="READY TO SHIP", profile="API",
                        security_proof_result=PROOF_PASS, proof_authenticated=True)
    assert (r["verdict"], r["security_state"]) == ("READY TO SHIP", "PASS"), r
    # Sane defaults with authenticated attestation.
    assert compute_verdict([], proposed="READY TO SHIP", security_proof_result=PROOF_PASS,
                           proof_authenticated=True)["exit_code"] == 0
    assert compute_verdict([], proposed="NOT READY", security_proof_result=PROOF_PASS)["exit_code"] == 2
    print("verdict self-test OK (validation, integrity, attestation, overrides, exit codes)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print("usage: verdict.py findings.json [--proposed VERDICT] [--profile NAME] "
              "[--gate-attestation FILE] [--severity-overrides FILE] "
              "[--classification-overrides FILE] [--target REPO] "
              "[--security-proof FILE] [--security-exception TEXT] "
              "[--security-out-dir DIR] [--protected-root DIR] [--self-test]", file=sys.stderr)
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

        def opt(flag):
            return argv[argv.index(flag) + 1] if flag in argv else None

        # Unverifiable owner authorization is refused rather than trusted.
        for flag in ("--security-exception-approval", "--scan-disposition"):
            if flag in argv:
                raise VerdictInputError(
                    f"{flag} is not supported: owner identity cannot be verified "
                    "from a written record in this architecture")
        # Caller-supplied proof bundles are diagnostic only and must name the
        # repository they are being checked against.
        if "--security-proof" in argv and opt("--target") is None:
            raise VerdictInputError(
                "--security-proof requires --target: evidence must be bound to "
                "the repository being evaluated")

        # Trusted Security invocation: only an in-process scan executed by
        # this component can produce authenticated evidence. A caller-written
        # proof file is verified for integrity but never trusted.
        proof_result = None
        proof_path = None
        proof_authenticated = False
        target = opt("--target")
        if "--security-proof" in argv:
            import security_proof as _sp
            proof_path = opt("--security-proof")
            proof_result = _sp.verify_bundle(
                proof_path, target=target, require_trusted=False)
        elif target is not None:
            import security_proof as _sp
            proof_result = _sp.run_scan(
                target,
                opt("--security-out-dir") or tempfile.mkdtemp(prefix="finalcode_security_"),
                protected_root=opt("--protected-root"))
            proof_path = proof_result.get("proof_path")
            proof_authenticated = True  # scan executed by this component
        max_age = opt("--max-scan-age-seconds")
        if max_age is None and "--security-proof" in argv:
            max_age = str(DEFAULT_FILE_PROOF_MAX_AGE_SECONDS)
        result = compute_verdict(
            findings,
            proposed=opt("--proposed"),
            profile=opt("--profile"),
            severity_overrides=load_json("--severity-overrides"),
            classification_overrides=load_json("--classification-overrides"),
            gate_attestation=load_json("--gate-attestation"),
            security_proof_result=proof_result,
            security_exception=opt("--security-exception"),
            target=target,
            profile_justification=opt("--profile-justification"),
            proof_path=proof_path,
            proof_authenticated=proof_authenticated,
            scan_evidence_required=True,
            max_scan_age_seconds=int(max_age) if max_age else None,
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
