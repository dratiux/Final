# P44 Knowledge Triage — Twelve Core Knowledge Documents

**Status:** COMPLETE (individual decisions)
**Source location in v7:** `skills/final-verification/references/audit-core/<name>.md`
**Decision vocabulary:** `INTEGRATED_REFERENCE` (preserved as an internal reference owned by a named stage) · `SUPERSEDED` (function now implemented by a v7 component) · `RETAINED_HISTORICAL` · `RETIRED_WITH_RATIONALE`.
**Evidence convention:** "no live consumer" = `grep -rl <name> skills specs scripts .github` returns nothing outside the document itself and legacy/historical files (reproduced in this session).

No document is deleted. No internal document is exposed as public product documentation. No new engine was implemented: none of the twelve reveals a missing requirement of the eight-stage contracts; they describe deeper analysis heuristics of the former audit engine whose deterministic parts remain under `skills/final/scripts/engines/`.

---

## 1. api-contract.md

- Original path: `skills/finalcode/core/api-contract.md` → now `skills/final-verification/references/audit-core/api-contract.md` (215 lines).
- Purpose: validates API contracts between client, server and shared types.
- Knowledge: input/output contract, preconditions/postconditions, analysis procedure.
- Dependencies/references: none live (`grep` → none).
- v7 destination/successor: Design stage owns API contract authoring (`design_stage.py` validates method/path/examples/errors); Verification owns acceptance evidence.
- Comparison: Design validates structure and examples; the document describes deeper client/server/shared-type consistency than implemented.
- Missing/duplicated: no v7 requirement is unmet; deeper analysis is unimplemented (not a v7 acceptance criterion).
- Decision: **INTEGRATED_REFERENCE** (Design + Verification) — preserved, indexed, no engine claim.

## 2. cicd-audit.md

- Original path: `skills/finalcode/core/cicd-audit.md` → `audit-core/cicd-audit.md` (304 lines).
- Purpose: reviews CI/CD configuration and deployment workflows.
- Knowledge: audit areas, reference contract, pre/postconditions.
- Dependencies: none live.
- Destination: Verification (CI/CD readiness gate) and Delivery (release pipeline evidence).
- Comparison: v7 Verification checks test evidence and Delivery checks release artifacts; no CI-configuration auditor is implemented.
- Missing/duplicated: not a v7 acceptance requirement; no duplicate implementation.
- Decision: **INTEGRATED_REFERENCE** (Verification/Delivery).

## 3. context-aware-roadmap.md

- Original path: `skills/finalcode/core/context-aware-roadmap.md` → `audit-core/context-aware-roadmap.md` (103 lines).
- Purpose: adapts recommendations and priorities to project type/profile.
- Knowledge: context fields (reason, gain, effort, priority, profile dependency).
- Dependencies: overlaps `roadmap-planner.md` (duplicate concept family).
- Destination: Planning (prioritized plan) with profile context.
- Comparison: `planning_stage.py` validates tasks, dependencies, coverage and risks; it does not compute recommendation scores.
- Missing/duplicated: duplicate of roadmap-planner's prioritization intent.
- Decision: **INTEGRATED_REFERENCE** (Planning); duplication recorded.

## 4. context-documentation.md

- Original path: `skills/finalcode/core/context-documentation.md` → `audit-core/context-documentation.md` (103 lines).
- Purpose: standardizes terminology in context-aware certification reports.
- Knowledge: engineering/repository context, profile, intent, applied rules definitions.
- Dependencies: none live.
- Destination: Design (vocabulary for design records) and Verification report terminology.
- Comparison: v7 stage artifacts use their own schemas; no terminology engine exists.
- Missing/duplicated: partly duplicated by stage contract glossaries.
- Decision: **INTEGRATED_REFERENCE** (Design/Verification).

## 5. context-memory.md

- Original path: `skills/finalcode/core/context-memory.md` → `audit-core/context-memory.md` (142 lines).
- Purpose: stores classifications, profile history, context changes, intent evolution, certification history.
- Knowledge: persistent-context categories.
- Dependencies: overlaps `engineering-memory.md` heavily.
- Destination/successor: **Project State** (`final.project-state/1`) implements persistent project identity, decisions, assumptions, history and impact analysis.
- Comparison: Project State covers decisions/assumptions/history; the document's profile/intent history is not modeled (no profile engine in v7).
- Missing/duplicated: duplicated by engineering-memory; the persistent function is superseded.
- Decision: **SUPERSEDED** by Project State (file preserved as historical reference).

## 6. continuous-risk.md

- Original path: `skills/finalcode/core/continuous-risk.md` → `audit-core/continuous-risk.md` (195 lines).
- Purpose: tracks regression, security, architecture drift, debt and coverage trends.
- Knowledge: trend metrics and reference contract.
- Dependencies: none live.
- Destination: Verification (regression analysis; the verification report records regression checks) and Project State (history for trends).
- Comparison: v7 records evidence per run; trend computation is not implemented.
- Missing/duplicated: no duplicate; trend analysis unimplemented (not required by v7 acceptance).
- Decision: **INTEGRATED_REFERENCE** (Verification).

