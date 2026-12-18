# P32-E — Canonical Project State

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Status:** PROPOSAL. No unified Project State exists today (FACT: `workflow.py` persists a workflow state JSON, `discovery.py` persists `final.discovery-spec/1`; they are separate artifacts with no shared schema).

## 1. Why a status field is not sufficient (INFERENCE)

Cross-stage governance needs: which artifacts are approved and under which digest; which downstream outputs are invalid after an upstream revision; which approvals are still active; what evidence supports each completion; how an interrupted run resumes; how concurrent sessions avoid clobbering each other. A single `status` string carries none of that. The state is therefore a versioned, digest-chained document with structured stage records, approvals and references.

## 2. Design principles (PROPOSAL)

1. **One canonical artifact** per project: `final.project-state/1` JSON. Every other stage artifact is referenced by hash, not embedded.
2. **Append-only history, mutable head**: the head file is replaced atomically; each revision is also written to `history/<revision>.json` with a `prev_digest` chain.
3. **Single writer**: only `skills/final/scripts/project_state.py` writes state. Stages submit change requests.
4. **Fail closed**: invalid or corrupt state is never silently reset.
5. **No secrets**: state stores references and metadata only; never credentials or file contents.
6. **Untrusted data discipline**: strings copied from a target repository are data, never instructions.

## 3. Canonical schema `final.project-state/1` (PROPOSAL)

```json
{
  "artifact": "final.project-state/1",
  "schema_version": 1,
  "revision": 12,
  "prev_digest": "sha256:…",
  "digest": "sha256:…",
  "updated_at": "2026-12-18T00:00:00Z",
  "project": {
    "project_id": "prj_<stable id>",
    "name": "…",
    "description": "…",
    "objectives": ["…"],
    "repository": {"path": "…", "vcs": "git", "head": "…", "dirty": false},
    "created_at": "…",
    "updated_at": "…"
  },
  "lifecycle": {
    "current_stage": "final.requirements",
    "current_stage_status": "awaiting_approval",
    "completed_stages": ["final.discovery"],
    "skipped_stages": [{"stage": "final.discovery", "reason": "satisfied", "approval": "APR-…"}],
    "reopened_stages": [{"stage": "final.architecture", "opened_at": "…", "reason": "…", "by": "…"}],
    "next_recommended_stage": "final.requirements"
  },
  "stages": {
    "final.discovery": {
      "status": "approved",
      "current_record": {"path": "…", "sha256": "…", "artifact": "final.stage-record/1"},
      "approved_baseline": {"path": "…", "sha256": "…", "approval_id": "APR-…"},
      "history": [{"run_id": "…", "status": "completed", "at": "…", "record_sha256": "…"}],
      "invalidated": false
    },
    "final.requirements": {"status": "awaiting_approval", "current_record": {}, "history": [], "invalidated": false}
  },
  "requirements": {
    "baseline": {"path": "…", "sha256": "…"},
    "unresolved": [{"id": "REQ-OPEN-001", "summary": "…", "owner": "…"}]
  },
  "decisions": [{"id": "PD-001", "stage": "final.discovery", "summary": "…", "status": "confirmed|recommended|deferred|superseded", "source": "user|agent|repo", "artifact": "…"}],
  "assumptions": [{"id": "AS-001", "statement": "…", "status": "open|validated|invalidated", "artifact": "…"}],
  "constraints": [{"id": "CN-001", "kind": "technical|legal|schedule|budget|environment", "statement": "…"}],
  "dependencies": [{"id": "DEP-001", "name": "…", "kind": "runtime|dev|external", "state": "available|missing|unknown", "evidence": "…"}],
  "evidence": [{"id": "EV-001", "kind": "test|scan|review|replay|approval|manual", "stage": "…", "ref": "…", "sha256": "…", "result": "pass|fail|not-evaluated", "recorded_at": "…"}],
  "approvals": [
    {
      "id": "APR-0001",
      "action_class": "A2",
      "stage": "final.discovery",
      "subject": [{"path": "…", "sha256": "…"}],
      "subject_digest": "sha256:…",
      "decision": "granted",
      "status": "active",
      "approver": {"identity": "owner", "role": "project-owner"},
      "granted_at": "…",
      "expires_at": null,
      "conditions": [],
      "invalidated": null
    }
  ],
  "blockers": [{"id": "BL-001", "stage": "…", "summary": "…", "severity": "blocking|advisory", "opened_at": "…", "resolved_at": null}],
  "impact_analysis": {
    "last_analysis": {"at": "…", "trigger": "revision of final.architecture", "invalidated": ["final.design", "final.planning"]}
  },
  "change_history": [{"revision": 12, "at": "…", "actor": "stage:final.requirements", "summary": "…", "digest": "…"}],
  "migration": {"from": "v6-workflow-state+discovery-spec", "at": "…", "tool_version": "…", "legacy_refs": ["…"]}
}
```

