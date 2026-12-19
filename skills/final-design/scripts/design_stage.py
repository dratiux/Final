#!/usr/bin/env python3
"""Design stage deterministic helper (final.design). Stdlib only.

Validates a final.design-record/1 artifact: identity, unique IDs,
screen→flow resolution, state completeness, typed API contracts with error
entries, data-model integrity, accessibility per screen, and flow coverage
of user-facing requirements when a requirements baseline is supplied.

Usage:
    python3 design_stage.py --validate record.json [--requirements baseline.json]
    python3 design_stage.py --self-test
Exit codes: 0 valid - 2 invalid input.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.design-record/1"
SCHEMA_VERSION = 1
REQUIRED_STATES = ("default", "empty", "loading", "error")


def validate(record, requirements=None):
    errs = []
    if not isinstance(record, dict):
        return ["record is not an object"]
    if record.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if record.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not record.get("project_id"):
        errs.append("project_id is required")
    flows = record.get("user_flows")
    if not isinstance(flows, list) or not flows:
        errs.append("user_flows must be a non-empty list")
        flows = []
    flow_ids = set()
    for flow in flows:
        fid = flow.get("id")
        if not isinstance(fid, str) or not fid.startswith("FLOW-"):
            errs.append(f"invalid flow id {fid!r}")
        if fid in flow_ids:
            errs.append(f"duplicate flow id {fid}")
        flow_ids.add(fid)
        if not flow.get("actor") or not flow.get("goal"):
            errs.append(f"{fid}: actor and goal are required")
        if not isinstance(flow.get("requirements"), list) or not flow["requirements"]:
            errs.append(f"{fid}: at least one requirement reference is required")
    screens = record.get("screens")
    if not isinstance(screens, list) or not screens:
        errs.append("screens must be a non-empty list")
        screens = []
    screen_ids = set()
    for scr in screens:
        sid = scr.get("id")
        if not isinstance(sid, str) or not sid.startswith("SCR-"):
            errs.append(f"invalid screen id {sid!r}")
        if sid in screen_ids:
            errs.append(f"duplicate screen id {sid}")
        screen_ids.add(sid)
        if scr.get("flow") not in flow_ids:
            errs.append(f"{sid}: unknown flow {scr.get('flow')}")
        states = scr.get("states")
        if not isinstance(states, dict):
            errs.append(f"{sid}: states must be an object")
            continue
        for required in REQUIRED_STATES:
            if required not in states:
                errs.append(f"{sid}: missing '{required}' state (or an explicit N/A reason)")
            elif not str(states[required]).strip():
                errs.append(f"{sid}: '{required}' state is empty")
    ifaces = record.get("api_contracts")
    if not isinstance(ifaces, list):
        errs.append("api_contracts must be a list")
        ifaces = []
    api_ids = set()
    for api in ifaces:
        aid = api.get("id")
        if not isinstance(aid, str) or not aid.startswith("API-"):
            errs.append(f"invalid api id {aid!r}")
        if aid in api_ids:
            errs.append(f"duplicate api id {aid}")
        api_ids.add(aid)
        if not api.get("method") or not api.get("path"):
            errs.append(f"{aid}: method and path are required")
        for field in ("request_example", "response_example"):
            if not isinstance(api.get(field), dict):
                errs.append(f"{aid}: {field} must be an object")
        errors = api.get("errors")
        if not isinstance(errors, list) or not errors:
            errs.append(f"{aid}: at least one error entry is required")
        else:
            for err in errors:
                if not err.get("status") or not err.get("code"):
                    errs.append(f"{aid}: error entries need status and code")
    model = record.get("data_model") or {}
    entities = model.get("entities") or []
    names = set()
    for ent in entities:
        if not ent.get("name"):
            errs.append("data model entity without name")
            continue
        if ent["name"] in names:
            errs.append(f"duplicate entity {ent['name']}")
        names.add(ent["name"])
        if not isinstance(ent.get("fields"), list) or not ent["fields"]:
            errs.append(f"{ent['name']}: fields are required")
        for rel in ent.get("relations") or []:
            if rel not in names and rel not in {e.get("name") for e in entities}:
                errs.append(f"{ent['name']}: unknown relation {rel}")
    acc = record.get("accessibility")
    if not isinstance(acc, list):
        errs.append("accessibility must be a list")
        acc = []
    covered = {a.get("screen") for a in acc}
    for sid in screen_ids - covered:
        errs.append(f"{sid}: missing accessibility checks")
    tokens = record.get("design_tokens")
    if not isinstance(tokens, dict) or not tokens:
        errs.append("design_tokens must be a non-empty object")
    if requirements is not None:
        user_facing = [r["id"] for r in requirements.get("requirements") or []
                       if r.get("status") == "active" and r.get("type") == "functional"]
        referenced = {rid for flow in flows for rid in flow.get("requirements") or []}
        missing = sorted(set(user_facing) - referenced)
        if missing:
            errs.append(f"user-facing requirements without a flow: {missing}")
    return errs


def _fixture():
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "information_architecture": [{"id": "IA-001", "name": "Home", "parent": None}],
        "user_flows": [{"id": "FLOW-001", "actor": "user", "goal": "log in",
                        "steps": ["open", "submit"], "requirements": ["REQ-F-001"]}],
        "screens": [{"id": "SCR-001", "flow": "FLOW-001",
                     "states": {"default": "form", "empty": "n/a: no list",
                                "loading": "spinner", "error": "banner"},
                     "components": ["form"]}],
        "interaction_rules": [], "design_tokens": {"color": {"primary": "#111"}},
        "data_model": {"entities": [{"name": "User", "fields": ["id", "email"],
                                     "relations": []}]},
        "api_contracts": [{"id": "API-001", "method": "POST", "path": "/login",
                           "request_example": {"email": "a@b.c"},
                           "response_example": {"token": "..."},
                           "errors": [{"status": 401, "code": "invalid_credentials"}]}],
        "accessibility": [{"screen": "SCR-001", "checks": ["keyboard", "contrast", "labels"]}],
        "assets": [], "unresolved": [],
    }


def self_test():
    import copy
    rec = _fixture()
    assert validate(rec) == []
    reqs = {"requirements": [{"id": "REQ-F-001", "status": "active", "type": "functional"}]}
    assert validate(rec, requirements=reqs) == []

    bad = copy.deepcopy(rec); bad["screens"][0]["states"].pop("error")
    assert any("missing 'error' state" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["screens"][0]["flow"] = "FLOW-999"
    assert any("unknown flow" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["api_contracts"][0]["errors"] = []
    assert any("error entry" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["api_contracts"][0]["response_example"] = "not a dict"
    assert any("response_example" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["accessibility"] = []
    assert any("missing accessibility" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["user_flows"][0]["requirements"] = []
    assert any("not covered" in e or "without a flow" in e for e in validate(bad, requirements=reqs))
    bad = copy.deepcopy(rec); bad["data_model"]["entities"].append(dict(rec["data_model"]["entities"][0]))
    assert any("duplicate entity" in e for e in validate(bad))
    print("design_stage self-test OK (IDs, flow/screen resolution, states, API contracts, data model, accessibility, coverage)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="design_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", metavar="RECORD")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--requirements", metavar="BASELINE")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        record = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        requirements = json.loads(Path(args.requirements).read_text(encoding="utf-8")) if args.requirements else None
    except (OSError, json.JSONDecodeError) as exc:
        print(f"design: cannot read input: {exc}", file=sys.stderr)
        return 2
    errs = validate(record, requirements)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
