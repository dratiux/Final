#!/usr/bin/env python3
"""Architecture stage deterministic helper (final.architecture). Stdlib only.

Validates a final.architecture-record/1 artifact: identity, unique component,
interface, ADR and quality-attribute IDs, interface endpoint resolution,
ADR completeness, acyclic component dependencies, and requirement coverage
when a requirements baseline is supplied.

Usage:
    python3 architecture_stage.py --validate record.json [--requirements baseline.json]
    python3 architecture_stage.py --self-test
Exit codes: 0 valid - 2 invalid input.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.architecture-record/1"
SCHEMA_VERSION = 1


def _unique(errs, seen, value, label, pattern_prefix):
    if not isinstance(value, str) or not value.startswith(pattern_prefix):
        errs.append(f"invalid {label} id {value!r}")
    if value in seen:
        errs.append(f"duplicate {label} id {value}")
    seen.add(value)


def detect_cycles(graph):
    """Return a list of cycles (each a list of nodes); empty when acyclic."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in graph}
    stack, cycles = [], []

    def visit(node):
        color[node] = GRAY
        stack.append(node)
        for dep in graph.get(node, []):
            if dep not in graph:
                continue
            if color[dep] == GRAY:
                cycles.append(stack[stack.index(dep):] + [dep])
            elif color[dep] == WHITE:
                visit(dep)
        stack.pop()
        color[node] = BLACK

    for node in graph:
        if color[node] == WHITE:
            visit(node)
    return cycles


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
    comps = record.get("components")
    if not isinstance(comps, list) or not comps:
        errs.append("components must be a non-empty list")
        comps = []
    comp_ids, seen = set(), set()
    graph = {}
    for comp in comps:
        if not isinstance(comp, dict):
            errs.append("component is not an object")
            continue
        _unique(errs, seen, comp.get("id"), "component", "CMP-")
        comp_ids.add(comp.get("id"))
        if not comp.get("responsibility"):
            errs.append(f"{comp.get('id')}: responsibility is required")
        if not isinstance(comp.get("requirements"), list):
            errs.append(f"{comp.get('id')}: requirements must be a list")
        for dep in comp.get("depends_on") or []:
            if dep not in (c.get("id") for c in comps):
                errs.append(f"{comp.get('id')}: unknown dependency {dep}")
        graph[comp.get("id")] = list(comp.get("depends_on") or [])
    for cycle in detect_cycles(graph):
        errs.append(f"component dependency cycle: {' -> '.join(map(str, cycle))}")
    ifaces = record.get("interfaces")
    if not isinstance(ifaces, list):
        errs.append("interfaces must be a list")
        ifaces = []
    seen = set()
    for iface in ifaces:
        _unique(errs, seen, iface.get("id"), "interface", "IF-")
        if iface.get("producer") not in comp_ids:
            errs.append(f"{iface.get('id')}: unknown producer {iface.get('producer')}")
        for consumer in iface.get("consumers") or []:
            if consumer not in comp_ids:
                errs.append(f"{iface.get('id')}: unknown consumer {consumer}")
        if iface.get("type") not in ("api", "event", "artifact", "library"):
            errs.append(f"{iface.get('id')}: invalid interface type")
    adrs = record.get("adrs")
    if not isinstance(adrs, list) or not adrs:
        errs.append("adrs must be a non-empty list")
        adrs = []
    seen = set()
    for adr in adrs:
        _unique(errs, seen, adr.get("id"), "ADR", "ADR-")
        for field in ("title", "context", "decision", "consequences"):
            if not adr.get(field):
                errs.append(f"{adr.get('id')}: {field} is required")
        if adr.get("status") not in ("accepted", "proposed", "superseded", "rejected"):
            errs.append(f"{adr.get('id')}: invalid status")
    qas = record.get("quality_attributes")
    if isinstance(qas, list):
        seen = set()
        for qa in qas:
            _unique(errs, seen, qa.get("id"), "quality attribute", "QA-")
            if not qa.get("scenario") or not qa.get("target"):
                errs.append(f"{qa.get('id')}: scenario and target are required")
    if requirements is not None:
        active = [r["id"] for r in requirements.get("requirements") or [] if r.get("status") == "active"]
        mapped = set()
        for comp in comps:
            mapped.update(comp.get("requirements") or [])
        deferred = set(record.get("deferred_requirements") or [])
        missing = sorted(set(active) - mapped - deferred)
        if missing:
            errs.append(f"requirements not covered by a component: {missing}")
    return errs


def _fixture():
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "components": [
            {"id": "CMP-001", "name": "api", "responsibility": "HTTP API",
             "requirements": ["REQ-F-001"], "interfaces": ["IF-001"], "depends_on": []},
            {"id": "CMP-002", "name": "db", "responsibility": "storage",
             "requirements": ["REQ-N-001"], "interfaces": [], "depends_on": ["CMP-001"]},
        ],
        "interfaces": [{"id": "IF-001", "producer": "CMP-001", "consumers": ["CMP-002"],
                        "type": "api", "contract": "OpenAPI"}],
        "adrs": [{"id": "ADR-001", "title": "Use Postgres", "context": "relational data",
                  "decision": "Postgres", "alternatives": ["SQLite"], "consequences": ["ops cost"],
                  "status": "accepted"}],
        "quality_attributes": [{"id": "QA-001", "attribute": "latency",
                                "scenario": "p95 read", "target": "<300ms"}],
        "technology_decisions": [], "data_architecture": {}, "integration_design": [],
        "security_architecture": {"trust_boundaries": ["http"], "threats": [], "controls": []},
        "dependency_inventory": [], "unresolved": [], "deferred_requirements": [],
    }


def self_test():
    import copy
    rec = _fixture()
    assert validate(rec) == []
    reqs = {"requirements": [{"id": "REQ-F-001", "status": "active"},
                             {"id": "REQ-N-001", "status": "active"}]}
    assert validate(rec, requirements=reqs) == []

    bad = copy.deepcopy(rec); bad["components"][1]["depends_on"] = ["CMP-001"]; bad["components"][0]["depends_on"] = ["CMP-002"]
    assert any("cycle" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["interfaces"][0]["producer"] = "CMP-999"
    assert any("unknown producer" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["adrs"][0]["consequences"] = ""
    assert any("consequences" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["components"][1]["requirements"] = []
    assert any("not covered" in e for e in validate(bad, requirements=reqs))
    bad = copy.deepcopy(rec); bad["components"].append(dict(rec["components"][0]))
    assert any("duplicate component" in e for e in validate(bad))
    bad = copy.deepcopy(rec); bad["artifact"] = "x/1"
    assert any("artifact" in e for e in validate(bad))
    print("architecture_stage self-test OK (IDs, interfaces, ADRs, quality attributes, dependency DAG, coverage)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="architecture_stage.py")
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
        print(f"architecture: cannot read input: {exc}", file=sys.stderr)
        return 2
    errs = validate(record, requirements)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
