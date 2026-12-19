#!/usr/bin/env python3
"""Final stage runner: deterministic orchestration helper. Stdlib only.

/ final and the independent stage commands use this module to resolve the
canonical stage, validate prerequisites, select the entry stage, begin and
finish a stage run, record justified skips, and resume interrupted work.

It NEVER approves a stage: `finish` moves a stage to awaiting_approval only.
Approval is written by governance.py after the owner's explicit decision.

Usage:
    python3 stage_runner.py --state-dir DIR --plan [--request TEXT] [--existing-repo]
    python3 stage_runner.py --state-dir DIR --check STAGE [--repo DIR]
    python3 stage_runner.py --state-dir DIR --begin STAGE [--run-id ID]
    python3 stage_runner.py --state-dir DIR --finish STAGE --record FILE [--repo DIR]
    python3 stage_runner.py --state-dir DIR --skip STAGE --reason satisfied|not-applicable
        --justification TEXT --approval APR
    python3 stage_runner.py --state-dir DIR --next STAGE
    python3 stage_runner.py --state-dir DIR --resume
    python3 stage_runner.py --self-test

Exit codes: 0 ok - 2 invalid input/state - 3 blocked/locked.
"""
import argparse
import hashlib
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project_state import (  # noqa: E402
    StateBusy, StateError, _now, commit_change, load_state, set_stage_status,
    subject_digest,
)
from stage_registry import RegistryError, StageRegistry  # noqa: E402

STAGE_RECORD = "final.stage-record/1"
RECORD_STATUSES = ("completed", "partial", "failed", "blocked")
SKIP_REASONS = ("satisfied", "not-applicable")
SATISFIED_STATUSES = ("approved", "skipped", "superseded")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stage_record_errors(record, stage_id, repo=None):
    errs = []
    if not isinstance(record, dict):
        return ["stage record is not an object"]
    if record.get("artifact") != STAGE_RECORD:
        errs.append(f"artifact must be {STAGE_RECORD!r}")
    if record.get("stage") != stage_id:
        errs.append(f"record stage {record.get('stage')!r} does not match {stage_id!r}")
    if record.get("status") not in RECORD_STATUSES:
        errs.append(f"invalid status {record.get('status')!r}")
    if not record.get("run_id"):
        errs.append("run_id is required")
    for group in ("inputs", "outputs", "evidence", "limitations"):
        if not isinstance(record.get(group), list):
            errs.append(f"{group} must be a list")
    for item in record.get("outputs") or []:
        if not item.get("path") or not item.get("sha256"):
            errs.append("every output needs path and sha256")
        elif repo and Path(item["path"]).is_absolute():
            real = Path(item["path"])
            if not real.is_file() or sha256_file(real) != item["sha256"]:
                errs.append(f"output {item['path']} hash does not match the file")
    for item in record.get("evidence") or []:
        if not item.get("id") or not item.get("kind"):
            errs.append("every evidence item needs id and kind")
    nxt = record.get("next_recommended_stage")
    if nxt is not None and not isinstance(nxt, str):
        errs.append("next_recommended_stage must be a string or null")
    return errs


def _stage_entry(state, stage_id):
    entry = (state.get("stages") or {}).get(stage_id)
    if entry is None:
        raise StateError(f"stage {stage_id} is not part of this project state")
    return entry


def prerequisite_errors(registry, state, stage_id, repo=None):
    """Return reasons the stage cannot begin (empty when ready)."""
    errs = []
    entry = registry.get(stage_id)
    for dep in entry["dependencies"]:
        dep_entry = _stage_entry(state, dep)
        if dep_entry["status"] not in SATISFIED_STATUSES:
            errs.append(f"upstream {dep} is {dep_entry['status']}, not approved/skipped")
    current = _stage_entry(state, stage_id)["status"]
    if current == "approved":
        errs.append(f"{stage_id} is already approved (reopen first)")
    if current == "awaiting_approval":
        errs.append(f"{stage_id} is awaiting approval; it must not be re-run")
    if any(b.get("severity") == "blocking" and not b.get("resolved_at")
           for b in state.get("blockers") or []):
        errs.append("a blocking blocker is open")
    if repo is not None:
        root = Path(repo)
        for rel in (entry["skill_path"], entry["contract_file"] and f"specs/final/{entry['contract_file']}"):
            if rel and not (root / rel).is_file():
                errs.append(f"missing required file {rel}")
        script = Path(entry["skill_path"]).parent / "scripts" / entry["script"]
        if not (root / script).is_file():
            errs.append(f"missing stage script {script}")
    return errs


