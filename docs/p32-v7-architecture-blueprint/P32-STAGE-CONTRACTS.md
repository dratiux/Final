# P32-D — Stage Contract Model for the Eight Official Stages

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Status:** PROPOSAL (contract structure and per-stage fields). Stage names/IDs/commands are APPROVED.

## 1. Common stage contract structure (PROPOSAL)

Each stage is defined by one normative contract in `specs/final/<stage>/1.<stage>.md`, pinned in `registry.json` under `contracts` (contract ID `final.<stage>`) and referenced by exactly one stage skill (`skills/final-<stage>/SKILL.md`). The contract is the single source of truth for stage behavior; SKILL.md operationalizes it and must not restate normative schemas (existing anti-duplication rule).

Required sections in every stage contract:

1. Identity: stage ID, display name, command, skill path, contract version, owner.
2. Purpose and non-goals.
3. Input schema (artifact IDs + required fields; upstream references by hash).
4. Output schema (primary artifact + `final.stage-record/1` + `final.envelope` run record).
5. Preconditions (state, approvals, upstream artifacts validity).
6. Postconditions (what must be true on success).
7. Acceptance criteria (checkable, listed with IDs).
8. Evidence requirements (what must be captured and hash-pinned).
9. Approval requirements (approval classes from `P32-GOVERNANCE-APPROVALS.md`).
10. Failure, blocked and recovery behavior.
11. State effects (allowed state writes; forbidden writes).
12. Security and trust boundaries.
13. Documentation and tests.
14. Versioning and change control.

## 2. Common artifact wrapper (PROPOSAL)

Every stage run emits one `final.stage-record/1` (JSON), analogous to the existing `final.envelope` discipline:

```json
{
  "artifact": "final.stage-record/1",
  "schema_version": 1,
  "stage": "final.requirements",
  "stage_contract_version": "1",
  "run_id": "<uuid>",
  "project_id": "<stable project id>",
  "state_revision": 12,
  "status": "completed | partial | failed | blocked",
  "started_at": "2026-12-18T00:00:00Z",
  "completed_at": "2026-12-18T00:10:00Z",
  "inputs":  [{"id": "discovery-baseline", "path": "…", "artifact": "final.discovery-spec/1", "sha256": "…"}],
  "outputs": [{"id": "requirements-baseline", "path": "…", "artifact": "final.requirements-baseline/1", "sha256": "…"}],
  "evidence": [{"id": "trace-matrix", "kind": "artifact|test|scan|review|replay|approval|manual", "ref": "…", "sha256": "…", "result": "pass|fail|not-evaluated"}],
  "decisions": [{"id": "REQ-D-001", "summary": "…", "status": "confirmed|recommended|deferred|open"}],
  "assumptions": [],
  "limitations": [],
  "approvals_required": ["A1", "A2"],
  "approvals": [{"id": "APR-…", "status": "active"}],
  "next_recommended_stage": "final.architecture"
}
```

Rules: every referenced path is hash-pinned; a `completed` status requires all required outputs and evidence present (B-5-style lifecycle discipline, already established for envelopes); process exit alone never proves completion; limitations are preserved verbatim as data and grant no authority.

## 3. Stage 1 — Discovery (`final.discovery`, `/final-discovery`)

| Field | Specification |
|---|---|
| Purpose | Establish the problem, intent, stakeholders, constraints, success signals and unknowns; determine greenfield vs existing product. |
| Existing basis (FACT) | `skills/finalcode/scripts/discovery.py` (536 lines), `references/discovery.md`, `specs/final/discovery/1.discovery.md` (implemented), `final.discovery-spec/1` 20-section artifact with decision statuses, completion gate and approval baseline digest. |
| Inputs | User request; repository inspection summary (existing code/docs); prior discovery artifact (resume); constraints from state. |
| Outputs | `final.discovery-spec/1` (retained artifact ID; schema extended only additively), `final.stage-record/1`, envelope run record. |
| Preconditions | A request exists; no approved discovery baseline for the current project scope (otherwise reopen flow). |
| Postconditions | Completion gate passes; every material decision is `confirmed`, `recommended_default`, `deferred` or `not_applicable`; contradictions resolved or recorded; approval baseline digest bound. |
| Acceptance criteria | D-A1 no pending mandatory decisions; D-A2 no contradictions; D-A3 every assumption labeled (never falsely confirmed); D-A4 existing-repository mode grounded in actual inspection. |
| Evidence | Interview record, repository inspection summary, gate result, baseline digest. |
| Approvals | A1 stage output, A2 transition. |
| Failure/recovery | Incomplete gate → no approval; rejected/changes requested → edit → re-approve (new baseline); interrupted → resume from artifact. |
| Tests | Existing discovery self-test; new contract tests for stage record, gate→approval, tamper detection. |

