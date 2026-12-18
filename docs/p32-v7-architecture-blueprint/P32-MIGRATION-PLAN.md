# P32-J — Ordered, Reversible Migration Plan for Final v7.0.0

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Baseline:** `main` @ `2d234ac…` (v6.2.1). **No step in this plan is executed in P32.**

## 1. Sequencing principles

1. Contracts before code; state and governance before stages; stages before orchestration; orchestration before hosts; migration of existing capabilities before their retirement; public docs after the architecture is frozen; release last.
2. Nothing old is removed until its replacement exists, passes parity, and preserves required functionality.
3. Every phase is independently revertible (one or a few commits), leaves the tree green, and never moves a tag or rewrites history.
4. Data migrations (Project State) are forward-only with a preserved backup; code and docs are reversible by revert.
5. The protected TCB is the highest-risk coupling and gets its own sub-phase with an admin reinstall procedure.
6. No phase publishes anything. Release publication remains an owner action after P32-style approval.

## 2. Dependency graph

```
P0  P31 integration decision (owner) ──┐
P1  Baseline & inventory (done in P32) ─┤
P2  Architecture & registry ───────────┤
P3  Stage contracts & schemas ────────►┤
P4  Project State ────────────────────►┤
P5  Governance ───────────────────────►┤
P6  Stage skills & commands ───────────┤
P7  /final orchestration ──────────────┤
P8  Plugin & hosts ────────────────────┤
P9  Migrate existing functionality ────┤
P10 Public documentation reset ────────┤
P11 Test & evidence validation ────────┤
P12 Release preparation ───────────────┘
```

P10 may start in parallel once P2-P3 are frozen. P9 and P8 can partly interleave, but P9's skill moves must precede the final host regeneration.

## 3. Phase 0 (precondition) — P31 fix integration decision

| Field | Plan |
|---|---|
| Preconditions | P32 baseline verified (`P32-BASELINE.md`); owner available. |
| Scope | Decide and, if approved, integrate `94bf329` into `main` (owner action) or carry the branch into the v7 line. No v7 work depends on a new tag. |
| Files | `CHANGELOG.md`, `plugin/README.md`, `plugin/final.js`, `plugin/final.test.mjs` (branch content). |
| Dependencies | None. |
| Required work | Owner chooses Option A/B/C from `P32-PLUGIN-HOST-INTEGRATION.md` §5. Recommended: A (merge to `main`, no new tag). |
| Acceptance | `main` contains the fix or the v7 branch is explicitly based on it; 13/13 plugin tests pass; no tag moved. |
| Automated tests | `node --test plugin/final.test.mjs`. |
| Manual validation | None required beyond P31's recorded TUI evidence. |
| Rollback | `git revert` of the merge commit (branch retained). |
| Risks | Low. P31 branch is clean and tested. |

## 4. Phase 1 — Baseline and inventory

| Field | Plan |
|---|---|
| Preconditions | P32 authorized. |
| Scope | This P32 package: verified Git baseline, full inventory, all design decisions documented. No product change. |
| Files | `docs/p32-v7-architecture-blueprint/P32-*.md` only. |
| Dependencies | None. |
| Required work | Baseline commands, inventory, mapping, contracts, state, governance, hosts, docs spec, migration, release criteria, tests, decisions, report. |
| Acceptance | All P32 acceptance criteria (mission §13) met; `git status` shows only new P32 docs. |
| Automated tests | Baseline suite run and recorded (`P32-BASELINE.md` §6). |
| Manual validation | Owner review of P32 package. |
| Rollback | Delete the P32 docs directory; no product effect. |
| Risks | Historical reports (P31) could be stale; mitigated by re-verification in this session. |

## 5. Phase 2 — Canonical architecture and registry