def select_entry(registry, state=None, request=None, existing_repo=False):
    """Choose the entry stage and action from state and (optionally) a request."""
    stages = list(registry.stage_ids)
    if state is None:
        mapping = {"full_discovery": (stages[0], "run"),
                   "existing_repo_discovery": (stages[0], "run")}
        route = None
        if request:
            try:
                from workflow import classify_request  # same skill, legacy classifier
                route = classify_request(request, existing_repo=existing_repo)["route"]
            except Exception:
                route = None
        if route == "explanation":
            return {"starting_stage": None, "action": "answer-directly",
                    "reason": "explanatory request: answer directly, no workflow"}
        mapping.setdefault("lightweight_fix", (stages[5] if len(stages) > 5 else stages[0],
                                               "run-with-proposed-skips"))
        stage, action = mapping.get(route, (stages[0], "run"))
        return {"starting_stage": stage, "action": action,
                "reason": f"no project state; route {route or 'unspecified'}"}
    for sid in stages:
        entry = state["stages"][sid]
        status = entry["status"]
        if status in ("approved", "skipped", "superseded"):
            continue
        action = {"not_started": "run", "in_progress": "resume",
                  "awaiting_approval": "await-approval", "invalidated": "reopen",
                  "blocked": "recover", "failed": "recover",
                  "interrupted": "recover", "rejected": "revise"}.get(status, "inspect")
        return {"starting_stage": sid, "action": action,
                "reason": f"first incomplete stage (status {status})"}
    return {"starting_stage": None, "action": "complete",
            "reason": "every stage is approved or skipped"}


def plan(registry, state=None, request=None, existing_repo=False):
    selection = select_entry(registry, state, request=request, existing_repo=existing_repo)
    rows = []
    start = selection["starting_stage"]
    start_seen = start is None
    for sid in registry.stage_ids:
        if sid == start:
            start_seen = True
        status = state["stages"][sid]["status"] if state else "not_started"
        if not start_seen:
            rows.append({"stage": sid, "action": "done",
                         "reason": f"status {status}"})
        elif sid == start:
            rows.append({"stage": sid, "action": selection["action"],
                         "reason": selection["reason"]})
        else:
            rows.append({"stage": sid, "action": "pending",
                         "reason": "depends on the starting stage"})
        if sid == start and selection["action"] == "run-with-proposed-skips":
            for row in rows[:-1]:
                if row["action"] == "done" and row["reason"] == "status not_started":
                    row["action"] = "skip-proposed"
                    row["reason"] = "proposed skip for a lightweight fix; requires A2 approval"
    return {"starting_stage": start, "action": selection["action"],
            "approval_required": start is not None,
            "stages": rows}


def begin(state_dir, stage_id, run_id="runner", repo=None):
    registry = StageRegistry.load(repo=repo)
    state = load_state(state_dir)
    errs = prerequisite_errors(registry, state, stage_id)
    if errs:
        raise StateError("cannot begin: " + "; ".join(errs))
    set_stage_status(state, stage_id, "in_progress", note=f"run {run_id} begun")
    return commit_change(state_dir, state, f"stage:{stage_id}",
                         f"begin {stage_id} ({run_id})", run_id=run_id)


def finish(state_dir, stage_id, record_path, repo=None):
    registry = StageRegistry.load(repo=repo)
    state = load_state(state_dir)
    entry = _stage_entry(state, stage_id)
    if entry["status"] != "in_progress":
        raise StateError(f"cannot finish {stage_id} from {entry['status']}")
    record = json.loads(Path(record_path).read_text(encoding="utf-8"))
    errs = stage_record_errors(record, stage_id, repo=repo)
    if errs:
        raise StateError("invalid stage record: " + "; ".join(errs))
    to = {"completed": "awaiting_approval", "partial": "awaiting_approval",
          "failed": "failed", "blocked": "blocked"}[record["status"]]
    entry["current_record"] = {"path": str(record_path), "sha256": sha256_file(record_path),
                               "artifact": STAGE_RECORD}
    set_stage_status(state, stage_id, to, note=f"record {record['status']}")
    return commit_change(state_dir, state, f"stage:{stage_id}",
                         f"finish {stage_id} -> {to}")


def skip(state_dir, stage_id, reason, justification, approval_id, repo=None):
    if reason not in SKIP_REASONS:
        raise StateError(f"reason must be one of {SKIP_REASONS}")
    registry = StageRegistry.load(repo=repo)
    state = load_state(state_dir)
    entry = _stage_entry(state, stage_id)
    if entry["status"] != "not_started":
        raise StateError(f"only a not-started stage can be skipped (is {entry['status']})")
    approval = next((a for a in state["approvals"] if a["id"] == approval_id), None)
    if not approval or approval.get("status") != "active" or approval.get("action_class") != "A2":
        raise StateError(f"skip requires an active A2 approval ({approval_id})")
    if approval.get("stage") != stage_id:
        raise StateError("the A2 approval does not belong to this stage")
    bound = subject_digest([{"path": f"skip:{stage_id}", "sha256": _sha_text(justification)}])
    if approval.get("subject_digest") != bound:
        raise StateError("the A2 approval is not bound to this skip justification")
    set_stage_status(state, stage_id, "skipped", note=f"skip ({reason}): {justification}")
    state["lifecycle"]["skipped_stages"].append(
        {"stage": stage_id, "reason": reason, "justification": justification,
         "approval": approval_id, "at": _now()})
    approval.setdefault("used_for", []).append(f"skip:{stage_id}")
    return commit_change(state_dir, state, f"stage:{stage_id}", f"skip {stage_id} ({reason})")


