#!/usr/bin/env python3
"""Planning stage deterministic helper (final.planning). Stdlib only.

Validates a final.plan/1 artifact: unique IDs, dependency DAG, topological
execution order, task acceptance/definition-of-done, test references and
coverage, requirement coverage when a requirements baseline is supplied,
and rollout/rollback presence.

Usage:
    python3 planning_stage.py --validate plan.json [--requirements baseline.json]
    python3 planning_stage.py --self-test
Exit codes: 0 valid - 2 invalid input.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.plan/1"
SCHEMA_VERSION = 1
TEST_KINDS = ("unit", "integration", "e2e", "security", "manual")


def detect_cycles(graph):
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in graph}
    cycles = []

    def visit(node, stack):
        color[node] = GRAY
        stack.append(node)
        for dep in graph.get(node, []):
            if dep not in graph:
                continue
            if color[dep] == GRAY:
                cycles.append(stack[stack.index(dep):] + [dep])
            elif color[dep] == WHITE:
                visit(dep, stack)
        stack.pop()
        color[node] = BLACK

    for node in graph:
        if color[node] == WHITE:
            visit(node, [])
    return cycles


def validate(plan, requirements=None):
    errs = []
    if not isinstance(plan, dict):
        return ["plan is not an object"]
    if plan.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if plan.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not plan.get("project_id"):
        errs.append("project_id is required")
    milestones = plan.get("milestones")
    if not isinstance(milestones, list) or not milestones:
        errs.append("milestones must be a non-empty list")
        milestones = []
    ms_ids = set()
    for ms in milestones:
        mid = ms.get("id")
        if not isinstance(mid, str) or not mid.startswith("MS-"):
            errs.append(f"invalid milestone id {mid!r}")
        if mid in ms_ids:
            errs.append(f"duplicate milestone id {mid}")
        ms_ids.add(mid)
        if not ms.get("outcome"):
            errs.append(f"{mid}: outcome is required")
    tasks = plan.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        errs.append("tasks must be a non-empty list")
        tasks = []
    task_ids, graph = set(), {}
    for task in tasks:
        tid = task.get("id")
        if not isinstance(tid, str) or not tid.startswith("TASK-"):
            errs.append(f"invalid task id {tid!r}")
        if tid in task_ids:
            errs.append(f"duplicate task id {tid}")
        task_ids.add(tid)
        if task.get("milestone") not in ms_ids:
            errs.append(f"{tid}: unknown milestone {task.get('milestone')}")
        if not task.get("acceptance"):
            errs.append(f"{tid}: acceptance links are required")
        if not task.get("definition_of_done"):
            errs.append(f"{tid}: definition_of_done is required")
        graph[tid] = list(task.get("dependencies") or [])
    for tid, deps in graph.items():
        for dep in deps:
            if dep not in task_ids:
                errs.append(f"{tid}: unknown dependency {dep}")
    for cycle in detect_cycles(graph):
        errs.append(f"task dependency cycle: {' -> '.join(map(str, cycle))}")
    tests = plan.get("test_plan")
    if not isinstance(tests, list) or not tests:
        errs.append("test_plan must be a non-empty list")
        tests = []
    test_ids = set()
    for test in tests:
        tid = test.get("id")
        if not isinstance(tid, str) or not tid.startswith("TEST-"):
            errs.append(f"invalid test id {tid!r}")
        if tid in test_ids:
            errs.append(f"duplicate test id {tid}")
        test_ids.add(tid)
        if test.get("kind") not in TEST_KINDS:
            errs.append(f"{tid}: invalid kind")
        if not test.get("covers"):
            errs.append(f"{tid}: covers is required")
    for task in tasks:
        mapped = task.get("tests") or []
        if not mapped:
            errs.append(f"{task.get('id')}: no test mapped")
        for test in mapped:
            if test not in test_ids:
                errs.append(f"{task.get('id')}: unknown test {test}")
    risks = plan.get("risk_register")
    if not isinstance(risks, list):
        errs.append("risk_register must be a list")
        risks = []
    risk_ids = set()
    for risk in risks:
        rid = risk.get("id")
        if not isinstance(rid, str) or not rid.startswith("R-"):
            errs.append(f"invalid risk id {rid!r}")
        if rid in risk_ids:
            errs.append(f"duplicate risk id {rid}")
        risk_ids.add(rid)
        if risk.get("likelihood") not in ("low", "medium", "high"):
            errs.append(f"{rid}: invalid likelihood")
        if not risk.get("mitigation"):
            errs.append(f"{rid}: mitigation is required")
    strategy = plan.get("execution_strategy") or {}
    order = strategy.get("order") or []
    if sorted(order) != sorted(task_ids):
        errs.append("execution order must list every task exactly once")
    position = {tid: i for i, tid in enumerate(order)}
    for tid, deps in graph.items():
        for dep in deps:
            if tid in position and dep in position and position[dep] >= position[tid]:
                errs.append(f"execution order violates {dep} before {tid}")
    if not strategy.get("rollout") or not strategy.get("rollback"):
        errs.append("execution strategy must define rollout and rollback")
    if requirements is not None:
        active = [r["id"] for r in requirements.get("requirements") or [] if r.get("status") == "active"]
        covered = {rid for task in tasks for rid in task.get("requirements") or []}
        missing = sorted(set(active) - covered)
        if missing:
            errs.append(f"requirements without a task: {missing}")
    return errs


def _fixture():
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "milestones": [{"id": "MS-001", "name": "MVP", "outcome": "login works",
                        "tasks": ["TASK-001", "TASK-002"]}],
        "tasks": [
            {"id": "TASK-001", "title": "API", "milestone": "MS-001", "dependencies": [],
             "requirements": ["REQ-F-001"], "acceptance": ["AC-001-1"], "tests": ["TEST-001"],
             "definition_of_done": "endpoint green", "estimate": {"value": 1, "unit": "day", "basis": "similar work"},
             "risk": None},
            {"id": "TASK-002", "title": "UI", "milestone": "MS-001", "dependencies": ["TASK-001"],
             "requirements": ["REQ-F-001"], "acceptance": ["AC-001-1"], "tests": ["TEST-001"],
             "definition_of_done": "form green", "estimate": {"value": None, "unit": "day", "basis": "unknown"},
             "risk": None},
        ],
        "test_plan": [{"id": "TEST-001", "kind": "integration", "covers": ["AC-001-1"]}],
        "risk_register": [{"id": "R-001", "description": "scope creep", "likelihood": "medium",
                           "impact": "schedule", "mitigation": "weekly review"}],
        "execution_strategy": {"order": ["TASK-001", "TASK-002"], "parallelizable": [],
                               "rollout": "feature branch", "rollback": "revert commit"},
        "unresolved": [],
    }


def self_test():
    import copy
    plan = _fixture()
    assert validate(plan) == []
    reqs = {"requirements": [{"id": "REQ-F-001", "status": "active"}]}
    assert validate(plan, requirements=reqs) == []

    bad = copy.deepcopy(plan); bad["tasks"][0]["dependencies"] = ["TASK-002"]
    assert any("cycle" in e for e in validate(bad))
    bad = copy.deepcopy(plan); bad["tasks"][1]["tests"] = []
    assert any("no test mapped" in e for e in validate(bad))
    bad = copy.deepcopy(plan); bad["tasks"][1]["tests"] = ["TEST-999"]
    assert any("unknown test" in e for e in validate(bad))
    bad = copy.deepcopy(plan); bad["execution_strategy"]["order"] = ["TASK-002", "TASK-001"]
    assert any("violates" in e for e in validate(bad))
    bad = copy.deepcopy(plan); bad["execution_strategy"]["rollback"] = ""
    assert any("rollout and rollback" in e for e in validate(bad))
    bad = copy.deepcopy(plan)
    for task in bad["tasks"]:
        task["requirements"] = []
    assert any("without a task" in e for e in validate(bad, requirements=reqs))
    bad = copy.deepcopy(plan); bad["tasks"][0]["milestone"] = "MS-999"
    assert any("unknown milestone" in e for e in validate(bad))
    bad = copy.deepcopy(plan); bad["artifact"] = "x/1"
    assert any("artifact" in e for e in validate(bad))
    print("planning_stage self-test OK (IDs, DAG, topological order, acceptance/DoD, test mapping, risks, rollout/rollback, coverage)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="planning_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", metavar="PLAN")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--requirements", metavar="BASELINE")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        plan = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        requirements = json.loads(Path(args.requirements).read_text(encoding="utf-8")) if args.requirements else None
    except (OSError, json.JSONDecodeError) as exc:
        print(f"planning: cannot read input: {exc}", file=sys.stderr)
        return 2
    errs = validate(plan, requirements)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
