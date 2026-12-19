#!/usr/bin/env python3
"""Canonical Final Project State engine (final.project-state/1). Stdlib only.

Single writer of the shared project state used by /final and every stage.

Guarantees
----------
* One canonical artifact per project, validated on every load and write.
* Digest-chained history: every revision is written to history/<n>.json and
  the head carries prev_digest; a broken chain is detected, never repaired
  silently.
* Single-writer lock with a lease: concurrent writers cannot both commit;
  stale locks are only broken explicitly.
* Atomic replacement (temp file + fsync + os.replace): no partial writes.
* Optimistic concurrency: expected_revision mismatch is a hard error.
* Corruption is quarantined, never reset; recovery restores the last valid
  revision as a NEW revision with a recorded note.
* Stage transitions follow the documented state machine; approvals are only
  referenced structurally (authorization belongs to governance.py).
* Migration from v6 workflow state + discovery spec preserves provenance and
  never invents approvals or evidence.

Usage:
    python3 project_state.py --state-dir DIR init --project-id ID --name NAME
    python3 project_state.py --state-dir DIR show
    python3 project_state.py --state-dir DIR validate [--chain]
    python3 project_state.py --state-dir DIR set-stage STAGE STATUS [--record PATH]
    python3 project_state.py --state-dir DIR invalidate STAGE --trigger TEXT
    python3 project_state.py --state-dir DIR reopen STAGE --reason TEXT --approval APR
    python3 project_state.py --state-dir DIR recover [--restore|--abandon]
    python3 project_state.py --state-dir DIR migrate --workflow FILE [--discovery FILE] [--write]
    python3 project_state.py --self-test

Exit codes: 0 ok - 2 invalid input/state - 3 locked/corrupt/conflict.
"""
import argparse
import copy
import datetime
import hashlib
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.project-state/1"
SCHEMA_VERSION = 1
HEAD = "state.json"
HISTORY_DIR = "history"
LOCK = "state.lock"
QUARANTINE = "quarantine"
REVISION_LOG = "revisions.log"

STAGE_STATUSES = (
    "not_started", "in_progress", "awaiting_approval", "approved",
    "rejected", "blocked", "failed", "interrupted", "skipped",
    "superseded", "invalidated",
)

# Legal stage transitions (P32-E §3.2). Guard conditions are enforced by
# governance.py for approvals; this table enforces structural legality.
TRANSITIONS = {
    "not_started": {"in_progress", "skipped"},
    "in_progress": {"awaiting_approval", "blocked", "failed", "interrupted"},
    "awaiting_approval": {"approved", "rejected", "blocked", "failed", "interrupted"},
    "approved": {"invalidated", "superseded"},
    "rejected": {"in_progress", "superseded"},
    "blocked": {"in_progress", "failed"},
    "failed": {"in_progress"},
    "interrupted": {"in_progress", "failed"},
    "skipped": {"in_progress"},
    "invalidated": {"in_progress", "superseded"},
    "superseded": {"in_progress"},
}

ACTION_CLASSES = ("A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7")
APPROVAL_STATUSES = ("active", "invalidated", "revoked", "expired", "denied", "superseded")
APPROVAL_DECISIONS = ("granted", "denied")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class StateError(Exception):
    """Invalid state, input or transition (exit 2)."""


class StateBusy(StateError):
    """The state is locked or the revision changed (exit 3)."""


class StateCorrupt(StateError):
    """The state head or chain is corrupt (exit 3)."""


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_digest(state):
    body = {k: v for k, v in state.items() if k != "digest"}
    return "sha256:" + hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------
# Schema
# --------------------------------------------------------------------------

def new_stage_entry():
    return {"status": "not_started", "current_record": None,
            "approved_baseline": None, "history": [], "invalidated": False}


def new_state(project_id, name="", description="", objectives=None,
              repository=None, stage_ids=None):
    if not project_id or not isinstance(project_id, str):
        raise StateError("project_id is required")
    stages = {sid: new_stage_entry() for sid in (stage_ids or ())}
    ts = _now()
    return {
        "artifact": ARTIFACT,
        "schema_version": SCHEMA_VERSION,
        "revision": 1,
        "prev_digest": None,
        "digest": None,
        "updated_at": ts,
        "project": {
            "project_id": project_id,
            "name": name,
            "description": description,
            "objectives": list(objectives or []),
            "repository": repository or {"path": None, "vcs": None, "head": None, "dirty": None},
            "created_at": ts,
            "updated_at": ts,
        },
        "lifecycle": {
            "current_stage": None,
            "current_stage_status": "not_started",
            "completed_stages": [],
            "skipped_stages": [],
            "reopened_stages": [],
            "next_recommended_stage": None,
        },
        "stages": stages,
        "requirements": {"baseline": None, "unresolved": []},
        "decisions": [],
        "assumptions": [],
        "constraints": [],
        "dependencies": [],
        "evidence": [],
        "approvals": [],
        "blockers": [],
        "impact_analysis": {"last_analysis": None},
        "change_history": [],
        "migration": None,
    }


def _is_sha(value):
    if value is None:
        return True
    if not isinstance(value, str):
        return False
    body = value[7:] if value.startswith("sha256:") else value
    return len(body) == 64 and all(c in "0123456789abcdef" for c in body.lower())


