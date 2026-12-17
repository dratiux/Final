#!/usr/bin/env python3
"""CI drift check for specs/final/ (D-α, stdlib only).

Guards the canonical Final capability spec directory against silent drift:
verifies that the machine-readable registry (specs/final/registry.json) and
the normative spec documents stay mutually consistent, pinning the
D-β Revision 10 (APPROVED) output-root contract and the final.envelope/1.0
(APPROVED) envelope contract by identifier, version, platform roots,
enums, limitation strings, lifecycle/field matrix, B-4 declaration
semantics, test-index coverage, and the canonical residual-window
sentence byte-for-byte.

Usage:
    python3 specs/final/scripts/validate-specs.py [--fail-drill]

Exit codes:
    0  registry and spec documents are consistent (drill, if requested, passed)
    1  drift detected, registry/spec malformed, or missing file — each
       failure message identifies the violated contract/value
    2  usage error (argparse rejects unknown arguments)

The --fail-drill self-test proves detection works: it runs the full drift
detection against a matrix of deliberately corrupted fixtures (registry
copies in a temp dir / in-memory variants / spec and README text variants,
never the tracked files) covering version mismatch, residual-sentence
corruption, a missing/altered limitation string, an altered enum label, a
missing test-index identifier, a wrong README script path, an unauthorized
FinalDeploy entry, a malformed registry structure, and an unknown CLI
argument (via subprocess). Every case must be rejected. This is the
deterministic evidence that the check cannot pass silently while corrupted:
explicit failures, no silent fallback, per the D8.16 P1.5 requirement.
"""
import argparse
import copy
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
FINAL_DIR = REPO_ROOT / "specs" / "final"
REGISTRY = "registry.json"
OUTPUT_ROOT_SPEC = "output-root/1.output-root.md"
ENVELOPE_SPEC = "envelope/1.envelope.md"
CAPABILITY_SPEC = "capabilities/finalcode.md"
README = "README.md"
VALIDATOR_REL = "scripts/validate-specs.py"

CONTRACT_ID = "final.output-root"
CONTRACT_VERSION = "revision-10"
ENVELOPE_ID = "final.envelope"
ENVELOPE_VERSION = "1.0"
# B-5 closed lifecycle enum and B-1 field-requirement matrix (D7.4 approved).
EXPECTED_LIFECYCLE = ["not_started", "running", "completed", "failed",
                      "aborted", "partial"]
EXPECTED_FIELD_REQUIREMENTS = {
    "envelope":    {"router": "R", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "R"},
    "capability":  {"router": "R", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "R"},
    "run_id":      {"router": "R", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "R"},
    "target":      {"router": "N/A", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "C"},
    "mode":        {"router": "R", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "R"},
    "outputs":     {"router": "C", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "C"},
    "execution":   {"router": "R", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "R"},
    "limitations": {"router": "R", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "R"},
    "inputs":      {"router": "C", "certifying": "C", "assessing": "C", "verifying": "R", "governance": "C"},
    "policy_ref":  {"router": "N/A", "certifying": "R", "assessing": "O", "verifying": "C", "governance": "O"},
    "outcome_ref": {"router": "O", "certifying": "R", "assessing": "R", "verifying": "R", "governance": "C"},
}
USED_ENUM = ["required", "produces", "consumes", "optional"]
# Canonical residual-window sentence — owner-selected plain 287-byte form
# (D8.16.2 F-1; Vault/D8.16-brief representation). D8.10/D8.11 carry the
# 291-byte Markdown code-span form; the rendered sentence is semantically
# identical, and no byte equality between the forms is claimed.
RESIDUAL_SENTENCE = (
    "A root marker created after C1.d's inspection and before or during "
    "the C2 leaf mkdir is within the documented residual window. This "
    "remains true whether the marker persists until mkdir completion or "
    "is removed before completion. No detection or rejection is guaranteed "
    "for this interval."
)

# Registry-pinned platform paths that must appear verbatim in the spec.
PLATFORM_SPEC_MARKERS = [
    "$HOME/.local/share/finalcode",
    "$HOME/Library/Application Support/finalcode",
    r"%USERPROFILE%\AppData\Local\finalcode",
    r"%LOCALAPPDATA%\finalcode",
]

EXPECTED_PLATFORMS = {
    "linux": ("$XDG_DATA_HOME/finalcode", "$HOME/.local/share/finalcode"),
    "macos": ("$HOME/Library/Application Support/finalcode", None),
    "windows": (r"%LOCALAPPDATA%\finalcode",
                r"%USERPROFILE%\AppData\Local\finalcode"),
}

EXPECTED_ENUMS = {
    "input_classes": ["class-i-invalid-input", "class-ii-rejected-candidate",
                      "class-iii-operational-failure"],
    "failure_classes": ["validation-failure", "revalidation-failure",
                        "creation-failure",
                        "successful-creation-acknowledged-residual-race"],
    "namespace_state_transitions": ["T%d" % i for i in range(1, 10)],
    "c1_order": ["C1.a", "C1.b", "C1.c", "C1.d"],
    "creation_stage": ["C2"],
    "marker_forms": ["directory", "file"],
}

