# P32-M — Decisions, Recommendations and Open Issues

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Note:** OPEN IDs are shared across the P32 documents to keep cross-references stable; not every number is allocated. Nothing here is an owner approval unless marked APPROVED.

## 1. Confirmed decisions in this blueprint

| ID | Decision | Type |
|---|---|---|
| D-P32-01 | Final is the only product identity; the eight stages are its only user-facing lifecycle surface. | APPROVED (mission) |
| D-P32-02 | Stage names, IDs and commands are exactly those in the approved table (`final.discovery` … `final.delivery`). | APPROVED (mission) |
| D-P32-03 | One stage executes per invocation; no stage transitions automatically; the next stage requires explicit user approval. | APPROVED (mission) |
| D-P32-04 | `specs/final/registry.json` remains the single contract authority and is extended with stage entries; no second registry. | PROPOSAL |
| D-P32-05 | One stage contract per stage at `specs/final/<stage>/1.<stage>.md`, following the existing flat convention. | PROPOSAL |
| D-P32-06 | Every stage run emits `final.stage-record/1`; stage-specific artifacts are referenced by hash. | PROPOSAL |
| D-P32-07 | Project State is a digest-chained, single-writer `final.project-state/1` artifact, external by default. | PROPOSAL |
| D-P32-08 | Governance is separate from stage execution; A1/A2/A3/A4/A5/A7 are owner-only; A6 requires separation of duties. | PROPOSAL |
| D-P32-09 | Deterministic engines are owned by one stage or by Final infrastructure; no stage imports another stage's code. | PROPOSAL |
| D-P32-10 | The P31 fix is not integrated; recommended path is merging it to `main` without a new tag (Option A). | PROPOSAL |
| D-P32-11 | Public documentation is authored from scratch; CHANGELOG begins at 7.0.0; git history and legal notices are preserved. | PROPOSAL |
| D-P32-12 | Introduce `version.json` plus a version-sync validator as the product-version authority. | PROPOSAL |
| D-P32-13 | Keep the D-β output-root contract unchanged for v7.0.0 unless the owner approves a namespace change (O-P32-01). | PROPOSAL pending owner |
| D-P32-14 | All seven legacy capability identities are retired at v7.0.0 after parity verification. | PROPOSAL |
| D-P32-15 | No npm/plugin/marketplace publication is part of v7.0.0 scope. | PROPOSAL |
| D-P32-16 | Host claims are limited to recorded evidence; structural tests never justify a live claim. | APPROVED (mission) + PROPOSAL |

## 2. Evidence-based recommendations (not owner decisions)

| ID | Recommendation | Evidence |
|---|---|---|
| R1 | Merge P31 `94bf329` into `main` before v7 work; adapt it later to the nine-command surface. | Branch is 1 ahead, clean, 13/13 tests (re-run in P32); no tag needed; avoids building v7 plugin work on a known defect. |
| R2 | Change the public output identity (verdict banner) to Final in v7 and re-baseline byte tests. | Current banner `FINALCODE CERTIFICATION REPORT` is user-visible and contradicts the identity reset; keeping it leaks the retired identity. Owner must accept the byte break. |
| R3 | Keep D-β Rev10 namespace (`finalcode`) for v7.0.0. | It is an approved pinned contract; changing it is a breaking path change with no functional benefit, and it is not product presentation. |
| R4 | Generate host command surfaces from the registry. | Four hand-maintained copies already exist for two commands; nine commands would multiply drift. |
| R5 | Keep test suites beside their skill (existing convention), shared fixtures under `tests/fixtures/`. | Consistency with 27 existing self-tests. |
| R6 | Sequence the TCB path migration as its own sub-phase with an admin reinstall procedure. | `scripts/install-trusted.py` hard-codes `skills/finalcode/scripts/...`; a move silently breaks Class 1 trust. |
| R7 | Keep `docs/p20/…` and `archive/` in the repository as internal/historical records but exclude them from public navigation. | Preserves history and decisions without exposing migration history in the product narrative. |

## 3. Open issues and owner decisions

### 3.1 Requiring explicit owner input

