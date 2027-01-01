#!/usr/bin/env python3
"""Optional workflow state helper for seamless session resume (stdlib only).

Stores an optional ``final.state/1`` JSON file (default ``.final/state.json``)
tracking project sizing, stage statuses, artifact SHA-256 hashes, and owner
decisions. Markdown-only workflows continue working without it.

It never auto-advances stages, never grants approval authority, refuses
obvious credential/token patterns, and writes atomically via a temporary file.

Usage:
    python3 workflow_state.py init --project NAME --sizing tiny|standard|critical
        [--state .final/state.json] [--force]
    python3 workflow_state.py status [--state .final/state.json] [--root .]
    python3 workflow_state.py record-stage --stage STAGE --status STATUS
        [--output PATH] [--root .] [--state .final/state.json]
    python3 workflow_state.py record-decision --id ID --question Q --decision D
        [--state .final/state.json]
    python3 workflow_state.py validate [--state .final/state.json] [--root .]
    python3 workflow_state.py --self-test
Exit codes: 0 ok - 1 invalid/drift - 2 usage or unsafe input.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artifact_identity  # noqa: E402

STATE_ARTIFACT = "final.state/1"
SCHEMA_VERSION = 1
DEFAULT_STATE_PATH = ".final/state.json"

STAGES = (
    "discovery",
    "requirements",
    "architecture",
    "design",
    "planning",
    "development",
    "verification",
    "delivery",
)
SIZING_PROFILES = ("tiny", "standard", "critical")
STAGE_STATUSES = ("not-started", "in-progress", "completed", "needs-revisit")

# Conservative secret-shape checks so accidental tokens are never persisted.
_SECRET_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-(?:live|proj|test)?[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:bearer|token|password|passwd|secret|api[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9_/+.-]{16,}"),
)


class StateError(Exception):
    """Invalid, unsafe, or secret-bearing workflow state input."""


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _check_no_secret(value, field_name):
    if not isinstance(value, str):
        return
    for pattern in _SECRET_PATTERNS:
        if pattern.search(value):
            raise StateError(
                f"refusing to record possible secret/token in {field_name}; "
                "record only a non-sensitive reference or decision summary"
            )


def _atomic_write_json(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=False) + "\n"
    fd, tmp = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=target.parent)
    try:
        if target.exists():
            try:
                os.fchmod(fd, stat.S_IMODE(target.stat().st_mode))
            except (AttributeError, OSError):
                pass
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load_state(path):
    target = Path(path)
    if not target.is_file():
        raise StateError(f"state file not found: {target}")
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise StateError(f"cannot read state file {target}: {exc}") from exc
    if not isinstance(data, dict):
        raise StateError("state root must be a JSON object")
    return data


def _hash_artifact(root, rel_path):
    root = Path(root).resolve()
    raw = artifact_identity.confined_filesystem_bytes(root, rel_path)
    return hashlib.sha256(raw).hexdigest()


def init_state(project, sizing):
    project = (project or "").strip()
    if not project:
        raise StateError("project name must be non-empty")
    if sizing not in SIZING_PROFILES:
        raise StateError(f"sizing must be one of {SIZING_PROFILES}, got {sizing!r}")
    _check_no_secret(project, "project")
    return {
        "artifact": STATE_ARTIFACT,
        "schema_version": SCHEMA_VERSION,
        "project": project,
        "sizing": sizing,
        "current_stage": "discovery",
        "stages": {
            stage: {
                "status": "not-started",
                "output_path": None,
                "sha256": None,
                "updated_at": None,
            }
            for stage in STAGES
        },
        "owner_decisions": [],
        "approval": "none (workflow state tracks progress only, never approval)",
    }


def record_stage(state, stage, status, *, output_path=None, root=None):
    """Update one stage's status without auto-advancing to the next stage."""
    if stage not in STAGES:
        raise StateError(f"unknown stage {stage!r}; expected one of {STAGES}")
    if status not in STAGE_STATUSES:
        raise StateError(f"unknown status {status!r}; expected one of {STAGE_STATUSES}")
    stages = state.setdefault("stages", {})
    if stage not in stages or not isinstance(stages[stage], dict):
        stages[stage] = {
            "status": "not-started",
            "output_path": None,
            "sha256": None,
            "updated_at": None,
        }
    entry = stages[stage]
    current = entry.get("status", "not-started")
    if current == "not-started" and status == "needs-revisit":
        raise StateError(
            f"invalid transition for {stage}: cannot mark 'needs-revisit' before starting"
        )
    digest = entry.get("sha256")
    recorded_path = entry.get("output_path")
    if output_path is not None:
        _check_no_secret(output_path, "output_path")
        rel = Path(output_path).as_posix()
        if Path(output_path).is_absolute() or ".." in Path(rel).parts:
            raise StateError(f"output_path must be repo-relative and confined: {output_path!r}")
        if root is None:
            raise StateError("root is required to hash output_path")
        try:
            digest = _hash_artifact(root, rel)
        except artifact_identity.ArtifactPathError as exc:
            raise StateError(f"cannot hash output_path {rel!r}: {exc}") from exc
        recorded_path = rel
    entry["status"] = status
    entry["output_path"] = recorded_path
    entry["sha256"] = digest
    entry["updated_at"] = _now()
    # Point current_stage at the stage being worked/revisited — never auto-advance forward.
    state["current_stage"] = stage
    return state