## 7. correlation-engine.md

- Original path: `skills/finalcode/core/correlation-engine.md` → `audit-core/correlation-engine.md` (336 lines).
- Purpose: correlates findings and detects root causes.
- Knowledge: correlation rules, decision stage.
- Dependencies: none live.
- Destination: Verification (findings analysis before routing).
- Comparison: `validate_findings.py` validates schema; no correlation is implemented.
- Missing/duplicated: unimplemented deeper analysis; not a v7 requirement.
- Decision: **INTEGRATED_REFERENCE** (Verification).

## 8. engineering-memory.md

- Original path: `skills/finalcode/core/engineering-memory.md` → `audit-core/engineering-memory.md` (272 lines).
- Purpose: maintains persistent knowledge about a project (identity, stack, decisions, debt).
- Knowledge: memory categories and lifecycle.
- Dependencies: overlaps `context-memory.md`.
- Destination/successor: **Project State** (identity, decisions, assumptions, constraints, dependencies, evidence references, history).
- Comparison: Project State covers the governed subset; free-form memory is intentionally not persisted.
- Missing/duplicated: duplicate of context-memory.
- Decision: **SUPERSEDED** by Project State.

## 9. learning-engine.md

- Original path: `skills/finalcode/core/learning-engine.md` → `audit-core/learning-engine.md` (133 lines).
- Purpose: learns from historical decisions (successful/failed patterns, repeated mistakes).
- Knowledge: pattern extraction over historical runs.
- Dependencies: none live.
- Destination: none in v7. Organization/adaptive-learning scope was excluded by the owner (O-P32-14).
- Comparison: no v7 component implements learning.
- Missing/duplicated: none; explicitly out of scope.
- Decision: **RETIRED_WITH_RATIONALE** from active scope (file retained as historical reference; no public exposure).

## 10. pr-review.md

- Original path: `skills/finalcode/core/pr-review.md` → `audit-core/pr-review.md` (248 lines).
- Purpose: senior-engineer-style pull-request review (risk, breaking changes, security impact), with a trust boundary.
- Knowledge: review categories, trust boundary.
- Dependencies: read by `engines/tests/test_approval_contract.py` (trust-boundary assertions) — the only live consumer.
- Destination: Verification change-set review (`final_review.py`: deterministic per-file dispositions) plus review evidence in the verification report.
- Comparison: deterministic dispositions implemented; the richer review dimensions are reference-only.
- Missing/duplicated: no duplicate implementation.
- Decision: **INTEGRATED_REFERENCE** (Verification), with its trust-boundary rules retained by test.

## 11. roadmap-planner.md

- Original path: `skills/finalcode/core/roadmap-planner.md` → `audit-core/roadmap-planner.md` (312 lines).
- Purpose: prioritized engineering roadmap (priority/risk/ROI, sprint organization).
- Knowledge: classification and sequencing model.
- Dependencies: overlaps `context-aware-roadmap.md`.
- Destination: Planning (`final.plan/1`: milestones, tasks, dependencies, ordering, risk register).
- Comparison: `planning_stage.py` validates the plan structure and coverage; it does not generate priorities.
- Missing/duplicated: overlap with context-aware-roadmap.
- Decision: **INTEGRATED_REFERENCE** (Planning).

## 12. technical-debt-analyzer.md

- Original path: `skills/finalcode/core/technical-debt-analyzer.md` → `audit-core/technical-debt-analyzer.md` (247 lines).
- Purpose: classifies and prioritizes technical debt.
- Knowledge: debt categories (architecture, security, performance, testing, …).
- Dependencies: referenced by `audit-core/decision-history.md`.
- Destination: Verification (maintainability/debt dimensions of the audit gates; findings classification).
- Comparison: the audit gate set covers maintainability findings; no dedicated debt scorer exists.
- Missing/duplicated: no duplicate.
- Decision: **INTEGRATED_REFERENCE** (Verification).

---

## Summary

| Decision | Count | Documents |
|---|---|---|
| INTEGRATED_REFERENCE | 9 | api-contract, cicd-audit, context-aware-roadmap, context-documentation, continuous-risk, correlation-engine, pr-review, roadmap-planner, technical-debt-analyzer |
| SUPERSEDED | 2 | context-memory, engineering-memory |
| RETIRED_WITH_RATIONALE | 1 | learning-engine |

No document revealed a missing v7 requirement. The only live consumers are one test (pr-review trust boundary) and one reference cross-link (technical-debt-analyzer ← decision-history).

## Internal ownership index

`skills/final-verification/references/README.md` records the same mapping beside the preserved documents so the knowledge stays discoverable internally.