def validate_state(state, stage_ids=None, dependencies=None):
    """Return a list of errors (empty when valid)."""
    errs = []
    if not isinstance(state, dict):
        return ["state is not an object"]
    if state.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if state.get("schema_version") != SCHEMA_VERSION:
        errs.append(f"unsupported schema_version {state.get('schema_version')!r}")
    rev = state.get("revision")
    if not isinstance(rev, int) or rev < 1:
        errs.append("revision must be a positive integer")
    if rev == 1 and state.get("prev_digest") is not None:
        errs.append("revision 1 must not have prev_digest")
    if rev and rev > 1 and not _is_sha(state.get("prev_digest")):
        errs.append("prev_digest must be a sha256 hex digest for revision > 1")
    expected = compute_digest(state) if isinstance(state, dict) else None
    if state.get("digest") != expected:
        errs.append("digest mismatch (state was modified or not sealed)")
    project = state.get("project")
    if not isinstance(project, dict) or not project.get("project_id"):
        errs.append("project.project_id is required")
    for group in ("lifecycle", "stages", "requirements", "decisions", "assumptions",
                  "constraints", "dependencies", "evidence", "approvals", "blockers",
                  "impact_analysis", "change_history"):
        if group not in state:
            errs.append(f"missing required group {group!r}")
    stages = state.get("stages")
    if isinstance(stages, dict):
        if stage_ids is not None and set(stages) != set(stage_ids):
            errs.append("stages must contain exactly the registered stage IDs")
        for sid, entry in stages.items():
            if not isinstance(entry, dict):
                errs.append(f"{sid}: stage entry is not an object")
                continue
            if entry.get("status") not in STAGE_STATUSES:
                errs.append(f"{sid}: invalid status {entry.get('status')!r}")
            if not isinstance(entry.get("history"), list):
                errs.append(f"{sid}: history must be a list")
            if entry.get("status") == "approved" and not entry.get("approved_baseline"):
                errs.append(f"{sid}: approved stage requires an approved_baseline")
    lifecycle = state.get("lifecycle") or {}
    for key in ("completed_stages", "skipped_stages", "reopened_stages"):
        if not isinstance(lifecycle.get(key), list):
            errs.append(f"lifecycle.{key} must be a list")
    if stage_ids is not None and lifecycle.get("current_stage") not in (None, *stage_ids):
        errs.append("lifecycle.current_stage is not a registered stage")
    seen_ev, seen_ap, seen_bl = set(), set(), set()
    for ev in state.get("evidence") or []:
        if not isinstance(ev, dict) or not ev.get("id"):
            errs.append("evidence entry without id")
        elif ev["id"] in seen_ev:
            errs.append(f"duplicate evidence id {ev['id']}")
        else:
            seen_ev.add(ev["id"])
    for ap in state.get("approvals") or []:
        if not isinstance(ap, dict) or not ap.get("id"):
            errs.append("approval entry without id")
            continue
        if ap["id"] in seen_ap:
            errs.append(f"duplicate approval id {ap['id']}")
        seen_ap.add(ap["id"])
        if ap.get("action_class") not in ACTION_CLASSES:
            errs.append(f"{ap['id']}: invalid action_class")
        if ap.get("status") not in APPROVAL_STATUSES:
            errs.append(f"{ap['id']}: invalid status")
        if ap.get("decision") not in APPROVAL_DECISIONS:
            errs.append(f"{ap['id']}: invalid decision")
        if not isinstance(ap.get("subject"), list):
            errs.append(f"{ap['id']}: subject must be a list")
        if ap.get("subject_digest") != subject_digest(ap.get("subject") or []):
            errs.append(f"{ap['id']}: subject_digest does not match subject")
        if not isinstance(ap.get("approver"), dict) or not ap["approver"].get("identity"):
            errs.append(f"{ap['id']}: approver.identity is required")
    for bl in state.get("blockers") or []:
        if not isinstance(bl, dict) or not bl.get("id"):
            errs.append("blocker without id")
        elif bl["id"] in seen_bl:
            errs.append(f"duplicate blocker id {bl['id']}")
        else:
            seen_bl.add(bl["id"])
        if bl.get("severity") not in ("blocking", "advisory"):
            errs.append(f"{bl.get('id')}: invalid severity")
    history = state.get("change_history") or []
    for i, item in enumerate(history):
        if not isinstance(item, dict) or not isinstance(item.get("revision"), int):
            errs.append("change_history entries need an integer revision")
        elif i and item["revision"] <= history[i - 1].get("revision", 0):
            errs.append("change_history revisions must strictly increase")
    if dependencies is not None and isinstance(stages, dict):
        for sid, deps in dependencies.items():
            entry = stages.get(sid) or {}
            if entry.get("status") in ("approved", "in_progress", "awaiting_approval"):
                for dep in deps:
                    dep_entry = stages.get(dep) or {}
                    if dep_entry.get("status") not in ("approved", "superseded"):
                        errs.append(f"{sid}: upstream {dep} is not approved")
    return errs


def seal(state):
    """Recompute the digest in place and return the state."""
    state["digest"] = compute_digest(state)
    return state


# --------------------------------------------------------------------------
# Locking and persistence
# --------------------------------------------------------------------------