EXPECTED_LIMITATION_STRINGS = {
    "namespace_not_fully_inspectable": "namespace not fully inspectable",
    "marker_appeared_after_validation": "repository marker appeared after validation",
    "namespace_dropped_before_revalidation":
        "namespace disappeared between validation and revalidation",
    "namespace_not_inspectable_at_revalidation":
        "namespace not inspectable at revalidation",
    "namespace_state_changed": "namespace state changed at creation boundary",
}

CHECKS = []


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


def read_repo(rel):
    """Read a file at *rel* relative to specs/final/."""
    return (FINAL_DIR / rel).read_text(encoding="utf-8")


def errs_or_none(msgs):
    return "; ".join(msgs) if msgs else None


def contract(ctx):
    return ctx["rg"]["contracts"][CONTRACT_ID]


@check("registry: parses as JSON object")
def registry_parses(ctx):
    if not isinstance(ctx["rg"], dict):
        return "specs/final/registry.json root is not a JSON object"


@check("registry: structural shape (contracts/resolution/enums objects)")
def registry_structure(ctx):
    rg = ctx["rg"]
    errs = []
    if not isinstance(rg.get("contracts"), dict):
        errs.append("contracts is %s, expected JSON object"
                    % type(rg.get("contracts")).__name__)
        return errs_or_none(errs)
    c = rg["contracts"].get(CONTRACT_ID)
    if not isinstance(c, dict):
        errs.append("contracts[%r] missing or not an object" % CONTRACT_ID)
        return errs_or_none(errs)
    for field in ("resolution", "enums", "pinned_parameters",
                  "limitation_strings", "pinned_values", "acceptance_tests"):
        if not isinstance(c.get(field), dict):
            errs.append("contracts[%r].%s is %s, expected JSON object"
                        % (CONTRACT_ID, field, type(c.get(field)).__name__))
    res = c.get("resolution") or {}
    if not isinstance(res.get("platforms"), dict):
        errs.append("resolution.platforms is %s, expected JSON object"
                    % type(res.get("platforms")).__name__)
    cls = c.get("capability_local_specs")
    if not (isinstance(cls, list) and all(isinstance(x, str) for x in cls)):
        errs.append("capability_local_specs must be a list of strings")
    return errs_or_none(errs)


@check("registry: D-α identity incl. explicit non-identity vs rule registry")
def registry_identity(ctx):
    rg = ctx["rg"]
    errs = []
    if rg.get("registry_type") != "final.spec-registry":
        errs.append("registry_type is %r, expected 'final.spec-registry'"
                    % rg.get("registry_type"))
    if rg.get("schema_version") != 1:
        errs.append("schema_version is %r, expected 1" % rg.get("schema_version"))
    ni = rg.get("non_identity_with", {})
    if ni.get("path") != "skills/finalcode/rules/rule-registry.json":
        errs.append("non_identity_with.path must explicitly pin "
                    "'skills/finalcode/rules/rule-registry.json'")
    return errs_or_none(errs)


@check("registry: decision states grounded in D8 matrices (D-α/D-β/D-γ/H)")
def decision_states(ctx):
    ds = ctx["rg"].get("decision_states", {})
    errs = []
    if ds.get("D-alpha") != "APPROVED":
        errs.append("decision_states.D-alpha is %r, expected 'APPROVED'"
                    % ds.get("D-alpha"))
    db = ds.get("D-beta", "")
    if "Revision 10" not in db or "NONE" not in db:
        errs.append("decision_states.D-beta is %r, expected to record "
                    "APPROVED at Revision 10 with implementation "
                    "authorization NONE" % db)
    if ds.get("D-gamma") != "DEFERRED":
        errs.append("decision_states.D-gamma is %r, expected 'DEFERRED'"
                    % ds.get("D-gamma"))
    # H resolved architecturally in D8.34 (shared D-beta namespace); the
    # resolution itself is recorded in the registry value.
    if not str(ds.get("H", "")).startswith("RESOLVED"):
        errs.append("decision_states.H is %r, expected RESOLVED (D8.34)"
                    % ds.get("H"))
    return errs_or_none(errs)


EXPECTED_TAG_STATES = {
    "FC": "frozen",
    "CTRL": "implemented",
    "FVER": "implemented",
    "FREV": "implemented",
    "FSEC": "implemented",
    "FDEP": "implemented",
    "FHN": "rejected",
}


@check("registry: capability tag states pinned (C-1/S-5 lifecycle)")
def tag_states(ctx):
    actual = ctx["rg"].get("capability_tag_states")
    if actual != EXPECTED_TAG_STATES:
        return ("capability_tag_states is %r, expected %r"
                % (actual, EXPECTED_TAG_STATES))