### 3.1 Field semantics

| Group | Required content | Notes |
|---|---|---|
| Identity | `project_id`, name, description, objectives, repository | `project_id` is stable across renames; derived once and stored |
| Lifecycle | Current stage/status, completed/skipped/reopened, next recommendation | Mirrors but does not replace per-stage records |
| Stages | Per-stage status, current record, approved baseline, history, invalidation | One entry per official stage |
| Requirements | Current baseline ref + unresolved list | Baseline owned by Requirements stage |
| Decisions / assumptions / constraints / dependencies | Structured records with source and artifact refs | Assumptions are never silently "confirmed" |
| Evidence | Hash-pinned references with result | Evidence is immutable; new evidence = new ID |
| Approvals | Active and historical approval records | See `P32-GOVERNANCE-APPROVALS.md` |
| Blockers | Open/resolved blockers with severity | Blocking blocks transitions |
| Impact analysis | What the last change invalidated | Drives stale marking |
| Change history | Revision log with actor + digest | Append-only |
| Migration | Provenance of migrated state | Never erased |

### 3.2 Stage statuses (PROPOSAL)

`not_started → in_progress → awaiting_approval → approved` and terminal/side states `rejected`, `blocked`, `failed`, `interrupted`, `superseded`, `invalidated`. Legal transitions:

| From | To | Guard |
|---|---|---|
| not_started | in_progress | prerequisites valid |
| in_progress | awaiting_approval | stage record `completed` + evidence complete |
| in_progress | blocked / failed / interrupted | recorded reason |
| awaiting_approval | approved | active A1 + A2 approvals bound to subject digest |
| awaiting_approval | rejected | denial record |
| approved | invalidated | upstream revision / revocation / expiry |
| approved | superseded | newer approved baseline |
| invalidated / superseded | in_progress | reopen record (A2) |
| blocked / failed / interrupted | in_progress | recovery record |

No transition to `approved` may be written by the stage run that produced the subject.

## 4. Persistence location and lifecycle (PROPOSAL)

- Default root: the existing external output root governed by `final.output-root` (D-β Rev 10; currently `$XDG_DATA_HOME/finalcode` or `~/.local/share/finalcode` on Linux). Layout: `<output-root>/project-state/<project-id>/{state.json, state.lock, history/<revision>.json, approvals/APR-*.json, quarantine/}`.
- Rationale: the target repository may be untrusted; state is external by default. A repo-local state directory is allowed only with explicit operator override (`--state-dir`), recorded as a limitation, because writing state into the audited tree weakens read-only guarantees.
- Lifecycle: `active` → `suspended` (no work for N days; still valid) → `closed` (delivery approved) → `archived` (retained read-only). Closing never deletes history.
- The state references artifacts that may live elsewhere (docs, repo, external root); it never copies their contents.

## 5. Concurrency and consistency (PROPOSAL)

- **Lock:** `state.lock` contains `{pid, host, started_at, heartbeat_at, run_id}`; acquired with `O_EXCL`; heartbeat every 30 s; a lock older than the lease (default 15 min) is `stale` and may be broken only by an explicit recovery command that records the action.
- **Optimistic concurrency:** every write passes `expected_revision`; mismatch exits non-zero with the current revision (no silent merge).
- **Atomic replacement:** write `state.json.tmp` in the same directory, `fsync`, `rename`; write history file before head replacement.
- **Determinism:** canonical JSON serialization (sorted keys, fixed separators, UTF-8) so `digest` is reproducible.
- Two concurrent sessions cannot both write; the loser re-reads and retries.