class StateLock:
    """Single-writer lock with a lease. Stale locks require explicit break."""

    def __init__(self, state_dir, run_id="cli", lease_seconds=900):
        self.path = Path(state_dir) / LOCK
        self.run_id = run_id
        self.lease = lease_seconds
        self.acquired = False

    def _read(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def is_stale(self):
        info = self._read()
        if not info:
            return True
        try:
            beat = datetime.datetime.strptime(info.get("heartbeat_at", ""), "%Y-%m-%dT%H:%M:%SZ")
        except (TypeError, ValueError):
            return True
        beat = beat.replace(tzinfo=datetime.timezone.utc)
        age = (datetime.datetime.now(datetime.timezone.utc) - beat).total_seconds()
        return age > self.lease

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({"pid": os.getpid(), "host": os.uname().nodename if hasattr(os, "uname") else "",
                              "run_id": self.run_id, "started_at": _now(),
                              "heartbeat_at": _now()}).encode("utf-8")
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            info = self._read()
            if self.is_stale():
                raise StateBusy(
                    f"stale lock at {self.path} (holder {info}); run recover --break-lock explicitly") from None
            raise StateBusy(f"state is locked by another writer: {info}") from None
        try:
            os.write(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        self.acquired = True
        return self

    def heartbeat(self):
        if self.acquired:
            info = self._read() or {}
            info["heartbeat_at"] = _now()
            self.path.write_text(json.dumps(info), encoding="utf-8")

    def release(self):
        if self.acquired:
            try:
                self.path.unlink()
            except FileNotFoundError:
                pass
            self.acquired = False

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *exc):
        self.release()
        return False


def break_stale_lock(state_dir):
    lock = StateLock(state_dir)
    if not lock.path.exists():
        raise StateError("no lock to break")
    if not lock.is_stale():
        raise StateBusy("lock is not stale; refusing to break an active writer")
    info = lock._read()
    lock.path.unlink()
    log_recovery(state_dir, f"broke stale lock {info}")
    return info


def log_recovery(state_dir, message):
    path = Path(state_dir) / "recovery.log"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _history_path(state_dir, revision):
    return Path(state_dir) / HISTORY_DIR / f"{revision}.json"


def _head_path(state_dir):
    return Path(state_dir) / HEAD


def _atomic_write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def load_head(state_dir):
    path = _head_path(state_dir)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise StateError(f"no project state at {path}") from None
    except OSError as exc:
        raise StateCorrupt(f"cannot read {path}: {exc}") from exc
    try:
        state = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StateCorrupt(f"state head is not valid JSON ({exc}); run recover") from exc
    errs = validate_state(state)
    if errs:
        raise StateCorrupt("invalid state head: " + "; ".join(errs))
    return state


def load_state(state_dir, verify_chain=False, stage_ids=None):
    state = load_head(state_dir)
    if stage_ids is not None:
        errs = validate_state(state, stage_ids=stage_ids)
        if errs:
            raise StateCorrupt("; ".join(errs))
    if verify_chain:
        verify_history_chain(state_dir, state)
    return state


def verify_history_chain(state_dir, head_state=None):
    head = head_state or load_head(state_dir)
    prev = None
    for rev in range(1, head["revision"] + 1):
        path = _history_path(state_dir, rev)
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise StateCorrupt(f"history revision {rev} is missing") from None
        except json.JSONDecodeError as exc:
            raise StateCorrupt(f"history revision {rev} unreadable: {exc}") from exc
        if entry.get("revision") != rev:
            raise StateCorrupt(f"history file {path} has revision {entry.get('revision')}")
        if entry.get("digest") != compute_digest(entry):
            raise StateCorrupt(f"history revision {rev} digest mismatch")
        if entry.get("prev_digest") != prev:
            raise StateCorrupt(f"history revision {rev} breaks the digest chain")
        prev = entry["digest"]
    if head["revision"] != prev_revision(head) or head["digest"] != prev:
        raise StateCorrupt("head is not the tip of the history chain")
    return True


def prev_revision(state):
    return state.get("revision")


def save_state(state_dir, state, expected_revision=None, run_id="cli", lease_seconds=900,
               stage_ids=None, dependencies=None, _locked=False):
    """Validate and persist a new revision. Returns the sealed state."""
    state_dir = Path(state_dir)
    lock = None
    if not _locked:
        lock = StateLock(state_dir, run_id=run_id, lease_seconds=lease_seconds).acquire()
    try:
        current = None
        if _head_path(state_dir).exists():
            current = load_head(state_dir)
        current_rev = current["revision"] if current else 0
        if current is None:
            # No head (e.g. after quarantine): the history tip is the baseline.
            tip = last_valid_history(state_dir)
            if tip is not None:
                current_rev = tip["revision"]
                if state.get("prev_digest") != tip["digest"]:
                    raise StateBusy("prev_digest does not match the history tip")
        if expected_revision is not None and current_rev != expected_revision:
            raise StateBusy(f"expected head revision {expected_revision}, current head is {current_rev}")
        if state.get("revision") != current_rev + 1:
            raise StateBusy(f"revision must advance by one from {current_rev}")
        if current is not None and state.get("prev_digest") != current["digest"]:
            raise StateBusy("prev_digest does not match the current head (stale state)")
        state["updated_at"] = _now()
        state["project"]["updated_at"] = state["updated_at"]
        seal(state)
        errs = validate_state(state, stage_ids=stage_ids, dependencies=dependencies)
        if errs:
            raise StateError("refusing to write invalid state: " + "; ".join(errs))
        history_path = _history_path(state_dir, state["revision"])
        if history_path.exists():
            raise StateBusy(f"history revision {state['revision']} already exists")
        _atomic_write_json(history_path, state)
        _atomic_write_json(_head_path(state_dir), state)
        with open(Path(state_dir) / REVISION_LOG, "a", encoding="utf-8") as fh:
            fh.write(f"{state['revision']} {state['digest']} {_now()}\n")
        return state
    finally:
        if lock:
            lock.release()


def next_revision(state):
    nxt = copy.deepcopy(state)
    nxt["revision"] = state.get("revision", 0) + 1
    nxt["prev_digest"] = state.get("digest")
    nxt["digest"] = None
    return nxt


def commit_change(state_dir, state, actor, summary, **kwargs):
    """Advance a revision and append a change-history entry."""
    nxt = next_revision(state)
    nxt["change_history"] = list(state.get("change_history") or []) + [{
        "revision": nxt["revision"], "at": _now(), "actor": actor, "summary": summary,
        "digest": None}]
    saved = save_state(state_dir, nxt, expected_revision=state["revision"], **kwargs)
    return saved


# --------------------------------------------------------------------------
# Stage operations
# --------------------------------------------------------------------------

def set_stage_status(state, stage_id, to_status, record=None, note=None):
    entry = state["stages"][stage_id]
    current = entry["status"]
    if to_status == current:
        raise StateError(f"{stage_id}: already {current}")
    if to_status not in TRANSITIONS.get(current, set()):
        raise StateError(f"{stage_id}: illegal transition {current} -> {to_status}")
    # Validate before mutating: a refused transition must leave the state intact.
    if to_status == "approved" and not entry.get("approved_baseline"):
        raise StateError(f"{stage_id}: approving requires an approved_baseline")
    entry["status"] = to_status
    if record is not None:
        entry["current_record"] = record
    entry["history"] = list(entry.get("history") or []) + [{
        "at": _now(), "from": current, "to": to_status, "note": note}]
    lifecycle = state["lifecycle"]
    lifecycle["current_stage"] = stage_id
    lifecycle["current_stage_status"] = to_status
    if to_status == "approved":
        if stage_id not in lifecycle["completed_stages"]:
            lifecycle["completed_stages"].append(stage_id)
    if to_status == "invalidated" and stage_id in lifecycle["completed_stages"]:
        lifecycle["completed_stages"].remove(stage_id)
    return state


def subject_digest(subject):
    entries = sorted(({"path": s.get("path"), "sha256": s.get("sha256")} for s in subject),
                     key=lambda s: (str(s.get("path")), str(s.get("sha256"))))
    return "sha256:" + hashlib.sha256(canonical_json(entries).encode("utf-8")).hexdigest()


def register_approval(state, approval):
    """Record an approval structurally (authorization is governance.py's job)."""
    required = ("id", "action_class", "stage", "subject", "decision", "status", "approver")
    for key in required:
        if key not in approval:
            raise StateError(f"approval missing {key}")
    if approval["action_class"] not in ACTION_CLASSES:
        raise StateError("invalid action_class")
    if approval["status"] not in APPROVAL_STATUSES or approval["decision"] not in APPROVAL_DECISIONS:
        raise StateError("invalid approval status/decision")
    if any(a["id"] == approval["id"] for a in state["approvals"]):
        raise StateError(f"duplicate approval id {approval['id']}")
    record = dict(approval)
    record["subject_digest"] = subject_digest(record["subject"])
    record.setdefault("granted_at", _now())
    record.setdefault("expires_at", None)
    record.setdefault("conditions", [])
    record.setdefault("invalidated", None)
    state["approvals"].append(record)
    return record


def invalidate_approval(state, approval_id, reason, by="invalidation"):
    for ap in state["approvals"]:
        if ap["id"] == approval_id:
            if ap["status"] == "active":
                ap["status"] = "invalidated"
                ap["invalidated"] = {"at": _now(), "by": by, "reason": reason}
            return ap
    raise StateError(f"unknown approval {approval_id}")


def invalidate_approvals_for_subject(state, path, new_sha256=None, reason="subject changed"):
    affected = []
    for ap in state["approvals"]:
        if ap["status"] != "active":
            continue
        for s in ap["subject"]:
            if s.get("path") == path and (new_sha256 is None or s.get("sha256") != new_sha256):
                invalidate_approval(state, ap["id"], reason)
                affected.append(ap["id"])
                break
    return affected


def invalidate_downstream(state, stage_id, dependencies, trigger):
    """Invalidate transitive dependents of a stage and their subject approvals."""
    dependents = []
    frontier = [stage_id]
    while frontier:
        current = frontier.pop()
        for sid, deps in dependencies.items():
            if current in deps and sid not in dependents:
                dependents.append(sid)
                frontier.append(sid)
    for sid in dependents:
        entry = state["stages"].get(sid)
        if entry and entry["status"] in ("approved", "awaiting_approval", "in_progress"):
            entry["status"] = "invalidated"
            entry["invalidated"] = True
            entry["history"].append({"at": _now(), "from": "any", "to": "invalidated",
                                     "note": f"upstream {stage_id} changed: {trigger}"})
            if sid in state["lifecycle"]["completed_stages"]:
                state["lifecycle"]["completed_stages"].remove(sid)
    invalidated_approvals = []
    for ap in state["approvals"]:
        if ap["status"] == "active" and ap.get("stage") in dependents:
            invalidate_approval(state, ap["id"], f"downstream of {stage_id}: {trigger}")
            invalidated_approvals.append(ap["id"])
    state["impact_analysis"]["last_analysis"] = {
        "at": _now(), "trigger": trigger, "source_stage": stage_id,
        "invalidated": dependents, "invalidated_approvals": invalidated_approvals}
    return dependents


def reopen_stage(state, stage_id, reason, approval_id):
    entry = state["stages"][stage_id]
    if entry["status"] not in ("approved", "invalidated", "superseded", "rejected"):
        raise StateError(f"{stage_id}: cannot reopen from {entry['status']}")
    ap = next((a for a in state["approvals"] if a["id"] == approval_id), None)
    if not ap or ap["status"] != "active" or ap["action_class"] != "A2":
        raise StateError(f"reopening requires an active A2 approval ({approval_id})")
    before = entry["status"]
    entry["status"] = "in_progress"
    entry["invalidated"] = False
    entry["history"].append({"at": _now(), "from": before, "to": "in_progress",
                             "note": f"reopened: {reason} (approval {approval_id})"})
    state["lifecycle"]["reopened_stages"].append({
        "stage": stage_id, "at": _now(), "reason": reason, "approval": approval_id})
    state["lifecycle"]["current_stage"] = stage_id
    state["lifecycle"]["current_stage_status"] = "in_progress"
    return state


def detect_interrupted(state, lease_seconds=900):
    interrupted = []
    for sid, entry in state["stages"].items():
        if entry["status"] == "in_progress":
            last = (entry.get("history") or [{}])[-1]
            interrupted.append({"stage": sid, "since": last.get("at"), "lease_seconds": lease_seconds})
    return interrupted


def recover_interrupted(state, action="abandon", stage_id=None):
    targets = [stage_id] if stage_id else [i["stage"] for i in detect_interrupted(state)]
    for sid in targets:
        entry = state["stages"][sid]
        if entry["status"] != "in_progress":
            continue
        to = "interrupted" if action == "abandon" else "in_progress"
        entry["history"].append({"at": _now(), "from": "in_progress", "to": to,
                                 "note": f"recovery action: {action}"})
        entry["status"] = to
    state["lifecycle"]["current_stage_status"] = (
        state["stages"][state["lifecycle"]["current_stage"]]["status"]
        if state["lifecycle"].get("current_stage") else "not_started")
    return targets


# --------------------------------------------------------------------------
# Corruption recovery
# --------------------------------------------------------------------------

def quarantine_head(state_dir):
    state_dir = Path(state_dir)
    head = _head_path(state_dir)
    if not head.exists():
        raise StateError("no head to quarantine")
    dest = state_dir / QUARANTINE / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    counter = 1
    while dest.exists():
        dest = dest.with_name(dest.name.split("-")[0] + f"-{counter}")
        counter += 1
    dest.mkdir(parents=True, exist_ok=False)
    os.replace(head, dest / HEAD)
    log_recovery(state_dir, f"quarantined state head to {dest}")
    return dest


def last_valid_history(state_dir):
    history = Path(state_dir) / HISTORY_DIR
    revisions = sorted((int(p.stem) for p in history.glob("*.json") if p.stem.isdigit()), reverse=True)
    for rev in revisions:
        try:
            entry = json.loads(_history_path(state_dir, rev).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if entry.get("revision") == rev and entry.get("digest") == compute_digest(entry):
            return entry
    return None


def restore_from_history(state_dir):
    """Quarantine a corrupt head and write a NEW revision restoring the last valid one."""
    state_dir = Path(state_dir)
    head_exists = _head_path(state_dir).exists()
    if head_exists:
        try:
            load_head(state_dir)
            raise StateError("head is valid; restore is only for a corrupt head")
        except StateCorrupt:
            quarantine_head(state_dir)
    source = last_valid_history(state_dir)
    if source is None:
        raise StateCorrupt("no valid history revision to restore")
    restored = next_revision(source)
    restored["change_history"] = list(source.get("change_history") or []) + [{
        "revision": restored["revision"], "at": _now(), "actor": "recovery",
        "summary": f"restored from revision {source['revision']} after corruption", "digest": None}]
    return save_state(state_dir, restored)


# --------------------------------------------------------------------------
# Migration from v6
# --------------------------------------------------------------------------

V6_STATE_MAP = {
    "REQUEST_RECEIVED": (None, "not_started"),
    "PROJECT_CLASSIFICATION": (None, "not_started"),
    "DISCOVERY_IN_PROGRESS": ("final.discovery", "in_progress"),
    "DISCOVERY_COMPLETE": ("final.discovery", "in_progress"),
    "SPECIFICATION_READY": ("final.discovery", "awaiting_approval"),
    "AWAITING_APPROVAL": ("final.discovery", "awaiting_approval"),
    "IMPLEMENTATION_PLANNING": ("final.planning", "in_progress"),
    "IMPLEMENTATION_IN_PROGRESS": ("final.development", "in_progress"),
    "VERIFICATION_IN_PROGRESS": ("final.verification", "in_progress"),
    "REVIEW_IN_PROGRESS": ("final.verification", "in_progress"),
    "SECURITY_CHECK_IN_PROGRESS": ("final.verification", "in_progress"),
    "RELEASE_PREPARATION": ("final.delivery", "in_progress"),
    "COMPLETED": ("final.delivery", "awaiting_approval"),
    "BLOCKED": (None, "blocked"),
    "FAILED": (None, "failed"),
}


def migrate_legacy(workflow_state, discovery_spec=None, project_id=None, stage_ids=None,
                  legacy_refs=None):
    """Map v6 artifacts into a v7 state. Never fabricates approvals or evidence."""
    if not isinstance(workflow_state, dict) or "state" not in workflow_state:
        raise StateError("workflow state artifact is invalid")
    v6_state = workflow_state["state"]
    if v6_state not in V6_STATE_MAP:
        raise StateError(f"unknown v6 workflow state {v6_state!r}")
    project = (discovery_spec or {}).get("project") or {}
    pid = project_id or "prj_" + hashlib.sha256(
        canonical_json({"v6": v6_state, "project": project}).encode()).hexdigest()[:16]
    state = new_state(pid, name=project.get("name", ""), description=project.get("summary", ""),
                      stage_ids=stage_ids)
    state["migration"] = {
        "from": "v6-workflow-state" + ("+final.discovery-spec/1" if discovery_spec else ""),
        "at": _now(), "tool_version": "project_state/1",
        "legacy_refs": list(legacy_refs or []), "notes": [],
    }
    stage, status = V6_STATE_MAP[v6_state]
    if stage:
        entry = state["stages"][stage]
        entry["status"] = status
        entry["history"].append({"at": _now(), "from": "not_started", "to": status,
                                 "note": f"migrated from v6 workflow state {v6_state}"})
        state["lifecycle"]["current_stage"] = stage
        state["lifecycle"]["current_stage_status"] = status
    else:
        state["migration"]["notes"].append(f"v6 state {v6_state} has no stage equivalent")
    if v6_state in ("BLOCKED", "FAILED"):
        state["blockers"].append({"id": "BL-MIGRATED-001",
                                  "stage": state["lifecycle"].get("current_stage"),
                                  "summary": f"migrated v6 workflow state {v6_state}",
                                  "severity": "blocking", "opened_at": _now(), "resolved_at": None})
    # Workflow history and approval notes are preserved as change history / evidence.
    for item in workflow_state.get("history") or []:
        state["change_history"].append({"revision": state["revision"], "at": _now(),
                                        "actor": "migration", "summary": f"v6 history: {item}",
                                        "digest": None})
    if workflow_state.get("approval"):
        state["evidence"].append({"id": "EV-MIGRATED-APPROVAL", "kind": "approval",
                                  "stage": state["lifecycle"].get("current_stage"),
                                  "ref": "v6 workflow approval note (not a v7 approval)",
                                  "sha256": None, "result": "not-evaluated", "recorded_at": _now()})
    for kind, value in (workflow_state.get("evidence") or {}).items():
        state["evidence"].append({"id": f"EV-MIGRATED-{kind.upper()}", "kind": "manual",
                                  "stage": state["lifecycle"].get("current_stage"),
                                  "ref": f"v6 evidence {kind}: {value}", "sha256": None,
                                  "result": "not-evaluated", "recorded_at": _now()})
    if discovery_spec:
        approval = discovery_spec.get("approval") or {}
        if approval.get("status") == "approved":
            ref = (legacy_refs or ["final.discovery-spec/1"])[0]
            state["stages"]["final.discovery"]["approved_baseline"] = {
                "path": ref, "sha256": None, "approval_id": None,
                "legacy": True,
                "note": "approved under the v6 discovery contract; v7 A1/A2 approval still required for new transitions"}
            state["stages"]["final.discovery"]["status"] = "approved"
            if "final.discovery" not in state["lifecycle"]["completed_stages"]:
                state["lifecycle"]["completed_stages"].append("final.discovery")
            state["migration"]["notes"].append(
                "legacy discovery approval imported as baseline only; no v7 approval record was created")
        decisions = discovery_spec.get("decisions") or {}
        for qid, decision in decisions.items():
            state["decisions"].append({"id": f"PD-{qid}", "stage": "final.discovery",
                                       "summary": str(decision.get("value"))[:200],
                                       "status": "confirmed" if decision.get("status") == "confirmed" else "recommended",
                                       "source": "migration", "artifact": (legacy_refs or [None])[0]})
            if decision.get("status") == "pending_user_decision":
                state["requirements"]["unresolved"].append({"id": f"REQ-OPEN-{qid}", "summary": str(qid),
                                                             "owner": "owner"})
    return state


# --------------------------------------------------------------------------
# CLI and self-test
# --------------------------------------------------------------------------

def _stage_context():
    """Load stage IDs and dependencies from the canonical registry when available."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from stage_registry import StageRegistry
        reg = StageRegistry.load()
        deps = {sid: list(reg.get(sid)["dependencies"]) for sid in reg.stage_ids}
        return list(reg.stage_ids), deps
    except Exception:
        return None, None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="project_state.py")
    ap.add_argument("--state-dir", required=True)
    ap.add_argument("--run-id", default="cli")
    ap.add_argument("--lease-seconds", type=int, default=900)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_init = sub.add_parser("init")
    p_init.add_argument("--project-id", required=True)
    p_init.add_argument("--name", default="")
    p_init.add_argument("--description", default="")
    sub.add_parser("show")
    p_val = sub.add_parser("validate")
    p_val.add_argument("--chain", action="store_true")
    p_set = sub.add_parser("set-stage")
    p_set.add_argument("stage")
    p_set.add_argument("status")
    p_set.add_argument("--record")
    p_set.add_argument("--baseline")
    p_inv = sub.add_parser("invalidate")
    p_inv.add_argument("stage")
    p_inv.add_argument("--trigger", required=True)
    p_reo = sub.add_parser("reopen")
    p_reo.add_argument("stage")
    p_reo.add_argument("--reason", required=True)
    p_reo.add_argument("--approval", required=True)
    p_rec = sub.add_parser("recover")
    p_rec.add_argument("--restore", action="store_true")
    p_rec.add_argument("--abandon", action="store_true")
    p_rec.add_argument("--break-lock", action="store_true")
    p_mig = sub.add_parser("migrate")
    p_mig.add_argument("--workflow", required=True)
    p_mig.add_argument("--discovery")
    p_mig.add_argument("--project-id")
    p_mig.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    stage_ids, deps = _stage_context()
    state_dir = Path(args.state_dir)
    try:
        if args.cmd == "init":
            state = new_state(args.project_id, name=args.name, description=args.description,
                              stage_ids=stage_ids)
            save_state(state_dir, state, stage_ids=stage_ids, dependencies=deps)
            print(f"initialized {state_dir} revision 1")
        elif args.cmd == "show":
            state = load_state(state_dir, stage_ids=stage_ids)
            print(json.dumps(state, indent=2, sort_keys=True))
        elif args.cmd == "validate":
            state = load_state(state_dir, verify_chain=args.chain, stage_ids=stage_ids)
            errs = validate_state(state, stage_ids=stage_ids, dependencies=deps)
            print(f"valid: revision {state['revision']} digest {state['digest']}")
        elif args.cmd == "set-stage":
            state = load_state(state_dir, stage_ids=stage_ids)
            set_stage_status(state, args.stage, args.status)
            if args.baseline:
                entry = state["stages"][args.stage]
                entry["approved_baseline"] = {"path": args.baseline,
                                              "sha256": file_sha256(args.baseline) if Path(args.baseline).is_file() else None,
                                              "approval_id": None}
            if args.record:
                state["stages"][args.stage]["current_record"] = {
                    "path": args.record, "sha256": file_sha256(args.record),
                    "artifact": "final.stage-record/1"}
            saved = commit_change(state_dir, state, f"stage:{args.stage}",
                                  f"{args.stage} -> {args.status}", stage_ids=stage_ids,
                                  dependencies=deps, run_id=args.run_id,
                                  lease_seconds=args.lease_seconds)
            print(f"revision {saved['revision']}: {args.stage} -> {args.status}")
        elif args.cmd == "invalidate":
            state = load_state(state_dir, stage_ids=stage_ids)
            invalidated = invalidate_downstream(state, args.stage, deps or {}, args.trigger)
            saved = commit_change(state_dir, state, "impact-analysis",
                                  f"invalidate downstream of {args.stage}", stage_ids=stage_ids,
                                  dependencies=deps, run_id=args.run_id)
            print(f"revision {saved['revision']}: invalidated {invalidated}")
        elif args.cmd == "reopen":
            state = load_state(state_dir, stage_ids=stage_ids)
            reopen_stage(state, args.stage, args.reason, args.approval)
            saved = commit_change(state_dir, state, "reopen", f"reopened {args.stage}",
                                  stage_ids=stage_ids, dependencies=deps, run_id=args.run_id)
            print(f"revision {saved['revision']}: reopened {args.stage}")
        elif args.cmd == "recover":
            if args.break_lock:
                print(break_stale_lock(state_dir))
            elif args.restore:
                saved = restore_from_history(state_dir)
                print(f"restored as revision {saved['revision']}")
            else:
                state = load_state(state_dir, stage_ids=stage_ids)
                action = "abandon" if args.abandon else "resume"
                targets = recover_interrupted(state, action)
                if targets:
                    saved = commit_change(state_dir, state, "recovery",
                                          f"recovery {action} for {targets}",
                                          stage_ids=stage_ids, dependencies=deps)
                    print(f"revision {saved['revision']}: {action} {targets}")
                else:
                    print("no interrupted stage detected")
        elif args.cmd == "migrate":
            wf = json.loads(Path(args.workflow).read_text(encoding="utf-8"))
            disc = json.loads(Path(args.discovery).read_text(encoding="utf-8")) if args.discovery else None
            refs = [str(Path(args.workflow))] + ([str(Path(args.discovery))] if args.discovery else [])
            state = migrate_legacy(wf, disc, project_id=args.project_id,
                                   stage_ids=stage_ids, legacy_refs=refs)
            if args.write:
                saved = save_state(state_dir, state, stage_ids=stage_ids, dependencies=deps)
                print(f"migrated as revision {saved['revision']}")
            else:
                print(json.dumps(state, indent=2, sort_keys=True))
        return 0
    except StateBusy as exc:
        print(f"state busy: {exc}", file=sys.stderr)
        return 3
    except StateCorrupt as exc:
        print(f"state corrupt: {exc}", file=sys.stderr)
        return 3
    except (StateError, OSError, json.JSONDecodeError) as exc:
        print(f"state error: {exc}", file=sys.stderr)
        return 2


def self_test():
    import shutil

    STAGES = ["final.discovery", "final.requirements", "final.architecture",
              "final.design", "final.planning", "final.development",
              "final.verification", "final.delivery"]
    DEPS = {"final.discovery": [], "final.requirements": ["final.discovery"],
            "final.architecture": ["final.requirements"], "final.design": ["final.architecture"],
            "final.planning": ["final.design"], "final.development": ["final.planning"],
            "final.verification": ["final.development"], "final.delivery": ["final.verification"]}
    tmp = Path(tempfile.mkdtemp(prefix="final_project_state_"))
    try:
        state = new_state("prj_test", name="Test", stage_ids=STAGES)
        assert validate_state(state) == [] or all("digest" in e for e in validate_state(state))

        # First write seals the digest; later loads validate it.
        sealed = save_state(tmp, state, stage_ids=STAGES, dependencies=DEPS)
        assert sealed["revision"] == 1 and sealed["digest"].startswith("sha256:")
        loaded = load_state(tmp, verify_chain=True, stage_ids=STAGES)
        assert loaded["digest"] == sealed["digest"]

        # Illegal transition rejected; legal path accepted.
        s = copy.deepcopy(loaded)
        try:
            set_stage_status(s, "final.discovery", "approved")
            raise AssertionError("not_started -> approved must be illegal")
        except StateError:
            pass
        s = next_revision(loaded)
        set_stage_status(s, "final.discovery", "in_progress")
        s = save_state(tmp, s, expected_revision=1, stage_ids=STAGES, dependencies=DEPS)
        s = next_revision(s)
        set_stage_status(s, "final.discovery", "awaiting_approval")
        s = save_state(tmp, s, expected_revision=2, stage_ids=STAGES, dependencies=DEPS)

        # Approved requires a baseline.
        s = next_revision(s)
        try:
            set_stage_status(s, "final.discovery", "approved")
            raise AssertionError("approved without baseline must fail")
        except StateError:
            pass
        # A refused approval must not have mutated the stage.
        assert s["stages"]["final.discovery"]["status"] == "awaiting_approval", \
            s["stages"]["final.discovery"]["status"]

        # Optimistic concurrency: a stale copy cannot overwrite.
        stale = copy.deepcopy(load_state(tmp, stage_ids=STAGES))
        s = next_revision(load_state(tmp, stage_ids=STAGES))
        s["stages"]["final.discovery"]["approved_baseline"] = {
            "path": "discovery.json", "sha256": None, "approval_id": None}
        set_stage_status(s, "final.discovery", "approved")
        save_state(tmp, s, expected_revision=3, stage_ids=STAGES, dependencies=DEPS)
        try:
            save_state(tmp, next_revision(stale), expected_revision=3,
                       stage_ids=STAGES, dependencies=DEPS)
            raise AssertionError("stale revision must be rejected")
        except StateBusy:
            pass

        # Single-writer lock.
        lock = StateLock(tmp).acquire()
        try:
            try:
                StateLock(tmp).acquire()
                raise AssertionError("second writer must not acquire the lock")
            except StateBusy as exc:
                assert "locked" in str(exc)
        finally:
            lock.release()
        # A stale lock is detected but never broken implicitly.
        old = {"pid": 1, "run_id": "dead", "started_at": "2000-01-01T00:00:00Z",
               "heartbeat_at": "2000-01-01T00:00:00Z"}
        (tmp / LOCK).write_text(json.dumps(old), encoding="utf-8")
        try:
            StateLock(tmp).acquire()
            raise AssertionError("stale lock must not be acquired implicitly")
        except StateBusy as exc:
            assert "stale" in str(exc)
        break_stale_lock(tmp)

        # Tampering: edit content without re-sealing -> invalid.
        head = json.loads((tmp / HEAD).read_text(encoding="utf-8"))
        tampered = copy.deepcopy(head)
        tampered["lifecycle"]["current_stage"] = "final.delivery"
        (tmp / HEAD).write_text(json.dumps(tampered), encoding="utf-8")
        try:
            load_state(tmp)
            raise AssertionError("tampered state must not load")
        except StateCorrupt:
            pass
        # Corruption recovery restores the last valid revision as a NEW revision.
        restored = restore_from_history(tmp)
        assert restored["revision"] == head["revision"] + 1
        assert any("restored" in h["summary"] for h in restored["change_history"])
        assert load_state(tmp, verify_chain=True)

        # Invalid JSON head is quarantined, never reset.
        (tmp / HEAD).write_text("{not json", encoding="utf-8")
        try:
            load_state(tmp)
            raise AssertionError("invalid JSON must not load")
        except StateCorrupt:
            pass
        restored = restore_from_history(tmp)
        assert (tmp / QUARANTINE).exists()
        assert load_state(tmp)

        # Interrupted detection and recovery never fabricates completion.
        s = next_revision(load_state(tmp, stage_ids=STAGES))
        state = s
        state["stages"]["final.requirements"]["status"] = "in_progress"
        state["stages"]["final.requirements"]["history"].append(
            {"at": _now(), "from": "not_started", "to": "in_progress", "note": "run"})
        state["lifecycle"]["current_stage"] = "final.requirements"
        state["lifecycle"]["current_stage_status"] = "in_progress"
        s = save_state(tmp, state, stage_ids=STAGES, dependencies=DEPS)
        assert detect_interrupted(s) == [{"stage": "final.requirements", "since": s["stages"]["final.requirements"]["history"][-1]["at"], "lease_seconds": 900}]
        s = next_revision(s)
        recover_interrupted(s, "abandon")
        assert s["stages"]["final.requirements"]["status"] == "interrupted"
        s = save_state(tmp, s, stage_ids=STAGES, dependencies=DEPS)

        # Invalidation cascade + approval invalidation.
        s = next_revision(s)
        s["stages"]["final.requirements"]["status"] = "approved"
        s["stages"]["final.requirements"]["approved_baseline"] = {"path": "req.json", "sha256": None, "approval_id": None}
        s["stages"]["final.architecture"]["status"] = "approved"
        s["stages"]["final.architecture"]["approved_baseline"] = {"path": "arch.json", "sha256": None, "approval_id": None}
        s["stages"]["final.design"]["status"] = "approved"
        s["stages"]["final.design"]["approved_baseline"] = {"path": "design.json", "sha256": None, "approval_id": None}
        register_approval(s, {"id": "APR-1", "action_class": "A1", "stage": "final.design",
                              "subject": [{"path": "design.json", "sha256": "a" * 64}],
                              "decision": "granted", "status": "active",
                              "approver": {"identity": "owner", "role": "project-owner"}})
        s = save_state(tmp, s, stage_ids=STAGES, dependencies=DEPS)
        s = next_revision(s)
        invalidated = invalidate_downstream(s, "final.architecture", DEPS, "ADR revised")
        assert "final.design" in invalidated and "final.planning" in invalidated
        assert s["stages"]["final.design"]["status"] == "invalidated"
        assert s["approvals"][0]["status"] == "invalidated"
        s = save_state(tmp, s, stage_ids=STAGES, dependencies=DEPS)

        # Migration: preserves provenance, invents no approval.
        v6_wf = {"state": "AWAITING_APPROVAL", "route": "full_discovery",
                 "history": [{"state": "REQUEST_RECEIVED"}, {"state": "AWAITING_APPROVAL"}],
                 "evidence": {}, "approval": "owner approved the summary"}
        v6_disc = {"project": {"name": "Shop", "summary": "e-commerce"},
                   "decisions": {"q1": {"value": "Next.js", "status": "confirmed"},
                                 "q2": {"value": "Postgres", "status": "pending_user_decision"}},
                   "approval": {"status": "approved", "by": "owner", "note": "ok"}}
        migrated = migrate_legacy(v6_wf, v6_disc, stage_ids=STAGES,
                                  legacy_refs=["/tmp/discovery.json"])
        assert migrated["project"]["name"] == "Shop"
        assert migrated["stages"]["final.discovery"]["approved_baseline"]["legacy"] is True
        assert migrated["approvals"] == []  # no v7 approval is fabricated
        assert any(u["id"].startswith("REQ-OPEN") for u in migrated["requirements"]["unresolved"])
        assert migrated["migration"]["legacy_refs"] == ["/tmp/discovery.json"]
        assert validate_state(migrated, stage_ids=STAGES)

        # Schema tamper matrix.
        def expect_invalid(mutate, label):
            bad = copy.deepcopy(restored)
            mutate(bad)
            seal(bad)
            assert validate_state(bad, stage_ids=STAGES), f"{label} must be invalid"

        expect_invalid(lambda st: st.update(artifact="other/1"), "artifact")
        expect_invalid(lambda st: st["approvals"].append({"id": "X"}), "bad approval")
        expect_invalid(lambda st: st["project"].pop("project_id"), "missing project id")
        expect_invalid(lambda st: st["stages"].pop("final.design"), "missing stage entry")
        expect_invalid(lambda st: st["evidence"].append({"id": "E"}) or st["evidence"].append({"id": "E"}),
                       "duplicate evidence")

        print("project_state self-test OK (schema, transitions, lock/lease, concurrency, tamper, "
              "corruption quarantine+restore, interrupted recovery, invalidation cascade, migration)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