@check("registry: FinalDeploy identifiers only via authorized final.deploy (H resolved D8.34)")
def no_finaldeploy(ctx):
    """Structural check on identifier fields only (contract keys/ids/specs).

    H was resolved in D8.34 to the shared namespace, so exactly one
    FinalDeploy identifier family is authorized: contract key/id
    ``final.deploy`` and capability declaration key ``finaldeploy``.
    Any other identifier whose normalized form contains 'finaldeploy'
    is rejected. Free-text notes are not identifiers and not scanned.
    """
    rg = ctx["rg"]
    errs = []

    def norm(s):
        return re.sub(r"[^a-z0-9]", "", str(s).lower())

    def unauthorized(ident):
        return "finaldeploy" in norm(ident) and norm(ident) != "finaldeploy" \
            and str(ident) != "final.deploy"

    contracts = rg.get("contracts") or {}
    if isinstance(contracts, dict):
        for key, node in contracts.items():
            if unauthorized(key):
                errs.append("unauthorized FinalDeploy contract key %r" % key)
            if isinstance(node, dict):
                cid = node.get("contract_id", "")
                if unauthorized(cid):
                    errs.append("unauthorized FinalDeploy contract_id %r" % cid)
                for spec in node.get("capability_local_specs") or []:
                    if "finaldeploy" in norm(spec) and "deploy/" not in str(spec) \
                            and "finaldeploy" not in str(spec):
                        errs.append("unauthorized FinalDeploy capability "
                                    "spec %r" % spec)
    decls = rg.get("capability_declarations") or {}
    if isinstance(decls, dict):
        for cap in decls:
            if unauthorized(cap):
                errs.append("unauthorized FinalDeploy capability key %r" % cap)
    return errs_or_none(errs)


@check("registry: D-β contract identity (approved, revision-10, spec_file)")
def contract_identity(ctx):
    c = contract(ctx)
    errs = []
    if c.get("contract_id") != CONTRACT_ID:
        errs.append("contract_id is %r, expected %r"
                    % (c.get("contract_id"), CONTRACT_ID))
    if c.get("status") != "approved":
        errs.append("contract status is %r, expected 'approved'" % c.get("status"))
    if c.get("version") != CONTRACT_VERSION:
        errs.append("contract version is %r, expected %r"
                    % (c.get("version"), CONTRACT_VERSION))
    if c.get("spec_file") != OUTPUT_ROOT_SPEC:
        errs.append("contract spec_file is %r, expected %r"
                    % (c.get("spec_file"), OUTPUT_ROOT_SPEC))
    return errs_or_none(errs)


def envelope_contract(ctx):
    return ctx["rg"]["contracts"][ENVELOPE_ID]


@check("registry: final.envelope identity (approved, version 1.0, spec_file)")
def envelope_identity(ctx):
    c = envelope_contract(ctx)
    errs = []
    if c.get("contract_id") != ENVELOPE_ID:
        errs.append("contract_id is %r, expected %r"
                    % (c.get("contract_id"), ENVELOPE_ID))
    if c.get("status") != "approved":
        errs.append("envelope contract status is %r, expected 'approved'"
                    % c.get("status"))
    if c.get("version") != ENVELOPE_VERSION:
        errs.append("envelope contract version is %r, expected %r"
                    % (c.get("version"), ENVELOPE_VERSION))
    if c.get("spec_file") != ENVELOPE_SPEC:
        errs.append("envelope spec_file is %r, expected %r"
                    % (c.get("spec_file"), ENVELOPE_SPEC))
    return errs_or_none(errs)


@check("registry+spec: B-5 lifecycle enum pinned exactly and present in spec")
def envelope_lifecycle(ctx):
    errs = []
    actual = envelope_contract(ctx).get("lifecycle_states")
    if actual != EXPECTED_LIFECYCLE:
        errs.append("lifecycle_states is %r, expected %r (B-5 closed enum)"
                    % (actual, EXPECTED_LIFECYCLE))
    for state in EXPECTED_LIFECYCLE:
        if state not in ctx["envelope_text"]:
            errs.append("lifecycle state %r missing from envelope spec" % state)
    return errs_or_none(errs)


@check("registry+spec: B-1 field-requirement matrix pinned exactly (no flattening)")
def envelope_fields(ctx):
    errs = []
    actual = envelope_contract(ctx).get("field_requirements")
    if not isinstance(actual, dict):
        return "field_requirements is %s, expected JSON object" \
            % type(actual).__name__
    for field, expected in EXPECTED_FIELD_REQUIREMENTS.items():
        if actual.get(field) != expected:
            errs.append("field_requirements.%s is %r, expected %r "
                        "(B-1 capability-class distinction)"
                        % (field, actual.get(field), expected))
        if "`%s`" % field not in ctx["envelope_text"]:
            errs.append("field %r missing from envelope spec matrix" % field)
    extra = set(actual) - set(EXPECTED_FIELD_REQUIREMENTS)
    if extra:
        errs.append("field_requirements has unsupported extra fields %s"
                    % sorted(extra))
    # Landmark rows pinning the conditional/N-A distinctions in spec text.
    for row in ("| `target` | **N/A**", "| `inputs` | C | C | C | R | C |",
                "| `policy_ref` | N/A | R | O |"):
        if row not in ctx["envelope_text"]:
            errs.append("B-1 matrix landmark row %r missing from spec" % row)
    return errs_or_none(errs)


