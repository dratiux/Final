# P35 Report — Unified Project State

**Status: VERIFIED**

## 1. Delivered

`skills/final/scripts/project_state.py` (stdlib-only, `--self-test`) implements `final.project-state/1`:

| Required behavior | Implementation |
|---|---|
| Versioned schema + validation | `ARTIFACT`/`SCHEMA_VERSION`, `validate_state()` (groups, stage entries, approvals, evidence, blockers, change history) |
| Persistence | External state directory: head `state.json`, `history/<n>.json`, `revisions.log`, lock, quarantine |
| Digest-chained history | `compute_digest()` over canonical JSON; `prev_digest` chain verified by `verify_history_chain()` |
| Single-writer locking | `StateLock` with `O_EXCL`, lease and heartbeat; stale locks require explicit `recover --break-lock` |
| Atomic writes | temp file in the same directory + `fsync` + `os.replace` |
| Recovery | `detect_interrupted()` / `recover_interrupted()` (resume or abandon), never assumes completion |
| Corruption quarantine | `quarantine_head()` + `restore_from_history()` writes a NEW revision with a recorded note |
| Stage transitions | `TRANSITIONS` table; illegal transitions refused; approved requires an `approved_baseline` |
| Approval references | `register_approval()` (structural only), subject digest binding, `invalidate_approval()` |
| Artifact references | Hash-pinned records in `stages.*.current_record/approved_baseline` |
| Change impact + stale invalidation | `invalidate_downstream()` transitive over the registry dependency graph; invalidates approvals |
| Stage reopening | `reopen_stage()` requires an active A2 approval and records the reopen |
| Migration | `migrate_legacy()` from v6 workflow state + `final.discovery-spec/1`; dry-run by default |

## 2. Verification evidence

| Check | Command | Result |
|---|---|---|
| Self-test | `python3 skills/final/scripts/project_state.py --self-test` | pass — schema, transitions, lock/lease, concurrency, tamper, corruption quarantine+restore, interrupted recovery, invalidation cascade, migration |
| CLI smoke: init | `--state-dir /tmp/opencode/p35-state init --project-id prj_smoke` | revision 1 written |
| CLI smoke: validate chain | `validate --chain` | `valid: revision 1` then `revision 3` after transitions |
| CLI smoke: legal transitions | `set-stage final.discovery in_progress` → `awaiting_approval` | revisions 2 and 3 |
| CLI smoke: illegal transition | `set-stage final.requirements approved` | exit 2, `illegal transition not_started -> approved` |

The self-test also caught and drove two real fixes in the engine during development (`expected_revision` semantics against the head, and digest format validation); both are covered by regression assertions now.

## 3. Honest boundaries

- Approval **authorization** is not implemented here: `register_approval` is structural. A6 separation of duties, owner-only rules and bypass prevention are P36 (`governance.py`).
- State integrity is consistency, not authenticity: a same-uid actor can rewrite state and history. No cryptographic non-repudiation is claimed (matches P32-E §10).
- The v6→v7 lifecycle mapping is covered by a fixture; the full mapping table still needs owner review before migrating real projects (O-P32-08).
- The state directory default is not wired into the stages yet; `/final` will pass it from the output-root resolution in P38.