| Field | Plan |
|---|---|
| Preconditions | P32 package approved (at least P32-C/D/E/F architecture). |
| Scope | Extend `specs/final/registry.json` with a `stages` section (8 entries: id, display name, command, skill path, contract path, version) and register `final.stage-record/1`, `final.project-state/1`, `final.approval/1`; extend the drift validator; update `specs/final/README.md` as internal spec orientation. No skill code yet. |
| Files | `specs/final/registry.json`, `specs/final/scripts/validate-specs.py`, `specs/final/README.md`, new stage spec directories (contract stubs in phase 3). |
| Dependencies | P1. |
| Required work | Registry schema extension; validator pins for stage IDs/commands/contract IDs; adversarial drift tests; ensure existing D-β pins unchanged. |
| Acceptance | `python3 specs/final/scripts/validate-specs.py` passes; existing registry entries unchanged byte semantics; new pins fail on tamper. |
| Automated tests | `validate-specs.py` self-test (if present) plus drift run; new adversarial cases for stage entries. |
| Manual validation | Review of registry diff for accidental changes to existing contracts. |
| Rollback | Revert the commit; validator and registry return to v6.2.1 state. |
| Risks | Breaking the existing single-authority validator; mitigated by additive schema and full old-pin regression. |

## 6. Phase 3 — Stage contracts and schemas

| Field | Plan |
|---|---|
| Preconditions | P2 registry entries. |
| Scope | Author eight stage contracts (`specs/final/<stage>/1.<stage>.md`) per `P32-STAGE-CONTRACTS.md`; machine-readable schemas (JSON Schema or documented schema) for `final.stage-record/1` and each stage's primary artifact; contract completeness test. |
| Files | `specs/final/{discovery,requirements,architecture,design,planning,development,verification,delivery}/…`; schema files under `specs/final/schemas/`; tests. |
| Dependencies | P2. |
| Required work | Contract text with all 14 required sections; fixtures (valid/invalid) per artifact; cross-reference checker (registry ↔ contract ↔ skill path later). |
| Acceptance | Every contract has all required sections; every registered stage has one contract; fixtures validate/reject as expected; drift validator encompasses stage pins. |
| Automated tests | Schema fixture tests; contract-section completeness test; registry cross-reference test. |
| Manual validation | Engineering review of each contract for ambiguity (implementation-readiness review). |
| Rollback | Revert phase commit(s); registry entries removed in the same revert. |
| Risks | Over-specification (YAGNI) or contradictions between contracts; mitigated by a single shared template and review. |

## 7. Phase 4 — Shared Project State

| Field | Plan |
|---|---|
| Preconditions | P3 `final.stage-record/1` schema. |
| Scope | Implement `skills/final/scripts/project_state.py` (state engine), `state` schema validation, lock/lease, atomic writes, history chain, impact/invalidation, corruption quarantine, and the v6→v7 migration in **dry-run** mode. |
| Files | `skills/final/scripts/project_state.py`, `test_project_state.py`, `skills/final/references/project-state.md`, fixtures (`tests/fixtures/state/…`). |
| Dependencies | P3. |
| Required work | CRUD of state groups; transitions table enforcement; optimistic revision; lock; digest; backup; quarantine; migrate dry-run + report. |
| Acceptance | All state transitions tested; two concurrent writers cannot both commit; interrupted run detected; corrupt state never silently reset; migration dry-run maps fixtures without data loss. |
| Automated tests | Unit tests for every transition, concurrency (subprocess race), corruption, recovery, digest tamper, migration fixtures (v6 workflow JSON + discovery spec). |
| Manual validation | Simulated interrupted stage in a disposable project; kill -9 recovery. |
| Rollback | Revert commit; no existing data is migrated in this phase (dry-run only), so nothing to restore. |
| Risks | Data loss on migration; mitigated by dry-run, backups, and never writing during tests. |

## 8. Phase 5 — Approval and governance integration

| Field | Plan |
|---|---|
| Preconditions | P4 state engine. |
| Scope | Implement `governance.py` (approval records, validation, invalidation, separation of duties), extend the harness contract into the approval contract, rewire `workflow.py`'s AWAITING_APPROVAL gate to governance, keep FinalHarness control evaluation as evidence. |
| Files | `skills/final/scripts/governance.py`, `test_governance.py`, `skills/final/references/governance.md`, `specs/final/harness/1.harness.md` (extension or successor), `skills/final/scripts/workflow.py`, `skills/finalharness/scripts/harness.py` (compatibility wrapper). |
| Dependencies | P4. |
| Required work | `final.approval/1` schema; writer/validator; subject digest; invalidation cascade; denied/revoked; self-approval rejection; stage cannot write approvals; migration of existing approval notes. |
| Acceptance | All 10 governance tests from `P32-GOVERNANCE-APPROVALS.md` §12 pass; no stage script has approval write capability; old harness approval artifacts remain consumable by Delivery. |
| Automated tests | The governance test list plus existing harness/approval-contract self-tests. |
| Manual validation | Owner approval round-trip in a disposable project (grant, invalidate, revoke, deny). |
| Rollback | Revert; the old workflow approval path must still exist until P9 parity (keep both behind a tested branch). |
| Risks | Approval bypass; mitigated by separation and static checks. |