@check("registry: B-4 declaration model pinned (used enum, omit-unused, mandatory envelope)")
def declaration_model(ctx):
    dm = envelope_contract(ctx).get("declaration_model")
    if not isinstance(dm, dict):
        return "declaration_model is %s, expected JSON object" \
            % type(dm).__name__
    errs = []
    if dm.get("used_enum") != USED_ENUM:
        errs.append("declaration_model.used_enum is %r, expected %r"
                    % (dm.get("used_enum"), USED_ENUM))
    if dm.get("supported_form") != "declared-list-of-majors":
        errs.append("declaration_model.supported_form is %r, expected "
                    "'declared-list-of-majors' (range expressions forbidden)"
                    % dm.get("supported_form"))
    if dm.get("omit_unused") is not True:
        errs.append("declaration_model.omit_unused is %r, expected True"
                    % dm.get("omit_unused"))
    if dm.get("mandatory_contract") != ENVELOPE_ID:
        errs.append("declaration_model.mandatory_contract is %r, expected %r"
                    % (dm.get("mandatory_contract"), ENVELOPE_ID))
    if dm.get("unknown_major") != "incompatible":
        errs.append("declaration_model.unknown_major is %r, expected "
                    "'incompatible'" % dm.get("unknown_major"))
    return errs_or_none(errs)


@check("registry: B-4 capability declarations shape/semantics (empty until adoption)")
def capability_declarations(ctx):
    decls = ctx["rg"].get("capability_declarations")
    if not isinstance(decls, dict):
        return ("capability_declarations is %s, expected JSON object "
                "(empty {} until a capability adopts a contract)"
                % type(decls).__name__)
    errs = []
    id_re = re.compile(r"^final\.[a-z0-9]+(-[a-z0-9]+)*$")
    ver_re = re.compile(r"^\d+(\.\d+)?$")
    major_re = re.compile(r"^\d+$")
    allowed_keys = {"contract", "used", "implemented", "supported"}
    for cap, node in decls.items():
        if not isinstance(cap, str) or not cap:
            errs.append("capability key %r is not a non-empty string" % (cap,))
            continue
        if not isinstance(node, dict):
            errs.append("capability_declarations[%r] is %s, expected object"
                        % (cap, type(node).__name__))
            continue
        extra = set(node) - {"contracts"}
        if extra:
            errs.append("capability_declarations[%r] has unsupported fields "
                        "%s (schema v1 permits only 'contracts')"
                        % (cap, sorted(extra)))
        contracts = node.get("contracts")
        if not isinstance(contracts, list) or not contracts:
            errs.append("capability_declarations[%r].contracts must be a "
                        "non-empty list (omit the capability entirely "
                        "instead — B-4 omit-unused)" % cap)
            continue
        seen = set()
        for decl in contracts:
            if not isinstance(decl, dict):
                errs.append("capability %r declaration %r is not an object"
                            % (cap, decl))
                continue
            bad_keys = set(decl) - allowed_keys
            if bad_keys:
                errs.append("capability %r declaration has unsupported "
                            "fields %s" % (cap, sorted(bad_keys)))
            for req in ("contract", "used", "implemented"):
                if req not in decl:
                    errs.append("capability %r declaration missing required "
                                "field %r" % (cap, req))
            cid = decl.get("contract")
            if not isinstance(cid, str) or not id_re.match(cid):
                errs.append("capability %r declaration contract id %r is "
                            "malformed (expected final.<name>)" % (cap, cid))
                continue
            if cid in seen:
                errs.append("capability %r duplicate declaration for "
                            "contract %r" % (cap, cid))
            seen.add(cid)
            used = decl.get("used")
            if used == "not-applicable":
                errs.append("capability %r declaration for %r uses "
                            "'not-applicable' — forbidden by B-4 rule 1 "
                            "(omit unused contracts instead)" % (cap, cid))
            elif used not in USED_ENUM:
                errs.append("capability %r declaration used=%r is not in "
                            "the closed B-4 used enum %r" % (cap, used, USED_ENUM))
            impl = decl.get("implemented")
            if not isinstance(impl, str) or not ver_re.match(impl):
                errs.append("capability %r declaration implemented=%r is "
                            "not a valid version string (expected e.g. "
                            "'1' or '1.0')" % (cap, impl))
            if "supported" in decl:
                # B-4 (D8.18.2 F-A): [] is valid and equivalent to omission
                # (no additional readable majors declared; rule 4 semantics).
                sup = decl["supported"]
                if (not isinstance(sup, list) or
                        any(not isinstance(x, str) or not major_re.match(x)
                            for x in sup)):
                    errs.append("capability %r declaration supported=%r is "
                                "not a list of major versions (range "
                                "expressions are forbidden, B-4 rule 3)"
                                % (cap, sup))
        if ENVELOPE_ID not in seen:
            errs.append("capability %r is missing the mandatory %r "
                        "declaration (B-4 rule 1)" % (cap, ENVELOPE_ID))
    return errs_or_none(errs)