def record_decision(state, decision_id, question, decision):
    for name, val in (("id", decision_id), ("question", question), ("decision", decision)):
        if not isinstance(val, str) or not val.strip():
            raise StateError(f"decision {name} must be non-empty")
        _check_no_secret(val, f"decision.{name}")
    decisions = state.setdefault("owner_decisions", [])
    if not isinstance(decisions, list):
        raise StateError("owner_decisions must be a list")
    entry = {
        "id": decision_id.strip(),
        "question": question.strip(),
        "decision": decision.strip(),
        "recorded_at": _now(),
    }
    for idx, existing in enumerate(decisions):
        if isinstance(existing, dict) and existing.get("id") == entry["id"]:
            decisions[idx] = entry
            return state
    decisions.append(entry)
    return state


def validate_state(state, root=None):
    """Return a list of schema, transition, and artifact-hash drift errors."""
    errs = []
    if not isinstance(state, dict):
        return ["state root must be a JSON object"]
    if state.get("artifact") != STATE_ARTIFACT:
        errs.append(f"artifact must be {STATE_ARTIFACT!r}")
    if state.get("schema_version") != SCHEMA_VERSION:
        errs.append(f"unsupported schema_version {state.get('schema_version')!r}")
    if not isinstance(state.get("project"), str) or not state["project"].strip():
        errs.append("project must be a non-empty string")
    if state.get("sizing") not in SIZING_PROFILES:
        errs.append(f"sizing must be one of {SIZING_PROFILES}")
    if state.get("current_stage") not in STAGES:
        errs.append(f"current_stage must be one of {STAGES}")
    stages = state.get("stages")
    if not isinstance(stages, dict):
        errs.append("stages must be an object")
    else:
        missing = [s for s in STAGES if s not in stages]
        extra = [s for s in stages if s not in STAGES]
        if missing:
            errs.append(f"missing stages: {', '.join(missing)}")
        if extra:
            errs.append(f"unknown stages: {', '.join(extra)}")
        for name in STAGES:
            entry = stages.get(name)
            if not isinstance(entry, dict):
                errs.append(f"stage {name!r} must be an object")
                continue
            status = entry.get("status")
            if status not in STAGE_STATUSES:
                errs.append(f"stage {name!r} has invalid status {status!r}")
            out_path = entry.get("output_path")
            sha = entry.get("sha256")
            if out_path is not None:
                if not isinstance(out_path, str) or Path(out_path).is_absolute() or ".." in Path(out_path).parts:
                    errs.append(f"stage {name!r} has unsafe output_path {out_path!r}")
                elif root is not None:
                    try:
                        actual = _hash_artifact(root, out_path)
                    except artifact_identity.ArtifactPathError as exc:
                        errs.append(f"stage {name!r} artifact unavailable ({out_path}): {exc}")
                    else:
                        if sha and actual != sha:
                            errs.append(
                                f"stage {name!r} hash drift for {out_path}: "
                                f"recorded {sha[:12]} != actual {actual[:12]}"
                            )
    decisions = state.get("owner_decisions")
    if not isinstance(decisions, list):
        errs.append("owner_decisions must be a list")
    else:
        seen = set()
        for idx, item in enumerate(decisions):
            if not isinstance(item, dict):
                errs.append(f"owner_decisions[{idx}] must be an object")
                continue
            for key in ("id", "question", "decision", "recorded_at"):
                if not isinstance(item.get(key), str) or not item[key].strip():
                    errs.append(f"owner_decisions[{idx}] missing {key!r}")
            did = item.get("id")
            if did in seen:
                errs.append(f"duplicate decision id {did!r}")
            seen.add(did)
    return errs


def summarize(state, root=None):
    errs = validate_state(state, root=root)
    counts = {s: 0 for s in STAGE_STATUSES}
    for name in STAGES:
        st = ((state.get("stages") or {}).get(name) or {}).get("status")
        if st in counts:
            counts[st] += 1
    return {
        "artifact": state.get("artifact"),
        "project": state.get("project"),
        "sizing": state.get("sizing"),
        "current_stage": state.get("current_stage"),
        "stage_counts": counts,
        "owner_decisions": len(state.get("owner_decisions") or []),
        "valid": not errs,
        "errors": errs,
    }


