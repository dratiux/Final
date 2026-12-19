#!/usr/bin/env python3
"""Gate Criteria advisory evaluator (P22 criteria; wired into the verdict by P75).

Deterministic, evidence-backed per-Gate evaluation over the existing
findings set, derived from the machine-readable criteria in
``rules/gate-criteria.json`` (itself derived mechanically from
``references/gates.md`` and ``core/certification-profiles.md``).

ADVISORY INTEGRATION (non-authoritative)
----------------------------------------
``verdict.py`` now calls this evaluator and includes its
``final.gate-evaluation/1`` artifact in the verdict output
(``gate_evaluation``) plus a compact ``gate_warnings`` list. The evaluator
remains non-authoritative (``authority: advisory_non_blocking``): it cannot
change READY/NOT READY decisions, exit codes, or Security PASS/BYPASSED
semantics, and it never replaces ``verdict.py`` as the verdict authority.
A FAIL or WARN on a non-blocking Gate is a recorded warning only. The one
blocking condition remains the existing rule: a Confirmed Critical
Security finding forces NOT READY in ``verdict.py``. Any further policy
authority for Gate outcomes is deferred (ADR-002 / decision register D-14)
and requires a separate owner-approved decision.

Repository checks (tests/README/docs) are deterministic filesystem checks
run only when the verdict has a target directory; without one they are
explicitly recorded as not evaluated, never assumed present.

Outcomes per Gate: PASS, WARN, FAIL, NOT_APPLICABLE, MISSING_EVIDENCE,
INVALID_EVIDENCE. Semantics: PASS = evaluated with no Confirmed finding
at or above ``warn_at``; WARN = a Confirmed finding at or above
``warn_at`` and below ``fail_at``; FAIL = a Confirmed finding at or
above ``fail_at`` (effective severity: a preserved ``original_severity``
wins over ``severity``, mirroring verdict.py, so an upstream downgrade
cannot hide a threshold crossing); MISSING_EVIDENCE = required evidence
absent (including unresolved profile applicability: never PASS, never
NOT_APPLICABLE); INVALID_EVIDENCE = evidence present but malformed,
contradictory, untrusted, or internally inconsistent (fail-closed);
NOT_APPLICABLE = the profile explicitly excludes the Gate (recorded,
never inferred from absent evidence).

Applicability is explicit and deterministic, taken only from the
criteria matrix. A Gate/profile combination the profile tables do not
list is ``unknown`` (owner policy decision required — see
``unresolved_applicability`` in the criteria and the evaluation
artifact); it evaluates to MISSING_EVIDENCE, never PASS or
NOT_APPLICABLE. An unknown or missing profile is likewise explicit
(INVALID_EVIDENCE / MISSING_EVIDENCE for every Gate), never silently
replaced with Default Certification.

Evidence is validated, not merely checked for existence: findings must
satisfy ``validate_findings.py`` schema plus the verdict's Critical
security-metadata integrity rules; caller claims in extra finding
fields are ignored. For the Security Gate, a PASS additionally requires
a verified trusted security-proof result (the shape produced by
``security_proof.verify_bundle``/``run_scan``; via the CLI the proof
bundle is re-verified against the target instead of trusting a claim).
An owner-authenticated ``security_exception`` bypass for an
optional-Security profile surfaces as WARN
(``security_exception_bypassed``) — the advisory vocabulary has no
BYPASSED status and a bypass is never PASS. Free text without a validated
owner approval is INVALID_EVIDENCE. Invalid proof plus bypass is
INVALID_EVIDENCE (owner-approved fail-closed rule P20.5/D-05, mirrored
here).

Result shape (per Gate): ``gate_id``, ``name``, ``status``,
``applicability`` + ``applicability_reason``, ``profile``,
``evidence_refs`` / ``evidence_missing``, sorted deterministic
``reason_codes``, ``evaluator_version``, ``criteria_version`` and
``evaluated_at``. The module is the single source for the six statuses;
``rules/gate-criteria.json`` pins the same set.

Usage:
    python3 gate_evaluator.py [findings.json] --profile NAME
        [--security-proof PROOF.json [--target REPO]]
        [--security-exception TEXT]
        [--criteria PATH] [--out PATH] [--evaluated-at ISO] [--self-test]

Exit codes: 0 = an advisory artifact was produced (Gate statuses are the
result; they are not process exit states and never a verdict); 3 =
evaluator failure (criteria missing/invalid, output unwritable) — the
existing verdict is unaffected because nothing in the verdict path
imports this module. Stdlib only.
"""
import argparse
import datetime
import json
import re
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from profile_resolution import PROFILES, canonical_profile  # noqa: E402
try:
    from validate_findings import validate as validate_findings_schema  # noqa: E402
    from validate_findings import SEVERITIES as FINDING_SEVERITIES  # noqa: E402
    from validate_findings import CLASSIFICATIONS as FINDING_CLASSIFICATIONS  # noqa: E402
except Exception:  # pragma: no cover - sibling validator is part of the skill
    validate_findings_schema = None
    FINDING_SEVERITIES = {"Critical", "High", "Medium", "Low", "Informational"}
    FINDING_CLASSIFICATIONS = {"Confirmed Defect", "Security Vulnerability",
                               "Engineering Recommendation",
                               "Architectural Suggestion", "Style Recommendation"}

