# P32-G — Functional Mapping: Existing Inventory to Final v7.0.0

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Disposition taxonomy (required):** `1` Absorbed into a stage · `2` Retained internal engine/shared service · `3` Retained cross-cutting governance · `4` Replaced by new canonical implementation · `5` Deprecated after verified migration · `6` Unused/redundant with evidence · `7` Unresolved pending investigation.

## 1. Identity and command mapping

| Existing item | Existing responsibility | Target | Action | Required tests | Evidence |
|---|---|---|---|---|---|
| Final (`skills/final/`) | Parent router, `/final`, workflow state machine, approval gate | `/final` orchestrator over 8 stages | **4** (reimplemented as lifecycle orchestrator; identity retained) | Orchestration contract tests, resume, skip rules, no auto-transition | `skills/final/SKILL.md`, `workflow.py` (330 lines) |
| FinalCode (`skills/finalcode/`) | Discovery stage, requirements/architecture/planning sections, 13-gate engine, verdict | Stages 1–5 + Verification engine | **1** (split across stages) | Stage parity tests; verdict byte-identity | `SKILL.md` (336 lines), 20 scripts |
| FinalHarness (`skills/finalharness/`) | Control evaluation, approval run records | Cross-cutting governance | **3** | Approval-chain tests; no parallel authority | `harness.py` (319), `controls.json` |
| FinalVerify (`skills/finalverify/`) | Envelope replay verification | Verification engine | **2** | Existing self-test + acceptance-matrix integration | `final_verify.py` (321) |
| FinalReview (`skills/finalreview/`) | Change-set dispositions | Verification engine | **2** | Existing self-test + manifest integration | `final_review.py` (184) |
| FinalSecurity (`skills/finalsecurity/`) | Read-only credential scanning; pre-read gate support | Verification engine (used by Development pre-read gate) | **2** | Existing self-test; redaction regression | `final_security.py` (433) |
| FinalDeploy (`skills/finaldeploy/`) | Release preparation, execution refused | Delivery engine | **1** | Existing self-test; approval revalidation; `--execute` refusal | `final_deploy.py` (232) |
| `/final` command | Single entry point | Primary command | **4** | Command surface test across hosts | `.opencode/commands/final.md`, host mirrors, plugin |
| `/finalcode` command | Restricted internal entry | None | **5** (retired after stage parity) | Absence test at release; transitional presence only | `.opencode/commands/finalcode.md`, `hosts/gemini/commands/finalcode.toml` |
| OpenCode plugin (`plugin/`) | Optional registration sugar | Host registration infrastructure; P31 fix adapted | **2** (retained, updated) | `node --test` incl. 8 stage commands; collision/idempotency | `final.js` (97), P31 `94bf329` |
| Multi-host installer (`scripts/install-hosts.py`) | Thin adapters for 5 hosts | Retained | **2** | Existing installer suite extended per host | 637 lines, 5 hosts |
| TCB installer (`scripts/install-trusted.py`) | Protected verdict-stack install | Retained; source paths must follow moved files | **2** (high-risk update) | Installer refusal/digest tests; admin re-install procedure | 210 lines, hard-coded `skills/finalcode/scripts/…` |

## 2. Stage mapping of FinalCode sub-flows

| Existing responsibility | Target stage | Disposition | Notes |
|---|---|---|---|
| Adaptive discovery interview, `final.discovery-spec/1`, completion gate, approval baseline | Discovery (`final.discovery`) | **1** | Contract `final.discovery` retained and extended |
| Requirements sections of the discovery spec (functional/non-functional/acceptance) | Requirements (`final.requirements`) | **1** | New artifact `final.requirements-baseline/1` with traceability |
| Architecture sections, technical decisions, ADR practice (`docs/p20/.../adrs`) | Architecture (`final.architecture`) | **1** | Existing ADR practice becomes the stage's decision record format |
| UX/UI, frontend design knowledge, design-system checklists | Design (`final.design`) | **1** | Weakest existing basis; new engine |
| Implementation-plan section of the discovery spec | Planning (`final.planning`) | **1** | New artifact `final.plan/1` |
| Inspect/Repair/Refactor/Certify modes, pre-read credential gate, code development | Development (`final.development`) | **1** | Mode semantics preserved as internal development modes |
| 13 gates, verdict, health score, findings validation, profiles, policy, report scaffold | Verification (`final.verification`) | **2** (engine) | Verdict bytes preserved |
| Gate Criteria shadow evaluation | Verification | **2** | Stays non-authoritative |
| Security Proof, protected TCB, snapshot scanner | Verification (+ governance for trust class) | **2** | Security semantics unchanged |
| Envelope writer / replay verification | Verification | **2** | |
| Change-set review | Verification | **2** | |
| Release preparation | Delivery (`final.delivery`) | **1** | |