@check("registry: platform roots pinned (Linux/macOS/Windows, macOS no-fallback)")
def platform_roots(ctx):
    p = contract(ctx)["resolution"]["platforms"]
    errs = []
    for plat, (first, fallback) in EXPECTED_PLATFORMS.items():
        node = p.get(plat)
        if not isinstance(node, dict):
            errs.append("platforms.%s missing" % plat)
            continue
        if node.get("first_candidate") != first:
            errs.append("platforms.%s.first_candidate is %r, expected %r"
                        % (plat, node.get("first_candidate"), first))
        if node.get("fallback_candidate") != fallback:
            # D-β rev-5: macOS has no fallback edge — null is mandatory.
            expected = "null (no fallback edge on %s, D-β rev-5)" % plat \
                if fallback is None else repr(fallback)
            errs.append("platforms.%s.fallback_candidate is %r, expected %s"
                        % (plat, node.get("fallback_candidate"), expected))
    return errs_or_none(errs)


@check("registry+spec: enum sets pinned exactly and landmarked in spec")
def enum_sets(ctx):
    enums = contract(ctx).get("enums") or {}
    errs = []
    for field, expected in EXPECTED_ENUMS.items():
        actual = enums.get(field)
        if actual != expected:
            errs.append("enums.%s is %r, expected %r" % (field, actual, expected))
    spec = ctx["spec_text"]
    for landmark in ("Class I", "Class II", "Class III"):
        if landmark not in spec:
            errs.append("input-class landmark %r missing from spec" % landmark)
    return errs_or_none(errs)


@check("registry+spec: limitation strings pinned exactly and present verbatim")
def limitation_strings(ctx):
    actual = contract(ctx).get("limitation_strings") or {}
    errs = []
    for key, expected in EXPECTED_LIMITATION_STRINGS.items():
        if actual.get(key) != expected:
            errs.append("limitation_strings.%s is %r, expected %r"
                        % (key, actual.get(key), expected))
        elif expected not in ctx["spec_text"]:
            errs.append("limitation string %r pinned in registry not found "
                        "verbatim in output-root spec" % expected)
    return errs_or_none(errs)


@check("registry+spec: residual-window sentence byte-pinned (287-byte plain form)")
def residual_sentence(ctx):
    pinned = contract(ctx)["pinned_values"]["residual_window_sentence"]
    errs = []
    if len(RESIDUAL_SENTENCE.encode("utf-8")) != 287:
        errs.append("validator constant is not 287 bytes (internal error)")
    if len(pinned.encode("utf-8")) != 287:
        errs.append("registry residual_window_sentence is %d bytes, expected "
                    "287 (canonical plain form, D8.16.2 F-1)"
                    % len(pinned.encode("utf-8")))
    if pinned != RESIDUAL_SENTENCE:
        errs.append("registry residual_window_sentence does not byte-match "
                    "the canonical 287-byte plain sentence (see "
                    "output-root/1.output-root.md §1.15)")
    if RESIDUAL_SENTENCE not in ctx["spec_text"]:
        errs.append("canonical residual-window sentence not found verbatim "
                    "in output-root/1.output-root.md §1.15")
    return errs_or_none(errs)


@check("spec: registry-pinned platform paths appear verbatim")
def spec_platform_roots(ctx):
    errs = []
    for marker in PLATFORM_SPEC_MARKERS:
        if marker not in ctx["spec_text"]:
            errs.append("platform path %r pinned in registry not found "
                        "verbatim in output-root spec" % marker)
    return errs_or_none(errs)


@check("registry+spec: Check B pinned parameters (depth=1, ceiling=1000)")
def checkb_params(ctx):
    pp = contract(ctx)["pinned_parameters"]
    errs = []
    if pp.get("check_b_depth") != 1:
        errs.append("check_b_depth is %r, expected 1" % pp.get("check_b_depth"))
    if pp.get("check_b_entry_ceiling") != 1000:
        errs.append("check_b_entry_ceiling is %r, expected 1000"
                    % pp.get("check_b_entry_ceiling"))
    if pp.get("check_b_follows_symlinks") is not False:
        errs.append("check_b_follows_symlinks is %r, expected False"
                    % pp.get("check_b_follows_symlinks"))
    if pp.get("marker_detection_level") != "marker-level-only":
        errs.append("marker_detection_level is %r, expected 'marker-level-only'"
                    % pp.get("marker_detection_level"))
    if "1000" not in ctx["spec_text"]:
        errs.append("Check B entry ceiling 1000 not found in output-root spec")
    return errs_or_none(errs)


@check("registry+spec: acceptance inventory Tests 1-47 (range + index coverage)")
def test_range(ctx):
    errs = []
    ar = contract(ctx)["acceptance_tests"]
    if ar.get("range") != [1, 47]:
        errs.append("acceptance_tests.range is %r, expected [1, 47]"
                    % ar.get("range"))
    return errs_or_none(errs)