EVALUATOR_VERSION = "1.1.0"
ARTIFACT = "final.gate-evaluation/1"
SCHEMA_VERSION = 1
ENGINE_DIR = Path(__file__).resolve().parent
# Repo layout: <skill>/scripts/engines. Flat protected install: the engine
# files and their references live directly under the protected root.
SKILL_ROOT = (ENGINE_DIR if (ENGINE_DIR / "references").is_dir()
              else ENGINE_DIR.parents[1])
DEFAULT_CRITERIA = ENGINE_DIR / "rules" / "gate-criteria.json"
AUTHORITY = "advisory_non_blocking"

# Deterministic repository evidence checks (no execution of target code).
# Each returns (present, detail); details are stable strings, never mtimes.
def _has_tests(root):
    root = Path(root)
    markers = ("pytest.ini", "tox.ini", "noxfile.py", "jest.config.js",
               "jest.config.ts", "vitest.config.ts", "vitest.config.js",
               "phpunit.xml", "go.mod")
    if any((root / m).is_file() for m in markers):
        return True, "test configuration present"
    for p in root.rglob("*"):
        if p.is_file() and (p.name.startswith("test_") or p.name.endswith("_test.py")
                            or p.name.endswith(".test.js") or p.name.endswith(".test.ts")
                            or p.name.endswith(".spec.js") or p.name.endswith(".spec.ts")
                            or p.name.endswith("_test.go")):
            return True, f"test file present: {p.relative_to(root).as_posix()}"
    return False, "no test files or test configuration found"


def _has_readme(root):
    root = Path(root)
    for name in ("README.md", "README.rst", "README.txt", "README"):
        if (root / name).is_file():
            return True, f"{name} present"
    return False, "no README file found"


def _has_docs(root):
    root = Path(root)
    docs = root / "docs"
    if docs.is_dir() and any(p.is_file() and p.suffix == ".md"
                             for p in docs.rglob("*.md")):
        return True, "docs/ contains documentation"
    return False, "no docs/ documentation directory"


REPOSITORY_CHECKS = {"tests_present": _has_tests,
                     "readme_present": _has_readme,
                     "docs_present": _has_docs}
REQUIRED_REPOSITORY_CHECKS = {"testing": ("tests_present",),
                             "documentation": ("readme_present", "docs_present")}

STATUSES = ("PASS", "WARN", "FAIL", "NOT_APPLICABLE",
            "MISSING_EVIDENCE", "INVALID_EVIDENCE")
APPLICABILITY_VALUES = ("mandatory", "optional", "not_applicable", "unknown")
SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3,
                  "Informational": 4}
# Mirrors verdict.py SECURITY_CATEGORIES / _signals semantics.
SECURITY_TOKENS = {"security", "sec"}
ID_PREFIX_GATES = {"SEC": "security", "DEAD": "dead-code",
                   "ERR": "error-handling", "TEST": "testing"}
EXPECTED_GATE_IDS = ("architecture", "code-quality", "dead-code", "dependency",
                     "type-safety", "error-handling", "testing", "performance",
                     "security", "accessibility", "ui-consistency",
                     "documentation", "github-readiness")
EXPECTED_BLOCKING = {"blocking": True, "severities": ["Critical"],
                     "statuses": ["Confirmed"], "security_only": True}
NON_BLOCKING = {"blocking": False, "severities": [], "statuses": [],
                "security_only": False}
