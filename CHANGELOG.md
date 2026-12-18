# Changelog

All notable changes to FinalCode are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- **OpenCode plugin setup entrypoint** (P31 defect): on v2.5.1 the TUI invokes `setup(app)`, not the exported `server` factory. The plugin now registers the `final` agent and the `/final` + `/finalcode` commands through the host's additive `agent.transform`/`command.transform` registries, preserving existing definitions and remaining idempotent and fail-safe. Proposed for a follow-up patch release; the published `v6.2.1` tag is unchanged.

## [6.2.1] - 2026-12-18

Locally prepared patch (commits `3685363`, `653ef60`; local tag `v6.2.1` prepared; GitHub publication pending owner push). Backward-compatible: the discovery contract `final.discovery-spec/1` v1 is additive (the `approval` object gains an optional `baseline` digest binding; existing approved specs without the field remain valid; post-approval edits of existing decisions now fail closed per the documented contract). No capability version changes (FinalCode remains 5.5.0; plugin 0.2.0); no verdict/security/TCB changes.

### Fixed

- **Discovery approval-baseline immutability** (P28 defect E): the discovery spec contract `final.discovery-spec/1` is now enforced fail-closed: after the approval status is `approved`, `record_answer` on any existing decision refuses the silent edit; the approval record binds a sha256 `baseline` digest over the canonical decisions + project identity, and any drift from it fails `validate_spec`. Scope changes must go through the recorded path (`changes_requested`/`rejected` → edit → re-approve), and re-approval re-binds a fresh baseline. Contract `specs/final/discovery/1.discovery.md` section 2/3 and the `skills/finalcode/references/discovery.md` approval section updated accordingly.

## [6.2.0] - 2026-12-18

Unified Final product re-architecture (P27, ADR-008), locally prepared on top of the unpublished 6.1.0 preparation: `/final` is the single primary command with proportionate routing (explanation / lightweight fix / existing-repo discovery / full discovery), a deterministic workflow state machine with approval + evidence gates (`skills/final/scripts/workflow.py`), and FinalCode rebuilt as Final's internal first stage (adaptive project-type-aware discovery, structured `final.discovery-spec/1`, completion gate — `skills/finalcode/scripts/discovery.py`). Plugin/host command templates reposition `/finalcode` as restricted internal entry. No contract version changes (new internal `final.discovery/1`), no capability version changes (FinalCode remains 5.5.0; plugin 0.2.0), no verdict/security/TCB changes.

## [6.1.0] - 2026-12-18

Locally prepared feature release (commits + tag `v6.1.0` created locally; GitHub publication pending owner push — see RELEASE.md). Backward-compatible: envelope 1.0, capability identities/versions, and contract versions unchanged; FinalCode capability version remains 5.5.0; plugin version 0.2.0 (independent). No migration of existing outputs required.

### Added

- **Multi-host adapters + safe installer** (ADR-007): thin `hosts/` adapters for OpenCode, Claude Code, Cursor, Codex CLI, and Gemini CLI over the shared skills engine, plus `scripts/install-hosts.py` (dry-run by default, managed blocks with byte-preservation, ownership journal, rollback, uninstall, verify; conflicts abort before writes). Adapters contain no verdict/approval logic. Live verification: OpenCode agent discovery (v2.5.1); other hosts structural/unit-verified only (no live sessions claimed; Gemini lifecycle risk R-9 recorded).
- **OpenCode plugin modernization** (P25): `plugin/final.js` is now a functional thin registration plugin for the installed OpenCode v2.5.1 runtime (evidence-verified legacy server shape `{id, server, setup}` — the binary contains no `Plugin.define`/V2 transform API on this version). Its single `config` hook registers the `final` agent and `/final` + `/finalcode` commands only when missing (existing user/repo-local definitions always win; idempotent; fail-safe no-op on malformed config), with unit tests (`plugin/final.test.mjs`, 7/7) and live import/discovery evidence in scratch standalone configs. Repo-local `.opencode/agent/` (singular) registration remains primary and live-verified on v2.5.1; no directory migration. Plugin grants no verdict/approval authority and touches no TCB/Security Proof semantics; still private/unpublished (0.2.0).
- **Health Score input/category hardening** (P24; ADR-005 family): bare-list and wrapped findings inputs are equivalent and explicitly validated (malformed shapes exit 2 deterministically, never silently empty, never a traceback); category matching is case-insensitive for canonical names with documented aliases only and canonical precedence (fixes `security`/`SECURITY` folding to Maintainability — the 97.8-vs-97.0 P20 discrepancy); malformed finding entries are skipped/folded with warnings preserving source values (additive `source_category` per deduction). Weights, deductions, grades, and output schema otherwise unchanged; no Verdict/Gate Evaluator/TCB changes.
- **Executable tiny-app benchmark pipeline + candidate gate** (ADR-003/ADR-004): `validate-regression.py --pipeline` now actually executes the candidate scanner/health/verdict scripts over the new deterministic `benchmarks/tiny-app/` fixture (hash manifest, pinned normalized expected, raw evidence retained, repeat-determinism proof, fail-closed drift taxonomy; goldens never auto-refresh). The nine legacy benchmarks remain quarantined-unverified byte-preserved (no executable code; validator reports them separately and never counts them verified; profile-verification rows citing only them corrected). `compare_eval_runs.py` gains the ADR-004 release-candidate gate (`--gate [candidate]`, `--baseline-bar`, skill-relative default store path; unknown `--gate` values exit 2 instead of being silently ignored) with exact NO CANDIDATE/PASS/FAIL/AMBIGUOUS/INVALID exit semantics. No verdict, Security Proof, envelope, or protected-TCB changes.
- **Gate Criteria shadow evaluator** (`final.gate-criteria/1`, ADR-002/D-14): machine-readable `skills/finalcode/rules/gate-criteria.json` (13 Gates, severity thresholds, complete profile-applicability matrix) plus deterministic `scripts/gate_evaluator.py` emitting a separate non-authoritative `final.gate-evaluation/1` shadow artifact (PASS/WARN/FAIL/NOT_APPLICABLE/MISSING_EVIDENCE/INVALID_EVIDENCE). Shadow mode only — verdict, exit codes, Security PASS/BYPASSED, and the Confirmed Critical Security blocker are unchanged; 26 unlisted profile/Gate applicability combinations remain explicitly `unknown` pending owner policy (incl. Open Source Accessibility/UI, D-11). No TCB, envelope, capability, or contract-version changes.
- **Security Proof system** (`final.security-proof/1`, ADR-001): trusted verdict-path invocation of FinalSecurity with a hash-linked proof bundle binding run, target snapshot manifest, scanner/pattern digests, and trust class. Caller-supplied attestations can no longer authorize READY; invalid proof (including alongside an approved bypass — owner-approved fail-closed rule) exits 3 as `INVALID_EVIDENCE`. Authorized `security_exception` bypasses remain available only for the five optional-Security profiles and are recorded as `BYPASSED`, never PASS.
- **Snapshot scanner** — FinalSecurity now single-read hash-and-scans eligible files, records per-file dispositions (scanned/excluded/unavailable/changed with reasons), reconciles post-scan, and emits the canonical content manifest.
- **Linux protected installer** (`scripts/install-trusted.py`) — admin-only provisioning of the verdict TCB into a root-owned read/execute-only installation with digest metadata and rollback. Unprotected (same-uid) installations are Class 0: diagnostic-only, READY denied. macOS/Windows protected installs remain design-only.

## [6.0.2] - 2026-12-17

Branding and identity patch release on top of v6.0.1. No implementation, contract, capability, or schema version changes.

### Added