def resume_summary(state):
    rows = []
    for sid, entry in state["stages"].items():
        if entry["status"] in ("in_progress", "interrupted", "awaiting_approval", "blocked", "failed"):
            rows.append({"stage": sid, "status": entry["status"],
                         "action": {"in_progress": "resume-or-recover",
                                    "interrupted": "recover",
                                    "awaiting_approval": "request approval",
                                    "blocked": "resolve blocker",
                                    "failed": "diagnose and retry"}[entry["status"]]})
    return rows


def self_test():
    import copy
    import tempfile
    import shutil
    from project_state import new_state

    def fixture_registry():
        def stage(i, name, deps):
            return {"stage_id": f"final.{name}", "order": i, "display_name": name.title(),
                    "description": f"{name} work.", "command": f"/final-{name}",
                    "command_name": f"final-{name}", "skill": f"final-{name}",
                    "skill_path": f"skills/final-{name}/SKILL.md",
                    "script": f"{name}_stage.py", "contract": f"final.{name}",
                    "contract_version": "1", "contract_file": f"{name}/1.{name}.md",
                    "primary_artifact": f"final.{name}-record/1",
                    "stage_record": "final.stage-record/1", "dependencies": deps,
                    "applicability": "always", "required_evidence": ["stage-record"],
                    "approval_policy": {"output": ["A1"], "transition": ["A2"]}}
        names = ["discovery", "requirements", "architecture", "design", "planning",
                 "development", "verification", "delivery"]
        stages = {f"final.{n}": stage(i + 1, n, [] if i == 0 else [f"final.{names[i-1]}"])
                  for i, n in enumerate(names)}
        return StageRegistry({"contracts": {f"final.{n}": {"contract_id": f"final.{n}"} for n in names},
                              "stages": {"order": [f"final.{n}" for n in names], "stages": stages}})

    reg = fixture_registry()
    assert select_entry(reg)["starting_stage"] == "final.discovery"
    assert select_entry(reg, request="explain this code")["action"] == "answer-directly"
    assert select_entry(reg, request="fix the login bug")["action"] == "run-with-proposed-skips"

    tmp = Path(tempfile.mkdtemp(prefix="final_stage_runner_"))
    try:
        state = new_state("prj_runner", stage_ids=reg.stage_ids)
        from project_state import save_state
        state = save_state(tmp, state,
                           stage_ids=reg.stage_ids,
                           dependencies={s: reg.get(s)["dependencies"] for s in reg.stage_ids})
        # Plan starts at discovery.
        p = plan(reg, state)
        assert p["starting_stage"] == "final.discovery" and p["approval_required"]

        # Cannot begin a stage whose upstream is not approved (requirements).
        errs = prerequisite_errors(reg, state, "final.requirements")
        assert any("upstream final.discovery" in e for e in errs)

        # Begin/finish discovery; finish never approves.
        state = begin(tmp, "final.discovery", run_id="run-1")
        assert state["stages"]["final.discovery"]["status"] == "in_progress"
        record = {"artifact": STAGE_RECORD, "stage": "final.discovery", "status": "completed",
                  "run_id": "run-1", "inputs": [], "outputs": [], "evidence": [
                      {"id": "EV-1", "kind": "gate"}], "limitations": [],
                  "next_recommended_stage": "final.requirements"}
        rec_path = tmp / "record.json"
        rec_path.write_text(json.dumps(record), encoding="utf-8")
        state = finish(tmp, "final.discovery", rec_path)
        assert state["stages"]["final.discovery"]["status"] == "awaiting_approval"

        # Re-running an awaiting-approval stage is refused.
        try:
            begin(tmp, "final.discovery", run_id="run-2")
            raise AssertionError("awaiting approval must not re-run")
        except StateError:
            pass

        # Approve through governance-style state mutation, then skip requirements with a bound A2 approval.
        from project_state import next_revision
        nxt = next_revision(state)
        nxt["stages"]["final.discovery"]["approved_baseline"] = {"path": "d.json", "sha256": None, "approval_id": "APR-A1"}
        set_stage_status(nxt, "final.discovery", "approved")
        justification = "Requirements are already covered by the approved external specification."
        nxt["approvals"].append({
            "id": "APR-SKIP", "action_class": "A2", "stage": "final.requirements",
            "subject": [{"path": "skip:final.requirements", "sha256": _sha_text(justification)}],
            "subject_digest": subject_digest([{"path": "skip:final.requirements",
                                               "sha256": _sha_text(justification)}]),
            "decision": "granted", "status": "active",
            "approver": {"identity": "owner", "role": "project-owner"},
            "granted_at": _now(), "expires_at": None, "conditions": [],
            "invalidated": None, "used_for": []})
        from project_state import save_state as save2
        save2(tmp, nxt, stage_ids=reg.stage_ids,
              dependencies={s: reg.get(s)["dependencies"] for s in reg.stage_ids})
        state = skip(tmp, "final.requirements", "satisfied", justification, "APR-SKIP")
        assert state["stages"]["final.requirements"]["status"] == "skipped"
        assert state["lifecycle"]["skipped_stages"][0]["approval"] == "APR-SKIP"
        # A different justification is not covered by the same approval.
        try:
            skip(tmp, "final.architecture", "not-applicable", "different text", "APR-SKIP")
            raise AssertionError("approval is bound to the exact justification")
        except StateError:
            pass

        # Resume summary surfaces pending work.
        rows = resume_summary(state)
        assert any(r["stage"] == "final.requirements" and r["status"] == "skipped" for r in rows) is False
        assert select_entry(reg, state)["starting_stage"] == "final.architecture"

        # Invalid stage record refused.
        state = begin(tmp, "final.architecture", run_id="run-3")
        bad = dict(record, stage="final.design")
        rec2 = tmp / "bad.json"
        rec2.write_text(json.dumps(bad), encoding="utf-8")
        try:
            finish(tmp, "final.architecture", rec2)
            raise AssertionError("mismatched record must be refused")
        except StateError:
            pass
        print("stage_runner self-test OK (entry selection, prerequisites, begin/finish without approval, "
              "skip approval binding, resume, record validation)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="stage_runner.py")
    ap.add_argument("--state-dir", required=True)
    ap.add_argument("--repo")
    ap.add_argument("--request")
    ap.add_argument("--existing-repo", action="store_true")
    ap.add_argument("--run-id", default="runner")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan", action="store_true")
    g.add_argument("--check", metavar="STAGE")
    g.add_argument("--begin", metavar="STAGE")
    g.add_argument("--finish", metavar="STAGE")
    g.add_argument("--skip", metavar="STAGE")
    g.add_argument("--next", metavar="STAGE")
    g.add_argument("--resume", action="store_true")
    ap.add_argument("--record")
    ap.add_argument("--reason")
    ap.add_argument("--justification")
    ap.add_argument("--approval")
    args = ap.parse_args(argv)
    try:
        registry = StageRegistry.load(repo=args.repo)
        state = load_state(args.state_dir) if Path(args.state_dir, "state.json").exists() else None
        if args.plan:
            print(json.dumps(plan(registry, state, request=args.request,
                                  existing_repo=args.existing_repo), indent=2))
        elif args.check:
            entry = registry.resolve(args.check)
            errs = prerequisite_errors(registry, state, entry["stage_id"], repo=args.repo)
            print(json.dumps({"stage": entry["stage_id"], "ready": not errs, "errors": errs}, indent=2))
            return 0 if not errs else 3
        elif args.begin:
            saved = begin(args.state_dir, registry.resolve(args.begin)["stage_id"], args.run_id, repo=args.repo)
            print(f"revision {saved['revision']}: began {args.begin}")
        elif args.finish:
            if not args.record:
                raise StateError("--record is required with --finish")
            saved = finish(args.state_dir, registry.resolve(args.finish)["stage_id"],
                           args.record, repo=args.repo)
            print(f"revision {saved['revision']}: finished {args.finish} -> "
                  f"{saved['stages'][registry.resolve(args.finish)['stage_id']]['status']}")
        elif args.skip:
            for flag in ("reason", "justification", "approval"):
                if not getattr(args, flag):
                    raise StateError(f"--{flag} is required with --skip")
            saved = skip(args.state_dir, registry.resolve(args.skip)["stage_id"],
                         args.reason, args.justification, args.approval, repo=args.repo)
            print(f"revision {saved['revision']}: skipped {args.skip} ({args.reason})")
        elif args.next:
            entry = registry.resolve(args.next)
            nxt = registry.next_stage(entry["stage_id"])
            print(nxt["stage_id"] if nxt else "none (final stage)")
        elif args.resume:
            if state is None:
                print("no project state")
            else:
                print(json.dumps(resume_summary(state), indent=2))
        return 0
    except (StateBusy,) as exc:
        print(f"blocked: {exc}", file=sys.stderr)
        return 3
    except (StateError, RegistryError, OSError, json.JSONDecodeError) as exc:
        print(f"stage-runner error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
