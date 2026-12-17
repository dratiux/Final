<div align="center">

<a href="https://github.com/dratiux/Final">
  <img src="assets/finalcode-logo.svg" alt="FinalCode" width="468" />
</a>

<p>&nbsp;</p>

**Context-Aware Production Certification & Engineering Organization Intelligence Platform**

[![Skills](https://www.skills.sh/b/dratiux/Final)](https://www.skills.sh/b/dratiux/Final)
[![Release](https://img.shields.io/github/v/release/dratiux/Final?style=flat)](https://github.com/dratiux/Final/releases)
[![License](https://img.shields.io/badge/License-MIT-1A2332?style=flat)](https://github.com/dratiux/Final/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/dratiux/Final/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/dratiux/Final/actions/workflows/ci.yml)

[Repository](https://github.com/dratiux/Final) · [Quick Start](#quick-start) · [Security](./SECURITY.md)

</div>

---

FinalCode is a context-aware production certification and organization intelligence platform. It runs a senior-engineering audit across 13 quality gates, automatically adapts certification requirements to project type, architecture, deployment target, and maturity, validates engineering decisions to distinguish defects from intentional trade-offs, and extends analysis from single repositories to entire engineering organizations — correlating, comparing, and improving multi-repository ecosystems with cross-repository findings, organizational dashboards, team insights, and executive reporting. Produces a standardized Certification Report with a clear verdict: READY TO SHIP, READY WITH WARNINGS, or NOT READY.

Engineering quality is universal. Certification requirements are contextual. Not every deviation from best practice is a defect — FinalCode's Engineering Decision Validation Framework ensures intentional decisions and accepted trade-offs are recognized, not penalized.

## Project Status

FinalCode is an independent open-source project created and maintained by Dratiux. It is distributed through the Skills ecosystem and compatible with Skills-compatible AI coding agents.

## Table of Contents

- [Quick Start](#quick-start)
- [Installation](#installation)
- [The Final Ecosystem (Seven Capabilities)](#the-final-ecosystem-seven-capabilities)
- [Workflow](#workflow)
- [Quality Gates](#quality-gates)
- [Certification Verdict](#certification-verdict)
- [Architecture](#architecture)
- [Configuration](#configuration)
- [Requirements](#requirements)
- [Examples](#examples)
- [Engineering Documentation](#engineering-documentation)
- [Contributing](#contributing)
- [Security](#security)
- [Support](#support)

## Quick Start

```bash
npx skills add dratiux/Final
```

Then restart your AI coding agent and run:

```
Run FinalCode
```

## Installation

Install FinalCode using the official skills.sh CLI:

```bash
npx skills add dratiux/Final
```

skills.sh automatically detects your environment and installs FinalCode to the correct location. No manual configuration required.

**Options:**

| Flag | Description |
|------|-------------|
| `-g` | Install globally (available in all projects) |
| `-y` | Skip confirmation prompts |
| `--skill finalcode` | Install only the FinalCode skill |
| `--list` | List available skills before installing |

**Examples:**

```bash
# Global installation
npx skills add dratiux/Final -g

# Non-interactive installation
npx skills add dratiux/Final -y

# List available skills
npx skills add dratiux/Final --list
```

### Updating

```bash
npx skills add dratiux/Final --update
```

### Manual installation (fallback)

The `npx skills add` route above requires network access (to fetch the Skills CLI) and the skills.sh service/catalog. If that route is unavailable, you can install the skill package manually from a repository clone:

1. Clone this repository (or download its archive).
2. Copy the entire `skills/finalcode/` directory (or any other `skills/<capability>/` directory from the ecosystem table below) — preserving its internal structure (`SKILL.md` entry point, `core/`, `references/`, `scripts/`, `rules/`, `plugins/`, `evals/` for FinalCode) — into a Skills directory your agent scans, keeping the package directory name (required `<skill-id>/SKILL.md` form).
3. Restart or reload your agent and confirm the skill is discovered (e.g. it appears in the agent's skill list, or the `/finalcode` command responds).

**OpenCode discovery paths** (officially documented at <https://opencode.ai/docs/skills>): global `~/.config/opencode/skills/`, project `.opencode/skills/`, plus compatibility sources `~/.claude/skills/` and `~/.agents/skills/` (global) and `.claude/skills/` / `.agents/skills/` (project). The corresponding FinalCode installations are `~/.config/opencode/skills/finalcode/SKILL.md` (global) or `.opencode/skills/finalcode/SKILL.md` (project-local). Additional configured sources are supported via the `skills` array in `opencode.json(c)`.

Notes and limits:

- Copying the package does **not** guarantee automatic discovery by every agent — discovery depends on the agent's supported Skills directory and configuration. The paths above are the documented OpenCode locations; other agents have their own conventions.
- OpenCode Desktop uses the same documented discovery mechanism, but its Desktop-specific UI behavior has **not been independently tested** here; verify discovery after copying as in step 3.
- The bundled scripts require only Python 3 (standard library); no package installation is needed for the skill itself.

## The Final Ecosystem (Seven Capabilities)

This repository (`dratiux/Final`) contains the FinalCode certification skill plus six companion capabilities that share the contracts in `specs/final/`. FinalCode remains the certification capability and verdict authority; the others route, verify, review, scan, govern, or prepare releases around it without ever replacing its verdict.

| Capability | Skill directory | Purpose |
|---|---|---|
| FinalCode | `skills/finalcode/` | Production certification across 13 quality gates; sole verdict authority (READY TO SHIP / READY WITH WARNINGS / NOT READY), version 5.5.0 |
| Final (router) | `skills/final/` | Presence-based routing to installed capabilities; preserves each verdict byte-for-byte and emits a routing envelope |
| FinalHarness | `skills/finalharness/` | CTRL control evaluation and fail-closed approval records |
| FinalVerify | `skills/finalverify/` | Replay verification of producer envelopes (stale-hash / incompatible-major fail closed) |
| FinalReview | `skills/finalreview/` | Deterministic per-file change-set review dispositions; read-only |
| FinalSecurity | `skills/finalsecurity/` | Read-only heuristic credential-pattern scanning with redacted, hash-bound observations |
| FinalDeploy | `skills/finaldeploy/` | Release-manifest preparation gated on FinalHarness approvals; deployment **execution is not implemented** and always refused |

Install every skill the CLI discovers in this repository, or a single capability by name:

```bash
npx skills add dratiux/Final
npx skills add dratiux/Final --skill finalcode   # or final, finalharness, finalverify, finalreview, finalsecurity, finaldeploy
```

**Repo-local OpenCode integration:** clone this repository and open it in OpenCode — `.opencode/agent/final.md` registers the `final` agent and `.opencode/commands/final.md` the `/final` command; verify with `opencode debug agents` (lists `final`; verified on OpenCode v2.4.5). No plugin is required: the optional plugin in `plugin/` is a private, unpublished scaffold whose registration API is unverified (see `RELEASE.md`; P8 status: PARTIALLY CLOSED). Script requirements: Python ≥3.9 (standard library only); Node ≥18 is needed only for the optional plugin scaffold.

**Final v6.0.0** is the first major release of this ecosystem (FinalCode capability version 5.5.0). Integrity manifest, upgrade/rollback procedures, and known limitations: see [RELEASE.md](RELEASE.md) and [docs/architecture.md](docs/architecture.md). Upgrade is replacing the skills tree; rollback is restoring the previous tree — artifacts already written remain valid hash-pinned records, and no capability migrates existing outputs.

## Workflow

FinalCode operates in four modes:

| Mode | Modifies Files | Use Case |
|------|----------------|----------|
| **Inspect** | No | Audit the repository and produce a report |
| **Repair** | Yes | Apply verified fixes, then re-inspect |
| **Refactor** | Yes | Improve maintainability without behavior change |
| **Certify** | No | Final sign-off before release |

### Commands

```
Run FinalCode                          # Inspect mode
Run FinalCode in Repair Mode           # Repair mode
Run FinalCode in Refactor Mode         # Refactor mode
Run FinalCode in Certify Mode          # Certify mode
```

## Quality Gates

FinalCode evaluates repositories across 13 quality gates:

| Gate | Scope |
|------|-------|
| Architecture | Project structure, module organization, dependency management |
| Code Quality | Complexity, duplication, naming conventions |
| Dead Code | Unused files, exports, variables, functions |
| Dependencies | Outdated packages, security vulnerabilities, license compliance |
| Type Safety | TypeScript strictness, type annotations, type errors |
| Error Handling | Try-catch blocks, error propagation, error recovery |
| Testing | Unit tests, integration tests, E2E tests, coverage |
| Performance | Bundle size, load times, memory usage |
| Security | 14-category security analysis (Security Gate 2.0) |
| Accessibility | WCAG compliance, screen reader support, keyboard navigation |
| UI Consistency | Design system compliance, component consistency |
| Documentation | README, API docs, inline comments, changelog |
| GitHub Readiness | Issue templates, PR templates, CI/CD, badges |

Detailed checklists: [skills/finalcode/references/gates.md](skills/finalcode/references/gates.md) and [skills/finalcode/references/security-gate.md](skills/finalcode/references/security-gate.md).

## Certification Verdict

| Verdict | Exit Code | Meaning |
|---------|-----------|---------|
| READY TO SHIP | 0 | All mandatory gates PASS |
| READY WITH WARNINGS | 1 | Mandatory gates PASS but warnings exist |
| NOT READY | 2 | One or more mandatory gates FAIL |
| NO PROJECT FOUND | 3 | No valid project detected |

## Architecture

FinalCode uses a Single Source of Truth (SSOT) architecture. All editable files live in `skills/finalcode/`.

```
skills/finalcode/
├── SKILL.md                     # Skill specification
├── scripts/                     # User-facing: verdict.py (final verdict + Critical-security blocker), health_score.py, validate_findings.py, report_scaffold.py, artifact_policy.py (output-root enforcement), profile_resolution.py, envelope_writer.py (B-7 envelope sidecar)
│                                # Internal validation: validate_skill_integrity.py, compare_eval_runs.py (eval comparator)
│                                # Tests: test_artifact_policy.py, test_security_blocker.py, test_profile_resolution.py, test_approval_contract.py
├── evals/                       # Measurable evals + fixtures (5 evals)
├── rules/
│   └── rule-registry.json       # Canonical in-package registry: all 20 active rules
├── core/                        # Core engine + organization intelligence layer
│   ├── organization-registry.md           # Repository inventory
│   ├── multi-repository-analysis.md       # Cross-repo analysis
│   ├── engineering-organization-dashboard.md # Org dashboard
│   ├── organization-roadmap.md            # Org-wide roadmap
│   ├── team-engineering-insights.md       # Team metrics
│   ├── organization-memory.md             # Org knowledge
│   ├── organization-benchmark.md          # Internal repo ranking
│   ├── executive-reporting.md             # Executive summaries
│   ├── decision-validation.md             # Phase 0.5 intent validation
│   ├── decision-confidence.md             # Decision confidence
│   ├── tradeoff-registry.md               # Trade-off standardization
│   ├── decision-explainability.md         # Recommendation explanation
│   ├── recommendation-roi.md              # Recommendation ROI
│   ├── engineering-recognition.md         # Engineering strengths
│   ├── decision-timeline.md               # Decision history
│   ├── decision-engine.md       # Decision pipeline and rule matching
│   ├── policy-engine.md         # Policy engine and built-in policies
│   ├── rule-registry.md         # Rule registry format and lifecycle
│   ├── report-engine.md         # Report engine and section definitions
│   └── certification-engine.md  # Certification pipeline and validation
├── plugins/                     # Plugin layer
│   ├── sdk.md                   # Plugin SDK and registration
│   ├── profiles.md              # Framework profiles (14 frameworks)
│   └── marketplace.md           # Extension marketplace foundation
└── references/                  # Reference documentation
    ├── examples.md              # Worked example reports
    ├── gates.md                 # Quality gate checklists
    ├── security-gate.md         # Security gate checklist
    ├── configuration.md         # Configuration schema
    ├── plugins.md               # Plugin architecture
    ├── capabilities-registry.md # Unified capability registry (supersedes 11 former capability-*.md)
    ├── workflows.md             # Unified workflow registry
    ├── health-score.md          # Health score formula
    ├── confidence-model.md      # Confidence model 2.0
    ├── finding-classification.md # Finding classification
    ├── explainability.md        # Explainability engine
    ├── release-engine.md        # Release blocker engine
    └── architecture.md          # System architecture
```

Archived component documentation (45 legacy capability docs from earlier generations, plus the earlier unified-registry precursors) lives at the repository root `archive/`, outside the skill package.

## Configuration

FinalCode can be configured without editing the skill. Place a `finalcode.config.json` at the repository root or `.finalcode/config.json`. See [skills/finalcode/references/configuration.md](skills/finalcode/references/configuration.md) for the schema.

### Built-in Policies

| Policy | Use Case |
|--------|----------|
| POLICY-DEFAULT | Default behavior |
| POLICY-PRODUCTION | Production systems |
| POLICY-ENTERPRISE | Enterprise environments |
| POLICY-STARTUP | Rapid development |
| POLICY-OPENSOURCE | Open source projects |
| POLICY-EDUCATIONAL | Learning projects |
| POLICY-MINIMAL | Minimum checks |
| POLICY-STRICT | Maximum strictness |

### Policy Selection

1. Explicit configuration (`policy: "POLICY-PRODUCTION"`)
2. Project profile default
3. Command-line flag (`--policy POLICY-ENTERPRISE`)
4. Default (`POLICY-DEFAULT`)

## Requirements

| Requirement | Minimum |
|-------------|---------|
| Node.js | 18+ |
| npm | 9+ |

FinalCode works with any Skills-compatible AI coding agent. Refer to the [Skills documentation](https://skills.sh) for the latest supported environments.

## Examples

### Clean Repository

```
Certification: READY TO SHIP
Exit Code: 0
Health Score: 94 / 100
Grade: A+
```

### Repository with Issues

```
Certification: NOT READY
Exit Code: 2
Health Score: 67 / 100
Grade: C+
Blocking Issues: 3
```

Full examples: [skills/finalcode/references/examples.md](skills/finalcode/references/examples.md).

## Engineering Documentation

FinalCode generates persistent documentation inside `.finalcode/`:

| Document | Purpose |
|----------|---------|
| `reports/<timestamp>-<mode>.md` | Immutable execution reports |
| `CHANGE_REPORT.md` | Engineering change log |
| `REFACTOR_REPORT.md` | Refactoring history |
| `FINALCODE_SUMMARY.md` | Executive summary |
| `CERTIFICATION_HISTORY.md` | Certification log |
| `TREND.md` | Historical trend analysis |
| `BASELINE.md` | First-execution baseline |

Reports are immutable. New executions create new timestamped files.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

See [SECURITY.md](SECURITY.md).

## Support

- [GitHub Issues](https://github.com/dratiux/Final/issues)
- [GitHub Discussions](https://github.com/dratiux/Final/discussions)
- dratiux@gmail.com

See [SUPPORT.md](SUPPORT.md) for troubleshooting.

---

<p align="center">
  © 2026 <a href="https://github.com/dratiux">Abdullah K.</a> • Released under the MIT License
</p>