@check("spec: §3 Test Coverage Summary Index covers Tests 1-47 with source pointers")
def test_index_coverage(ctx):
    spec = ctx["spec_text"]
    errs = []
    if "## 3. Test Coverage Summary Index (Tests 1–47)" not in spec:
        errs.append("§3 heading 'Test Coverage Summary Index (Tests 1–47)' "
                    "missing from spec (F-3 summary-index form)")
        return errs_or_none(errs)
    m = re.search(r"^## 3\..*?(?=^## 4\.)", spec, re.M | re.S)
    section = m.group(0) if m else ""
    covered = set()
    rows = 0
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells or cells[0] in ("Tests", "---"):
            continue
        rows += 1
        if not re.search(r"D8\.\d+", line):
            errs.append("test-index row %r has no D8 source pointer" % cells[0])
        first = cells[0]
        for lo, hi in re.findall(r"(\d+)\s*[-–—]\s*(\d+)", first):
            covered.update(range(int(lo), int(hi) + 1))
        for n in re.findall(r"\d+", first):
            covered.add(int(n))
    missing = [n for n in range(1, 48) if n not in covered]
    if missing:
        errs.append("test-index identifiers missing coverage for Tests %s"
                    % missing)
    if rows < 7:
        errs.append("test-index has only %d data rows, expected grouped "
                    "coverage of Tests 1-47" % rows)
    return errs_or_none(errs)


@check("spec: landmark clauses present (Check A/B, C1.d, failure classes)")
def landmarks(ctx):
    spec = ctx["spec_text"]
    errs = []
    for t in ("Check A", "Check B", "C1.d",
              "Validation failure", "Revalidation failure", "Creation failure",
              "Successful creation with acknowledged residual race"):
        if t not in spec:
            errs.append("contract landmark %r missing from spec" % t)
    return errs_or_none(errs)


@check("spec: T1-T9 state-transition rows present")
def transition_rows(ctx):
    spec = ctx["spec_text"]
    missing = [r for r in ("| T1 ", "| T2 ", "| T3 ", "| T4 ", "| T5 ",
                           "| T6 ", "| T7 ", "| T8 ", "| T9 ")
               if r not in spec]
    return errs_or_none("T1-T9 transition-table rows missing from spec: %s" % missing
                        if missing else None)


@check("spec+registry: FinalCode capability-local spec bound")
def capability_spec(ctx):
    rg = ctx["rg"]
    cap = ctx["cap_text"]
    errs = []
    c = rg["contracts"][CONTRACT_ID]
    if c.get("capability_local_specs") != [CAPABILITY_SPEC]:
        errs.append("capability_local_specs is %r, expected [%r]"
                    % (c.get("capability_local_specs"), CAPABILITY_SPEC))
    if OUTPUT_ROOT_SPEC not in cap:
        errs.append("capability spec does not reference the governing "
                    "contract file %s" % OUTPUT_ROOT_SPEC)
    if CONTRACT_ID not in cap:
        errs.append("capability spec does not cite the registry contract id")
    for marker in ("$FINALCODE_OUTPUT_DIR", "~/.finalcode/reports", ".finalcode/"):
        if marker not in cap:
            errs.append("FinalCode binding %r missing from capability spec" % marker)
    return errs_or_none(errs)


@check("directory: README indexes registry, contract, capability spec, validator")
def readme_index(ctx):
    errs = []
    for ref in (REGISTRY, OUTPUT_ROOT_SPEC, ENVELOPE_SPEC, CAPABILITY_SPEC):
        if ref not in ctx["readme_text"]:
            errs.append("README does not index %s" % ref)
    if VALIDATOR_REL not in ctx["readme_text"]:
        errs.append("README does not document the actual validator path %s"
                    % VALIDATOR_REL)
    if not (FINAL_DIR / VALIDATOR_REL).is_file():
        errs.append("validator file %s not found on disk" % VALIDATOR_REL)
    return errs_or_none(errs)


def run_checks(ctx):
    failures = []
    for name, fn in CHECKS:
        try:
            res = fn(ctx)
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            failures.append("[%s] malformed registry/spec structure: %s: %s"
                            % (name, type(e).__name__, e))
            continue
        if res:
            failures.append("[%s] %s" % (name, res))
    return failures