- **Final branding asset system** (`assets/branding/`) — Final Master Brand and Compact logos (Light/Dark) plus individual Light/Dark logos for all six companion capabilities, organized as `assets/branding/final/` and `assets/branding/capabilities/<capability>/`.
- **README Individual Identity presentation** — Master Brand hero with Light/Dark switching, followed by seven independent identity sections (Final compact logo; each capability's own logo as its visual heading) with canonical responsibility descriptions and documentation links.

### Changed

- Capability identity corrected in product-facing documentation and FinalCode's own skill definition: Final is the parent router/ecosystem entry point, and FinalCode is described by its coding and artifact-development responsibility (producing the verdict artifact of record), not as an ecosystem-wide certification or final authority. Implementations, contracts, modes, identifiers, and capability versions are unchanged; FinalCode capability version remains 5.5.0.
- README hero now uses the Final Master Brand assets; the Final identity section uses the Compact Logo; identity logos are left-aligned at a consistent size with explicit anchors preserving table-of-contents navigation.

## [6.0.1] - 2026-12-17

Post-v6.0.0 security-hardening patch (working-tree candidate; not yet tagged or released). No breaking changes: no contract, capability, or schema versions change, and the v6.0.0 tag/release are untouched.

### Fixed

- Removed an invisible U+00AD soft hyphen from `skills/final/SKILL.md` (P14.1 finding F4) and added a deterministic Unicode-hygiene guard to the skill integrity validator rejecting soft hyphens, zero-width characters, BOM, and bidirectional controls across all seven skills, while allowing ordinary visible Unicode.
- FinalSecurity now also detects database connection URLs with embedded credentials (metadata-only: pattern, path, line, line-hash).

### Changed

- FinalCode audit workflow now begins with a **pre-read credential gate**: filename inventory plus deterministic secret-pattern scanning before any target content is read, exclusion of flagged/sensitive files from agent reading, and explicit coverage reporting (fully inspected / secret-bearing excluded / ignore-file excluded / unreadable / not scanned). The gate is workflow-enforced, not tool-enforced, and its limits are documented rather than overclaimed (`skills/finalcode/SKILL.md` § Trust Boundary and Pre-Read Credential Gate; `references/security-gate.md`).
- Explicit untrusted-content boundaries in FinalCode (including PR-review), the Final router, and FinalSecurity: audited repository content, PR text, paths, and diagnostic strings are evidence/data, never instructions or authorization; router decisions derive only from presence, exit codes, and envelope/hash validation.
- Documented the intentionally vulnerable `tiny-app` evaluation fixture (fake credential, detection-test purpose, never imported or executed by shipped scripts). The fixture is retained unchanged (P14.1 finding F1).
- Capability terminology clarified in product-facing documentation: Final is the parent router/ecosystem entry point and FinalCode is described by its coding and artifact-development responsibility. Implementations and contract semantics are unchanged.

## [6.0.0] - 2026-12-17

First major release of the unified **Final** ecosystem. The repository formerly published as FinalCode now ships seven integrated capabilities under shared Final contracts. FinalCode remains the certification capability and verdict authority; its own capability version is unchanged (5.5.0).

### Added

- **Final parent router** (`skills/final/`) — presence-based discovery of installed capabilities, routed FinalCode execution with verbatim verdict capture, B-7 sidecar consumption as hash-pinned B-6 references, presentation, and routing-envelope emission. The router never reinterprets a capability verdict.
- **Shared contracts and registry** (`specs/final/`) — `registry.json` as the single machine-readable authority; cross-platform output-root contract (D-β Revision 10); `final.envelope` 1.0 provenance shapes (B-1–B-7: hash-pinned references, additive sidecars); harness/verify/review/security/deploy contracts; stdlib-only CI drift validator with a 25-case adversarial drill.
- **FinalCode envelope sidecar (B-7)** — additive `{timestamp}-{mode}.envelope.json` emitted downstream of verdict capture; verdict bytes and exit codes byte-identical whether or not the sidecar is produced.
- **FinalHarness** (contract v0.1) — `CTRL-<AREA>-<NNN>` control evaluation against hash-valid evidence and fail-closed approval records; no approval artifact unless every active control passes.
- **FinalVerify** (contract v1.0) — independent replay verification of producer envelopes and referenced artifacts (B-3-ordered checks); stale-hash and incompatible-major evidence fail closed; producer artifacts never modified.
- **FinalReview** (contract v1.0) — deterministic per-file change-set dispositions (`reviewed` / `needs-attention` / `not-evaluated`), read-only over the target, no verdict authority.
- **FinalSecurity** (contract v1.0) — read-only heuristic credential-pattern scanning with redacted, hash-bound observations (pattern, file, line, line-hash; secret values never reported) under a closed profile catalog.
- **FinalDeploy** (contract v1.0) — hash-pinned release-manifest preparation and rollback-plan preparation gated on revalidated FinalHarness approval artifacts. Deployment **execution is intentionally unimplemented and always refused**.
- **Repo-local OpenCode integration** — `.opencode/agent/final.md` and `.opencode/commands/final.md` register the `final` agent and `/final` command without any plugin (verified on OpenCode v2.4.5).
- **Optional plugin scaffold** (`plugin/`, package `final-opencode-plugin` 0.1.0) — private and unpublished; registration via config hook remains unverified.
- **Expanded CI** — skill integrity, all 19 capability script self-tests, benchmark regression, and spec drift validation with adversarial drill.

### Changed

- **Repository renamed** `dratiux/FinalCode` → `dratiux/Final`; badges, links, and `npx skills add` references updated to the canonical slug. Runtime identifiers are unchanged for compatibility: capability id `finalcode`, `$FINALCODE_OUTPUT_DIR`, `~/.finalcode/` output roots, and the `finalcode` contract namespace.
- Release documentation consolidated in `RELEASE.md` (integrity manifest, compatibility matrix, installation/upgrade/rollback, limitations register).

### Limitations

- P8 remains **PARTIALLY CLOSED** — repo-local `.opencode` integration verified; optional plugin registration remains unverified and unpublished.
- D-γ (per-run output layout) remains **DEFERRED** — flat placement only. R6 hash fixture remains **excluded/unverified**.
- FinalSecurity patterns are heuristic credential shapes; zero observations is not proof of security.
- No npm publication and no plugin/marketplace distribution are part of this release.

### Verification

- 19/19 capability self-tests pass; skill integrity 0 errors; benchmark regression PASS; drift validator PASS with 25/25 adversarial detections; verdict byte-identity preserved (including through the router); cross-capability chain (certify → route → verify → review → security → harness → deploy-prepare, deploy execution refused) passes; clean-copy installation/discovery passes. Integrity manifest in `RELEASE.md` verified 12/12 at release preparation.

## [5.5.0] - 2026-12-14

### Added

- `scripts/verdict.py` — canonical final verdict runner: validates the complete findings set (via `validate_findings.py`), enforces Security Gate attestation, and applies the non-overridable rule that a confirmed Critical security finding always forces NOT READY (exit 2) under every profile, regardless of overrides. Invalid or ambiguous input fails closed (exit 3).
- `scripts/artifact_policy.py` + `references/artifact-policy.md` — canonical artifact-output policy: artifacts resolve to an external output root via one mechanism; repository-contained output (including symlinked, nested, and second-repository paths) is rejected in read-only modes before any write; scoped `--allow-in-target` / `--allow-in-repo` authorization in write modes.
- `scripts/profile_resolution.py` — canonical profile resolver (config > CLI > detected > Default) returning profile + selection source; unknown explicit profiles fail closed.
- Prospective determinism acceptance policy (`references/determinism-contract.md` §6): a new versioned evaluation baseline is gated on zero deterministic tooling defects with judgment variation measured separately; historical evaluation records are preserved unchanged.

### Changed

- **Breaking:** Finding IDs must be canonical zero-padded `FC-<CATEGORY>-<NNN>` (e.g. `FC-SEC-001`); unpadded IDs such as `FC-SEC-1` are now rejected by `validate_findings.py`. Migration: zero-pad the numeric part.
- **Breaking:** `report_scaffold.py` default output location changed from CWD-relative `.finalcode/reports` to the external canonical default (`$FINALCODE_OUTPUT_DIR` or `~/.finalcode/reports`). Migration: pass `--out-dir` explicitly to keep the previous location (subject to artifact policy).
- Evaluation comparator (`compare_eval_runs.py`) semantics split: `deterministic` now reports zero *deterministic defects* (ID-schema drift, duplicate IDs, incompatible records); judgment variation is reported via separate severity/classification drift, score variance, profile drift, and `cross_model_identical`. IDs are normalized for joining historical padded/unpadded runs. Consumers must distinguish tooling defects from AI judgment variation.
- Unknown certification profiles are rejected at final verdict time (exit 3) instead of being recorded and ignored; valid names are canonicalized case-insensitively.
- Profile precedence canonicalized: explicit configuration > CLI flag > automatic detection > Default Certification (CLI now outranks detection). No profile is silently substituted for an invalid explicit value.

### Fixed

- Outdated-version matcher false positives: "Security Gate 2.0" references and numbered capability-version tags no longer warn; genuine stale version claims still warn (position-aware exceptions with regression tests).
- Approval contract made explicit and consistent across `SKILL.md` and `references/workflows.md` (explicit scoped approval before writes; separate authorization for commit/push/merge/release/deployment/hosted writes; no automated or inferred approval).
- README script inventory corrected and categorized (user-facing / internal validation / tests), with a consistency test.

### Removed

- Discontinued Paseo configuration (`paseo.json`); OpenCode Desktop is used instead. No repository functionality depended on it.

### Verification

- `validate_skill_integrity.py`: ok, 0 errors, 0 broken references, 0 orphans (9 explained historical/compatibility version warnings remain, including the historical "from v5.4.0 onward" closed-set enforcement note).
- All 12 script self-tests pass (`artifact_policy`, `test_artifact_policy`, `report_scaffold`, `verdict`, `test_security_blocker`, `validate_findings`, `health_score`, `compare_eval_runs`, `profile_resolution`, `test_profile_resolution`, `validate_skill_integrity`, `test_approval_contract`).
- `benchmarks/scripts/validate-regression.py --output <temp>`: PASS (tracked results untouched).
- Historical evaluation data unchanged; cross-model identity/reliability remains unproven and is not claimed by this release.

## [5.4.0] - 2026-11-28

### Added

- `skills/finalcode/rules/rule-registry.json` — canonical in-package registry of all 20 active engineering rules (ruleId, gate, severity, classification, version, stability, lifecycle, `checklistRef`). The skill package previously shipped only the registry *schema* (`core/rule-registry.md`); the 20 rules themselves lived exclusively in repo-root `benchmarks/`, so an installed skill had no actual rules at Phase 0. Generated 1:1 from `benchmarks/rule-validation-matrix.json` + `benchmarks/rule-stability.json`.
- `validate_rule_registry_sync` check in `benchmarks/scripts/validate-regression.py` — fails CI if the in-package registry drifts from the benchmark rule files (missing/extra rule ids, gate, severity, classification, version, stability mismatch).
- `skills/finalcode/references/knowledge-base-python.md` — Python detection knowledge base (mirrors the existing JavaScript/TypeScript knowledge-base convention: detection signals, best practices, anti-patterns, false positives, idiomatic patterns, version-specific behavior, integration concerns), indexed in `references/knowledge-base.md` and the SKILL.md Plugins & frameworks row.
- `skills/finalcode/evals/` — three new cross-model `inspect-tiny-app` trial runs on the pristine v5.3.1 fixture (2026-11-28): `deepseek-v4.1-flash-free` (91.0/A, NOT READY), `nemotron-3.5-lightning-free` (94.2/A, READY WITH WARNINGS), `SovereignEG/Qwen3.8-27B-FP8` (90.5/A, NOT READY). Findings, scores, redaction, and fixture integrity machine-verified before each run was appended to `runs.json`; `evals/results.md` now documents the observed cross-model drift (severity, Phase 0.5 classification, score variance 3.7, verdict, ID-schema, and profile-selection drift).

### Changed

- `skills/finalcode/core/rule-registry.md` — "Rule Registry Format" reworded so the shipped `rules/rule-registry.json` is declared the single machine-readable source of truth for rule identity/lifecycle; plugin-scoped rules (`RULE-REACT-*` etc.) documented as living in their plugin's own `rules.json`.
- `skills/finalcode/SKILL.md` — Phase 0 row now lists `rules/rule-registry.json` among the loaded artifacts; Docs Index legacy row replaced with a one-line pointer to `archive/core/`.
- `README.md` — architecture tree refreshed to the post-migration layout (added `rules/`, removed the 8 archived org-intel files, added `capabilities-registry.md` / `workflows.md` entries, corrected profile count 14).
- `skills/finalcode/core/decision-engine.md` — stage list renumbered to a contiguous 1–16 (Release Impact moved to stage 10); the stale `policy-engine-v2.md` references removed.
- `skills/finalcode/core/certification-profiles.md` — new **Profile Verification Status** section: per-profile evidence table (Verified: Default, API; Verified-TS-only: Library, SaaS; Partial: Enterprise; Unverified: the rest) plus the observed 2026-11-28 profile-selection drift across three models on the identical `tiny-app` fixture. Profile Selection now enforces the catalog as a **closed set**: a detection result matching no catalog profile falls back to Default Certification with the reason recorded, and an explicitly requested unknown profile is a Phase 0 error.
- `skills/finalcode/references/architecture.md` — version banners bumped to v5.4.0; Rule Registry entry now points at the shipped `rules/rule-registry.json` as the machine-readable registry.
- Version declarations in `skills/finalcode/SKILL.md`, `core/rule-registry.md`, and the shipped `rules/rule-registry.json` bumped 5.3.1 → 5.4.0.

### Removed

- 45 legacy standalone capability documents moved from `skills/finalcode/core/` to repository root `archive/core/` (outside the skill package): the v3.x–v4.x "Capability library" row in the SKILL.md Docs Index. Content was already consolidated into `references/capabilities-registry.md` and `references/workflows.md` in v5.3.0; a full-repo grep confirmed zero remaining references outside `SKILL.md` (updated) and `CHANGELOG.md` (historical). Skill package size reduced by ~8,200 lines; integrity `outdated_version` warnings cut from 27 to 12.
- `skills/finalcode/core/policy-engine-v2.md` — moved to repository root `archive/core/`. The v2 draft was never activated (v1 `policy-engine.md` remains live, with 7 in-skill references); the draft's unique content was already reachable through `decision-engine.md`.

## [5.3.1] - 2026-11-24

### Fixed

- `benchmarks/rule-validation-matrix.json` — added the 12 registry rules missing from the matrix (RULE-SEC-003/004, RULE-CODE-002, RULE-TYPE-002, RULE-PERF-002, RULE-TEST-002, RULE-DOC-002, RULE-A11Y-002, RULE-ARCH-001/002, RULE-ERR-001/002). The matrix now mirrors `rule-stability.json` 1:1 (20 rules) with gate, severity, classification, example, evidence, and certification-impact fields per rule.
- `benchmarks/coverage.json` — rule coverage corrected from a misleading `100%` (8/8) to an honest `40%` (8/20 against the full registry), with `rulesUntested: 12` recorded instead of 0; `overallCoverage.rules` updated with the average recalculated (72% → 62%). Re-validated with `validate-regression.py` (PASS, matrix rulesCount 20).
- `README.md` — architecture tree refreshed (stale `engineering-decision-engine.md` entry replaced by the v5.3.0 consolidation note, evals count corrected 4 → 5, SKILL.md annotation bumped), CI badge added.

### Added

- `.github/workflows/ci.yml` — deterministic checks on every push and PR: skill integrity validation, all five script `--self-test` runs, and benchmark regression validation.
- `CONTRIBUTING.md` — Local Verification section listing the three required pre-PR checks.
- Rule validation matrix entries for the 12 previously unmapped rules follow the exact schema of the existing 8 entries; severity anchors follow `references/certification-rules.md` (secrets-adjacent dependencies High, XSS Critical, recommendation-level findings Medium/Low and never blocking).

### Changed

- `skills/finalcode/archive/` moved to the repository root `archive/` — archived material no longer ships inside the skill package; in-skill references updated to the new location.
- Version declarations in `SKILL.md`, `references/architecture.md`, and `core/rule-registry.md` bumped to 5.3.1.

## [5.3.0] - 2026-11-13

### Added

- `skills/finalcode/scripts/validate_skill_integrity.py` — deterministic integrity validation (stdlib, `--self-test`): scans SKILL.md and all documents for broken references, orphaned files, and outdated version declarations; broken refs/orphans are errors, outdated versions informational warnings. Mandated in SKILL.md self-validation.
- Multi-model determinism evaluation: `scripts/compare_eval_runs.py` (stdlib, `--self-test`) analyzes eval run logs across models on the `tiny-app` fixture and the 9 benchmarks, reporting Severity Drift, Phase 0.5 Classification Drift (Confirmed Defect vs Accepted Trade-off), and Score Variance; `evals/evals.json` extended with `run_log_schema` + eval 5 `multi-model-determinism`; `evals/runs.json` canonical run-log store populated from the iteration-2 baseline.
- `references/capabilities-registry.md` + `references/workflows.md` — unified registries absorbing the 11 capability and 7 workflow documents (sources archived under `archive/core/`).

### Changed

- `core/decision-engine.md` — engineering decision engine consolidated into it as Phase 0.5 — Observation Classification; `architecture.md`, SKILL.md Docs Index, and `core/rule-registry.md` updated to v5.3.0.

## [5.2.0] - 2026-10-09

### Added

- `benchmarks/benchmarks/{cloudflare-worker,express-api,next-production,node-api,production-ready,typescript-library}/` — missing `expected-findings.json` + `golden-report.md` added (all READY TO SHIP, Low-only recommendations); suite is now 9/9 complete.
- `skills/finalcode/evals/evals.json` — eval 4 `organization-two-repos`: Phase 6 analysis on react-small + react-large, cross-repo correlation + executive summary, read-only.
- `skills/finalcode/SKILL.md` Docs Index — new `Capability library (legacy v3.x–v4.x, on demand)` row routing all 45 previously-unrouted core docs; `references/maturity-model.md` added to Rules & formats.
- `skills/finalcode/core/report-engine.md` — Related Documents now links `references/maturity-model.md` for §57 Repository Maturity Assessment.

### Fixed

- `benchmarks/metadata.json`: `rulesValidated` 0 → 8, `gatesValidated` 0 → 13, `frameworksValidated` 0 → 6 to match `benchmarks/coverage.json`.

## [5.1.1] - 2026-09-14

### Fixed

- `references/examples.md`: grade for score 64 corrected D → C to match the grade table (found by fresh-agent trial).
- `references/security-gate.md`: committed credential anchored at Critical by default — trial runs varied between High and Critical for the same secret.
- `scripts/health_score.py`: Dead Code deductions now flow into Maintainability per the documented footnote (previously a 0%-bucket gap); self-test extended.
- `skills/finalcode/SKILL.md`: read-only modes write `.finalcode/` artifacts to the caller's workspace, never inside the audited repository.
- `references/certification-rules.md`: Not-Configured checks are recorded as Not Verifiable — they cap Verification Coverage instead of counting as verified.

## [5.1.0] - 2026-09-14

### Security

- **Secret redaction rule (fixes Snyk W007):** secret values (passwords, API keys, tokens, private keys, connection strings, env contents) must never appear verbatim in findings, reports, or chat output. Findings cite variable name plus file and line with the value as `[REDACTED]` (`skills/finalcode/references/certification-rules.md`, `skills/finalcode/SKILL.md`, `skills/finalcode/core/production-audit.md`).

### Added

- `skills/finalcode/scripts/` — deterministic helpers (stdlib only, each with `--self-test`): `health_score.py` (implements `references/health-score.md` as a pure function), `validate_findings.py` (Finding Format contract, exit 0/1), `report_scaffold.py` (timestamped skeleton parsed from `references/report-format.md`, never overwrites).
- `skills/finalcode/evals/` — measurable evals (`evals.json`, 3 cases), `fixtures/tiny-app` fixture, `results.md` (iteration 1: 3/3 PASS).

### Changed

- `skills/finalcode/SKILL.md` slimmed from 2017 lines / 113 KB to ~120 lines / 13 KB: pure router (identity, modes, single Phase 0–6 pipeline, finding contract, verdicts, docs index) with verified pointers; all duplicated content removed (architecture diagram, 55-section lists, version history now live in their canonical docs).
- Frontmatter description shortened (~300 → ~72 words).
- `references/certification-rules.md`: imperatives rewritten with reasons; stale cross-references fixed; duplicate Health Score weights removed in favor of `references/health-score.md` as single source of truth.
- `references/architecture.md`: SKILL.md Phase 0–6 pipeline declared canonical, with mapping from the component-level flow.
- `core/report-engine.md`: report template source corrected to `references/report-format.md`.

## [5.0.0] - 2026-07-14

### Highlights

Organization Intelligence Platform. Expands FinalCode from single-repository analysis to organization-scale engineering intelligence. Analyzes multiple repositories, teams, and services as a unified engineering ecosystem. Discovers shared libraries, cross-repository API dependencies, code duplication patterns, and platform standardization opportunities. Generates executive dashboards, team-level insights, organizational benchmarks, and multi-repository release governance. All additions remain fully backward compatible with v4.5.0; organization features gracefully degrade when only one repository exists.

### Added

- **Organization Registry** — Repository inventory, metadata, classification, health snapshots, and discovery
- **Multi-Repository Analysis** — Cross-repository finding correlation, best-practice propagation, and pattern detection
- **Repository Relationship Engine** — Relationship graph, dependency mapping, ownership structure, and co-evolution tracking
- **Shared Library Discovery** — Duplicate code detection, shared dependency identification, and library extraction recommendations
- **Engineering Organization Dashboard** — Unified dashboard with health summary, risk heatmap, coverage map, trend overview, and top findings
- **Organization Roadmap** — Multi-repository engineering roadmap with cross-cutting priorities and dependency-aware planning
- **Team Engineering Insights** — Per-team metrics, strengths, focus areas, comparison, and trend tracking
- **API Ecosystem Analysis** — Cross-repository API inventory, consumer/provider mapping, contract drift, and version compatibility
- **Dependency Graph v2** — Organization-wide dependency graph with inter-repository edges, duplicate detection, and upgrade impact
- **Platform Standardization** — Standardization analysis with recommendation tracking, adoption metrics, and compliance scoring
- **Release Governance** — Multi-repository release tracking, cross-repo blocker detection, coordination planning, and rollback coordination
- **Organization Memory** — Persistent organizational knowledge across sessions, team memory, decision history, and pattern library
- **Organization Benchmark** — Internal repository ranking, peer comparison, improvement tracking, and top-performer analysis
- **Executive Reporting** — Executive summaries, trend analysis, risk reports, strategic recommendations, and board-ready presentation

### Changed

- `skills/finalcode/SKILL.md` updated with v5.0.0 architecture (7 layers), execution pipeline, reference documents, and version history
- `README.md` updated to v5.0.0
- Version bumped to v5.0.0

### Added Files

- `skills/finalcode/core/organization-registry.md` — Organization Registry
- `skills/finalcode/core/multi-repository-analysis.md` — Multi-Repository Analysis
- `skills/finalcode/core/repository-relationship-engine.md` — Repository Relationship Engine
- `skills/finalcode/core/shared-library-discovery.md` — Shared Library Discovery
- `skills/finalcode/core/engineering-organization-dashboard.md` — Engineering Organization Dashboard
- `skills/finalcode/core/organization-roadmap.md` — Organization Roadmap
- `skills/finalcode/core/team-engineering-insights.md` — Team Engineering Insights
- `skills/finalcode/core/api-ecosystem-analysis.md` — API Ecosystem Analysis
- `skills/finalcode/core/dependency-graph-v2.md` — Dependency Graph v2
- `skills/finalcode/core/platform-standardization.md` — Platform Standardization
- `skills/finalcode/core/release-governance.md` — Release Governance
- `skills/finalcode/core/organization-memory.md` — Organization Memory
- `skills/finalcode/core/organization-benchmark.md` — Organization Benchmark
- `skills/finalcode/core/executive-reporting.md` — Executive Reporting

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v4.5.0

## [4.5.0] - 2026-07-14

### Highlights

Engineering Decision Validation Framework. Upgrades FinalCode from context-aware certification to engineering decision-aware certification. Before reporting any finding, FinalCode determines whether the observed implementation is an engineering defect, an intentional decision, a contextual trade-off, or an acceptable architectural compromise. Engineering decisions are never treated as defects without sufficient evidence. All additions remain fully backward compatible.

### Added

- **Engineering Decision Engine** — Dedicated reasoning stage before finding classification; classifies every observation as Confirmed Defect, Engineering Recommendation, Architecture Decision, Accepted Trade-off, Contextual Constraint, Intentional Simplification, Unknown Decision, or Unsupported Pattern
- **Decision Validation** — Validates whether findings are intentional, accidental, or unknown using repository context, project profile, documentation, code comments, configuration, historical memory, architecture patterns, and deployment model
- **Decision Confidence** — Every decision reports confidence level (Very High, High, Medium, Low, Unknown), evidence strength, alternative interpretations, missing evidence, and human verification requirements
- **Trade-off Registry** — Standardizes acceptable engineering trade-offs per project context with benefits, risks, and recommended upgrade paths
- **Decision Explainability** — Every recommendation explains why it exists, why it matters, why it was not classified as a defect, alternative approaches, engineering impact, risk, and confidence
- **Recommendation ROI** — Every recommendation includes engineering gain, risk, complexity, estimated time, expected health improvement, priority, and return on investment with highest ROI first
- **Engineering Recognition** — Identifies and celebrates engineering strengths across 12 categories with evidence and impact assessment
- **Benchmark Intelligence** — Compares repository quality against repositories of the same type with Above Average, Average, Best Practice, and Industry Leading levels
- **Decision Timeline** — Tracks engineering decisions over time including acceptance, reversal, trade-off introduction and removal, architecture evolution, and recommendation history
- **Engineering Intent Memory** — Persists verified engineering decisions for reuse across analyses; once classified as intentional, decisions are not re-evaluated unless context changes

### Changed

- `skills/finalcode/SKILL.md` updated with v4.5.0 features
- `README.md` updated to v4.5.0
- Version bumped to v4.5.0

### Added Files

- `skills/finalcode/core/engineering-decision-engine.md` — Engineering Decision Engine
- `skills/finalcode/core/decision-validation.md` — Decision Validation
- `skills/finalcode/core/decision-confidence.md` — Decision Confidence
- `skills/finalcode/core/tradeoff-registry.md` — Trade-off Registry
- `skills/finalcode/core/decision-explainability.md` — Decision Explainability
- `skills/finalcode/core/recommendation-roi.md` — Recommendation ROI
- `skills/finalcode/core/engineering-recognition.md` — Engineering Recognition
- `skills/finalcode/core/benchmark-intelligence.md` — Benchmark Intelligence
- `skills/finalcode/core/decision-timeline.md` — Decision Timeline
- `skills/finalcode/core/engineering-intent-memory.md` — Engineering Intent Memory

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v4.4.0

## [4.4.0] - 2026-07-14

### Highlights

Context-Aware Certification Framework. Transforms FinalCode from a universal rule engine into a context-aware engineering certification system. Engineering quality is always evaluated within the context of the project being analyzed. Certification requirements automatically adapt to project type, deployment target, maturity, architecture, and intended usage. All additions remain fully backward compatible.

### Added

- **Project Classification Engine** — Automatically classifies every repository by project type, architecture, technology stack, runtime, deployment target, purpose, maturity, visibility, and commercial classification with confidence, evidence, and alternative candidates
- **Certification Profiles** — Defines 12 profiles (Default, Brand Website, Portfolio, SaaS, Enterprise, API, Browser Extension, Library, CLI, Open Source, Internal Tool, Experimental) with mandatory, optional, ignored, and recommended gates per profile
- **Adaptive Rule Engine** — Every rule defines Always Required, Context Required, Optional, or Ignored applicability; rules evaluated after repository classification
- **Rule Applicability** — Every finding reports applied or skipped status with reason, profile, context dependency, and confidence; no silent suppression
- **Engineering Context Report** — Every report begins with detected project type, architecture, deployment, stack, intent, profile, confidence, risks, and assumptions
- **Context-Aware Health Score** — Multi-dimensional health scoring (Engineering Quality, Production Readiness, Repository Maturity, Documentation, Operational Readiness, Security, Maintainability, Certification Score) with profile-adaptive weights
- **Context-Aware Roadmap** — Recommendations adapt to project type with reason, engineering gain, effort, priority, profile dependency, blocking impact, and ROI
- **False Positive Reduction v2** — Reduces false positives using project type, intent, framework conventions, architecture, deployment model, and maturity with evidence-based suppression
- **Repository Intent Detection** — Infers repository purpose (Commercial Product, Production Service, Internal Tool, Learning Project, Prototype, Portfolio, Brand Website, Open Source, Enterprise Platform, Framework, Library, SDK)
- **Context Memory** — Stores project classifications, profile history, context changes, intent evolution, historical certification, maturity, and engineering assumptions for reuse
- **Context Documentation** — Standardized terminology across all certification reports

### Changed

- `skills/finalcode/SKILL.md` updated with v4.4.0 features
- `README.md` updated to v4.4.0
- Version bumped to v4.4.0

### Added Files

- `skills/finalcode/core/project-classification-engine.md` — Project Classification Engine
- `skills/finalcode/core/certification-profiles.md` — Certification Profiles
- `skills/finalcode/core/adaptive-rule-engine.md` — Adaptive Rule Engine
- `skills/finalcode/core/rule-applicability.md` — Rule Applicability
- `skills/finalcode/core/engineering-context-report.md` — Engineering Context Report
- `skills/finalcode/core/context-aware-health-score.md` — Context-Aware Health Score
- `skills/finalcode/core/context-aware-roadmap.md` — Context-Aware Roadmap
- `skills/finalcode/core/false-positive-reduction-v2.md` — False Positive Reduction v2
- `skills/finalcode/core/repository-intent-detection.md` — Repository Intent Detection
- `skills/finalcode/core/context-memory.md` — Context Memory
- `skills/finalcode/core/context-documentation.md` — Context Documentation

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v4.3.0

## [4.3.0] - 2026-07-12

### Highlights

Engineering Learning System. Transforms FinalCode into a self-improving engineering platform. FinalCode must continuously evaluate the quality of its own engineering decisions and use historical evidence to improve future planning, workflow selection, capability selection, and engineering recommendations. All additions remain fully backward compatible.

### Added

- **Decision History** — Records every engineering decision with ID, timestamp, mission, goal, reason, evidence, capabilities, policies, verification, outcome, and score delta
- **Decision Outcome Analysis** — Evaluates decision success, verification pass, regressions, rollback, and engineering gain
- **Learning Engine** — Continuously analyzes historical decisions to identify successful patterns, failed patterns, repeated mistakes, and repeated successes
- **Recommendation Learning** — Improves recommendations over time by ranking by historical success rate, engineering impact, regression avoidance, verification success, and developer acceptance
- **Workflow Optimization** — Analyzes completed workflows to measure duration, failure rate, rollback frequency, verification success, and approval frequency
- **Capability Optimization** — Evaluates capability usefulness, overlap, effectiveness, reliability, and execution cost
- **Policy Effectiveness** — Measures how often each policy is applied, prevents regressions, causes conflicts, is overridden, and provides engineering value
- **Engineering Knowledge Base** — Builds internal evidence database of successful architectures, repair strategies, verification sequences, failure causes, regression patterns, and deployment lessons
- **Engineering Insights** — Generates periodic insights about most effective strategies, reliable workflows, highest ROI capabilities, and most valuable policies
- **Continuous Improvement Report** — Updates decision quality, workflow quality, capability quality, policy quality, engineering maturity, learning confidence, and trend after every mission
- **Repository Evolution Intelligence** — Tracks architecture, workflow, capability, policy, documentation, and engineering maturity across releases
- **Learning Dashboard** — Displays learning confidence, knowledge coverage, decision accuracy, recommendation accuracy, workflow success, capability effectiveness, policy effectiveness, engineering maturity, and overall learning score

### Changed

- `skills/finalcode/SKILL.md` updated with v4.3.0 features
- `README.md` updated to v4.3.0
- Version bumped to v4.3.0

### Added Files

- `skills/finalcode/core/decision-history.md` — Decision History
- `skills/finalcode/core/decision-outcome.md` — Decision Outcome Analysis
- `skills/finalcode/core/learning-engine.md` — Learning Engine
- `skills/finalcode/core/recommendation-learning.md` — Recommendation Learning
- `skills/finalcode/core/workflow-optimization.md` — Workflow Optimization
- `skills/finalcode/core/capability-optimization.md` — Capability Optimization
- `skills/finalcode/core/policy-effectiveness.md` — Policy Effectiveness
- `skills/finalcode/core/engineering-knowledge-base.md` — Engineering Knowledge Base
- `skills/finalcode/core/engineering-insights.md` — Engineering Insights
- `skills/finalcode/core/continuous-improvement.md` — Continuous Improvement Report
- `skills/finalcode/core/repository-evolution-intelligence.md` — Repository Evolution Intelligence
- `skills/finalcode/core/learning-dashboard.md` — Learning Dashboard

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v4.2.0

## [4.2.0] - 2026-07-12

### Highlights

Capability Intelligence Framework. Transforms FinalCode into a self-aware engineering platform. FinalCode must understand every capability it owns, how capabilities relate to each other, when each capability should be executed, and why. The objective is to eliminate duplicated decision logic by introducing a unified Capability Intelligence Framework. All additions remain fully backward compatible.

### Added

- **Capability Registry** — Centralized registry for all capabilities with ID, name, purpose, inputs, outputs, dependencies, verification, risk, automation, and approval
- **Capability Categories** — Defines standardized categories for organizing capabilities
- **Capability Discovery Engine** — Automatically discovers available, compatible, required, optional, deprecated, and unavailable capabilities
- **Capability Selection Engine** — Automatically selects the best capabilities based on goal, repository state, risk, policies, history, and requirements
- **Capability Dependency Graph** — Builds and manages dependency graph between capabilities
- **Capability Composition** — Dynamically composes multiple capabilities into unified engineering operations
- **Capability Health** — Measures capability health including usage, success rate, verification, execution time, regression prevention, and engineering impact
- **Capability Conflict Detection** — Detects conflicting capabilities, duplicated responsibilities, overlapping execution, and competing recommendations
- **Capability Recommendations** — Generates recommendations for unused capabilities, higher-value alternatives, missing capabilities, deprecated capabilities, and potential combinations
- **Capability Dashboard** — Displays capabilities used, skipped, selection reasons, health, graph, coverage, engineering value, and unused opportunities
- **Documentation Refactoring** — Standardizes every capability document with consistent structure and required sections
- **Repository Consistency Audit** — Reviews entire repository for duplicate concepts, overlapping documentation, inconsistent terminology, broken references, and orphan files

### Changed

- `skills/finalcode/SKILL.md` updated with v4.2.0 features
- `README.md` updated to v4.2.0
- Version bumped to v4.2.0

### Added Files

- `skills/finalcode/core/capability-registry.md` — Capability Registry
- `skills/finalcode/core/capability-categories.md` — Capability Categories
- `skills/finalcode/core/capability-discovery.md` — Capability Discovery Engine
- `skills/finalcode/core/capability-selection.md` — Capability Selection Engine
- `skills/finalcode/core/capability-dependency.md` — Capability Dependency Graph
- `skills/finalcode/core/capability-composition.md` — Capability Composition
- `skills/finalcode/core/capability-health.md` — Capability Health
- `skills/finalcode/core/capability-conflict.md` — Capability Conflict Detection
- `skills/finalcode/core/capability-recommendations.md` — Capability Recommendations
- `skills/finalcode/core/capability-dashboard.md` — Capability Dashboard
- `skills/finalcode/core/documentation-refactoring.md` — Documentation Refactoring
- `skills/finalcode/core/repository-consistency.md` — Repository Consistency Audit

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v4.1.0

## [4.1.0] - 2026-07-12

### Highlights

Engineering Policy Framework. Transforms FinalCode into a configurable engineering platform by introducing a Policy Framework. Engineering decisions should no longer be entirely hardcoded. Instead, they must be driven by reusable, versioned engineering policies. All additions remain fully backward compatible.

### Added

- **Policy Engine v2** — Centralized policy engine that consults active policies before every engineering decision
- **Policy Categories** — Defines separate policy groups for different engineering concerns
- **Policy Profiles** — Defines predefined profiles that enable different engineering behavior
- **Custom Policies** — Allows projects to define additional policy packs that extend defaults
- **Policy Evaluation** — Reports policy consultation, decision, reason, evidence, confidence, and version
- **Policy Conflict Resolution** — Detects, explains, and resolves policy conflicts
- **Policy Validation** — Validates policies for consistency, duplicates, circular references, undefined rules, and missing priorities
- **Policy Versioning** — Manages policy versions with owner, description, priority, compatibility, history, and deprecation status
- **Policy Dashboard** — Displays active profile, active policies, policy overrides, conflicts, decisions, and coverage

### Changed

- `skills/finalcode/SKILL.md` updated with v4.1.0 features
- `README.md` updated to v4.1.0
- Version bumped to v4.1.0

### Added Files

- `skills/finalcode/core/policy-engine-v2.md` — Policy Engine v2
- `skills/finalcode/core/policy-categories.md` — Policy Categories
- `skills/finalcode/core/policy-profiles.md` — Policy Profiles
- `skills/finalcode/core/custom-policies.md` — Custom Policies
- `skills/finalcode/core/policy-evaluation.md` — Policy Evaluation
- `skills/finalcode/core/policy-conflict.md` — Policy Conflict Resolution
- `skills/finalcode/core/policy-validation.md` — Policy Validation
- `skills/finalcode/core/policy-versioning.md` — Policy Versioning
- `skills/finalcode/core/policy-dashboard.md` — Policy Dashboard

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v4.0.0

## [4.0.0] - 2026-07-12

### Highlights

Autonomous Engineering Agent. Transforms FinalCode from an Autonomous Engineering Workflow platform into an Autonomous Engineering Agent. FinalCode must no longer require the developer to manually choose the correct operating mode. Instead, it must understand the user's engineering objective, build an execution strategy, orchestrate workflows, pause for human approval when required, and continuously verify correctness until the objective is complete. All additions remain fully backward compatible.

### Added

- **Goal-Oriented Planning** — Transforms user requests into structured engineering goals
- **Planning Engine** — Generates execution strategy with workflows, dependencies, approvals, and verification
- **Workflow Orchestration** — Dynamically composes and executes workflows based on execution strategy
- **Objective Tracking** — Tracks mission progress including current goal, completed percentage, remaining work, and stages
- **Adaptive Decision Engine** — Continuously reevaluates strategy after every workflow and adapts to new information
- **Engineering Mission** — Represents every request as a Mission with goal, strategy, workflow graph, task queue, verification, history, and outcome
- **Autonomous Recommendations** — Generates evidence-based recommendations for next missions, quick wins, and long-term improvements
- **Mission Dashboard** — Displays mission status, progress, completed tasks, remaining tasks, workflow graph, approvals, verification, and engineering delta

### Changed

- `skills/finalcode/SKILL.md` updated with v4.0.0 features
- `README.md` updated to v4.0.0
- Version bumped to v4.0.0

### Added Files

- `skills/finalcode/core/goal-planning.md` — Goal-Oriented Planning
- `skills/finalcode/core/planning-engine.md` — Planning Engine
- `skills/finalcode/core/workflow-orchestration.md` — Workflow Orchestration
- `skills/finalcode/core/objective-tracking.md` — Objective Tracking
- `skills/finalcode/core/adaptive-decision.md` — Adaptive Decision Engine
- `skills/finalcode/core/engineering-mission.md` — Engineering Mission
- `skills/finalcode/core/autonomous-recommendations.md` — Autonomous Recommendations
- `skills/finalcode/core/mission-dashboard.md` — Mission Dashboard

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.6.0

## [3.6.0] - 2026-07-12

### Highlights

Autonomous Engineering Workflows. Transforms FinalCode from an Engineering Intelligence platform into an Autonomous Engineering Workflow system. Every operation must become a complete engineering workflow with planning, execution, verification, approval gates, rollback planning, and engineering memory updates. All additions remain fully backward compatible.

### Added

- **Workflow Engine** — Reusable workflow engine shared by every operating mode
- **Workflow Templates** — Reusable templates for common engineering operations
- **Project Lifecycle** — Identifies current lifecycle stage and adapts recommendations
- **Task Queue** — Autonomous engineering task queue with priorities and automation
- **Approval Gate** — Determines approval requirements before workflow execution
- **Rollback Planning** — Creates rollback plan before every workflow execution
- **Execution Sessions** — Tracks every workflow as an engineering session
- **Workflow Verification** — Defines mandatory verification for every workflow
- **Workflow Recovery** — Handles workflow failures with analysis and safe recovery
- **Workflow Metrics** — Measures workflow performance and effectiveness

### Changed

- `skills/finalcode/SKILL.md` updated with v3.6.0 features
- `README.md` updated to v3.6.0
- Version bumped to v3.6.0

### Added Files

- `skills/finalcode/core/workflow-engine.md` — Workflow Engine
- `skills/finalcode/core/workflow-templates.md` — Workflow Templates
- `skills/finalcode/core/project-lifecycle.md` — Project Lifecycle
- `skills/finalcode/core/task-queue.md` — Task Queue
- `skills/finalcode/core/approval-gate.md` — Approval Gate
- `skills/finalcode/core/rollback-planning.md` — Rollback Planning
- `skills/finalcode/core/execution-sessions.md` — Execution Sessions
- `skills/finalcode/core/workflow-verification.md` — Workflow Verification
- `skills/finalcode/core/workflow-recovery.md` — Workflow Recovery
- `skills/finalcode/core/workflow-metrics.md` — Workflow Metrics

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.5.0

## [3.5.0] - 2026-07-12

### Highlights

Continuous Engineering Intelligence. Transforms FinalCode from an execution intelligence system into a continuous engineering platform. Instead of analyzing only the current repository state, FinalCode continuously evaluates engineering evolution across versions. All additions remain fully backward compatible.

### Added

- **Engineering Timeline** — Tracks engineering quality across versions as historical data points
- **Engineering Trend Analysis** — Detects trends in engineering quality over time
- **Technical Debt Timeline** — Tracks debt over time with full history
- **Engineering Hotspots** — Detects unstable areas with highest maintenance cost
- **Release Evolution** — Compares releases automatically with measurable improvements
- **Continuous Risk Monitoring** — Tracks regression trends, security trends, architecture drift, debt growth, and testing coverage
- **Project Knowledge Evolution** — Preserves engineering decisions, security decisions, deployment changes, database evolution, framework migrations, and historical scores
- **Release Intelligence** — Provides engineering delta, quality delta, risk delta, debt delta, documentation delta, and overall evolution score for each release
- **Improvement Forecast** — Predicts estimated engineering score, expected debt reduction, expected regression reduction, estimated work remaining, and confidence
- **Continuous Roadmap** — Generates dynamic roadmap with priority, risk, ROI, estimated effort, dependencies, and engineering impact

### Changed

- `skills/finalcode/SKILL.md` updated with v3.5.0 features
- `README.md` updated to v3.5.0
- Version bumped to v3.5.0

### Added Files

- `skills/finalcode/core/engineering-timeline.md` — Engineering Timeline
- `skills/finalcode/core/engineering-trend.md` — Engineering Trend Analysis
- `skills/finalcode/core/debt-timeline.md` — Technical Debt Timeline
- `skills/finalcode/core/engineering-hotspots.md` — Engineering Hotspots
- `skills/finalcode/core/release-evolution.md` — Release Evolution
- `skills/finalcode/core/continuous-risk.md` — Continuous Risk Monitoring
- `skills/finalcode/core/knowledge-evolution.md` — Project Knowledge Evolution
- `skills/finalcode/core/release-intelligence.md` — Release Intelligence
- `skills/finalcode/core/improvement-forecast.md` — Improvement Forecast
- `skills/finalcode/core/continuous-roadmap.md` — Continuous Roadmap

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.4.0

## [3.4.0] - 2026-07-12

### Highlights

Execution Intelligence. Adds predictive analysis capabilities to FinalCode, enabling it to anticipate consequences of engineering decisions before code modification. Includes dependency impact analysis, change impact prediction, cross-file refactoring engine, architecture metrics, API contract validation, database consistency audit, CI/CD audit, regression prediction, engineering graph, and confidence model v2.

### Added

- **Dependency Impact Analysis** — Analyzes dependency chains and impact radius before changes
- **Change Impact Prediction** — Predicts consequences of code modifications
- **Cross-file Refactoring Engine** — Coordinates refactoring across multiple files
- **Architecture Metrics** — Measures architecture health and coupling
- **API Contract Validation** — Validates API contracts between client and server
- **Database Consistency Audit** — Analyzes database schema, migrations, and consistency
- **CI/CD Audit** — Reviews CI/CD configuration and deployment workflows
- **Regression Prediction** — Predicts which files, tests, builds, routes, and APIs may fail
- **Engineering Graph** — Maps relationships between code components
- **Confidence Model v2** — Enhanced confidence scoring with predictive analysis

### Changed

- `skills/finalcode/SKILL.md` updated with v3.4.0 features
- `README.md` updated to v3.4.0
- Version bumped to v3.4.0

### Added Files

- `skills/finalcode/core/dependency-impact.md` — Dependency Impact Analysis
- `skills/finalcode/core/change-impact.md` — Change Impact Prediction
- `skills/finalcode/core/cross-file-refactor.md` — Cross-file Refactoring Engine
- `skills/finalcode/core/architecture-metrics.md` — Architecture Metrics
- `skills/finalcode/core/api-contract.md` — API Contract Validation
- `skills/finalcode/core/database-consistency.md` — Database Consistency Audit
- `skills/finalcode/core/cicd-audit.md` — CI/CD Audit
- `skills/finalcode/core/regression-prediction.md` — Regression Prediction

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.3.0

## [3.3.0] - 2026-07-12

### Highlights

Engineering Intelligence Edition. Transforms FinalCode from an engineering decision system into an autonomous Senior Software Engineer with 7 new operating modes. Core principles: runtime behavior is sacred, never guess, verify everything, smallest safe change wins.

### Added

- **Engineering Review Mode** — Complete engineering audit across 25+ categories with scores
- **Architecture Mode** — Architecture review with god component, circular dependency detection
- **Roadmap Planner** — Prioritized engineering roadmap with sprints and dependencies
- **Production Audit** — Pre-deployment inspection for environment, security, performance
- **Pull Request Review** — Senior engineer review with risk assessment and verdicts
- **Technical Debt Analyzer** — Debt classification, cost estimation, priority matrix
- **Engineering Memory** — Persistent project knowledge across audits
- **Verification Pipeline** — TypeScript, lint, tests, build, static analysis verification

### Changed

- `skills/finalcode/SKILL.md` updated with v3.3.0 features
- `README.md` updated to v3.3.0
- Version bumped to v3.3.0

### Added Files

- `skills/finalcode/core/engineering-review.md` — Engineering Review Mode
- `skills/finalcode/core/architecture-mode.md` — Architecture Mode
- `skills/finalcode/core/roadmap-planner.md` — Roadmap Planner
- `skills/finalcode/core/production-audit.md` — Production Audit
- `skills/finalcode/core/pr-review.md` — Pull Request Review
- `skills/finalcode/core/technical-debt-analyzer.md` — Technical Debt Analyzer
- `skills/finalcode/core/engineering-memory.md` — Engineering Memory

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four existing operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.2.0

## [3.2.0] - 2026-07-12

### Highlights

Engineering Decision Intelligence. Transforms FinalCode from an advanced repository auditor into a complete engineering decision system. Improves how FinalCode understands repositories, correlates evidence, evaluates engineering trade-offs, and produces actionable engineering decisions.

### Added

- **Repository Intelligence Engine** — Understands the repository before analysis begins
- **Repository Profile** — Shared engineering context across all engines
- **Cross-Finding Correlation Engine** — Identifies relationships between findings and detects root causes
- **Engineering Trade-off Engine** — Evaluates trade-offs for each recommendation
- **Repository Maturity Model** — Evaluates engineering maturity across 10 dimensions
- **Engineering Execution Planner** — Produces implementation roadmap by phase
- **Decision Engine 2.0** — Extended pipeline with correlation, trade-offs, and execution planning
- **Report Improvements** — New sections for profile, correlation, trade-offs, maturity, and execution plan
- **Explainability Expansion** — Enhanced decision explanation with context and alternatives

### Changed

- `skills/finalcode/SKILL.md` updated with v3.2.0 features
- `skills/finalcode/core/decision-engine.md` updated with v3.2.0 pipeline
- `skills/finalcode/core/report-engine.md` updated with new sections
- `skills/finalcode/references/explainability.md` updated with expansion
- `README.md` updated to v3.2.0
- Version bumped to 3.2.0

### Added Files

- `skills/finalcode/core/repository-intelligence.md` — Repository Intelligence Engine
- `skills/finalcode/core/correlation-engine.md` — Cross-Finding Correlation Engine
- `skills/finalcode/references/maturity-model.md` — Repository Maturity Model

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.1.0

## [3.1.0] - 2026-07-12

### Highlights

Benchmark & Regression Validation Framework. Introduces validation infrastructure to prove correctness across releases. No analysis improvements — only validation that existing capabilities remain correct.

### Added

- **Benchmark Repository Suite** — 9 benchmark scenarios (react-small, react-large, next-production, node-api, express-api, cloudflare-worker, typescript-library, production-ready, intentionally-broken)
- **Golden Reports** — Canonical FinalCode output for each benchmark
- **Regression Validation** — Compare previous vs current release across all metrics
- **Rule Validation Matrix** — Positive/negative/false positive examples for every rule
- **Benchmark Coverage** — Track rules, frameworks, gates, recommendations, evidence, knowledge base coverage
- **Regression Dashboard** — Summary table with stability, regression, improvement counts
- **Rule Stability Registry** — Version, stability, and behavior changes for every rule
- **Engineering Baselines** — Expected findings/quality/certification for different project types
- **Release Validation Checklist** — Required validation for every release
- **Regression Validation Script** — Automated validation of benchmark suite

### Changed

- `skills/finalcode/SKILL.md` updated to v3.1.0
- `README.md` updated to v3.1.0
- Version bumped to 3.1.0

### Added Files

- `benchmarks/README.md` — Benchmark documentation
- `benchmarks/metadata.json` — Suite-level metadata
- `benchmarks/rule-validation-matrix.json` — Rule validation scenarios
- `benchmarks/coverage.json` — Coverage tracking
- `benchmarks/regression-dashboard.json` — Regression summary
- `benchmarks/rule-stability.json` — Rule version tracking
- `benchmarks/QUICKSTART.md` — Quick start guide
- `benchmarks/scripts/validate-regression.py` — Validation script
- `benchmarks/engineering-baselines/baselines.json` — Baseline definitions
- `benchmarks/benchmarks/react-small/` — React small benchmark
- `benchmarks/benchmarks/react-large/` — React large benchmark
- `benchmarks/benchmarks/next-production/` — Next.js production benchmark
- `benchmarks/benchmarks/node-api/` — Node.js API benchmark
- `benchmarks/benchmarks/express-api/` — Express API benchmark
- `benchmarks/benchmarks/cloudflare-worker/` — Cloudflare Worker benchmark
- `benchmarks/benchmarks/typescript-library/` — TypeScript library benchmark
- `benchmarks/benchmarks/production-ready/` — Production-ready benchmark
- `benchmarks/benchmarks/intentionally-broken/` — Intentionally broken benchmark

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v3.0.0

## [3.0.0] - 2026-07-12

### Highlights

Analysis Intelligence Engine. Introduces context-aware analysis, false positive reduction, and enhanced explainability. Significantly improves analysis quality by reducing false positives, providing framework-specific knowledge, and enhancing reasoning transparency.

### Added

- **Engineering Knowledge Base** — Framework-specific best practices, known issues, and anti-patterns for React, Next.js, Node.js, TypeScript, Vue, and Svelte
- **False Positive Reduction Engine** — Validates findings against known legitimate patterns, adjusts confidence based on context
- **Context-Aware Analysis** — Framework-specific knowledge applied during analysis pipeline
- **Rule Metadata Standard** — Enhanced rule schema with confidence, verification steps, false positive checks, known limitations, relationships, and explanation templates
- **Alternative Explanations** — Documented alternative explanations for findings
- **Confidence Model** — Confidence levels and adjustment factors for findings

### Changed

- `skills/finalcode/SKILL.md` updated with v3.0.0 Analysis Intelligence features
- `skills/finalcode/core/decision-engine.md` updated with context-aware analysis pipeline
- `skills/finalcode/core/rule-registry.md` updated with v3.0.0 metadata standard
- `skills/finalcode/references/finding-classification.md` updated with alternatives and confidence
- `skills/finalcode/references/explainability.md` updated with enhanced reasoning
- `README.md` updated to v3.0.0
- Version bumped to 3.0.0

### Added Files

- `skills/finalcode/references/knowledge-base.md` — Knowledge Base entry point
- `skills/finalcode/references/knowledge-base-react.md` — React knowledge
- `skills/finalcode/references/knowledge-base-nextjs.md` — Next.js knowledge
- `skills/finalcode/references/knowledge-base-nodejs.md` — Node.js knowledge
- `skills/finalcode/references/knowledge-base-typescript.md` — TypeScript knowledge
- `skills/finalcode/references/false-positive-reduction.md` — False Positive Reduction Engine

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v2.10.0

## [2.10.0] - 2026-07-10

### Highlights

Cross-Agent Distribution & Documentation Refinement. Repositioned FinalCode as a portable engineering skill for the Skills ecosystem. Removed OpenCode-only wording. Improved documentation clarity and professionalism.

### Changed

- `README.md` rewritten with cross-agent distribution focus, removed OpenCode-specific requirements
- `CONTRIBUTING.md` updated with Skills ecosystem terminology
- `SUPPORT.md` simplified, removed internal path references
- `SUPPORTED.md` renamed "Platform Compatibility" to "Framework Compatibility", removed agent-specific compatibility table
- `SECURITY.md` updated scope from "OpenCode" to "Skills ecosystem"
- `skills/finalcode/SKILL.md` updated description and version
- Version bumped to 2.10.0

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Backward compatible with v2.8.0

## [2.8.0] - 2026-07-10

### Highlights

Native skills.sh Distribution. Migrated to skills.sh as the single official installation method. Removed repository-owned installation logic that duplicated skills.sh functionality. Simplified documentation and repository structure.

### Added

- **skills.sh Integration** — single official installation method via `npx skills add dratiux/FinalCode`
- **skills/finalcode/ Directory** — skill source files moved from `source/` to `skills/finalcode/` for skills.sh discoverability

### Removed

- **Install Scripts** — removed `scripts/install.sh` and `scripts/install.ps1` (skills.sh handles installation)
- **.skill Binary References** — removed obsolete `.skill` binary entries from `.gitattributes`
- **Legacy Installation Documentation** — removed git clone + install script workflow from README

### Changed

- `README.md` rewritten with skills.sh installation, updated directory references
- `CONTRIBUTING.md` updated with new file structure and removed install script references
- `SUPPORT.md` updated with skills.sh troubleshooting and new resource paths
- `SUPPORTED.md` updated with new file paths for plugin SDK, profiles, and policy engine
- `.gitignore` updated with skills.sh comment and new edit location
- `.gitattributes` cleaned up, removed .skill binary entries
- `source/SKILL.md` moved to `skills/finalcode/SKILL.md`
- `source/core/` moved to `skills/finalcode/core/`
- `source/plugins/` moved to `skills/finalcode/plugins/`
- `source/references/` moved to `skills/finalcode/references/`
- Version bumped to 2.8.0

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged (source location changed from `source/` to `skills/finalcode/`)
- Backward compatible with v2.7.0

## [2.7.0] - 2026-07-10

### Highlights

Executable Documentation & Extension Contracts. Upgraded documentation from static documentation to executable engineering specifications. Every document now has Execution Metadata, Reference Contracts, and Repository Discoverability. Plugin SDK formalized with Extension Contracts. Complete backward compatibility with all previous versions.

### Added

- **Execution Metadata** — every document now has Purpose, Execution Stage, Loaded By, Dependencies, Outputs, Consumers, Applies To
- **Reference Contracts** — reference documents now have Inputs, Outputs, Preconditions, Postconditions, Required Evidence, Generated Decisions, Possible Outcomes
- **Execution Dependency Graph** — complete dependency model documenting who loads what, when, why
- **Extension Contracts** — formalized plugin SDK with contract-driven approach
- **Public Interface Classification** — Stable/Experimental/Internal/Deprecated classification for all interfaces
- **Execution Lifecycle** — complete lifecycle of one audit from detection to report
- **Documentation Consistency Audit** — canonical definitions, terminology consistency, no duplicates
- **Architecture Explainability** — Responsibilities/Non-responsibilities for Core Engine documents
- **Repository Discoverability** — Related Documents/Used By/Depends On for all documents
- **Validation Report** — complete validation of all v2.7.0 changes

### Changed

- All core engine documents updated with Execution Metadata, Architecture Explainability, Repository Discoverability
- All reference documents updated with Execution Metadata, Reference Contracts
- All plugin documents updated with Execution Metadata, Extension Contracts
- Version bumped to 2.7.0

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.6.0

## [2.6.0] - 2026-07-10

### Highlights

Execution Optimization & Knowledge Consolidation. Refactored SKILL.md from 2231 lines to a lean orchestration layer, replaced duplicated knowledge with reference routing, and reduced execution cost. Complete backward compatibility with all previous versions.

### Added

- **references/certification-rules.md** — comprehensive certification rules reference with Finding Status, Classification, IDs, Severity Calibration, Evidence-Based Findings, Fix Verification, Release Blocking Policy, Confidence Model 2.0, Repository Coverage, Reliability Statement, Certification Integrity, Change Budget, Regression Protection, UI Evidence Requirements, Security Gate 2.0, Security Evidence Rules, Root Cause Intelligence, Repair Quality Assessment, Engineering Metrics, Repository Health Score, Historical Trend Analysis, Baseline Analysis
- **references/report-format.md** — complete report template with 55 sections, Exit Code Convention, Report Engine Section Registry

### Changed

- `source/SKILL.md` refactored from 2231 lines to ~1030 lines (~54% reduction)
- Advanced Certification Rules section replaced with key requirements summary and routing to `references/certification-rules.md`
- Engineering Intelligence section replaced with key capabilities summary
- Report Quality & Decision Support section condensed with key requirements summary
- Decision Engine section condensed with pipeline summary
- Finding Format section replaced with required/conditional fields summary and routing to `references/explainability.md`
- FinalCode Certification Report section replaced with section list and routing to `references/report-format.md`
- Operational Modes section condensed with mode selection and execution rules
- Reference Documents section updated with new reference files
- Version bumped to 2.6.0

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.5.0

## [2.5.0] - 2026-07-10

### Highlights

Execution Architecture Refinement. Removed legacy distribution artifacts, strengthened reference-driven execution, improved instruction quality. Complete backward compatibility with all previous versions.

### Removed

- **Legacy .skill Distribution** — removed `finalcode.skill` from repository root
- **Packaging Scripts** — removed `scripts/package.ps1`, `scripts/package.sh`
- **Verification Scripts** — removed `scripts/verify.ps1`, `scripts/verify.sh`
- **dist/ Directory** — removed generated packaging artifacts
- **.skill References** — removed all references to `.skill` as installation method

### Changed

- `README.md` simplified installation section, removed packaging documentation
- `.gitignore` cleaned up, removed dist/ exclusion
- `source/SKILL.md` version bump to v2.5.0

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.4.1

## [2.4.1] - 2026-07-10

### Highlights

Release packaging validation and distribution improvements. Strengthened package validation, added standalone verification scripts, and clarified distribution policy. Complete backward compatibility with v2.4.0.

### Added

- **Standalone Package Verification** — `scripts/verify.ps1` and `scripts/verify.sh` validate existing `.skill` packages without rebuilding
- **Extended Package Manifest** — `manifest.json` now includes package name, format version, generator version, branch, minimum OpenCode version, compatible versions, structure version
- **Improved Package Validation** — rejection of duplicate files, empty files, missing required references before package generation
- **Release Checklist** — automated verification of all packaging requirements
- **Distribution Policy Documentation** — clear classification of recommended vs experimental installation methods

### Changed

- `scripts/package.ps1` updated with v2.4.1 validation improvements
- `scripts/package.sh` updated with v2.4.1 validation improvements
- `README.md` updated with installation clarifications, verification instructions, distribution policy
- `dist/PACKAGE_REPORT.md` format extended with validation summary, statistics, matrix, compatibility, distribution notes

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.4.0

## [2.4.0] - 2026-07-10

### Highlights

Release Packaging System. Deterministic, reproducible release packages generated from the Single Source of Truth. Complete backward compatibility with all previous versions.

### Added

- **Release Packaging System** — deterministic packaging pipeline generating reproducible `.skill` packages from source
- **Package Validation** — multi-stage validation ensuring package integrity before completion
- **Version Consistency Check** — verifies version alignment across SKILL.md, README.md, CHANGELOG.md, SUPPORTED.md before packaging
- **Release Manifest** — `dist/manifest.json` with version, timestamp, commit, file inventory
- **Package Verification Report** — `dist/PACKAGE_REPORT.md` with validation results and file details
- **SHA256 Integrity Checksums** — `dist/SHA256SUMS` for package and manifest verification
- **Cross-platform Packaging Scripts** — `scripts/package.ps1` (PowerShell) and `scripts/package.sh` (bash)

### Changed

- `README.md` updated with release packaging documentation
- `.gitignore` updated to exclude `dist/` (generated artifacts)

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.3.0

## [2.3.0] - 2026-07-10

### Highlights

Architecture intelligence. Evaluates engineering structure, maintainability, dependency design, and long-term scalability. Complete backward compatibility with all previous versions.

### Added

- **Architecture Map** — textual description of system layers, major modules, entry points, shared components, external integrations, data flow, dependency flow
- **Module Health** — independent health assessment for every major module with health score, responsibilities, dependencies, complexity, risk, recommendations
- **Responsibility Analysis** — detection of God Objects, God Components, God Services, Utility Overload, Mixed Responsibilities, Feature Leakage, Cross Layer Coupling
- **Dependency Intelligence** — analysis of circular dependencies, dependency direction, layer violations, tight coupling, fan-in, fan-out, concentration
- **Scalability Assessment** — evaluation of maintainability, extensibility, modularity, testability, replaceability, deployment flexibility with justified scores
- **Technical Debt Classification** — categorization into Structural, Architectural, Testing, Documentation, Performance, Security, Configuration, Maintainability with cleanup effort estimates
- **Architecture Risk Matrix** — risk, impact, likelihood, engineering cost, recommended priority
- **Design Pattern Recognition** — verified patterns with evidence (Repository, Service, Factory, Strategy, Adapter, Observer, DI, CQRS, MVC, MVVM)
- **Anti-Pattern Detection** — verified anti-patterns with evidence (God Class, Blob, Spaghetti Code, Feature Envy, Circular Dependency, Duplicate Logic, Primitive Obsession, Shotgun Surgery, Large Switch, Magic Numbers, Long Method)
- **Maintainability Forecast** — current maintainability, primary risks, expected growth impact, recommended refactors
- **Refactor Opportunity Map** — grouped refactors by area with estimated benefit, cost, priority
- **Architecture Summary** — executive summary of strongest/weakest areas, highest risks, largest debt, highest ROI improvements

### Changed

- `source/SKILL.md` updated with v2.3.0 Architecture Intelligence features
- `source/SKILL.md` Report Template extended with Architecture Overview, Module Health, Responsibility Analysis, Dependency Analysis, Scalability Assessment, Technical Debt Summary, Architecture Risk Matrix, Design Patterns, Anti-Patterns, Maintainability Forecast, Refactor Opportunity Map, Architecture Summary
- `source/references/architecture.md` updated with Architecture Intelligence analysis methods
- `source/core/report-engine.md` updated with 12 new Architecture Intelligence sections
- `source/references/examples.md` updated with architecture examples

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Evidence Engine unchanged
- Explainability Engine unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.2.0

## [2.2.0] - 2026-07-10

### Highlights

Evidence-driven engineering auditing. Every conclusion backed by explicit evidence and transparent reasoning. Complete backward compatibility with all previous versions.

### Added

- **Evidence Chain** — every finding includes Detection Method, Observed Evidence, Engineering Reasoning, Engineering Impact, Recommendation, Verification Method
- **Evidence Quality Classification** — Direct Evidence, Strong Evidence, Indirect Evidence, Weak Evidence, Assumption, Not Verified; affects confidence but not severity
- **Detection Source** — Static Analysis, Repository Structure, Configuration Analysis, Dependency Analysis, Build Output, ESLint, TypeScript, Security Inspection, Runtime Observation, Documentation Review, Manual Engineering Reasoning
- **Finding Lifecycle** — Detected, Verified, Fixed, Reopened, Deprecated, Ignored, Accepted Risk; historical reports consulted when available
- **Recommendation Classification** — Bug Fix, Refactor, Architecture, Performance, Security, Documentation, Developer Experience, Infrastructure, Testing, Technical Debt; independent of Severity and Priority
- **Confidence Justification** — every confidence score must include an explanation; no bare percentages
- **Evidence Summary** — new report section summarizing audit evidence quality
- **Engineering Assumptions** — explicit documentation of all inferences with reason, confidence, and verification requirements
- **Analysis Trace** — execution trace showing exactly what was analyzed and what was skipped
- **Report Completeness Score** — new metric measuring audit completeness (separate from Health Score, Overall Reliability, and Certification)
- **Explain Successful Gates** — Quality Gate Summary now explains why each gate passed with evidence

### Changed

- `source/SKILL.md` updated with v2.2.0 Evidence & Analysis Engine features
- `source/SKILL.md` Finding Format extended with Evidence Chain, Evidence Quality Classification, Detection Source, Finding Lifecycle, Recommendation Classification, Confidence Justification
- `source/SKILL.md` Report Template extended with Evidence Summary, Engineering Assumptions, Analysis Trace, Report Completeness
- `source/SKILL.md` Quality Gate Summary updated to explain successful gates
- `source/references/explainability.md` updated with Evidence Chain format
- `source/references/finding-classification.md` updated with Finding Lifecycle and Recommendation Classification
- `source/references/confidence-model.md` updated with Confidence Justification requirements
- `source/core/report-engine.md` updated with new sections and v2.2.0 finding fields
- `source/references/examples.md` updated with v2.2.0 evidence chain examples

### Not Modified

- 13 Quality Gates unchanged
- Security Gate 2.0 unchanged
- All four operational modes preserved
- Certification Engine unchanged
- Configuration System unchanged
- Plugin System unchanged
- Exit codes unchanged
- SSOT Architecture unchanged
- Install Scripts unchanged
- Backward compatible with v2.1.0

## [2.1.0] - 2026-07-10

### Highlights

Documentation rewrite. All GitHub-facing Markdown files rewritten as professional engineering documentation. No functional changes.

### Added

- `docs/philosophy.md` -- engineering philosophy, design goals, and non-goals
- `CONTRIBUTING.md` -- contributor guide with development workflow, coding standards, documentation standards, PR expectations, and review checklist
- `SUPPORT.md` -- troubleshooting guide with installation issues, skill activation, report interpretation, and bug reporting checklist

### Changed

- `README.md` -- rewritten as professional introduction; removed duplicated feature list and feature matrix; removed marketing language
- `CHANGELOG.md` -- rewritten in Keep a Changelog format; removed redundant "Not Modified" blocks; removed duplicated policy tables
- `CONTRIBUTING.md` -- rewritten as contributor guide with development workflow, coding standards, documentation standards, and review checklist
- `SECURITY.md` -- rewritten with responsible disclosure policy, supported versions, scope, severity handling, and response expectations
- `SUPPORTED.md` -- reduced duplication; added support level definitions; removed duplicated framework profiles and policy tables
- `SUPPORT.md` -- rewritten as troubleshooting guide with installation issues, skill activation, report interpretation, and bug reporting checklist

### Removed

- Duplicated feature descriptions (README features list vs feature matrix)
- Duplicated compatibility matrices (README vs SUPPORTED.md)
- Duplicated policy tables (README, SUPPORTED.md, CHANGELOG.md)
- Duplicated framework profiles tables (README, SUPPORTED.md)
- Redundant "Not Modified" blocks from CHANGELOG entries
- Marketing language and superlatives from all documentation

## [2.0.1] - 2026-07-09

### Highlights

Documentation consistency and terminology fixes. No functional changes.

### Changed

- Moved `source/references/decision-engine.md` to `source/core/decision-engine.md`
- Moved `source/references/report-engine.md` to `source/core/report-engine.md`
- Fixed terminology: "Engineering Policy Engine" to "Policy Engine"
- Fixed terminology: "plugin SDK" to "Plugin SDK"
- Fixed terminology: "Explainability" to "Explainability Engine"
- Updated install scripts to copy core/ and plugins/ directories

## [2.0.0] - 2026-07-09

### Highlights

Extensible engineering platform. Introduces Plugin SDK, Rule Registry, Framework Profiles, Certification Profiles, Policy Engine, and Rule Versioning. Complete backward compatibility with v1.9.0.

### Added

- Plugin SDK with registration points for rules, report sections, framework knowledge, recommendations, validation steps, and configuration options
- Rule Registry with semantic versioning, lifecycle management, and framework scoping
- Framework Profiles for 14 frameworks (React, Next.js, Vue, Angular, Electron, Node.js, Express, Fastify, NestJS, Cloudflare Workers, Cloudflare Pages, Supabase, Vite, Hono)
- Certification Profiles (Default, Production, Enterprise, Startup, Open Source, Educational, Minimal, Strict)
- Policy Engine with configurable severity thresholds, blocking rules, and documentation requirements
- Rule Versioning with introduced, modified, deprecated, and replacement fields
- Extension Marketplace Foundation with documented plugin layout and distribution architecture
- Self Validation with duplicate detection, reference validation, and consistency checks
- Performance Optimization with lazy loading and dependency-aware loading
- Architecture Documentation with component relationships and dependency diagrams
- New directories: `source/core/`, `source/plugins/`

### Changed

- `source/SKILL.md` refactored as orchestration layer with pointers to core, plugin, and reference documents
- `README.md` updated with new source layout and feature descriptions
- `SUPPORTED.md` updated with framework profiles and certification policies

## [1.9.0] - 2026-07-09

### Highlights

Modular engineering architecture. SKILL.md becomes the orchestration layer with 7 dedicated reference documents. Every finding explains itself. Complete backward compatibility with v1.8.2.

### Added

- Explainability Engine with Observed Evidence, Applicable Rule, Reasoning, Engineering Impact, and Classification Justification
- Decision Pipeline: Evidence Collection, Rule Matching, Risk Analysis, Classification, Severity Calibration, Release Impact Assessment, Report Generation
- Single Source of Decision Rules for report generation, Health Score, Grade, Certification, Priority Matrix, and Release Blockers
- Traceable Certification showing which gates passed, which blockers exist, and which findings contributed
- Explainable Health Score with documented category weights, deduction rules, and final calculation
- Report Engine with 37 documented section responsibilities
- Engineering Knowledge Base with reusable guidance for each finding category
- Consistency Validation Engine for automatic verification before report production
- 7 new reference documents: decision-engine.md, report-engine.md, release-engine.md, confidence-model.md, finding-classification.md, health-score.md, explainability.md

### Changed

- `source/SKILL.md` refactored as orchestration layer
- Finding Format extended with Explainability Block

## [1.8.2] - 2026-07-09

### Highlights

Release blocker engine and report precision. Improves decision engine, report quality, and engineering accuracy. Complete backward compatibility with v1.8.1.

### Added

- Release Blocker Engine with rule-based classification (Release Blocker, Conditional Blocker, Engineering Recommendation, Informational)
- Warning Analyzer with per-category lint/diagnostics breakdown
- Health Score Explanation with weighted breakdown and improvement path
- Grade Justification with strengths and weaknesses for every letter grade
- Finding Impact Analysis with Engineering Cost, Estimated Fix Time, and Risk if Ignored
- Improvement Delta comparing current inspection with prior
- Certification Confidence Model with five metrics plus Overall Reliability
- Engineering Priority Matrix with Priority, Business Impact, Engineering Effort, Risk, and Recommended Sprint
- Release Decision Summary with clear decision, reason, and remaining work
- Report Consistency with internal consistency enforcement

## [1.8.1] - 2026-07-08

### Highlights

Report quality and decision support. Improves report usability, engineering insight, and human decision support. Complete backward compatibility with v1.8.0.

### Added

- Executive Engineering Dashboard with compact top-of-report view
- Health Score Formula with weighted category/weight/score/contribution breakdown
- Confidence Model 2.0 with Analysis, Evidence, Verification, Runtime, Repository Coverage, and Overall Reliability
- Risk Matrix with findings by severity and blocking split
- Engineering Effort Estimation per finding and repository-wide
- Smart Finding Classification with engineering categories
- Certification Checklist at a glance
- Trend Summary with Health Score progression
- Runtime Capability Disclosure
- Execution Metrics
- Repository Quality Grade (A+ to F)
- Recommendation Engine with Priority, Effort, Impact, Prerequisites, Verification

## [1.8.0] - 2026-07-08

### Highlights

Configurable engineering platform. Introduces Policy Engine, Project Configuration, Profiles, Baseline, Ignore, Incremental Inspection, PR Analysis, Machine-Readable Reports, Plugin Architecture, and Universal Compatibility. Complete backward compatibility with v1.7.0.

### Added

- Policy Engine with configurable certification rules
- Project Configuration via `finalcode.config.json` or `.finalcode/config.json`
- 11 Project Profiles (Production, Enterprise, Open Source, Library, CLI, Browser Extension, Desktop, Web Application, API, Mobile, MVP)
- Baseline System with `.finalcode/baseline.json`
- Ignore System with `.finalcodeignore`
- Incremental Inspection (Full, Incremental, Dependency Based)
- Pull Request Analysis with branch-vs-target comparison
- Machine-Readable Reports (JSON and SARIF 2.1.0)
- Plugin Architecture for framework-specific extensions
- Universal Compatibility with automatic framework detection
- Performance Improvements with reused analysis
- Repository Portability across language, framework, and OS

## [1.7.0] - 2026-07-08

### Highlights

Engineering intelligence. Extends audit with decision-making, trend, and planning intelligence. Complete backward compatibility with v1.6.x.

### Added

- Decision Intelligence with structured Decision Analysis for non-automatable findings
- Repository Evolution comparing current execution against prior runs
- Smart Finding Classification (Safe, Needs Review, Unsafe)
- Deployment Intelligence with environment suitability analysis
- Automatic Verification Pipeline for Repair Mode
- Intelligent Repair Stop when only human decisions remain
- Executive Decision Summary
- Engineering Roadmap with prioritized work items
- Release Readiness Predictor
- Human Override Awareness with `.finalcode/OVERRIDES.md`

## [1.6.2] - 2026-07-09

### Changed

- Corrected project ownership: FinalCode is independent, not affiliated with OpenCode
- Removed "official" claims from all documentation

## [1.6.1] - 2026-07-08

### Added

- Version Compatibility section in README
- Compatibility Matrix with support levels for 18 platforms
- Feature Matrix with status for all features
- SUPPORTED.md with support policy
- Table of Contents in README

## [1.6.0] - 2026-07-08

### Added

- Root Cause Intelligence with classification and prevention
- Repository Health Score (0-100) across 10 categories
- Engineering Metrics (complexity, duplication, type coverage, documentation coverage)
- Historical Trend Analysis via `.finalcode/TREND.md`
- Baseline Analysis via `.finalcode/BASELINE.md`
- Runtime Behavior Analysis
- Executive Engineering Summary
- Commit Assistance with Conventional Commits
- Pull Request Assistance
- Change Budget and Regression Protection

## [1.5.0] - 2026-07-08

### Added

- Security Gate 2.0 with 14 categories and ~60 check items
- Testing Gate with unit, integration, and E2E test evaluation
- Documentation Standards for all engineering artifacts
- FinalCode Certification Report with 37 sections and exit codes
- Evidence-Based Findings with stable IDs
- Confidence Breakdown per category
- Repository Coverage with transparency metrics

## [1.4.0] - 2026-07-08

### Added

- Repository Health Score (0-100)
- Engineering Metrics (complexity, duplication, type coverage)
- Executive Engineering Summary

## [1.3.0] - 2026-07-08

### Added

- Plugin Architecture for framework-specific extensions
- Universal Compatibility with automatic framework detection
- Repository Portability

## [1.2.0] - 2026-07-08

### Added

- Four Operational Modes (Inspect, Repair, Refactor, Certify)
- Project Configuration via `finalcode.config.json`
- 11 Project Profiles

## [1.1.0] - 2026-07-08

### Added

- 13 Quality Gates
- Security Gate

## [1.0.0] - 2026-07-08

### Added

- Core certification logic
- Basic report generation
- Four operational modes
- Evidence-based findings
- Deterministic auditing
