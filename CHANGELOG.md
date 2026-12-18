# Changelog

All notable changes to Final are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [7.0.1] - Unreleased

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

## [7.0.0] - Unreleased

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