def self_test():
    with tempfile.TemporaryDirectory(prefix="final_state_") as tmpdir:
        root = Path(tmpdir)
        state_file = root / DEFAULT_STATE_PATH
        doc = root / "docs" / "discovery.md"
        doc.parent.mkdir(parents=True)
        doc.write_text("# Discovery\nProblem confirmed.\n", encoding="utf-8")

        # 1. Init and atomic persist.
        state = init_state("demo-cli", "tiny")
        assert state["artifact"] == STATE_ARTIFACT
        assert state["current_stage"] == "discovery"
        assert set(state["stages"]) == set(STAGES)
        _atomic_write_json(state_file, state)
        loaded = _load_state(state_file)
        assert validate_state(loaded, root=root) == []

        # 2. Record stage completion with output hash (never auto-advances).
        record_stage(loaded, "discovery", "completed",
                     output_path="docs/discovery.md", root=root)
        assert loaded["current_stage"] == "discovery"
        assert loaded["stages"]["discovery"]["status"] == "completed"
        assert len(loaded["stages"]["discovery"]["sha256"]) == 64
        assert loaded["stages"]["requirements"]["status"] == "not-started"

        # 3. Invalid transition: needs-revisit on not-started stage fails.
        try:
            record_stage(loaded, "planning", "needs-revisit")
            raise AssertionError("invalid transition must fail")
        except StateError:
            pass

        # 4. Backward revision: completed -> needs-revisit works.
        record_stage(loaded, "discovery", "needs-revisit")
        assert loaded["stages"]["discovery"]["status"] == "needs-revisit"
        assert loaded["current_stage"] == "discovery"

        # 5. Owner decision persistence + secret rejection.
        record_decision(loaded, "DEC-001", "Target Python version?", "3.9+ stdlib only")
        assert len(loaded["owner_decisions"]) == 1
        record_decision(loaded, "DEC-001", "Target Python version?", "3.10+ stdlib only")
        assert len(loaded["owner_decisions"]) == 1
        assert loaded["owner_decisions"][0]["decision"] == "3.10+ stdlib only"
        try:
            record_decision(loaded, "DEC-002", "Token?", "ghp_" + "A" * 24)
            raise AssertionError("secret pattern must be rejected")
        except StateError:
            pass

        # 6. Hash drift detection when artifact changes on disk.
        _atomic_write_json(state_file, loaded)
        assert validate_state(_load_state(state_file), root=root) == []
        doc.write_text("# Discovery\nEdited after recording.\n", encoding="utf-8")
        drift = validate_state(_load_state(state_file), root=root)
        assert any("hash drift" in e for e in drift), drift

        # 7. Schema tampering rejected.
        bad = dict(loaded, artifact="wrong/1", sizing="huge")
        errs = validate_state(bad)
        assert any("artifact" in e for e in errs)
        assert any("sizing" in e for e in errs)
        print("workflow_state self-test OK (init, stage update, no auto-advance, "
              "backward revisit, owner decisions, secret guard, hash drift, schema check)")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    parser = argparse.ArgumentParser(prog="workflow_state.py")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create an optional .final/state.json file")
    p_init.add_argument("--project", required=True)
    p_init.add_argument("--sizing", required=True, choices=SIZING_PROFILES)
    p_init.add_argument("--state", default=DEFAULT_STATE_PATH)
    p_init.add_argument("--force", action="store_true")

    p_status = sub.add_parser("status", help="Show workflow state summary")
    p_status.add_argument("--state", default=DEFAULT_STATE_PATH)
    p_status.add_argument("--root", default=".")

    p_stage = sub.add_parser("record-stage", help="Record status and optional artifact hash for a stage")
    p_stage.add_argument("--stage", required=True, choices=STAGES)
    p_stage.add_argument("--status", required=True, choices=STAGE_STATUSES)
    p_stage.add_argument("--output", default=None)
    p_stage.add_argument("--root", default=".")
    p_stage.add_argument("--state", default=DEFAULT_STATE_PATH)

    p_dec = sub.add_parser("record-decision", help="Record an owner decision (no secrets)")
    p_dec.add_argument("--id", required=True)
    p_dec.add_argument("--question", required=True)
    p_dec.add_argument("--decision", required=True)
    p_dec.add_argument("--state", default=DEFAULT_STATE_PATH)

    p_val = sub.add_parser("validate", help="Validate state schema and recorded artifact hashes")
    p_val.add_argument("--state", default=DEFAULT_STATE_PATH)
    p_val.add_argument("--root", default=".")

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            target = Path(args.state)
            if target.exists() and not args.force:
                raise StateError(f"{target} already exists (use --force to overwrite)")
            state = init_state(args.project, args.sizing)
            _atomic_write_json(target, state)
            print(json.dumps(summarize(state), indent=2))
            return 0
        if args.command == "status":
            state = _load_state(args.state)
            print(json.dumps(summarize(state, root=args.root), indent=2))
            return 0
        if args.command == "record-stage":
            state = _load_state(args.state)
            record_stage(state, args.stage, args.status,
                         output_path=args.output, root=args.root)
            _atomic_write_json(args.state, state)
            print(json.dumps(summarize(state, root=args.root), indent=2))
            return 0
        if args.command == "record-decision":
            state = _load_state(args.state)
            record_decision(state, args.id, args.question, args.decision)
            _atomic_write_json(args.state, state)
            print(json.dumps(summarize(state), indent=2))
            return 0
        if args.command == "validate":
            state = _load_state(args.state)
            errs = validate_state(state, root=args.root)
            print(json.dumps({"valid": not errs, "errors": errs}, indent=2))
            return 1 if errs else 0
    except StateError as exc:
        print(f"workflow_state error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
