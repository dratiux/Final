#!/usr/bin/env python3
"""Requirements stage deterministic helper (final.requirements). Stdlib only.

Validates a final.requirements-baseline/1 artifact: identity, unique stable
IDs, types/priorities/statuses, acceptance-criterion coverage and
cross-references, duplicate statements, and traceability to discovery
decisions when a discovery spec is supplied.

Usage:
    python3 requirements_stage.py --validate baseline.json [--discovery spec.json]
    python3 requirements_stage.py --self-test
Exit codes: 0 valid - 2 invalid input.
"""
import argparse
import json
import re
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.requirements-baseline/1"
SCHEMA_VERSION = 1
REQ_ID = re.compile(r"^REQ-(F|N|C)-\d{3}$")
AC_ID = re.compile(r"^AC-\d{3}-\d+$")
TYPES = ("functional", "non-functional", "constraint")
PRIORITIES = ("must", "should", "could")
STATUSES = ("active", "deferred", "dropped")
SOURCE_KINDS = ("discovery-decision", "assumption", "user")


def validate(baseline, discovery=None):
    errs = []
    if not isinstance(baseline, dict):
        return ["baseline is not an object"]
    if baseline.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if baseline.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not baseline.get("project_id"):
        errs.append("project_id is required")
    reqs = baseline.get("requirements")
    if not isinstance(reqs, list) or not reqs:
        errs.append("requirements must be a non-empty list")
        reqs = []
    acs = baseline.get("acceptance_criteria")
    if not isinstance(acs, list):
        errs.append("acceptance_criteria must be a list")
        acs = []
    ac_by_id = {}
    for ac in acs:
        if not isinstance(ac, dict) or not AC_ID.match(str(ac.get("id"))):
            errs.append(f"invalid acceptance criterion {ac!r}")
            continue
        if ac["id"] in ac_by_id:
            errs.append(f"duplicate acceptance criterion {ac['id']}")
        ac_by_id[ac["id"]] = ac
        if not ac.get("check"):
            errs.append(f"{ac['id']}: check text is required")
    seen_ids, seen_statements = set(), {}
    for req in reqs:
        if not isinstance(req, dict):
            errs.append("requirement is not an object")
            continue
        rid = req.get("id")
        if not REQ_ID.match(str(rid)):
            errs.append(f"invalid requirement id {rid!r}")
        if rid in seen_ids:
            errs.append(f"duplicate requirement id {rid}")
        seen_ids.add(rid)
        if req.get("type") not in TYPES:
            errs.append(f"{rid}: invalid type {req.get('type')!r}")
        if req.get("priority") not in PRIORITIES:
            errs.append(f"{rid}: invalid priority {req.get('priority')!r}")
        if req.get("status") not in STATUSES:
            errs.append(f"{rid}: invalid status {req.get('status')!r}")
        statement = (req.get("statement") or "").strip()
        if not statement:
            errs.append(f"{rid}: statement is required")
        norm = " ".join(statement.lower().split())
        if norm and norm in seen_statements:
            errs.append(f"{rid}: duplicate statement of {seen_statements[norm]}")
        seen_statements.setdefault(norm, rid)
        src = req.get("source") or {}
        if src.get("kind") not in SOURCE_KINDS:
            errs.append(f"{rid}: invalid source kind {src.get('kind')!r}")
        if not src.get("ref"):
            errs.append(f"{rid}: source ref is required")
        crit = req.get("acceptance_criteria") or []
        if req.get("status") == "active" and not crit:
            errs.append(f"{rid}: active requirement needs an acceptance criterion")
        for acid in crit:
            if acid not in ac_by_id:
                errs.append(f"{rid}: unknown acceptance criterion {acid}")
            elif ac_by_id[acid].get("requirement") != rid:
                errs.append(f"{acid}: does not point back to {rid}")
    trace = baseline.get("traceability") or {}
    if trace.get("unmapped"):
        errs.append(f"traceability has unmapped discoveries: {trace['unmapped']}")
    if discovery is not None:
        decisions = set((discovery.get("decisions") or {}).keys())
        mapped = {r.get("source", {}).get("ref") for r in reqs if r.get("source", {}).get("kind") == "discovery-decision"}
        missing = sorted(decisions - mapped)
        if missing:
            errs.append(f"discovery decisions not mapped: {missing}")
    for item in baseline.get("unresolved") or []:
        if not item.get("id") or not item.get("summary"):
            errs.append("unresolved items need id and summary")
    return errs


