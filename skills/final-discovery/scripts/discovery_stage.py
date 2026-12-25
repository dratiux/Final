#!/usr/bin/env python3
"""Discovery stage deterministic helper (final.discovery). Stdlib only.

Compatibility CLI over the authoritative Discovery engine in
``discovery.py``. ``--gate`` and ``--validate`` delegate to the same
implementation used by ``discovery.py gate``; this module adds no gate rules of
its own. It performs no interview and writes no state or approval.

Usage:
    python3 discovery_stage.py --validate spec.json
    python3 discovery_stage.py --gate spec.json
    python3 discovery_stage.py --self-test
Exit codes: 0 ok/complete - 1 gate incomplete - 2 invalid input.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import discovery as engine  # noqa: E402

ARTIFACT = engine.ARTIFACT
VERSION = engine.VERSION
SECTIONS = engine.SECTIONS
DECISION_STATUSES = engine.DECISION_STATUSES


def baseline_digest(spec):
    """Compatibility alias for the authoritative baseline digest."""
    return engine.baseline_digest(spec)


def validate_spec(spec):
    """Compatibility alias for the authoritative structural validation."""
    return engine.validate_spec(spec)


def gate_errors(spec):
    """Compatibility alias: the authoritative gate's blocking reasons."""
    return list(engine.completion_gate(spec).get("errors") or [])


def evaluate_gate(spec):
    """Compatibility alias for the authoritative completion gate result."""
    return engine.completion_gate(spec)


def _complete_spec():
    """Answer every currently applicable mandatory question."""
    spec = engine.new_spec("portfolio", "Demo")
    for _ in range(100):
        mandatory = [q for q in engine.next_questions(spec, 50) if q["mandatory"]]
        if not mandatory:
            return spec
        spec = engine.record_answer(
            spec, mandatory[0]["id"],
            True if mandatory[0]["id"] == "backend_needed" else "provided")
    raise AssertionError("mandatory question loop did not terminate")


def _fixture():
    """Stage-contract fixture: one complete, valid Discovery spec."""
    return _complete_spec()


def self_test():
    import copy
    spec = _complete_spec()
    assert validate_spec(spec) == []
    gate = evaluate_gate(spec)
    assert gate["complete"] is True and gate["gate"] == "complete", gate
    assert gate_errors(spec) == []

    bad = copy.deepcopy(spec)
    bad["sections"].pop("testing_strategy")
    errs = validate_spec(bad)
    assert any("sections must be exactly" in e for e in errs), errs
    bad_gate = evaluate_gate(bad)
    assert bad_gate["complete"] is False
    assert bad_gate["validation_errors"] == errs
    assert gate_errors(bad) == errs

    incomplete = copy.deepcopy(spec)
    incomplete["decisions"].pop(next(q["id"] for q in engine.QUESTIONS
                                     if q["mandatory"]
                                     and q["id"] in incomplete["decisions"]))
    assert evaluate_gate(incomplete)["complete"] is False

    approved = engine.set_approval(spec, "approved", by="owner")
    drifted = copy.deepcopy(approved)
    drifted["decisions"]["purpose"]["value"] = "changed"
    assert any("baseline changed" in e for e in validate_spec(drifted))
    assert evaluate_gate(drifted)["complete"] is False
    print("discovery_stage self-test OK (delegates to one authoritative gate: "
          "artifact, sections, decisions, baseline binding, completion)")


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
    except (OSError, ValueError, KeyError, RecursionError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    if args.validate:
        errs = validate_spec(spec)
        print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
        return 0 if not errs else 2
    gate = evaluate_gate(spec)
    print(json.dumps(gate, indent=2))
    return 0 if gate["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