def load_registry(path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except json.JSONDecodeError as e:
        return None, "specs/final/registry.json is not valid JSON: %s" % e
    except (OSError, UnicodeDecodeError) as e:
        return None, "specs/final/registry.json unreadable: %s" % e


def fail_drill():
    """Prove detection: run a matrix of deliberately corrupted fixtures."""
    spec_text = read_repo(OUTPUT_ROOT_SPEC)
    envelope_text = read_repo(ENVELOPE_SPEC)
    cap_text = read_repo(CAPABILITY_SPEC)
    readme_text = read_repo(README)
    rg0_raw = read_repo(REGISTRY)
    rg0, err = load_registry(FINAL_DIR / REGISTRY)
    if err:
        return ["--fail-drill: tracked registry unparsable before drill: %s" % err]

    def ctx(rg=None, spec=None, readme=None, env=None):
        return {"rg": copy.deepcopy(rg0 if rg is None else rg),
                "spec_text": spec_text if spec is None else spec,
                "envelope_text": envelope_text if env is None else env,
                "cap_text": cap_text,
                "readme_text": readme_text if readme is None else readme}

    cases = []

    def case(name, mutated_ctx, needle=None):
        failures = run_checks(mutated_ctx)
        if not failures:
            cases.append((name, False, "NOT detected"))
        elif needle and not any(needle in f for f in failures):
            cases.append((name, False,
                          "detected but without expected diagnostic %r" % needle))
        else:
            cases.append((name, True, failures[0]))

    # 1. Version mismatch — via a temp-file copy (never the tracked file).
    with tempfile.TemporaryDirectory(prefix="final_spec_drift_") as tmp:
        f = Path(tmp) / "registry.json"
        f.write_text(rg0_raw.replace("revision-10", "revision-9"),
                     encoding="utf-8")
        rg_bad, err = load_registry(f)
        if err:
            cases.append(("version mismatch (temp fixture)", False, err))
        else:
            case("version mismatch (temp fixture)", ctx(rg=rg_bad), "version")

    # 2. Residual-sentence corruption.
    rg2 = copy.deepcopy(rg0)
    rg2["contracts"][CONTRACT_ID]["pinned_values"]["residual_window_sentence"] = \
        rg2["contracts"][CONTRACT_ID]["pinned_values"][
            "residual_window_sentence"].replace("C1.d's", "C1.b's")
    case("residual sentence corruption", ctx(rg=rg2), "residual")

    # 3. Missing/altered limitation string.
    rg3 = copy.deepcopy(rg0)
    rg3["contracts"][CONTRACT_ID]["limitation_strings"][
        "namespace_not_fully_inspectable"] = "namespace fully inspectable"
    case("altered limitation string", ctx(rg=rg3), "limitation_strings")

    # 4. Altered enum label.
    rg4 = copy.deepcopy(rg0)
    rg4["contracts"][CONTRACT_ID]["enums"]["input_classes"][0] = "class-I"
    case("altered enum label", ctx(rg=rg4), "enums")

    # 5. Missing test-index identifier (drop the Test 47 index row).
    spec5 = "\n".join(ln for ln in spec_text.splitlines()
                      if not ln.strip().startswith("| 47 |"))
    case("missing test-index identifier 47", ctx(spec=spec5), "47")

    # 6. Wrong README script path.
    readme6 = readme_text.replace(VALIDATOR_REL,
                                  "scripts/validate_final_spec_drift.py")
    case("wrong README script path", ctx(readme=readme6), "validator")

    # 7. Unauthorized FinalDeploy-lookalike entry (structural; the exact
    # authorized id final.deploy is allowlisted since H resolution D8.34).
    rg7 = copy.deepcopy(rg0)
    rg7["contracts"]["final.deployx"] = {
        "contract_id": "final.deployx", "status": "approved",
        "version": "1.0", "spec_file": OUTPUT_ROOT_SPEC,
        "capability_local_specs": [], "resolution": {"platforms": {}},
        "enums": {}, "pinned_parameters": {}, "limitation_strings": {},
        "pinned_values": {}, "acceptance_tests": {}}
    case("unauthorized FinalDeploy lookalike entry", ctx(rg=rg7), "FinalDeploy")

    # 8. Malformed registry structure (contracts object absent).
    rg8 = {"registry_type": "final.spec-registry", "schema_version": 1,
           "non_identity_with": {
               "path": "skills/finalcode/rules/rule-registry.json"}}
    case("malformed registry (no contracts)", ctx(rg=rg8), "malformed")

    def env_rg(mutate):
        rgx = copy.deepcopy(rg0)
        mutate(rgx)
        return rgx

    def decl_ctx(contracts):
        return ctx(rg=env_rg(lambda r: r.__setitem__(
            "capability_declarations",
            {"testcap": {"contracts": contracts}})))

    base_decl = {"contract": "final.envelope", "used": "required",
                 "implemented": "1", "supported": ["1"]}

    # 8a. Missing envelope contract entry.
    case("missing envelope contract entry",
         ctx(rg=env_rg(lambda r: r["contracts"].pop(ENVELOPE_ID))),
         ENVELOPE_ID)
    # 8b. Wrong envelope version.
    case("wrong envelope version",
         ctx(rg=env_rg(lambda r: r["contracts"][ENVELOPE_ID].__setitem__(
             "version", "2.0"))), "version")
    # 8c. Altered lifecycle enum.
    def _swap_lifecycle(r):
        s = r["contracts"][ENVELOPE_ID]["lifecycle_states"]
        s[0], s[1] = s[1], s[0]
    case("altered lifecycle enum", ctx(rg=env_rg(_swap_lifecycle)),
         "lifecycle")
    # 8d. Missing mandatory-field requirement.
    case("missing mandatory-field requirement",
         ctx(rg=env_rg(lambda r: r["contracts"][ENVELOPE_ID][
             "field_requirements"].pop("outputs"))), "outputs")
    # 8e. Altered capability-class distinction.
    case("altered capability-class distinction",
         ctx(rg=env_rg(lambda r: r["contracts"][ENVELOPE_ID][
             "field_requirements"]["target"].__setitem__(
                 "certifying", "O"))), "target")
    # 8f. Invalid used enum ('not-applicable' forbidden by B-4 rule 1).
    case("not-applicable used value",
         decl_ctx([dict(base_decl, used="not-applicable")]), "used")
    # 8g. Missing mandatory envelope declaration.
    case("missing mandatory envelope declaration",
         decl_ctx([{"contract": "final.evidence", "used": "required",
                    "implemented": "1"}]), "envelope")
    # 8h. Duplicate contract declaration.
    case("duplicate contract declaration",
         decl_ctx([dict(base_decl), dict(base_decl)]), "duplicate")
    # 8i. Invalid implemented version.
    case("invalid implemented version",
         decl_ctx([dict(base_decl, implemented="v1")]), "implemented")
    # 8j. Range-expression supported list (forbidden by B-4 rule 3).
    case("range-expression supported list",
         decl_ctx([dict(base_decl, supported=["1-2"])]), "supported")
    # 8k. Malformed declaration structure (contracts not a list).
    case("malformed declaration structure",
         ctx(rg=env_rg(lambda r: r.__setitem__(
             "capability_declarations",
             {"testcap": {"contracts": {"contract": "final.envelope"}}}))),
         "declaration")

    # 8L. Positive controls (D8.18.2 F-A): omitted supported and empty
    # supported [] are both valid and semantically equivalent (B-4 rule 4);
    # valid single/multi-major lists remain valid.
    for label, contracts in [
            ("omitted supported valid",
             [{"contract": "final.envelope", "used": "required",
               "implemented": "1"}]),
            ("empty supported [] valid (= omitted)",
             [dict(base_decl, supported=[])]),
            ("single-major supported valid", [dict(base_decl)]),
            ("multi-major supported valid",
             [dict(base_decl, supported=["1", "2"])]),
    ]:
        failures = run_checks(decl_ctx(contracts))
        if failures:
            cases.append((label, False,
                          "positive control rejected: %s" % failures[0]))
        else:
            cases.append((label, True, "accepted as expected"))

    # 8m. Tag-state regression (CTRL must remain implemented, not drift).
    case("tag state regression CTRL",
         ctx(rg=env_rg(lambda r: r["capability_tag_states"].__setitem__(
             "CTRL", "reserved-inactive"))), "CTRL")

    # 9. Unknown CLI argument must exit 2 via subprocess.
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--bogus-flag"],
        capture_output=True, text=True)
    if proc.returncode == 2:
        cases.append(("unknown CLI argument exits 2", True,
                      "exit 2 as expected"))
    else:
        cases.append(("unknown CLI argument exits 2", False,
                      "exit %r, expected 2" % proc.returncode))

    undetected = ["--fail-drill: case %r %s" % (name, why)
                  for name, ok, why in cases if not ok]
    if undetected:
        return undetected
    for name, _ok, why in cases:
        print("--fail-drill detected: %s (%s)" % (name, why.split("]")[0][:80]))
    print("--fail-drill PASS: %d/%d deliberate-drift cases detected"
          % (len(cases), len(cases)))
    return None


