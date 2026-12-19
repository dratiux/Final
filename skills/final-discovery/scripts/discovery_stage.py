#!/usr/bin/env python3
"""Discovery stage deterministic helper (final.discovery). Stdlib only.

Validates a final.discovery-spec/1 artifact and its approval baseline, and
evaluates the discovery completion gate. It performs no interview itself:
the adaptive interview is an agent procedure governed by the stage contract.

Usage:
    python3 discovery_stage.py --validate spec.json
    python3 discovery_stage.py --gate spec.json
    python3 discovery_stage.py --self-test
Exit codes: 0 ok/complete - 1 gate incomplete - 2 invalid input.
"""
import argparse
import hashlib
import json
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.discovery-spec/1"
VERSION = "1"
SECTIONS = (
    "product_overview", "project_scope", "functional_requirements",
    "non_functional_requirements", "roles_and_permissions", "user_journeys",
    "ux_visual_requirements", "frontend_architecture", "backend_architecture",
    "database_model", "api_contracts", "auth_model", "integrations",
    "security_requirements", "deployment_architecture", "testing_strategy",
    "acceptance_criteria", "implementation_plan", "risks_and_dependencies",
    "unresolved_decisions",
)
DECISION_STATUSES = ("confirmed", "recommended_default", "pending_user_decision",
                     "deferred", "not_applicable")
APPROVAL_STATUSES = ("not_requested", "awaiting_approval", "approved", "rejected",
                     "changes_requested")


def baseline_digest(spec):
    project = spec.get("project") or {}
    payload = {"decisions": spec.get("decisions") or {},
               "type": project.get("type"), "name": project.get("name"),
               "summary": project.get("summary")}
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def validate_spec(spec):
    errs = []
    if not isinstance(spec, dict):
        return ["spec is not an object"]
    if spec.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if spec.get("version") != VERSION:
        errs.append(f"version must be {VERSION!r}")
    project = spec.get("project")
    if not isinstance(project, dict) or not all(project.get(k) for k in ("name", "type", "summary")):
        errs.append("project requires name, type and summary")
    sections = spec.get("sections")
    if not isinstance(sections, dict):
        errs.append("sections must be an object")
    elif set(sections) != set(SECTIONS):
        errs.append(f"sections must be exactly the {len(SECTIONS)} spec sections "
                    f"(missing={sorted(set(SECTIONS) - set(sections))} "
                    f"extra={sorted(set(sections) - set(SECTIONS))})")
    decisions = spec.get("decisions")
    if not isinstance(decisions, dict):
        errs.append("decisions must be an object")
    else:
        for qid, decision in decisions.items():
            if not isinstance(decision, dict):
                errs.append(f"decision {qid} is not an object")
                continue
            if decision.get("status") not in DECISION_STATUSES:
                errs.append(f"decision {qid}: invalid status {decision.get('status')!r}")
            if "value" not in decision:
                errs.append(f"decision {qid}: missing value")
    approval = spec.get("approval")
    if not isinstance(approval, dict):
        errs.append("approval must be an object")
    else:
        if approval.get("status") not in APPROVAL_STATUSES:
            errs.append(f"invalid approval status {approval.get('status')!r}")
        if approval.get("status") == "approved":
            if not approval.get("baseline"):
                errs.append("approved spec must record its baseline digest")
            elif approval["baseline"] != baseline_digest(spec):
                errs.append("approved spec baseline changed after approval")
    return errs


def gate_errors(spec):
    """Completion-gate errors: material pending decisions block approval."""
    errs = []
    pending = sorted(q for q, d in (spec.get("decisions") or {}).items()
                     if isinstance(d, dict) and d.get("status") == "pending_user_decision")
    if pending:
        errs.append(f"pending user decisions: {pending}")
    unresolved = (spec.get("sections") or {}).get("unresolved_decisions")
    if isinstance(unresolved, dict) and unresolved.get("items"):
        errs.append("unresolved_decisions section still lists items")
    return errs


def _fixture():
    decisions = {"q1": {"value": "web app", "status": "confirmed"},
                 "q2": {"value": "Postgres", "status": "recommended_default", "delegated": True}}
    spec = {"artifact": ARTIFACT, "version": VERSION,
            "project": {"name": "Shop", "type": "ecommerce", "summary": "online shop"},
            "sections": {s: {"status": "complete"} for s in SECTIONS},
            "decisions": decisions,
            "approval": {"status": "not_requested"}}
    spec["approval"] = {"status": "approved", "by": "owner", "note": "ok",
                        "baseline": baseline_digest(spec)}
    return spec


def self_test():
    import copy
    spec = _fixture()
    assert validate_spec(spec) == []
    assert gate_errors(spec) == []

    bad = copy.deepcopy(spec); bad["sections"].pop("testing_strategy")
    assert any("sections must be exactly" in e for e in validate_spec(bad))
    bad = copy.deepcopy(spec); bad["decisions"]["q1"]["status"] = "guessed"
    assert any("invalid status" in e for e in validate_spec(bad))
    bad = copy.deepcopy(spec); bad["approval"]["baseline"] = "0" * 64
    assert any("baseline changed" in e for e in validate_spec(bad))
    bad = copy.deepcopy(spec); bad["decisions"]["q3"] = {"value": "?", "status": "pending_user_decision"}
    assert any("pending user decisions" in e for e in gate_errors(bad))
    bad = copy.deepcopy(spec); bad["artifact"] = "other/1"
    assert any("artifact" in e for e in validate_spec(bad))
    print("discovery_stage self-test OK (artifact, 20 sections, decision statuses, baseline binding, completion gate)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="discovery_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", metavar="SPEC")
    g.add_argument("--gate", metavar="SPEC")
    g.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        spec = json.loads(Path(args.validate or args.gate).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"discovery: cannot read spec: {exc}", file=sys.stderr)
        return 2
    if args.validate:
        errs = validate_spec(spec)
        print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
        return 0 if not errs else 2
    errs = validate_spec(spec) + gate_errors(spec)
    print(json.dumps({"gate": "complete" if not errs else "incomplete", "errors": errs}, indent=2))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