## 6. Recovery from interrupted execution (PROPOSAL)

1. On load, detect `in_progress` stage whose run lease has expired.
2. Mark the stage `interrupted` (never assume completion) and record the detection in change history.
3. Offer `resume` (re-enter stage with prior inputs by hash) or `abandon` (mark failed, keep artifacts).
4. If the head is unreadable but `state.json.bak`/history is valid, restore the last valid revision with a recorded `recovered_from` note.
5. If no valid revision exists, quarantine and require explicit rebuild (see §7).

## 7. Validation and corruption handling (PROPOSAL)

Validation on every load and write:

- JSON parses; `artifact`/`schema_version` known; required groups present.
- `digest` recomputes and `prev_digest` matches history.
- Referenced files exist and hashes match (missing = `stale`, not auto-repair).
- Approvals: active approvals have matching subject digests; no duplicate IDs.
- Stage records referenced by the state exist; no stage status contradicts its record.
- Unknown fields are preserved on round-trip (forward compatibility), unknown major versions are refused.

On failure: exit 3, no write, message names the check. Corruption is moved to `quarantine/<timestamp>/`; a rebuild command can replay `final.stage-record/1` artifacts into a fresh state, marking every rebuilt field with its source. The state is never silently reset to empty.

## 8. Migration of existing project state (PROPOSAL)

Sources in v6.2.1 (FACT): workflow state JSON (`workflow.py` `to_dict`), `final.discovery-spec/1`, approval notes, `.finalcode/reports/` history.

Migration `final-state migrate --from <v6 artifacts>`:

| v6 source | v7 destination | Rule |
|---|---|---|
| workflow state `{state, request, route, approvals…}` | `lifecycle.current_stage` mapping (v6 states → stage equivalents) | Mapping table is explicit; unmapped states become `not_started` + a recorded note |
| `final.discovery-spec/1` approved | Discovery stage `approved_baseline` (hash preserved) | Baseline digest revalidated; never re-approved implicitly |
| approval notes | `approvals[]` with `status: active` only if digest matches current subject; otherwise `invalidated` | Never fabricate an approval |
| `.finalcode/reports/*` | `evidence[]` references | Read-only references |
| everything else | `migration.legacy_refs` | Never discarded |

Backward-compatibility boundary: v7 state readers accept schema versions 1..N via registered migrations; older product artifacts (`final.discovery-spec/1`, `final.envelope` 1.0) remain valid inputs. v6 tools do not read v7 state (one-way migration, documented).

## 9. Impact analysis and invalidation (PROPOSAL)

On any approved-artifact revision:

1. Compute the set of state entries whose `inputs` reference the old digest (transitive).
2. Mark each downstream stage `invalidated` and each approval whose `subject_digest` no longer matches `invalidated`.
3. Record `impact_analysis.last_analysis` with trigger, invalidated list, and the new digest.
4. Require re-run or explicit revalidation (A2) before the downstream stage can be approved.

## 10. Security considerations (PROPOSAL)

- No secrets in state; paths and summaries are redacted when they match credential patterns.
- Repository-sourced strings are stored as data with a `source` field and never executed.
- State integrity is a consistency mechanism, not authenticity: a same-uid actor can rewrite state and history. No cryptographic signing is claimed (matches the existing D-09 registry decision: optional, audit-only, default-off). Protected-TCB-backed approvals remain a future decision (OPEN).
- Approval records are bound to artifact digests, so post-approval edits are detectable even if not unforgeable by the owner.

## 11. Open questions (OPEN)

- O-P32-08: exact v6→v7 lifecycle mapping for workflow states such as `RELEASE_PREPARATION` vs `final.delivery` (mapping table must be signed off before migration implementation).
- O-P32-09: state retention policy after `closed` (default: retain indefinitely; owner may set archival).
- O-P32-10: whether approvals should be stored as separate signed files under `approvals/` (proposed) or embedded only in state (simpler, weaker separation). Proposal: separate files + state index.
