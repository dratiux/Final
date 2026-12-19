#!/usr/bin/env python3
"""Verification stage deterministic helper (final.verification). Stdlib only.

Validates a final.verification-report/1 artifact: unique checks, result
vocabulary, evidence required for a pass, verdict/exit-code/security-state
consistency, non-overridable critical security blockers, routed findings, and
complete acceptance coverage when a requirements baseline is supplied.

Usage:
    python3 verification_stage.py --validate report.json [--requirements baseline.json]
    python3 verification_stage.py --self-test
Exit codes: 0 valid - 2 invalid input.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.verification-report/1"
SCHEMA_VERSION = 1
CHECK_KINDS = ("test", "security", "review", "replay", "gate", "regression")
RESULTS = ("pass", "fail", "not-evaluated")
VERDICTS = {"READY TO SHIP": 0, "READY WITH WARNINGS": 1, "NOT READY": 2, "NO PROJECT FOUND": 3}
SECURITY_STATES = ("PASS", "FAIL", "UNTRUSTED_EVIDENCE",
                   "INVALID_EVIDENCE", "MISSING_EVIDENCE")
ROUTABLE_STAGES = ("final.development",)


def validate(report, requirements=None):
    errs = []
    if not isinstance(report, dict):
        return ["report is not an object"]
    if report.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if report.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not report.get("project_id"):
        errs.append("project_id is required")
    target = report.get("target") or {}
    if not target.get("path"):
        errs.append("target.path is required")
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
            errs.append(f"{cid}: invalid kind")
        if check.get("result") not in RESULTS:
            errs.append(f"{cid}: invalid result")
        if check.get("result") == "pass" and not check.get("evidence"):
            errs.append(f"{cid}: pass requires an evidence reference")
        if not check.get("command"):
            errs.append(f"{cid}: command is required")
    matrix = report.get("acceptance_matrix")
    if not isinstance(matrix, list):
        errs.append("acceptance_matrix must be a list")
        matrix = []
    ac_seen = set()
    for row in matrix:
        acid = row.get("criterion")
        if acid in ac_seen:
            errs.append(f"duplicate acceptance row {acid}")
        ac_seen.add(acid)
        if row.get("result") not in RESULTS:
            errs.append(f"{acid}: invalid result")
        if row.get("result") == "pass" and not row.get("evidence"):
            errs.append(f"{acid}: pass requires evidence")
    verdict = report.get("verdict") or {}
    name = verdict.get("verdict")
    if name not in VERDICTS:
        errs.append(f"invalid verdict {name!r}")
    elif verdict.get("exit_code") != VERDICTS[name]:
        errs.append(f"exit code {verdict.get('exit_code')!r} does not match verdict {name!r}")
    if verdict.get("security_state") not in SECURITY_STATES:
        errs.append("invalid security_state")
    if not verdict.get("artifact_path"):
        errs.append("verdict artifact_path is required")
    blockers = report.get("critical_security_blockers") or []
    if blockers and not (name == "NOT READY" and verdict.get("exit_code") == 2):
        errs.append("a confirmed critical security blocker forces NOT READY (exit 2)")
    if verdict.get("security_state") in ("INVALID_EVIDENCE", "UNTRUSTED_EVIDENCE") \
            and name in ("READY TO SHIP", "READY WITH WARNINGS"):
        errs.append("invalid or untrusted security evidence cannot yield a READY verdict")
    for routed in report.get("findings_routed") or []:
        if not routed.get("id"):
            errs.append("routed finding without id")
        if routed.get("route") not in ROUTABLE_STAGES:
            errs.append(f"finding {routed.get('id')}: invalid route {routed.get('route')!r}")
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
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "target": {"path": "/repo", "head": "abc"},
        "checks": [{"id": "VC-001", "kind": "test", "command": "pytest", "result": "pass",
                    "evidence": "EV-TESTS", "limitations": []}],
        "acceptance_matrix": [{"criterion": "AC-001-1", "result": "pass", "evidence": "EV-TESTS"}],
        "verdict": {"artifact_path": "verdict.txt", "exit_code": 0, "verdict": "READY TO SHIP",
                    "security_state": "PASS"},
        "critical_security_blockers": [], "findings_routed": [], "limitations": [],
    }


def self_test():
    import copy
    rep = _fixture()
    assert validate(rep) == []
    reqs = {"requirements": [{"id": "REQ-F-001", "status": "active",
                              "acceptance_criteria": ["AC-001-1"]}]}
    assert validate(rep, requirements=reqs) == []

    bad = copy.deepcopy(rep); bad["checks"][0]["evidence"] = ""
    assert any("pass requires an evidence" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["verdict"]["exit_code"] = 2
    assert any("does not match verdict" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["verdict"]["security_state"] = "INVALID_EVIDENCE"
    assert any("cannot yield a READY verdict" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["critical_security_blockers"] = ["FC-SEC-001"]
    assert any("forces NOT READY" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["findings_routed"] = [{"id": "F-1", "route": "final.delivery"}]
    assert any("invalid route" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["acceptance_matrix"] = []
    assert any("without a matrix row" in e for e in validate(bad, requirements=reqs))
    bad = copy.deepcopy(rep); bad["checks"].append(dict(rep["checks"][0]))
    assert any("duplicate check" in e for e in validate(bad))
    bad = copy.deepcopy(rep); bad["artifact"] = "x/1"
    assert any("artifact" in e for e in validate(bad))
    print("verification_stage self-test OK (checks, evidence, verdict/exit/security consistency, blockers, routing, coverage)")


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
        requirements = json.loads(Path(args.requirements).read_text(encoding="utf-8")) if args.requirements else None
    except (OSError, json.JSONDecodeError) as exc:
        print(f"verification: cannot read input: {exc}", file=sys.stderr)
        return 2
    errs = validate(report, requirements)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