_SLUG_RE = re.compile(r"^[a-z][a-z0-9-]*$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


class GateCriteriaError(Exception):
    """Criteria file missing/invalid: the evaluator fails closed (no artifact)."""


def _norm_token(value):
    """Normalize a gate/category/profile-adjacent token for matching.

    Case-insensitive; ``-``/``_`` become spaces; whitespace collapses; a
    trailing ``gate`` word is dropped so ``Security Gate`` == ``security``.
    """
    if not isinstance(value, str):
        return ""
    token = re.sub(r"[-_]+", " ", value.strip().lower())
    token = re.sub(r"\s+", " ", token).strip()
    if token.endswith(" gate"):
        token = token[: -len(" gate")].strip()
    return token


def load_criteria(path=None):
    """Load gate criteria JSON; raise GateCriteriaError when unreadable."""
    criteria_path = Path(path) if path else DEFAULT_CRITERIA
    try:
        data = json.loads(criteria_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GateCriteriaError(
            f"cannot load gate criteria {criteria_path}: {exc}") from exc
    return data


def validate_criteria(data, skill_root=None):
    """Validate a criteria document. Returns a list of error strings.

    Enforces the P22 invariants: exactly the 13 core Gates with unique,
    mutually non-conflicting ids/names/aliases/categories; fail/warn
    thresholds ordered; only the Security Gate blocks (and it must block
    exactly as verdict.py does today — inventing a new blocking Gate or
    weakening the existing one is a criteria error); complete
    applicability over the canonical profile catalog; and an
    ``unresolved_applicability`` list consistent with the matrix.
    """
    root = Path(skill_root) if skill_root else SKILL_ROOT
    errs = []
    if not isinstance(data, dict):
        return ["gate criteria root must be a JSON object"]
    if data.get("schema_version") != SCHEMA_VERSION \
            or isinstance(data.get("schema_version"), bool):
        errs.append(f"schema_version must be {SCHEMA_VERSION}, "
                    f"got {data.get('schema_version')!r}")
    if not isinstance(data.get("criteria_version"), str) \
            or not data["criteria_version"].strip():
        errs.append("criteria_version must be a non-empty string")
    if data.get("shadow_only") is not False:
        errs.append("shadow_only must be false: the evaluator is wired into "
                    "the verdict path (P75); it remains non-authoritative")
    if data.get("authority") != AUTHORITY:
        errs.append(f"authority must be {AUTHORITY!r}")
    if data.get("statuses") != list(STATUSES):
        errs.append("statuses must pin exactly the six advisory statuses")
    if data.get("applicability_values") != list(APPLICABILITY_VALUES):
        errs.append("applicability_values must pin mandatory/optional/"
                    "not_applicable/unknown")
    gates = data.get("gates")
    if not isinstance(gates, list):
        errs.append("gates must be a list")
        return errs
    if len(gates) != len(EXPECTED_GATE_IDS):
        errs.append(f"gates must contain exactly {len(EXPECTED_GATE_IDS)} "
                    f"core gates, got {len(gates)}")
    token_owner = {}
    seen_ids, seen_names = set(), set()
    unknown_pairs = set()
    for gate in gates:
        if not isinstance(gate, dict):
            errs.append("every gate must be an object")
            continue
        gid = gate.get("id")
        name = gate.get("name")
        tag = gid if isinstance(gid, str) else repr(gid)
        if not isinstance(gid, str) or not _SLUG_RE.match(gid):
            errs.append(f"gate id {gid!r} must be a lowercase slug")
            continue
        if gid in seen_ids:
            errs.append(f"duplicate gate id {gid!r}")
        seen_ids.add(gid)
        if not isinstance(name, str) or not name.strip():
            errs.append(f"{tag}: name must be a non-empty string")
            name_key = None
        else:
            name_key = _norm_token(name)
            if name_key in seen_names:
                errs.append(f"duplicate gate name {name!r}")
            seen_names.add(name_key)
        aliases = gate.get("aliases")
        categories = gate.get("categories")
        if not isinstance(aliases, list) or not all(
                isinstance(a, str) and a.strip() for a in aliases):
            errs.append(f"{tag}: aliases must be a list of non-empty strings")
            aliases = []
        if not isinstance(categories, list) or not categories or not all(
                isinstance(c, str) and c.strip() for c in categories):
            errs.append(f"{tag}: categories must be a non-empty list of strings")
            categories = []
        for token in [gid, name_key] + [_norm_token(a) for a in aliases] \
                + [_norm_token(c) for c in categories]:
            if not token:
                continue
            owner = token_owner.get(token)
            if owner is not None and owner != gid:
                errs.append(f"conflicting gate definition: token {token!r} "
                            f"claimed by both {owner!r} and {gid!r}")
            token_owner[token] = gid
        fail_at, warn_at = gate.get("fail_at"), gate.get("warn_at")
        if fail_at not in SEVERITY_ORDER or warn_at not in SEVERITY_ORDER:
            errs.append(f"{tag}: fail_at/warn_at must be known severities")
        elif SEVERITY_ORDER[warn_at] <= SEVERITY_ORDER[fail_at]:
            errs.append(f"{tag}: warn_at must be strictly below fail_at "
                        f"(warn_at={warn_at!r}, fail_at={fail_at!r})")
        blocking = gate.get("blocking")
        if gid == "security":
            if blocking != EXPECTED_BLOCKING:
                errs.append("security gate blocking must encode exactly the "
                            "existing verdict rule (Confirmed Critical, "
                            "security-only); weakening or altering it is "
                            "rejected")
        elif blocking != NON_BLOCKING:
            errs.append(f"{tag}: non-security gates must be non-blocking; "
                        "new blocking gates require a separate owner "
                        "decision (P22 §6)")
        applicability = gate.get("profile_applicability")
        if not isinstance(applicability, dict):
            errs.append(f"{tag}: profile_applicability must be an object")
            applicability = {}
        if set(applicability) != set(PROFILES):
            errs.append(f"{tag}: profile_applicability must cover exactly the "
                        f"canonical profiles {sorted(PROFILES)}; "
                        f"missing={sorted(set(PROFILES) - set(applicability))} "
                        f"extra={sorted(set(applicability) - set(PROFILES))}")
        for profile, value in applicability.items():
            if value not in APPLICABILITY_VALUES:
                errs.append(f"{tag}: applicability for {profile!r} is "
                            f"{value!r}, expected one of {APPLICABILITY_VALUES}")
            elif value == "unknown":
                unknown_pairs.add((profile, gid))
        required = gate.get("required_evidence")
        expected_required = (["findings", "security_proof"] if gid == "security"
                             else ["findings"])
        if required != expected_required:
            errs.append(f"{tag}: required_evidence must be {expected_required}")
        checks = gate.get("checks")
        if not isinstance(checks, list) or not checks:
            errs.append(f"{tag}: checks must be a non-empty list")
            checks = []
        for check in checks:
            if not isinstance(check, dict) or check.get("type") != "judgment" \
                    or not isinstance(check.get("ref"), str) \
                    or not check["ref"].strip():
                errs.append(f"{tag}: every check needs type 'judgment' and a ref")
                continue
            if not (root / check["ref"]).is_file():
                errs.append(f"{tag}: check ref does not resolve: {check['ref']}")
        repo_checks = gate.get("repository_checks", [])
        if not isinstance(repo_checks, list) or not all(
                isinstance(c, str) and c in REPOSITORY_CHECKS for c in repo_checks):
            errs.append(f"{tag}: repository_checks must be known check ids "
                        f"{sorted(REPOSITORY_CHECKS)}")
            repo_checks = []
        for required in REQUIRED_REPOSITORY_CHECKS.get(gid, ()):
            if required not in repo_checks:
                errs.append(f"{tag}: repository_checks must include {required!r} "
                            "so its evidence cannot be silently skipped")
    if seen_ids != set(EXPECTED_GATE_IDS):
        errs.append(f"gate ids must be exactly {list(EXPECTED_GATE_IDS)}; "
                    f"got extra={sorted(seen_ids - set(EXPECTED_GATE_IDS))} "
                    f"missing={sorted(set(EXPECTED_GATE_IDS) - seen_ids)}")
    unresolved = data.get("unresolved_applicability")
    if not isinstance(unresolved, list):
        errs.append("unresolved_applicability must be a list")
    else:
        listed = set()
        for entry in unresolved:
            if not isinstance(entry, dict) \
                    or not isinstance(entry.get("profile"), str) \
                    or not isinstance(entry.get("gate_id"), str) \
                    or not isinstance(entry.get("reason"), str) \
                    or not entry["reason"].strip():
                errs.append("every unresolved_applicability entry needs "
                            "profile, gate_id and a reason")
                continue
            pair = (entry["profile"], entry["gate_id"])
            if pair in listed:
                errs.append(f"duplicate unresolved_applicability entry {pair}")
            listed.add(pair)
        if listed != unknown_pairs:
            errs.append("unresolved_applicability must list exactly the "
                        "'unknown' applicability pairs (matrix/list drift); "
                        f"unlisted={sorted(unknown_pairs - listed)} "
                        f"stale={sorted(listed - unknown_pairs)}")
    return errs


def _gate_lookup(gates):
    lookup = {}
    for gate in gates:
        tokens = [gate["id"], gate["name"]] + list(gate["aliases"]) \
            + list(gate["categories"])
        for token in tokens:
            lookup[_norm_token(token)] = gate["id"]
    return lookup


def _signals(finding):
    """Security-signal split mirroring verdict.py._signals exactly."""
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
            (sec if _norm_token(value) in SECURITY_TOKENS else nonsec).add(field)
    return sec, nonsec


def _effective_severity(finding):
    original = finding.get("original_severity")
    return original if original is not None else finding.get("severity")


def _finding_state(findings):
    """Validate findings evidence. Returns a deterministic state dict.

    ``missing`` (None), ``invalid_global`` (not a list / non-dict entries /
    validator failure), ``invalid_ids`` (schema or integrity failures,
    by finding id), ``contradictory_ids`` (Critical security-metadata
    integrity failures, mirroring verdict.py), and per-finding gate
    attribution is computed by the caller.
    """
    state = {"missing": findings is None, "invalid_global": False,
             "invalid_ids": set(), "contradictory_ids": set()}
    if findings is None:
        return state
    if not isinstance(findings, list):
        state["invalid_global"] = True
        return state
    if any(not isinstance(f, dict) for f in findings):
        state["invalid_global"] = True
        return state
    by_tag = {}
    for i, f in enumerate(findings):
        by_tag.setdefault(str(f.get("id", f"index {i}")), []).append(i)
        by_tag.setdefault(f"index {i}", []).append(i)
    if validate_findings_schema is not None:
        try:
            errors = validate_findings_schema(findings)
        except Exception:
            state["invalid_global"] = True
            return state
    else:
        errors = []
    for message in errors:
        tag = str(message).split(":", 1)[0].strip()
        for idx in by_tag.get(tag, []):
            fid = findings[idx].get("id")
            if isinstance(fid, str):
                state["invalid_ids"].add(fid)
        if tag not in by_tag:
            state["invalid_global"] = True
    for f in findings:
        fid = f.get("id")
        affected = isinstance(fid, str)
        for field, allowed in (("original_severity", FINDING_SEVERITIES),
                               ("original_classification",
                                FINDING_CLASSIFICATIONS)):
            value = f.get(field)
            if value is not None and value not in allowed and affected:
                state["invalid_ids"].add(fid)
        if _effective_severity(f) == "Critical":
            sec, nonsec = _signals(f)
            if (sec and nonsec) or (not sec and not nonsec):
                if affected:
                    state["contradictory_ids"].add(fid)
    return state


def _attribute(finding, lookup):
    """Map one finding to a gate id, or None; also flag gate/category conflict."""
    gate_gate = lookup.get(_norm_token(finding.get("gate"))) \
        if isinstance(finding.get("gate"), str) else None
    cat_gate = lookup.get(_norm_token(finding.get("category"))) \
        if isinstance(finding.get("category"), str) else None
    if gate_gate and cat_gate and gate_gate != cat_gate:
        return None, (gate_gate, cat_gate)
    attributed = gate_gate or cat_gate
    if attributed is None:
        fid = str(finding.get("id") or "")
        parts = fid.split("-")
        if len(parts) >= 3 and parts[0] == "FC":
            attributed = ID_PREFIX_GATES.get(parts[1].upper())
    return attributed, None


def _security_proof_state(proof_result, exception, profile,
                          security_applicability, exception_authorized=False):
    """Classify Security proof evidence. Returns (kind, reason_codes).

    kind is one of trusted_valid / invalid / untrusted / bypass / missing.
    A free-text exception is never a bypass: ``exception_authorized`` may only
    be true when the caller validated an owner approval (verdict.py does).
    A caller-claimed result must be internally consistent to be trusted:
    valid+trusted requires trust_class 'protected', a 64-hex
    manifest_digest and a non-empty run_id; trusted with valid=false or
    trust_class other than 'protected' is an escalation inconsistency and
    is INVALID, never trusted.
    """
    if proof_result is not None:
        if not isinstance(proof_result, dict):
            return "invalid", ["security_proof_result_invalid_shape"]
        valid = proof_result.get("valid")
        trusted = proof_result.get("trusted")
        reasons = proof_result.get("reasons") or []
        if not isinstance(valid, bool) or not isinstance(trusted, bool) \
                or not isinstance(reasons, list) \
                or not all(isinstance(r, str) for r in reasons):
            return "invalid", ["security_proof_result_invalid_shape"]
        if trusted and not valid:
            return "invalid", ["security_proof_trusted_claim_without_validity"]
        if not valid:
            return "invalid", ["security_proof_invalid"]
        if not trusted:
            return "untrusted", ["security_proof_untrusted"]
        digest = proof_result.get("manifest_digest")
        run_id = proof_result.get("run_id")
        if proof_result.get("trust_class") != "protected":
            return "invalid", ["security_proof_trusted_claim_not_protected"]
        if not isinstance(digest, str) or not _HEX64_RE.match(digest) \
                or not isinstance(run_id, str) or not run_id.strip():
            return "invalid", ["security_proof_trusted_claim_inconsistent"]
        return "trusted_valid", ["security_proof_trusted_valid"]
    if exception is not None:
        if not isinstance(exception, str) or not exception.strip():
            return "invalid", ["security_exception_malformed"]
        if not exception_authorized:
            return "invalid", ["security_exception_not_owner_authorized"]
        if security_applicability.get(profile) == "optional" \
                and profile is not None:
            return "bypass", ["security_exception_bypassed",
                              "security_proof_missing_bypassed_by_exception"]
        return "missing", ["security_exception_not_authorized_for_profile",
                           "security_proof_missing"]
    return "missing", ["security_proof_missing"]


def evaluate(findings=None, profile=None, criteria=None,
             security_proof_result=None, security_exception=None,
             evaluated_at=None, findings_load_error=None, target=None,
             candidate_digest=None, findings_digest=None,
             security_exception_authorized=False):
    """Deterministically evaluate every Gate in advisory mode.

    ``findings`` is None (evidence missing), a findings list, or any
    other value (evidence invalid). ``security_proof_result`` is a
    verified-result mapping as produced by ``security_proof`` (shape
    strictly validated here; the CLI re-verifies bundles instead of
    accepting claims). ``target`` enables deterministic repository checks
    (tests/README/docs); absent target records that they were not evaluated.
    Raises GateCriteriaError when the criteria document is invalid — no
    artifact is fabricated in that case.
    """
    if criteria is None:
        criteria = load_criteria()
    errors = validate_criteria(criteria)
    if errors:
        raise GateCriteriaError("invalid gate criteria: " + "; ".join(errors))
    gates = criteria["gates"]
    lookup = _gate_lookup(gates)
    by_id = {g["id"]: g for g in gates}
    security_gate = by_id["security"]
    security_applicability = security_gate["profile_applicability"]

    canonical = canonical_profile(profile) if isinstance(profile, str) else None
    if profile is None:
        profile_state = "missing"
    elif canonical is None:
        profile_state = "unknown"
    else:
        profile_state = "known"

    fstate = _finding_state(findings)
    attributed = {g["id"]: [] for g in gates}
    conflicting = {g["id"]: set() for g in gates}
    unmatched_ids = []
    if isinstance(findings, list):
        for f in findings:
            if not isinstance(f, dict):
                continue
            gate_id, conflict = _attribute(f, lookup)
            fid = f.get("id")
            fid_key = fid if isinstance(fid, str) else None
            if conflict:
                for gid in conflict:
                    if fid_key:
                        conflicting[gid].add(fid_key)
                if fid_key and fid_key in fstate["contradictory_ids"]:
                    pass
                continue
            if gate_id is None:
                if fid_key:
                    unmatched_ids.append(fid_key)
                continue
            attributed[gate_id].append(f)

    proof_kind = proof_reasons = None
    if findings_load_error:
        proof_kind, proof_reasons = "invalid", ["findings_file_unreadable"]
        fstate["invalid_global"] = True
        fstate["missing"] = False
    else:
        proof_kind, proof_reasons = _security_proof_state(
            security_proof_result, security_exception, canonical,
            security_applicability, exception_authorized=security_exception_authorized)

    repository_results = {}
    if target is not None:
        for gate in gates:
            for check_id in gate.get("repository_checks", []):
                if check_id not in repository_results:
                    repository_results[check_id] = REPOSITORY_CHECKS[check_id](target)
    results = []
    unresolved_for_profile = []
    for gate in gates:
        gid = gate["id"]
        gate_findings = attributed[gid]
        evidence_refs = sorted(
            {f["id"] for f in gate_findings if isinstance(f.get("id"), str)}
            | conflicting[gid])
        reasons = []
        evidence_missing = []
        if profile_state == "unknown":
            applicability = "unknown"
            applicability_reason = (
                "profile %r is not in the canonical catalog; applicability "
                "cannot be established and is never inferred" % (profile,))
            status = "INVALID_EVIDENCE"
            reasons += ["unknown_profile_applicability",
                        "profile_not_in_catalog"]
            evidence_missing.append("profile_applicability")
            if fstate["missing"]:
                evidence_missing.append("findings")
        elif profile_state == "missing":
            applicability = "unknown"
            applicability_reason = (
                "no profile supplied; applicability cannot be established "
                "and is never inferred as Default Certification")
            status = "MISSING_EVIDENCE"
            reasons += ["missing_profile_applicability"]
            evidence_missing += ["profile_applicability", "findings"] \
                if fstate["missing"] else ["profile_applicability"]
        else:
            applicability = gate["profile_applicability"][canonical]
            if applicability == "unknown":
                applicability_reason = (
                    "gate is not listed as mandatory, optional, or ignored "
                    "for profile %r in core/certification-profiles.md; "
                    "unresolved, owner policy decision required"
                    % canonical)
                status = "MISSING_EVIDENCE"
                reasons += ["applicability_unresolved_owner_decision_required"]
                evidence_missing.append("profile_applicability")
                if fstate["missing"]:
                    evidence_missing.append("findings")
                unresolved_for_profile.append({
                    "profile": canonical, "gate_id": gid,
                    "reason": applicability_reason})
            elif applicability == "not_applicable":
                applicability_reason = (
                    "profile %r explicitly ignores this gate "
                    "(core/certification-profiles.md); excluded by policy, "
                    "recorded as NOT_APPLICABLE" % canonical)
                status = "NOT_APPLICABLE"
                reasons += ["profile_explicitly_excludes_gate"]
            else:
                applicability_reason = (
                    "profile %r lists this gate as %s "
                    "(core/certification-profiles.md)" % (canonical, applicability))
                reasons.append("profile_mandatory" if applicability == "mandatory"
                               else "profile_optional")
                status = _evaluate_gate(
                    gate, gate_findings, fstate, conflicting[gid],
                    gid == "security", proof_kind, proof_reasons,
                    evidence_missing, reasons)
                check_ids = gate.get("repository_checks", [])
                if check_ids and target is None:
                    reasons.append("repository_checks_not_evaluated")
                elif target is not None:
                    for check_id in check_ids:
                        present, _detail = repository_results[check_id]
                        if not present:
                            evidence_missing.append(check_id)
                            reasons.append(f"repository_check_missing:{check_id}")
                            if status == "PASS":
                                status = "WARN"
        repo_evidence = [{"id": cid,
                          "present": repository_results[cid][0] if cid in repository_results else None,
                          "detail": repository_results[cid][1] if cid in repository_results else "not evaluated"}
                         for cid in gate.get("repository_checks", [])]
        result = {
            "gate_id": gid,
            "name": gate["name"],
            "status": status,
            "applicability": applicability,
            "applicability_reason": applicability_reason,
            "profile": canonical,
            "evidence_refs": evidence_refs,
            "evidence_missing": sorted(set(evidence_missing)),
            "repository_checks": repo_evidence,
            "reason_codes": sorted(set(reasons)),
            "evaluator_version": EVALUATOR_VERSION,
            "criteria_version": criteria["criteria_version"],
            "evaluated_at": evaluated_at,
        }
        results.append(result)

    counts = {status: 0 for status in STATUSES}
    for result in results:
        counts[result["status"]] += 1
    if profile_state == "known":
        unresolved = [u for u in criteria.get("unresolved_applicability", [])
                      if u["profile"] == canonical]
    else:
        unresolved = [{"profile": profile if isinstance(profile, str) else None,
                       "gate_id": r["gate_id"],
                       "reason": r["applicability_reason"]} for r in results]
    return {
        "artifact": ARTIFACT,
        "version": "1",
        "ok": True,
        "shadow": False,
        "authoritative": False,
        "authority": AUTHORITY,
        "mode": "advisory",
        "target": str(Path(target).resolve()) if target is not None else None,
        "candidate_digest": candidate_digest,
        "findings_digest": findings_digest,
        "evaluator_version": EVALUATOR_VERSION,
        "criteria_version": criteria["criteria_version"],
        "schema_version": criteria["schema_version"],
        "profile": canonical,
        "profile_requested": profile if isinstance(profile, (str, int)) else None,
        "evaluated_at": evaluated_at,
        "gates": results,
        "summary": counts,
        "unresolved_applicability": unresolved,
        "unmatched_finding_ids": sorted(set(unmatched_ids)),
        "limitations": [
            "Advisory evaluation is non-authoritative: it does not authorize "
            "READY and does not change the verdict or exit code produced by "
            "verdict.py, which remains the sole verdict authority.",
            "Gate FAIL/WARN outcomes on non-security gates are recorded "
            "warnings only and never block by themselves; the sole blocking "
            "rule remains a Confirmed Critical Security finding in verdict.py.",
            "Findings with unrecognized gate/category values are listed in "
            "unmatched_finding_ids and attributed to no gate; extend "
            "gate-criteria.json categories before relying on their absence.",
            "Security PASS requires a verified trusted security-proof "
            "result; caller attestations and exception bypasses never "
            "produce PASS here.",
            "Repository checks (tests/README/docs) run only when a target "
            "directory is supplied; without one they are explicitly not "
            "evaluated, never assumed present.",
        ],
    }


def _evaluate_gate(gate, gate_findings, fstate, conflicting_ids, is_security,
                   proof_kind, proof_reasons, evidence_missing, reasons):
    """Status for a mandatory/optional gate with a known profile."""
    if fstate["missing"]:
        evidence_missing.append("findings")
        if is_security and proof_kind == "missing":
            evidence_missing.append("security_proof")
        reasons.append("evidence_missing_findings")
        return "MISSING_EVIDENCE"
    invalid_here = set(conflicting_ids)
    gap_ids = {f["id"] for f in gate_findings if isinstance(f.get("id"), str)}
    invalid_here |= (gap_ids & fstate["invalid_ids"])
    if is_security:
        invalid_here |= fstate["contradictory_ids"]
    if fstate["invalid_global"]:
        invalid_here.add("__global__")
    if invalid_here:
        if fstate["invalid_global"]:
            reasons.append("evidence_invalid_global")
        if gap_ids & fstate["invalid_ids"]:
            reasons.append("evidence_invalid_schema")
        if conflicting_ids or (is_security and fstate["contradictory_ids"]):
            reasons.append("evidence_contradictory")
        if not reasons or reasons[-1] == "profile_mandatory" \
                or reasons[-1] == "profile_optional":
            reasons.append("evidence_invalid")
        return "INVALID_EVIDENCE"

    confirmed = [f for f in gate_findings
                 if f.get("status") == "Confirmed"
                 and _effective_severity(f) in SEVERITY_ORDER]
    unconfirmed = [f for f in gate_findings if f.get("status") != "Confirmed"]
    if unconfirmed:
        reasons.append("unconfirmed_findings_present_not_counted")
    fail_rank = SEVERITY_ORDER[gate["fail_at"]]
    warn_rank = SEVERITY_ORDER[gate["warn_at"]]
    ranks = [SEVERITY_ORDER[_effective_severity(f)] for f in confirmed]
    has_fail = any(r <= fail_rank for r in ranks)
    has_warn = any(r <= warn_rank for r in ranks)

    if is_security:
        if has_fail:
            reasons.append("confirmed_finding_at_or_above_fail_at")
            return "FAIL"
        if proof_kind == "invalid":
            reasons += proof_reasons
            return "INVALID_EVIDENCE"
        if proof_kind == "untrusted":
            reasons += proof_reasons
            return "INVALID_EVIDENCE"
        if proof_kind == "bypass":
            reasons.append("security_exception_bypassed_warn_never_pass")
            reasons.append("security_proof_missing_bypassed_by_exception")
            evidence_missing.append("security_proof")
            return "WARN"
        if proof_kind == "missing":
            reasons += proof_reasons
            evidence_missing.append("security_proof")
            return "MISSING_EVIDENCE"
        # trusted_valid
        if has_warn:
            reasons.append("confirmed_finding_at_or_above_warn_at")
            reasons.append("security_proof_trusted_valid")
            return "WARN"
        reasons.append("no_confirmed_finding_at_or_above_warn_at")
        reasons.append("security_proof_trusted_valid")
        return "PASS"

    if has_fail:
        reasons.append("confirmed_finding_at_or_above_fail_at")
        return "FAIL"
    if has_warn:
        reasons.append("confirmed_finding_at_or_above_warn_at")
        return "WARN"
    reasons.append("no_confirmed_finding_at_or_above_warn_at")
    return "PASS"


def _ts():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_findings(path):
    """Return (findings, load_error). Malformed/unreadable is invalid evidence."""
    if path is None:
        return None, None
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "findings_file_unreadable_or_malformed"
    if isinstance(data, dict):
        return data.get("findings") if "findings" in data else data, None
    return data, None


def _verify_proof_file(proof_path, target):
    """Re-verify a proof bundle via security_proof; never trust the claim."""
    try:
        import security_proof as _sp
        return _sp.verify_bundle(proof_path, target=target,
                                 require_trusted=False)
    except Exception as exc:  # verification infrastructure failure -> invalid
        return {"valid": False, "trusted": False,
                "trust_class": "unprotected",
                "reasons": [f"security proof verification unavailable: {exc}"],
                "run_id": None, "manifest_digest": None}


def self_test():
    criteria = load_criteria()
    assert validate_criteria(criteria) == [], validate_criteria(criteria)

    def finding(fid, severity="Low", status="Confirmed", category="Testing",
                classification="Confirmed Defect", **extra):
        f = {"id": fid, "severity": severity, "status": status,
             "category": category, "classification": classification,
             "evidence": "e", "affected_files": ["a"], "impact": "i",
             "root_cause": "r", "preventive_recommendation": "p",
             "recommended_fix": "x", "verification_method": "v",
             "confidence": "High"}
        f.update(extra)
        return f

    def by_gate(artifact):
        return {g["gate_id"]: g for g in artifact["gates"]}

    ts = "2026-12-18T00:00:00Z"
    clean = evaluate([], profile="API", criteria=criteria, evaluated_at=ts)
    gates = by_gate(clean)
    assert gates["testing"]["status"] == "PASS", gates["testing"]
    assert gates["security"]["status"] == "MISSING_EVIDENCE", gates["security"]
    assert gates["dead-code"]["status"] == "MISSING_EVIDENCE", gates["dead-code"]
    assert gates["dead-code"]["applicability"] == "unknown"
    assert all(g["evaluator_version"] == EVALUATOR_VERSION for g in clean["gates"])

    trusted = {"valid": True, "trusted": True, "trust_class": "protected",
               "reasons": [], "run_id": "t1", "manifest_digest": "0" * 64}
    passed = evaluate([], profile="API", criteria=criteria,
                      security_proof_result=trusted, evaluated_at=ts)
    assert by_gate(passed)["security"]["status"] == "PASS"
    assert passed["shadow"] is False and passed["authoritative"] is False
    assert passed["authority"] == AUTHORITY

    # Repository checks: absent target is explicit; an empty repository warns
    # Testing and Documentation instead of turning missing evidence into PASS.
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gate_repo_") as td:
        empty_repo = Path(td)
        no_target = by_gate(evaluate([], profile="API", criteria=criteria,
                                     evaluated_at=ts))
        assert "repository_checks_not_evaluated" in no_target["testing"]["reason_codes"]
        empty = by_gate(evaluate([], profile="API", criteria=criteria,
                                 target=empty_repo, evaluated_at=ts))
        assert empty["testing"]["status"] == "WARN", empty["testing"]
        assert empty["documentation"]["status"] == "WARN", empty["documentation"]
        assert "tests_present" in empty["testing"]["evidence_missing"]
        assert {"readme_present", "docs_present"} <= set(
            empty["documentation"]["evidence_missing"])
        (empty_repo / "tests").mkdir()
        (empty_repo / "tests" / "test_x.py").write_text("assert True\n", encoding="utf-8")
        (empty_repo / "README.md").write_text("# x\n", encoding="utf-8")
        (empty_repo / "docs").mkdir()
        (empty_repo / "docs" / "index.md").write_text("# docs\n", encoding="utf-8")
        filled = by_gate(evaluate([], profile="API", criteria=criteria,
                                  target=empty_repo, evaluated_at=ts))
        assert filled["testing"]["status"] == "PASS", filled["testing"]
        assert filled["documentation"]["status"] == "PASS", filled["documentation"]

    missing = evaluate(None, profile="API", criteria=criteria, evaluated_at=ts)
    assert by_gate(missing)["testing"]["status"] == "MISSING_EVIDENCE"
    assert "findings" in by_gate(missing)["testing"]["evidence_missing"]

    bad = evaluate([finding("FC-TEST-001", severity="critical")],
                   profile="API", criteria=criteria, evaluated_at=ts)
    assert by_gate(bad)["testing"]["status"] == "INVALID_EVIDENCE"

    unknown = evaluate([], profile="mvp", criteria=criteria, evaluated_at=ts)
    assert all(g["status"] == "INVALID_EVIDENCE" for g in unknown["gates"])
    print("gate_evaluator self-test OK (criteria valid, PASS/MISSING/INVALID/"
          "unknown-profile, advisory artifact shape)")


def main(argv):
    parser = argparse.ArgumentParser(
        description="FinalCode Gate Criteria advisory evaluator (non-authoritative)")
    parser.add_argument("findings", nargs="?", default=None,
                        help="findings JSON (list or {'findings': [...]})")
    parser.add_argument("--profile", default=None,
                        help="canonical certification profile name")
    parser.add_argument("--security-proof", default=None,
                        help="security-proof bundle JSON to re-verify")
    parser.add_argument("--target", default=None,
                        help="target repo for proof T4 reconciliation")
    parser.add_argument("--security-exception", default=None,
                        help="security exception text (bypass only with --security-exception-approved)")
    parser.add_argument("--security-exception-approved", action="store_true",
                        help="the caller validated an owner approval for the exception")
    parser.add_argument("--criteria", default=None,
                        help="gate criteria JSON path (default: shipped file)")
    parser.add_argument("--out", default=None,
                        help="write the advisory artifact to this path")
    parser.add_argument("--evaluated-at", default=None,
                        help="evaluation timestamp (default: current UTC)")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        criteria = load_criteria(args.criteria)
        errors = validate_criteria(criteria)
        if errors:
            raise GateCriteriaError("invalid gate criteria: " + "; ".join(errors))
    except GateCriteriaError as exc:
        print(json.dumps({"ok": False, "error": str(exc),
                          "shadow": False, "authoritative": False,
                          "authority": AUTHORITY}, indent=2))
        return 3
    findings, load_error = _load_findings(args.findings)
    proof_result = None
    if args.security_proof:
        proof_result = _verify_proof_file(args.security_proof, args.target)
    try:
        artifact = evaluate(
            findings, profile=args.profile, criteria=criteria,
            security_proof_result=proof_result,
            security_exception=args.security_exception,
            security_exception_authorized=args.security_exception_approved,
            evaluated_at=args.evaluated_at or _ts(),
            findings_load_error=load_error,
        )
    except GateCriteriaError as exc:
        print(json.dumps({"ok": False, "error": str(exc),
                          "shadow": False, "authoritative": False,
                          "authority": AUTHORITY}, indent=2))
        return 3
    text = json.dumps(artifact, indent=2, sort_keys=True)
    if args.out:
        try:
            Path(args.out).write_text(text + "\n", encoding="utf-8")
        except OSError as exc:
            print(json.dumps({"ok": False, "error": f"cannot write output: {exc}",
                              "shadow": False, "authoritative": False,
                          "authority": AUTHORITY}, indent=2))
            return 3
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