def _fixture():
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "requirements": [
            {"id": "REQ-F-001", "type": "functional", "statement": "Users can log in",
             "priority": "must", "source": {"kind": "discovery-decision", "ref": "q1"},
             "acceptance_criteria": ["AC-001-1"], "status": "active"},
            {"id": "REQ-N-001", "type": "non-functional", "statement": "P95 latency under 300 ms",
             "priority": "should", "source": {"kind": "assumption", "ref": "AS-1"},
             "acceptance_criteria": ["AC-001-2"], "status": "active"},
            {"id": "REQ-C-001", "type": "constraint", "statement": "Must run on Node 20",
             "priority": "must", "source": {"kind": "user", "ref": "owner"},
             "acceptance_criteria": ["AC-001-3"], "status": "active"},
        ],
        "acceptance_criteria": [
            {"id": "AC-001-1", "requirement": "REQ-F-001", "check": "login succeeds"},
            {"id": "AC-001-2", "requirement": "REQ-N-001", "check": "load test < 300ms"},
            {"id": "AC-001-3", "requirement": "REQ-C-001", "check": "runs on Node 20"},
        ],
        "glossary": {}, "out_of_scope": [], "unresolved": [],
        "traceability": {"discovery_decisions": 1, "mapped": 1, "unmapped": []},
    }


def self_test():
    import copy
    base = _fixture()
    assert validate(base) == []
    disc = {"decisions": {"q1": {"value": "x", "status": "confirmed"}}}
    assert validate(base, discovery=disc) == []

    bad = copy.deepcopy(base); bad["requirements"][0]["acceptance_criteria"] = []
    assert any("needs an acceptance criterion" in e for e in validate(bad))
    bad = copy.deepcopy(base); bad["requirements"][1]["statement"] = "  "
    assert any("statement is required" in e for e in validate(bad))
    bad = copy.deepcopy(base); bad["requirements"][1]["id"] = "REQ-1"
    assert any("invalid requirement id" in e for e in validate(bad))
    bad = copy.deepcopy(base); bad["requirements"].append(dict(base["requirements"][0], id="REQ-F-002"))
    assert any("duplicate statement" in e for e in validate(bad))
    bad = copy.deepcopy(base)
    bad["requirements"].append(dict(base["requirements"][1], id=base["requirements"][0]["id"]))
    assert any("duplicate requirement id" in e for e in validate(bad))
    bad = copy.deepcopy(base); bad["acceptance_criteria"][0]["requirement"] = "REQ-F-999"
    assert any("does not point back" in e for e in validate(bad))
    bad = copy.deepcopy(base); bad["traceability"]["unmapped"] = ["q2"]
    assert any("unmapped" in e for e in validate(bad))
    assert any("not mapped" in e for e in validate(base, discovery={"decisions": {"q9": {}}}))
    bad = copy.deepcopy(base); bad["requirements"][0]["status"] = "maybe"
    assert any("invalid status" in e for e in validate(bad))
    print("requirements_stage self-test OK (IDs, types, sources, acceptance coverage, duplicates, traceability)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="requirements_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", metavar="BASELINE")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--discovery", metavar="SPEC")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        baseline = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        discovery = json.loads(Path(args.discovery).read_text(encoding="utf-8")) if args.discovery else None
    except (OSError, json.JSONDecodeError) as exc:
        print(f"requirements: cannot read input: {exc}", file=sys.stderr)
        return 2
    errs = validate(baseline, discovery)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