def main(argv):
    ap = argparse.ArgumentParser(
        description="D-α spec drift check for specs/final/ (stdlib only)")
    ap.add_argument("--fail-drill", action="store_true",
                    help="self-test: verify deliberately corrupted fixtures "
                         "are detected (then exits 0 if drill passes)")
    args = ap.parse_args(argv)

    try:
        spec_text = read_repo(OUTPUT_ROOT_SPEC)
        envelope_text = read_repo(ENVELOPE_SPEC)
        cap_text = read_repo(CAPABILITY_SPEC)
        readme_text = read_repo(README)
        rg, err = load_registry(FINAL_DIR / REGISTRY)
        if err:
            print("FAIL: %s" % err, file=sys.stderr)
            return 1
    except OSError as e:
        print("FAIL: cannot read specs/final/ file: %s" % e, file=sys.stderr)
        return 1

    failures = run_checks({"rg": rg, "spec_text": spec_text,
                           "envelope_text": envelope_text,
                           "cap_text": cap_text, "readme_text": readme_text})
    if failures:
        for fl in failures:
            print("FAIL: %s" % fl, file=sys.stderr)
        print("FAIL: specs/final/ drift check failed (%d violation(s))"
              % len(failures), file=sys.stderr)
        return 1

    if args.fail_drill:
        drill_failures = fail_drill()
        if drill_failures:
            for fl in drill_failures:
                print("FAIL: %s" % fl, file=sys.stderr)
            return 1
        print("PASS: specs/final/ registry ↔ spec drift check "
              "(D-β rev-10 pinned; FinalCode-local; FinalDeploy only via authorized final.deploy)")
        return 0

    print("PASS: specs/final/ registry ↔ spec drift check "
          "(D-β rev-10 pinned; FinalCode-local; FinalDeploy only via authorized final.deploy)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