## 9. Phase 6 — Stage Skills and Commands

| Field | Plan |
|---|---|
| Preconditions | P3 contracts; P4 state; P5 governance. |
| Scope | Create eight stage skill packages (`skills/final-<stage>/SKILL.md` + scripts/tests), extend the skill integrity validator to all skills, generate host command surfaces from the registry (`scripts/generate-host-surfaces.py --check`), keep `/finalcode` temporarily. |
| Files | `skills/final-{discovery,requirements,architecture,design,planning,development,verification,delivery}/**`; `.opencode/commands/final-*.md`; `hosts/*/commands/*`; `scripts/generate-host-surfaces.py`; `skills/finalcode/scripts/validate_skill_integrity.py` (generalize root). |
| Dependencies | P3, P4, P5. |
| Required work | Thin SKILL.md (contract reference, invocation, boundaries); stage script entry points; per-stage self-tests; generated commands; integrity validator for all skill roots. |
| Acceptance | Nine skills validate; nine commands generated deterministically; `--check` clean; each stage command runs only its stage and stops. |
| Automated tests | Per-stage self-test; generator check; skill integrity across all skills; command template content test (no auto-transition language). |
| Manual validation | OpenCode scratch project: nine skills/commands discoverable (record actual evidence or explicitly defer). |
| Rollback | Stage skills are additive; delete directories and revert command files; existing skills untouched. |
| Risks | Discovery clutter/name collisions; mitigated by unique `final-` prefix and presence-based design. |

## 10. Phase 7 — Main `/final` orchestration

| Field | Plan |
|---|---|
| Preconditions | P6 stage skills. |
| Scope | Rewrite `skills/final/SKILL.md` as the v7 orchestrator; extend `workflow.py` (intent establishment, starting-stage selection, skip justification, stage dispatch, resume, approval boundaries, reporting) and add `stage_runner.py`; retain the routed certify path until P9. |
| Files | `skills/final/SKILL.md`, `scripts/workflow.py`, `scripts/stage_runner.py`, `scripts/final_router.py` (transitional), tests. |
| Dependencies | P6. |
| Required work | Orchestration decision table; skip rules; resume; approval request; milestone reporting; no auto-transition invariant. |
| Acceptance | Scenario suite: greenfield full lifecycle (dry-run), existing repo starting mid-lifecycle, skip with justification, interrupted resume, denied approval, stage failure. |
| Automated tests | `workflow.py --self-test` extended; orchestration scenario fixtures; resume tests; no-auto-transition assertion. |
| Manual validation | Disposable project end-to-end with owner approvals. |
| Rollback | Revert to the v6 workflow file (kept in git); stages remain invocable independently. |
| Risks | Orchestrator complexity; mitigated by a decision table and thin stages. |

## 11. Phase 8 — Plugin and host adapters

| Field | Plan |
|---|---|
| Preconditions | P6 command metadata; P0 decision; P7 commands final. |
| Scope | Adapt the P31 `setupFinal` implementation to register `final` + nine commands; regenerate host files; update the installer's host command lists and managed-block text; plugin tests; honest host documentation. |
| Files | `plugin/final.js`, `final.test.mjs`, `package.json`, `README.md`; `.opencode/**`; `hosts/**`; `scripts/install-hosts.py`; `skills/finalcode/scripts/test_install_hosts.py` (or moved test). |
| Dependencies | P6, P7, P0. |
| Required work | Registration table generated from registry; collision/idempotency/no-op tests for nine commands; installer fixtures per host; remove `/finalcode` at release. |
| Acceptance | Plugin registers each surface exactly once; existing definitions win; malformed host no-op; installer tests pass for five hosts; only evidenced host claims in docs. |
| Automated tests | `node --test` (new suite), installer self-test, generation `--check`. |
| Manual validation | OpenCode scratch TUI discovery; other hosts explicitly deferred (no runtime). |
| Rollback | Revert plugin/host commits; skills remain usable without plugin. |
| Risks | Host API version dependence; mitigated by testable `setupFinal` structure and recorded version evidence. |