## 3. Contracts and specifications

| Existing contract | Target | Disposition | Migration action |
|---|---|---|---|
| `final.envelope` 1.0 | Shared internal contract | **2** | Unchanged; stage records reference it |
| `final.output-root` Rev10 | Shared internal contract | **2** | Unchanged in v7.0.0 (namespace rename is OPEN, O-P32-01) |
| `final.security-proof` 1 | Verification engine contract | **2** | Path references updated only |
| `final.gate-criteria` 1 | Verification shadow contract | **2** | Unchanged |
| `final.harness` 0.1 | Governance contract | **3** | Extended into approval-record contract |
| `final.verify` / `final.review` / `final.security` 1.0 | Verification engine contracts | **2** | Unchanged |
| `final.deploy` 1.0 | Delivery contract | **1** | Extended with manifest/rollback requirements |
| `final.discovery` 1 | Discovery stage contract | **1** | Extended additively for stage record |
| `specs/final/capabilities/finalcode.md` | Capability-local binding | **5** | Superseded by per-stage local specs; retire after migration |
| `specs/final/registry.json` | Single contract authority | **2** | Extended with `stages` and stage contract entries |
| `specs/final/scripts/validate-specs.py` | Drift validation | **2** | Extended for stage contracts |
| New: stage contracts (requirements, architecture, design, planning, development, verification, delivery) | Stage specifications | New canonical implementation | Add one per stage |
| New: `final.stage-record/1`, `final.project-state/1`, `final.approval/1` | Shared artifacts | New canonical implementation | Add to registry |

## 4. Documentation inventory

| Existing item | Responsibility | Target | Disposition | Evidence |
|---|---|---|---|---|
| `README.md` | Public product narrative | New README (v7) | **4** | 481 lines, seven-capability narrative |
| `CHANGELOG.md` | Public history | New CHANGELOG starting v7.0.0 | **4** | 101 KB, begins "notable changes to FinalCode" |
| `RELEASE.md` | Internal release engineering | Internal, not public narrative | **2** (internal) | 23 KB |
| `SUPPORTED.md`, `SUPPORT.md` | Compatibility/support | Rewritten public support docs | **4** | Framework matrix is FinalCode-era |
| `CONTRIBUTING.md` | Contribution guide | New guide | **4** | Title "Contributing to FinalCode" |
| `SECURITY.md` | Security policy | New policy | **4** | Scope "seven skill definitions", stale versions |
| `CODE_OF_CONDUCT.md` | Community policy | Retained (Contributor Covenant) | **2** | No product identity in body; review contact fields |
| `LICENSE` | Legal | Retained unchanged (MIT, © 2026 Abdullah K.) | **2** | Must not be removed or rewritten |
| `docs/architecture.md` | Engineering overview | Rewritten architecture overview | **4** | 50 lines, ecosystem framing |
| `docs/philosophy.md` | Philosophy | Rewritten or demoted to internal | **4** | "Why FinalCode Exists" |
| `docs/p20-architecture-security-proof/**` (16 files) | Historical architecture/security decisions (incl. ADR-008 unified product) | Internal history | **2** (internal record; excluded from public narrative) | Not deleted; referenced by migration decisions |
| `archive/**` (74 files) | Legacy component documentation | Archive | **6** (historical, not runtime) | No SKILL.md or script references archive as executable input; README:386 calls it archived |
| `skills/finalcode/evals/**` | Eval fixtures and historical runs | Verification tooling | **2** | `iteration-2/` is ignored/local |
| `benchmarks/**` | Regression benchmarks | Verification tooling | **2** | 9 legacy quarantined-unverified + tiny-app pipeline |

## 5. FinalCode knowledge documents (grouped; full lists preserved)