| ID | Issue | Why engineering cannot decide | Recommendation |
|---|---|---|---|
| O-P32-01 | Rename the runtime output-root namespace `finalcode` → `final`? | `final.output-root` Rev10 is an approved contract with pinned literals; changing it alters users' artifact locations and the D-β contract. Only the contract owner can authorize. | Keep for v7.0.0 (R3); revisit in a later major. |
| O-P32-02 | P31 delivery: merge now (A), patch release v6.2.2 (B), fold into v7 (C), or nothing (D)? | Release strategy is the owner's. | Option A (R1). |
| O-P32-11 | Are owner-signed approval files acceptable in CI/non-interactive contexts, and with what authenticity? | Security policy and trust model. | Manual owner action only; CI validates, never grants. |
| O-P32-12 | Are FinalHarness controls mandatory evidence for A7 delivery approval? | Product policy. | Required only when a project declares a control profile. |
| O-P32-14 | Is organization/multi-repository intelligence in v7 scope? | Product scope. | Not in v7; archive docs after confirmation. |
| O-P32-18 | Publish the OpenCode plugin to npm? | Owner operation and cost/ownership. | Defer; v7 does not require it. |
| O-P32-19 | Public output identity: change the verdict banner (I-1), keep bytes (I-2), or keep the old string internally (I-3)? | Identity vs compatibility trade-off is a product decision. | I-1 (R2). |
| O-P32-20 | Disposition of the six legacy capability logo assets. | Branding/asset ownership. | Archive them under an internal path; keep Final logos only in public presentation. |
| O-P32-21 | Is `docs/p20/…` (and `RELEASE.md`) kept in the public repo, and how is RELEASE.md rewritten? | Public presentation policy. | Keep p20 unlinked; rewrite RELEASE.md short and internal. |
| O-P32-03 | Does the 23-framework support matrix remain a public promise? | Product support commitment. | Move to internal compatibility reference; public docs state supported hosts honestly. |

### 3.2 Engineering decisions (resolvable in P33 without owner input)

| ID | Issue | Recommendation |
|---|---|---|
| O-P32-04 | Per-stage `--self-test` scripts vs one shared stage-contract harness. | Shared harness + per-stage fixtures. |
| O-P32-05 | One `final` primary agent vs one agent per stage. | One primary agent; stage commands are prompts. |
| O-P32-06 | Where evals/benchmarks live after `finalcode` retires. | Under `final-verification`. |
| O-P32-07 | Update local ignored instruction files (`AI-CONTEXT.md`, `AGENTS.md`) during migration? | Update in the docs phase; never part of the release artifact. |
| O-P32-08 | Exact v6 workflow-state → v7 stage mapping. | Draft in P33 and review with the owner before migration. |
| O-P32-09 | State retention after `closed`. | Retain indefinitely by default. |
| O-P32-10 | Separate approval files vs embedded-only. | Separate files + state index. |
| O-P32-13 | Retention of denied/expired approvals. | Retain indefinitely (audit). |
| O-P32-15 | Per-document ownership of the 12 remaining core docs. | Assign during phase 9 triage. |
| O-P32-16 | Generated host surfaces vs consistency test only. | Generate + `--check` (R4). |
| O-P32-17 | Keep a hidden `/finalcode` alias after v7? | No; remove from user-facing surface. |
| O-P32-23 | `version.json` fields. | Minimal: product, version, schema_version. |
| O-P32-24 | Plugin version with the v7 surface. | Stay independent; bump only on publication decision. |
| O-P32-25 | Test location. | Beside each skill + shared fixtures (R5). |
| O-P32-26 | CI timeout for nine skills. | 20 minutes or a split job. |

## 4. Assumptions recorded

| ID | Assumption | Status |
|---|---|---|
| AS-P32-01 | The owner is the only approver and acts through the conversation. | Open until O-P32-11 is decided |
| AS-P32-02 | The eight stages can reuse the existing envelope contract without changing its 1.0 shape. | PROPOSAL; validate in phase 3 |
| AS-P32-03 | FinalCode's engine behavior can be relocated without changing semantics. | PROPOSAL; parity tests in phase 9 |
| AS-P32-04 | skills.sh installation continues to discover skills by `<skill-id>/SKILL.md`. | FACT from current install model; re-verify at release |
| AS-P32-05 | No other host will be claimed live-tested in v7. | Conservative; owner may run tests later |

## 5. Rejected alternatives

- Rename-only rebrand of the current seven-capability structure (mission prohibits a parallel product identity; the lifecycle must be the organizing structure).
- Keeping FinalCode as the primary skill and adding stage aliases (leaves the old identity user-facing).
- A ninth "Maintenance" stage (mission: maintenance/evolution are continuous activities, not a stage).
- Moving verdict/security engines into stage scripts with cross-stage imports (breaks the artifact-only boundary).
- Storing Project State in the target repository by default (weakens read-only guarantees over untrusted trees).
- Search-and-replace documentation rewrite (mission prohibits; would leak old identity and unsupported claims).
- Releasing v6.2.2 independently before v7 (possible but adds release churn; only if the owner prefers it).
