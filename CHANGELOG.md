# Changelog

All notable changes to Final are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - Unreleased

First official release of **Final**, the AI-powered project workflow orchestrator.

### Included

- **Eight-stage lifecycle**: Discovery, Requirements, Architecture, Design, Planning, Development, Verification and Delivery, each with an independent skill, command and contract (`final.discovery` … `final.delivery`).
- **`/final` orchestrator**: intent establishment, starting-stage selection, justified skips and reopenings, one-stage-at-a-time execution, explicit approval boundaries and resumable workflows.
- **Project State** (`final.project-state/1`): versioned, digest-chained, single-writer state with atomic writes, corruption quarantine and recovery, impact analysis, stale-output invalidation and migration.
- **Governance** (`final.approval/1`): action classes A0–A7, artifact- and context-bound owner approvals, separation of duties for verification decisions, replay resistance and a fail-closed Delivery gate.
- **Deterministic engines**: engineering audit gates with a security gate, verdict and health scoring, findings validation, Security Proof with snapshot scanning, envelope replay verification, change-set review, shadow gate evaluation, release preparation and a canonical content-addressed release identity.
- **Nine skills** for the parent workflow and every stage, installable through the Skills CLI.
- **Host adapters** for OpenCode, Claude Code, Cursor, Codex CLI and Gemini CLI, with an installer that preserves user content and supports rollback and uninstall.
- **Documentation set** covering the product, lifecycle, stages, Project State, governance, verification, installation and hosts.

### Known limitations

- Deployment execution is not implemented and is always refused.
- Security scanning is heuristic; zero observations is not proof of security.
- Host support beyond OpenCode agent discovery is structural/unit validated only.
- Protected installation of the trusted verification stack requires an administrator-owned environment.
- The public Snyk audit and the skills.sh catalog reconciliation depend on external platform action.

[0.1.0]: https://github.com/dratiux/Final/releases/tag/v0.1.0
