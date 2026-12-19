# Project State

Final keeps one canonical state artifact per project: `final.project-state/1`.

## Why

A chat session is not a reliable record. Project State makes work resumable,
auditable and consistent across sessions, stages and tools.

## What it records

- Project identity, description and objectives.
- Current, completed, skipped and reopened stages.
- Stage execution history with record references.
- Approved outputs and the baselines they bind.
- Decisions, assumptions, unresolved requirements, constraints and dependencies.
- Evidence references (tests, scans, reviews, replays, approvals, manual checks).
- Approval records and their status.
- Blockers and their resolution.
- Impact analysis: what a change invalidated.
- Invalidated or stale downstream outputs.
- Change history and migration provenance.

It does not store your source code or credentials. Artifacts are referenced by
path and SHA-256.

## Where it lives

By default in the external Final output root (for example
`$XDG_DATA_HOME/final/project-state/<project-id>/` on Linux, or
`~/.local/share/final/…`). Keeping state outside the audited repository
preserves read-only guarantees over untrusted trees. An explicit
`--state-dir` can override this.

Files:

```
state.json            current revision
state.lock            single-writer lock (pid, host, run, lease)
history/<n>.json      every revision, digest-chained
revisions.log         append-only revision/digest log
quarantine/           corrupt heads, never deleted
recovery.log          recovery actions
```

## Integrity and recovery

- Each revision carries a SHA-256 digest and the previous revision's digest. A broken chain is detected, never repaired silently.
- Writes are atomic (temp file, fsync, rename).
- One writer at a time; a stale lock is only broken explicitly.
- Interrupted stages are marked `interrupted`, never assumed complete.
- A corrupt head is quarantined and the last valid revision is restored as a **new** revision with a recorded note.

## Concurrency

Two sessions cannot both write. An optimistic revision check rejects stale writes instead of merging silently.

## Migration

Earlier workflow state and discovery artifacts can be migrated one way:

```bash
python3 skills/final/scripts/project_state.py --state-dir DIR migrate \
  --workflow old-workflow-state.json [--discovery discovery-spec.json]
```

A dry run prints the mapped state. Historical approvals are imported as
baseline/evidence only; no approval is invented.

## What Project State is not

It is a consistency and audit mechanism, not a cryptographic identity system.
A same-user actor can rewrite it. No non-repudiation is claimed unless a real
trusted identity mechanism is added.
