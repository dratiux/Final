#!/usr/bin/env python3
"""Verification stage deterministic helper (final.verification). Stdlib only.

Structurally validates a verification report: unique check IDs, result
vocabulary, evidence required for a pass, verdict/exit-code consistency,
security-state vocabulary, non-overridable critical security blockers,
routed-finding routes, and complete acceptance coverage when a requirements
baseline is supplied.

Usage:
    python3 verification_stage.py --validate report.json [--requirements baseline.json]
    python3 verification_stage.py --self-test
Exit codes: 0 valid - 2 invalid input.
"""
import argparse
import copy
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "verification-report"
CHECK_KINDS = ("test", "security", "review", "replay", "gate", "regression")
RESULTS = ("pass", "fail", "not-evaluated")
VERDICTS = {"READY TO SHIP": 0, "READY WITH WARNINGS": 1, "NOT READY": 2,
            "NO PROJECT FOUND": 3}
SECURITY_STATES = ("PASS", "FAIL", "MISSING_EVIDENCE", "INVALID_EVIDENCE")
ROUTABLE_STAGES = ("final.development",)


def _reference_id(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict) and isinstance(value.get("id"), str):
        return value["id"]
    return None


def validate(report, requirements=None):
    """Return a list of structural errors (empty list == valid)."""
    errs = []
    if not isinstance(report, dict):
        return ["report is not an object"]
    if report.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if not isinstance(report.get("project_id"), str) or not report.get("project_id"):
        errs.append("project_id is required")
    checks = report.get("checks")
    if not isinstance(checks, list) or not checks:
        errs.append("checks must be a non-empty list")
        checks = []
    seen = set()
    for check in checks:
        cid = check.get("id")
        if not isinstance(cid, str) or not cid.startswith("VC-"):
            errs.append(f"invalid check id {cid!r}")
        if cid in seen:
            errs.append(f"duplicate check id {cid}")
        seen.add(cid)
        if check.get("kind") not in CHECK_KINDS:
            errs.append(f"{cid}: invalid kind {check.get('kind')!r}")
        if check.get("result") not in RESULTS:
            errs.append(f"{cid}: invalid result {check.get('result')!r}")
        if check.get("result") == "pass" and not check.get("evidence"):
            errs.append(f"{cid}: pass requires an evidence reference")
        if check.get("evidence") is not None and _reference_id(check.get("evidence")) is None:
            errs.append(f"{cid}: malformed evidence reference")
        if check.get("result") in ("pass", "fail") and not check.get("command"):
            errs.append(f"{cid}: {check.get('result')} requires the command that produced it")
    matrix = report.get("acceptance_matrix")
    if not isinstance(matrix, list):
        errs.append("acceptance_matrix must be a list")
        matrix = []
    ac_seen = set()
    for row in matrix:
        cid = row.get("criterion")
        if cid in ac_seen:
            errs.append(f"duplicate acceptance row {cid}")
        ac_seen.add(cid)
        if row.get("result") not in RESULTS:
            errs.append(f"{cid}: invalid result {row.get('result')!r}")
        if row.get("result") == "pass" and not row.get("evidence"):
            errs.append(f"{cid}: pass requires evidence")
    verdict = report.get("verdict") or {}
    name = verdict.get("verdict")
    if name not in VERDICTS:
        errs.append(f"invalid verdict {name!r}")
    elif verdict.get("exit_code") != VERDICTS[name]:
        errs.append(f"exit_code {verdict.get('exit_code')!r} does not match verdict {name!r}")
    if verdict.get("security_state") not in SECURITY_STATES:
        errs.append(f"invalid security_state {verdict.get('security_state')!r}")
    if not verdict.get("artifact_path"):
        errs.append("verdict.artifact_path is required")
    blockers = report.get("critical_security_blockers") or []
    if blockers and not (name == "NOT READY" and verdict.get("exit_code") == 2):
        errs.append("a critical security blocker forces NOT READY (exit 2)")
    if verdict.get("security_state") == "INVALID_EVIDENCE" \
            and name in ("READY TO SHIP", "READY WITH WARNINGS"):
        errs.append("invalid security evidence cannot yield a READY verdict")
    for routed in report.get("findings_routed") or []:
        if not routed.get("id"):
            errs.append("routed finding without id")
        if routed.get("route") not in ROUTABLE_STAGES:
            errs.append(f"finding {routed.get('id','?')}: invalid route {routed.get('route')!r}")
    if requirements is not None:
        expected = set()
        for req in requirements.get("requirements") or []:
            if req.get("status") == "active":
                expected.update(req.get("acceptance_criteria") or [])
        missing = sorted(expected - ac_seen)
        if missing:
            errs.append(f"acceptance criteria without a matrix row: {missing}")
    return errs


def _fixture():
    return {
        "artifact": ARTIFACT, "project_id": "prj_t",
        "checks": [{"id": "VC-001", "kind": "test", "command": "pytest", "result": "pass",
                    "evidence": "EV-TESTS"}],
        "acceptance_matrix": [{"criterion": "AC-001-1", "result": "pass", "evidence": "EV-TESTS"}],
        "verdict": {"artifact_path": "verdict.txt", "exit_code": 0,
                    "verdict": "READY TO SHIP", "security_state": "PASS"},
        "critical_security_blockers": [], "findings_routed": [], "limitations": [],
    }


def self_test():
    rep = _fixture()
    assert validate(rep) == []
    reqs = {"requirements": [{"id": "REQ-F-001", "status": "active",
                              "acceptance_criteria": ["AC-001-1"]}]}
    assert validate(rep, requirements=reqs) == []

    bad = copy.deepcopy(rep); bad["checks"][0]["evidence"] = ""
    assert any("pass requires an evidence" in e for e in validate(bad))
    c = copy.deepcopy(rep); c["checks"][0]["command"] = ""
    assert any("requires the command" in e for e in validate(c))
    bad = copy.deepcopy(rep); bad["verdict"]["exit_code"] = 2
    assert any("does not match verdict" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["verdict"]["security_state"] = "INVALID_EVIDENCE"
    assert any("cannot yield a READY" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["critical_security_blockers"] = ["FC-SEC-001"]
    assert any("forces NOT READY" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["findings_routed"] = [{"id": "F-1", "route": "final.delivery"}]
    assert any("invalid route" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["acceptance_matrix"] = []
    assert any("without a matrix row" in e for e in validate(bad, requirements=reqs))
    bad = copy.deepcopy(rep); bad["acceptance_matrix"][0]["evidence"] = ""
    assert any("pass requires evidence" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["checks"].append(dict(rep["checks"][0]))
    assert any("duplicate check" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["artifact"] = "x/1"
    assert any("artifact" in e for e in validate(bad))

    print("verification_stage self-test OK (checks, verdict/exit/security consistency, "
          "blockers, routing, coverage)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="verification_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", metavar="REPORT")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--requirements", metavar="BASELINE")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        report = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        requirements = None
        if args.requirements:
            requirements = json.loads(Path(args.requirements).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"verification: cannot read input: {exc}", file=sys.stderr)
        return 2
    errs = validate(report, requirements)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
