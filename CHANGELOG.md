# Changelog

All notable changes to Final are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [7.0.3] - Unreleased

Consolidation and presentation release. No 7.0.2 release was ever published; this release contains the 7.0.2 changes plus the updates below.

### Changed

- **Official brand assets**: the Final dark and light logo variants are the approved visual identity. The README selects the dark variant for dark color schemes and the light variant for light ones.
- **README presentation**: refined product positioning, a governed-lifecycle introduction, a concise MIT license section, and a structured copyright, ownership and attribution notice.
- **Repository consolidation**: all maintenance work is integrated into `main`; no open pull requests remain.

### Compatibility

Backward compatible. Existing Project State and artifacts remain valid. Runtime namespace remains `final`.

### Limitations

- The public Snyk audit has not been re-run after the recent corrections; no clean audit is claimed.
- Six obsolete entries remain in the public skills.sh catalog until the platform or owner removes them.
- Privileged protected-installation reinstall remains an administrator action.
- Interactive TUI and non-OpenCode host sessions are not live-verified.

## [7.0.2] - Unreleased

Corrective and hardening patch on the v7.0.1 line. No breaking user-facing changes.

### Added

- End-to-end workflow acceptance test: drives a controlled fixture project through all eight stages using the real Project State, stage runner and governance engines, and verifies orchestration entry, stage independence, governance-bound transitions, fail-closed prerequisites, state continuity, downstream invalidation and corruption rejection.
- Owner-authenticated approval interface (`owner_approval.py`, `final.owner-policy/1`) requiring a matching OS owner, an interactive terminal and an exact confirmation phrase.
- Release-gate workflow with a read-only verification job and a publication job behind the protected `release` environment.

### Fixed

- Integrity validation in Git worktrees and submodules: a `.git` file now resolves the repository root.
- Project State transition integrity: a refused approval no longer mutates the stage in memory.
- Release manifest identity is canonical over committed Git blob content, with a single shared implementation; dirty shipped trees are refused.
- Stale plugin-install command removed from a historical reference.

### Changed

- Single-brand identity: one canonical logo (`assets/final-logo-dark.png`); no stage logos and no `branding/` directory.
- GitHub Actions pinned to full commit SHAs; CI split into deterministic, qualified-integration and aggregate jobs with explicit status semantics.

### Limitations

- The public Snyk audit has not been re-run after the corrections; no clean result is claimed.
- Six obsolete entries remain in the public skills.sh catalog pending platform/owner removal.
- Privileged protected-installation reinstall remains an administrator action.
- Interactive TUI and non-OpenCode host sessions remain unverified.

## [7.0.1] - 2026-12-18

Corrective patch for the v7.0.0 line. No feature or architecture changes.

### Fixed

- **Security diagnostics in unprotected environments**: the internal scanner is resolved from its actual location, so a Class 0 environment can produce a verifiable diagnostic security proof again. Trust classification is unchanged: Class 0 never yields a trusted result.
- **Hermetic security self-test**: the deterministic test no longer depends on a privileged protected installation; it uses a controlled fixture and asserts that it never consults the host protected root.
- **Reproducible release identity**: release manifests hash canonical Git blob content instead of checkout bytes, so line-ending configuration cannot change the release subject. Dirty shipped trees are refused.
- **Single release-identity implementation**: the manifest builder, release evaluator, Delivery stage and evidence collector share `artifact_identity.py` instead of duplicating the algorithm.

### Changed

- CI separates deterministic validation from qualified protected-installation integration and reports `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` rather than a false pass.
- Added a qualified integration test for a real protected installation (never counted as a unit test).

### Limitations

- Deployment execution remains unavailable and is always refused.
- Privileged protected-installation reinstall/rollback remains an administrator action.
- Host support is unchanged: OpenCode agent discovery is live-verified; other hosts are structural/unit-verified.

## [7.0.0] - 2026-12-18

Final v7.0.0 introduces the unified Final product and the eight-stage project lifecycle. It is a major release: the skill identities and command surface of earlier releases are replaced.

### Added

- **Eight official lifecycle stages**, each with an independent Skill, Command and contract: Discovery (`/final-discovery`), Requirements (`/final-requirements`), Architecture (`/final-architecture`), Design (`/final-design`), Planning (`/final-planning`), Development (`/final-development`), Verification (`/final-verification`) and Delivery (`/final-delivery`).
- **`/final` workflow orchestrator**: intent establishment, starting-stage selection, justified skips, one-stage-at-a-time execution, explicit approval boundaries and resumable workflows.
- **Canonical Project State** (`final.project-state/1`): versioned schema, digest-chained history, single-writer locking, atomic writes, corruption quarantine and recovery, impact analysis, stale-output invalidation, stage reopening and migration from earlier workflow artifacts.
- **Governance engine** (`final.approval/1`): action classes A0–A7, artifact-bound approvals, policy-version binding, separation of duties for verification decisions, replay resistance, invalidation on change, and a fail-closed Delivery gate.
- **Canonical stage registry** in `specs/final/registry.json` with stage IDs, commands, skills, contracts, dependencies, evidence and approval policies.
- **Stage contracts** for all eight stages, plus shared stage-record, project-state and approval artifact definitions.
- **Registry-driven host command generation** for OpenCode and Gemini CLI, with drift checking.
- **Final runtime namespace** (`FINAL_OUTPUT_DIR`, `~/.final`, platform roots under `final`), with the earlier namespace retained only as a documented read-only compatibility fallback.

### Changed

- Final is the only parent product identity; the lifecycle is organized around the eight stages.
- Verification engines are internal shared infrastructure under `skills/final/scripts/engines/` and are invoked by stages, not presented as products.
- Delivery prepares and validates releases; deployment execution remains unimplemented and is always refused.
- The public documentation set is rewritten around Final and the eight stages.

### Breaking

- The previous companion skill identities and their internal command are retired.
- Project State is a new artifact; earlier state is migrated one way.
- Runtime defaults move to the `final` namespace. Existing artifacts under the earlier namespace are not moved automatically.

### Limitations

- Deployment execution is not implemented.
- Host support beyond OpenCode agent discovery is structural/unit-verified only.
- Protected TCB installation validation requires an administrator-owned environment.
- Security scanning is heuristic; zero observations is not proof of security.