## 4. Stage 2 — Requirements (`final.requirements`, `/final-requirements`)

| Field | Specification |
|---|---|
| Purpose | Turn the approved discovery baseline into testable, prioritized, traceable requirements. |
| Inputs | Approved discovery artifact (hash); Project State; existing requirements documents if any. |
| Outputs | `final.requirements-baseline/1`: requirements `[{id: "REQ-F-001"|"REQ-N-001", type, statement, priority, acceptance_criteria[], source: {discovery_decision | assumption}, status: active|deferred|dropped}]`, glossary, out-of-scope, unresolved list; stage record; envelope. |
| Preconditions | Discovery approved and not stale; no upstream invalidation. |
| Postconditions | Every requirement traceable to a discovery decision or recorded assumption; no contradictions; each acceptance criterion testable; scope exclusions explicit. |
| Acceptance criteria | R-A1 traceability 100%; R-A2 no contradictory pairs; R-A3 every requirement has acceptance criteria; R-A4 IDs stable and unique. |
| Evidence | Trace matrix discovery→requirements; contradiction check; ambiguity review. |
| Approvals | A1, A2. |
| Failure/recovery | Missing discovery → blocked; contradiction → return to Discovery or record OPEN; changes after approval → new revision and downstream invalidation. |
| Tests | Schema validation; trace matrix; contradiction fixtures; ID stability; idempotent re-run. |

## 5. Stage 3 — Architecture (`final.architecture`, `/final-architecture`)

| Field | Specification |
|---|---|
| Purpose | Define system structure, components, boundaries, interfaces, technology decisions, quality attributes, security and deployment architecture. |
| Inputs | Approved requirements baseline; repository context; constraints. |
| Outputs | `final.architecture-record/1`: components[], interfaces[], data_flow[], ADRs[] (`{id, title, context, decision, alternatives, consequences, status}`), quality_attributes[], dependency inventory, threat-model seeds, unresolved[]; stage record; envelope. |
| Preconditions | Requirements approved and valid. |
| Postconditions | Every requirement maps to a component or is explicitly deferred; every technology choice has an ADR; no unresolved blocking decision. |
| Acceptance criteria | A-A1 requirement coverage 100% or justified deferrals; A-A2 ADR for every significant choice; A-A3 dependency graph acyclic; A-A4 security/deployment architecture addressed. |
| Evidence | Coverage matrix requirements→components; ADR index; dependency graph validation. |
| Approvals | A1, A2. |
| Failure/recovery | Unresolved blocking decision → stage `partial`, not approved; revision invalidates Design/Planning downstream. |
| Tests | Schema; coverage; DAG check; ADR completeness; cross-reference integrity. |

## 6. Stage 4 — Design (`final.design`, `/final-design`)

| Field | Specification |
|---|---|
| Purpose | Specify UX/UI and detailed technical design: flows, states, data model, API schemas, error/empty/loading states, accessibility, design tokens, module-level design. |
| Inputs | Approved architecture record; requirements baseline. |
| Outputs | `final.design-record/1`: user_flows[], screens/states (including empty/loading/error), interaction rules, design tokens, data model, API contracts (typed examples), accessibility notes, component design; optional design assets referenced by hash; stage record; envelope. |
| Preconditions | Architecture approved and valid. |
| Postconditions | Every user-facing flow has all states; every API has request/response/error examples; data model mapped to requirements; accessibility addressed. |
| Acceptance criteria | DS-A1 flow coverage 100%; DS-A2 no untyped interface; DS-A3 example payloads validate against schemas; DS-A4 accessibility checks listed per surface. |
| Evidence | Flow coverage matrix; schema validation results; accessibility checklist. |
| Approvals | A1, A2. |
| Failure/recovery | Missing architecture → blocked; design conflict with architecture → return to Architecture (reopen), recorded. |
| Tests | Schema; flow coverage; example validation; cross-reference to requirements. |