## 12. Phase 9 — Migration of existing functionality

| Field | Plan |
|---|---|
| Preconditions | P2–P8 green; parity matrix prepared; owner decisions O-P32-01/19 resolved. |
| Scope | Move engines to stage ownership: `discovery.py` → `final-discovery`; verdict stack/gate/health/envelope/security proof/scanner/replay/review → `final-verification`; `harness.py`/controls → `final` governance; `final_deploy.py` → `final-delivery`; `artifact_policy.py`/shared infra → `skills/final`; then retire `skills/finalcode/`, `finalharness/`, `finalverify/`, `finalreview/`, `finalsecurity/`, `finaldeploy/` after parity. Update `scripts/install-trusted.py` TCB source paths and `specs/final/capabilities/finalcode.md`. |
| Files | `skills/finalcode/**` (20 scripts + 79 docs), `skills/{finalharness,finalverify,finalreview,finalsecurity,finaldeploy}/**`, `skills/final/scripts/**`, `scripts/install-trusted.py`, `specs/final/registry.json`, all tests referencing moved paths, `RELEASE.md` manifest. |
| Dependencies | P3–P8. |
| Required work | `git mv` in reviewable commits; import-path fixes (stdlib-only, sibling presence); test moves; parity evidence for every moved behavior; TCB installer path update + protected reinstall procedure; retirement commits only after parity green; final `README`/docs links updated in P10. |
| Acceptance | Every v6 capability has a v7 owner and a passing parity test; no user-facing SKILL.md other than Final + eight stages; TCB install/verify/rollback works at the new paths (privileged test owner-only); full suite green; historical artifacts still verify. |
| Automated tests | Full 27-test suite migrated (count grows), plugin suite, installer suite, spec drift, benchmark structural + pipeline, cross-stage chain (discovery→…→delivery) with execution refusal, TCB digest tests. |
| Manual validation | Protected TCB reinstall as admin; one full lifecycle in a disposable project; owner acceptance of the new verdict byte baseline (if O-P32-19 = I-1). |
| Rollback | Each move is its own commit; revert a move and keep the old skill until parity is fixed. TCB reinstall rolls back with the installer's recorded rollback. Never move a tag. |
| Risks | **Highest risk phase.** TCB path breakage (R-P32-01), lost behavior in the 79 knowledge docs (R-P32-03), test path churn (R-P32-09). Mitigations: parity matrix, per-capability commits, protected reinstall test, no deletion until green. |

## 13. Phase 10 — Public documentation reset

| Field | Plan |
|---|---|
| Preconditions | P9 architecture frozen; O-P32-19/20/21 resolved. |
| Scope | Execute `P32-PUBLIC-IDENTITY-RESET.md` file by file. |
| Files | README, CHANGELOG, CONTRIBUTING, SECURITY, templates, docs tree, badges, repo description/topics, release notes. |
| Dependencies | P9 (identity text), P2-P3 (stage facts). |
| Required work | Write new docs from Final outward; retire old narrative from public navigation; preserve LICENSE and historical records. |
| Acceptance | No former name on the public allowlist surface; links resolve; badges verified; host claims match evidence; no historical release narrative; LICENSE byte-identical. |
| Automated tests | Former-name scan with allowlist; link checker; version-claim check. |
| Manual validation | Full human read-through; legal notice review. |
| Rollback | Docs-only revert; git history untouched. |
| Risks | Unsupported claims or accidental name leaks (R-P32-07). |

## 14. Phase 11 — Test and evidence validation

| Field | Plan |
|---|---|
| Preconditions | P9, P10 complete. |
| Scope | Execute the full matrix in `P32-TEST-AND-EVIDENCE-PLAN.md`: deterministic suites, regression, host validation, security validation, documentation validation, release evidence bundle. |
| Files | No product changes expected; fixes return to their owning phase. Evidence recorded in the release evidence directory (internal). |
| Dependencies | P9, P10. |
| Required work | Fresh runs of every suite; record commands, versions, hashes, pass/fail; resolve failures by reopening the owning phase. |
| Acceptance | Every mandatory row in the test matrix passes or is an owner-approved limitation; no unlabeled claim. |
| Automated tests | The complete suite. |
| Manual validation | Owner-only environment checks (real hosts with runtimes, protected TCB, GitHub settings). |
| Rollback | No code change; blocks release instead. |
| Risks | Time and environment limits (R-P32-08). |