The 52 `skills/finalcode/core/*.md` and 27 `references/*.md` documents are documentation, not executable capability. Disposition is by family; each family lists every member so the mapping is complete (`git ls-files skills/finalcode/core skills/finalcode/references` reproduces it).

| Family | Members | Target | Disposition |
|---|---|---|---|
| Organization intelligence (8) | organization-registry, multi-repository-analysis, engineering-organization-dashboard, organization-roadmap, team-engineering-insights, organization-memory, organization-benchmark, executive-reporting | No implementing script; outside the eight-stage lifecycle | **6** (documentation-only; archive after owner confirms no v7 org-intelligence scope) — OPEN O-P32-14 |
| Decision framework (10) | decision-validation, decision-confidence, tradeoff-registry, decision-explainability, recommendation-roi, engineering-recognition, decision-timeline, decision-engine, decision-outcome, decision-history | Verification decision model | **2** as reference; implemented status per doc **7** (verify each in migration) |
| Policy system (9) | policy-categories, policy-conflict, policy-dashboard, policy-effectiveness, policy-engine, policy-evaluation, policy-profiles, policy-validation, policy-versioning | Verification + governance references | **2** |
| Certification/report engine (13) | certification-engine, certification-profiles, context-aware-health-score, report-engine, production-audit, project-classification-engine, repository-intelligence, repository-intent-detection, adaptive-rule-engine, rule-applicability, rule-registry, architecture-mode, architecture-metrics | Verification references | **2** |
| Remaining core (12) | api-contract, cicd-audit, context-aware-roadmap, context-documentation, context-memory, continuous-risk, correlation-engine, engineering-memory, learning-engine, pr-review, roadmap-planner, technical-debt-analyzer | Mixed: Architecture/Design/Planning/Verification references | **2** by family; individual ownership assigned in P33 (OPEN O-P32-15) |
| Discovery & workflow refs | references/discovery | Discovery stage | **1** |
| Verification refs | references/gates, security-gate, certification-rules, confidence-model, finding-classification, false-positive-reduction, health-score, determinism-contract, explainability, report-format, maturity-model | Verification stage | **2** |
| Development/extension refs | references/configuration, plugins, extension-contract-schema | Development + Architecture stages | **2** |
| Release ref | references/release-engine | Delivery stage | **2** |
| Shared infra ref | references/artifact-policy | Final shared infrastructure | **2** |
| Capability registry ref | references/capabilities-registry | Superseded by stage registry | **4** |
| Examples ref | references/examples | Public examples reset | **4** |
| Language knowledge bases (6) | knowledge-base, -nextjs, -nodejs, -python, -react, -typescript | Development/Verification references | **2** |
| Workflow ref | references/workflows | Orchestration reference | **2** |

## 6. Required functional mapping check (mission §7)

| Function | Accounted for | Target |
|---|---|---|
| Discovery and its existing specification | Yes | Stage 1 |
| Requirements engineering | Yes | Stage 2 |
| Architecture decisions and technical design | Yes | Stage 3 |
| UX/UI and product design | Yes | Stage 4 |
| Planning and execution planning | Yes | Stage 5 |
| Development capabilities associated with FinalCode | Yes | Stage 6 |
| Verification, QA, testing, security analysis, deterministic review, replay | Yes | Stage 7 |
| Delivery and release preparation | Yes | Stage 8 |
| Governance and approval enforcement | Yes | Cross-cutting (Final + governance engine) |

## 7. Capabilities without a valid target (INFERENCE)

- Organization intelligence docs (§5 row 1): no stage owns multi-repository/org analysis in the approved eight-stage lifecycle; no engine implements it. Disposition **6/OPEN** pending owner confirmation.
- Market/plugin ecosystem docs (`skills/finalcode/plugins/marketplace.md`, `references/plugins.md`, `extension-contract-schema.md`): extension mechanism is not a v7 stage; retained as Development/Architecture reference only. No marketplace is claimed.
- Architecture-mode / context-memory / learning-engine docs: no deterministic implementation; must be individually triaged in P33 rather than assumed functional.
- The `finalcode` runtime namespace (output root literal, `$FINALCODE_OUTPUT_DIR`): no v7 identity target unless the owner approves a D-β contract revision (O-P32-01). Retained as an internal compatibility namespace meanwhile.

No capability is dropped silently: every group above has a disposition or an OPEN record.