## 7. Stage 5 — Planning (`final.planning`, `/final-planning`)

| Field | Specification |
|---|---|
| Purpose | Produce an executable implementation plan: milestones, tasks, dependencies, acceptance links, test plan, rollout and risk register. |
| Inputs | Approved design, architecture and requirements. |
| Outputs | `final.plan/1`: milestones[], tasks[] (`{id, title, deps[], requirements[], acceptance[], tests[], risk, estimate, definition_of_done}`), test plan, rollout plan, risk register; stage record; envelope. |
| Preconditions | Design approved and valid. |
| Postconditions | Every requirement maps to ≥1 task and ≥1 test; dependency graph acyclic; every task has a definition of done; no task without acceptance link. |
| Acceptance criteria | P-A1 requirement→task coverage 100%; P-A2 DAG; P-A3 test mapping; P-A4 no orphan task; P-A5 rollout/rollback defined for consequential changes. |
| Evidence | Coverage matrix; DAG validation; test mapping table. |
| Approvals | A1, A2 (plan approval gates Development). |
| Failure/recovery | Coverage gap → stage `partial`; plan revision invalidates no upstream but resets Development readiness. |
| Tests | Schema; coverage; DAG; test mapping; deterministic ordering. |

## 8. Stage 6 — Development (`final.development`, `/final-development`)

| Field | Specification |
|---|---|
| Purpose | Implement the approved plan: code and artifact changes, tests, commits; enforce the pre-read credential gate; record deviations. |
| Inputs | Approved plan, design, architecture, requirements; repository; Project State. |
| Outputs | `final.change-manifest/1` (files changed with before/after hashes), `final.development-record/1` (tasks completed, tests run, deviations, blockers), updated state; envelope. |
| Preconditions | Plan approved; **A3 file-modification approval recorded** for the approved scope; no invalidated upstream artifact. |
| Postconditions | Each completed task has acceptance evidence; tests executed and recorded; deviations recorded as scope changes; manifest matches actual diff; nothing outside approved scope changed. |
| Acceptance criteria | DV-A1 manifest equals actual change set; DV-A2 tests for completed tasks pass or failures recorded; DV-A3 no unapproved file writes; DV-A4 pre-read credential gate executed and its coverage recorded. |
| Evidence | Test outputs, manifest hashes, pre-read gate record, approval references, commit identifiers. |
| Approvals | A3 (file changes), A4 (destructive), A5 (security-sensitive), A1, A2. |
| Failure/recovery | Failing tests → fix loop or `blocked`; partial work → `partial` with task list; interrupted → resume from manifest + state; never silently complete. |
| Tests | Plan tests plus pre-read gate test, manifest accuracy test, scope-enforcement test. |

## 9. Stage 7 — Verification (`final.verification`, `/final-verification`)

| Field | Specification |
|---|---|
| Purpose | Independently verify the change set against requirements and standards: project tests, FinalCode 13-gate audit, gate-criteria shadow, Security Proof/scan, envelope replay, change-set review, acceptance matrix, verdict artifact. |
| Inputs | Development change manifest + record; approved requirements/design/plan; evidence artifacts. |
| Outputs | Verdict artifact (existing bytes, unchanged semantics), `final.verification-report/1` (per-check results, acceptance matrix, limitations), envelope sidecar, stage record. |
| Preconditions | Development outputs complete or explicitly partial with rationale; no stale upstream; **A6 verification-decision approval requirements known** (stage cannot self-approve). |
| Postconditions | Every acceptance criterion has `pass|fail|not-evaluated` with evidence; critical security blocker honored; verdict produced by the unchanged engine; no evidence upgraded. |
| Acceptance criteria | V-A1 acceptance matrix complete; V-A2 verdict artifact byte-preserved; V-A3 security evidence valid or limitation recorded; V-A4 replay/review dispositions recorded; V-A5 FAIL findings routed back with IDs. |
| Evidence | Full test logs, verdict bytes + exit code, security proof class, scanner manifest, replay results, review dispositions, gate shadow results, acceptance matrix. |
| Approvals | A1, A2, **A6** (verification decision approved by governance/owner, never by the verifying run itself). |
| Failure/recovery | FAIL → reopen Development with findings; stale evidence → invalidate and re-run; engine failure → `blocked`; never downgrade/upgrade verdict. |
| Tests | Existing engine self-tests; acceptance-matrix tests; stale-hash/tamper tests; self-approval rejection test. |