## 15. Phase 12 — Release preparation for v7.0.0

| Field | Plan |
|---|---|
| Preconditions | P11 pass; A7 delivery approval granted through governance; owner authorizes publication. |
| Scope | Version synchronization, release notes, integrity manifest, delivery manifest, rollback plan, tag/release **preparation** (publication is the owner's act after the phase). |
| Files | `version.json` (new), `CHANGELOG.md`, `README.md`, `RELEASE.md`/internal notes, `docs/releases/v7.0.0.md`, `plugin/package.json`, `SUPPORTED.md`/`SUPPORT.md`, integrity manifest. |
| Dependencies | P11. |
| Required work | Version-sync validator green; delivery manifest hash-verified; release notes reviewed; rollback plan references v6.2.1 manifest; owner approval recorded. |
| Acceptance | All version carriers agree; manifest verifies; approvals active; no blockers; release notes contain no unsupported claim; `--execute` still refused. |
| Automated tests | Version-sync test; manifest verification; approval-chain revalidation; `final_deploy.py --prepare` dry-run. |
| Manual validation | Owner review and publication authorization. |
| Rollback | Before tagging: revert. After tagging/publishing: never move the tag; publish a corrective release. |
| Risks | Irreversible publication (R-P32-10). |

## 16. Consolidated risk register (INFERENCE)

| ID | Risk | Likelihood | Impact | Mitigation | Phase |
|---|---|---|---|---|---|
| R-P32-01 | TCB installer path breakage / Class 1 trust loss | High | High | Dedicated sub-phase, admin reinstall test, parity digests, rollback | 9 |
| R-P32-02 | Marketplace/installed-user disruption from skill renames | High | Medium | Transitional phase, generic upgrade note, major version, no parallel identity at release | 9-10 |
| R-P32-03 | Loss of undocumented behavior in 79 FinalCode knowledge docs | Medium | High | Family-level disposition, parity matrix, archive instead of delete | 9 |
| R-P32-04 | Over-engineering the eight-stage model | Medium | Medium | Minimal common schema, thin stages, YAGNI review, owner can defer stages | 3-7 |
| R-P32-05 | Project State corruption / concurrency loss | Medium | High | Atomic writes, digest chain, lock/lease, quarantine, backup, tests | 4 |
| R-P32-06 | Approval bypass or self-approval | Low | Critical | Separation of duties, governance-only writer, adversarial tests | 5 |
| R-P32-07 | Public docs overclaim or leak old identity | Medium | Medium | Scan gate, allowlist, claim-evidence review | 10 |
| R-P32-08 | Host validation impossible in this environment | High | Medium | Explicit deferral, structural tests, no live claim | 8, 11 |
| R-P32-09 | Test-suite path churn / CI timeout | High | Medium | Update all path references, raise timeout as needed, run per phase | 6-9 |
| R-P32-10 | Irreversible release publication error | Low | High | A7 approval, manifest, rollback plan, never move tags | 12 |
| R-P32-11 | Runtime namespace `finalcode` contradicts identity | Medium | Low | Owner decision O-P32-01; document as internal if retained | 2, 10 |
| R-P32-12 | Mixed docs+code migration commits make bisect hard | Medium | Medium | One concern per commit, phase branches, always-green main | all |

## 17. Definition of done for v7.0.0 (PROPOSAL)

1. Exactly nine SKILL.md files (Final + eight stages); no other user-facing skill identity.
2. `/final` + eight `/final-<stage>` commands registered on every host that supports commands, with documented limitations elsewhere.
3. Project State, governance and approval validation implemented and tested.
4. Every v6 capability mapped to a v7 owner with parity evidence.
5. Public documentation reset complete and validated.
6. Version carriers synchronized at 7.0.0; delivery manifest and rollback plan verified.
7. Full test matrix green or owner-approved limitations recorded.
8. A7 delivery approval recorded; publication performed only by the owner.