## 10. Stage 8 — Delivery (`final.delivery`, `/final-delivery`)

| Field | Specification |
|---|---|
| Purpose | Prepare the release: version synchronization, changelog/release notes, hash-pinned manifest, rollback plan, approval-chain revalidation, delivery report. Execution of deployment remains refused/absent. |
| Inputs | Accepted verification (verdict + matrix), Project State, release metadata, prior manifest for rollback. |
| Outputs | `final.delivery-manifest/1` (artifacts + hashes), rollback plan, release notes, delivery report, final approval record; stage record; envelope. |
| Preconditions | Verification accepted; all approvals active; no blockers; version synchronization validated; **A7 final delivery approval** possible only after the rest. |
| Postconditions | Manifest complete and hash-valid; rollback plan references a prior manifest; every public claim backed; delivery approval recorded; publish remains an owner action outside the stage. |
| Acceptance criteria | DL-A1 manifest hashes verified; DL-A2 approval chain revalidated (stale/missing refuses); DL-A3 version sync across all carriers; DL-A4 no unsupported certification/trust claims; DL-A5 execution refused. |
| Evidence | Manifest, hash verification log, approval revalidation, version-sync report, release-notes source refs. |
| Approvals | A1, A2, **A7** (final delivery), plus A4/A5 if applicable. |
| Failure/recovery | Missing/stale approval → refuse (no manifest); version drift → fail; partial → no delivery approval; rollback plan always present. |
| Tests | Manifest hash verification; approval-chain refusal fixtures; version-sync test; `--execute` refusal test; notes-claims check. |

## 11. Cross-stage rules (PROPOSAL)

1. **No automatic transition.** A stage ends by recommending the next stage; the owner approves the transition (A2).
2. **One writer.** Only the state engine writes Project State; stages submit state-change requests.
3. **Invalidation.** A revision of an approved stage artifact invalidates all downstream artifacts derived from it (recorded in state as `stale`), until each is re-run or explicitly revalidated.
4. **No stage-to-stage imports.** Stages exchange hash-pinned artifacts only.
5. **No self-approval.** A stage run cannot create, validate, or activate its own approvals; governance does.
6. **Evidence or limitation.** Every stage claim maps to evidence or is labeled `not-evaluated`/limitation.
7. **Determinism where claimed.** Engine outputs are deterministic; agent-authored content is versioned as artifacts, not claimed deterministic.
8. **Skip is a recorded decision.** Skipping a stage requires `satisfied` (valid upstream artifact exists) or `not-applicable` (justified and approved), recorded in state.

## 12. Stage readiness against existing functionality (INFERENCE)

| Stage | Existing basis | Readiness gap |
|---|---|---|
| Discovery | Strong: engine, contract, tests | Rename/path migration only; extend for existing-repo grounding |
| Requirements | Partial: discovery spec sections only | New contract, engine, artifact schema, tests |
| Architecture | Partial: discovery sections + 8 ADRs as documentation | New contract/engine; ADR practice exists in docs |
| Design | Weak: gate knowledge only, no artifact | New contract/engine; largest greenfield design |
| Planning | Partial: discovery implementation-plan section | New contract/engine |
| Development | Strong engine basis (`FinalCode` modes, pre-read gate) | New contract, ownership split, manifest schema |
| Verification | Strongest: verdict stack, security proof, replay, review, gate shadow | Ownership consolidation + acceptance matrix |
| Delivery | Moderate: `final_deploy.py`, release manual process | New contract; release-prep automation and approval chain |
