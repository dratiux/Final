<div align="center">

<a href="https://github.com/dratiux/Final">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/final/master-logo-dark.png" />
    <img src="assets/branding/final/master-logo-light.png" alt="Final" width="468" />
  </picture>
</a>

<p>&nbsp;</p>

**Useful by default. Extensible by design. Governed by evidence.**

[![Skills](https://www.skills.sh/b/dratiux/Final)](https://www.skills.sh/b/dratiux/Final)
[![Release](https://img.shields.io/github/v/release/dratiux/Final?style=flat)](https://github.com/dratiux/Final/releases)
[![License](https://img.shields.io/badge/License-MIT-1A2332?style=flat)](https://github.com/dratiux/Final/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/dratiux/Final/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/dratiux/Final/actions/workflows/ci.yml)

[Repository](https://github.com/dratiux/Final) · [Releases](https://github.com/dratiux/Final/releases) · [Quick Start](#quick-start) · [Security](./SECURITY.md)

</div>

---

Final is a seven-capability engineering-audit ecosystem built on single-authority shared contracts — useful by default, extensible by design, governed by evidence. Its coding and artifact-development capability, FinalCode, inspects repositories and develops or remediates code and artifacts, running a senior-engineering audit across 13 quality gates, automatically adapting requirements to project type, architecture, deployment target, and maturity, validates engineering decisions to distinguish defects from intentional trade-offs, and extends analysis from single repositories to entire engineering organizations — correlating, comparing, and improving multi-repository ecosystems with cross-repository findings, organizational dashboards, team insights, and executive reporting. Produces a standardized Certification Report with a clear verdict: READY TO SHIP, READY WITH WARNINGS, or NOT READY.

Engineering quality is universal. Certification requirements are contextual. Not every deviation from best practice is a defect — FinalCode's Engineering Decision Validation Framework ensures intentional decisions and accepted trade-offs are recognized, not penalized.

## Project Status

Final is an independent open-source project created and maintained by Dratiux, distributed through the Skills ecosystem and compatible with Skills-compatible AI coding agents. Current prepared release: **Final v6.2.0** (locally tagged; publication pending owner push — last published release v6.0.2; the intermediate local v6.1.0 preparation was superseded before any publication). No npm publication exists; the optional OpenCode plugin in `plugin/` is a private, unpublished thin registration plugin (the repo-local `.opencode/` integration is the supported OpenCode path). Multi-host adapters (Claude Code, Cursor, Codex CLI, Gemini CLI) and their safe installer live in `hosts/` + `scripts/install-hosts.py`.

## Table of Contents

- [Quick Start](#quick-start)
- [Installation](#installation)
- [The Final Ecosystem (Seven Capabilities)](#the-final-ecosystem-seven-capabilities)
  - [Final](#final)
  - [FinalCode](#finalcode)
  - [FinalDeploy](#finaldeploy)
  - [FinalHarness](#finalharness)
  - [FinalReview](#finalreview)
  - [FinalSecurity](#finalsecurity)
  - [FinalVerify](#finalverify)
- [Architecture and security boundaries](#architecture-and-security-boundaries)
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

Install Final (all seven capabilities) using the official skills.sh CLI:

```bash
npx skills add dratiux/Final
```

skills.sh automatically detects your environment and installs the discovered Final skills to the correct location. No manual configuration required. Adding is project-scoped by default; use `-g` for a global (user-level) install or `-p` to force project scope.

**Options (verified against `npx skills add --help`):**

| Flag | Description |
|------|-------------|
| `-g` | Install globally (available in all projects) |
| `-p` | Install into the current project (overrides global scope) |
| `-y` | Skip confirmation prompts |
| `--skill <name>` | Install only the named skill(s), e.g. `--skill finalcode` |
| `--list` | List skills available in this repository without installing |

**Examples:**

```bash
# Global installation
npx skills add dratiux/Final -g

# Non-interactive installation
npx skills add dratiux/Final -y

# List skills available in this repository (installs nothing)
npx skills add dratiux/Final --list
```

### Updating and listing installed skills

Updating uses the separate `update` command (there is no `add --update` flag):

```bash
npx skills update            # update installed skills (auto-detected scope)
npx skills update -g         # update global skills only
npx skills update finalcode  # update a single installed skill by name
npx skills list              # list installed project skills
npx skills list -g           # list installed global skills
```

### Manual installation (fallback)

The `npx skills add` route above requires network access (to fetch the Skills CLI) and the skills.sh service/catalog. If that route is unavailable, you can install the skill package manually from a repository clone:

1. Clone this repository (or download its archive).
2. Copy the entire `skills/finalcode/` directory (or any other `skills/<capability>/` directory from the ecosystem table below) — preserving its internal structure (`SKILL.md` entry point, `core/`, `references/`, `scripts/`, `rules/`, `plugins/`, `evals/` for FinalCode) — into a Skills directory your agent scans, keeping the package directory name (required `<skill-id>/SKILL.md` form).
3. Restart or reload your agent and confirm the skill is discovered (e.g. it appears in the agent's skill list, or the `/finalcode` command responds).

**OpenCode discovery paths** (officially documented at <https://opencode.ai/docs/skills>): global `~/.config/opencode/skills/`, project `.opencode/skills/`, plus compatibility sources `~/.claude/skills/` and `~/.agents/skills/` (global) and `.claude/skills/` / `.agents/skills/` (project). The corresponding FinalCode installations are `~/.config/opencode/skills/finalcode/SKILL.md` (global) or `.opencode/skills/finalcode/SKILL.md` (project-local). Additional configured sources are supported via the `skills` array in `opencode.json(c)`.

**Multi-host installer (ADR-007):** `python3 scripts/install-hosts.py --host <opencode|claude-code|cursor|codex|gemini>` links the shared skills into the host's documented locations (dry-run by default; `--apply` to write; journal-owned rollback/uninstall; see `hosts/README.md`). Adapters are thin exposure only — no verdict logic lives in them.

Notes and limits:

- Copying the package does **not** guarantee automatic discovery by every agent — discovery depends on the agent's supported Skills directory and configuration. The paths above are the documented OpenCode locations; other agents have their own conventions.
- OpenCode Desktop uses the same documented discovery mechanism, but its Desktop-specific UI behavior has **not been independently tested** here; verify discovery after copying as in step 3.
- The bundled scripts require only Python 3 (standard library); no package installation is needed for the skill itself.

## The Final Ecosystem (Seven Capabilities)

This repository (`dratiux/Final`) contains the FinalCode coding and artifact-development capability plus six companion capabilities that share the contracts in `specs/final/`. Final is the parent router and ecosystem entry point; FinalCode produces the verdict artifact of record from its audit artifacts, and the others route, verify, review, scan, govern, or prepare releases around it without ever replacing its verdict. Workflows invoke only the capabilities they need — the router discovers installed capabilities by presence and each capability also runs standalone.

**Capabilities:** [Final](#final) · [FinalCode](#finalcode) · [FinalDeploy](#finaldeploy) · [FinalHarness](#finalharness) · [FinalReview](#finalreview) · [FinalSecurity](#finalsecurity) · [FinalVerify](#finalverify)

<p>&nbsp;</p>

<a id="final"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/final/logo-dark.png" />
  <img src="assets/branding/final/logo-light.png" alt="Final" width="260" />
</picture>

<p>&nbsp;</p>

**The Unified Product — One Command, `/final`** — *Governed by Evidence.*

Final is the single user-facing product. Describe what you want to build or fix in ordinary language; Final classifies the request, asks only the questions that matter (adaptive discovery for new projects), gates consequential work on your approval, coordinates its internal capabilities, and reports verified results. It discovers installed sibling capabilities by presence, routes executions through their own canonical sequences, preserves each capability's verdict artifact byte-for-byte with its exit code, and emits a routing envelope plus presentation. It never reinterprets, upgrades, or downgrades outcomes, and records absent capabilities honestly instead of fabricating results. Works without any plugin.

Documentation: [`skills/final/SKILL.md`](skills/final/SKILL.md) · [`specs/final/README.md`](specs/final/README.md) · [docs/architecture.md](docs/architecture.md)

<p>&nbsp;</p>

<a id="finalcode"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/capabilities/finalcode/logo-dark.png" />
  <img src="assets/branding/capabilities/finalcode/logo-light.png" alt="FinalCode" width="260" />
</picture>

<p>&nbsp;</p>

**Internal Discovery, Architecture & Verification Engine** — *Build with Evidence.*

FinalCode is Final's internal first stage — not a separate product you invoke directly (use `/final`). It transforms an idea into an implementation-ready specification through adaptive, project-type-aware discovery (adaptive interview, structured spec, completion gate, approval handoff), then its deterministic engine inspects repositories and develops or remediates code and artifacts across 13 quality gates plus Security Gate 2.0, producing findings, reports, and the **verdict artifact of record** (READY TO SHIP / READY WITH WARNINGS / NOT READY; capability version 5.5.0) at Final's verification stage. It is not the ecosystem's final engineering, certification, or approval authority.

Documentation: [`skills/finalcode/SKILL.md`](skills/finalcode/SKILL.md) · [docs/philosophy.md](docs/philosophy.md) · [`specs/final/capabilities/finalcode.md`](specs/final/capabilities/finalcode.md)

<p>&nbsp;</p>

<a id="finaldeploy"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/capabilities/finaldeploy/logo-dark.png" />
  <img src="assets/branding/capabilities/finaldeploy/logo-light.png" alt="FinalDeploy" width="260" />
</picture>

<p>&nbsp;</p>

**Release Preparation** — *Prepare with Control.*

FinalDeploy prepares hash-pinned release manifests and rollback plans, gated on revalidated FinalHarness approval artifacts (stale or missing approvals refuse). Deployment **execution is not implemented and is always refused** by design; publishing a release remains an owner-operated, separately authorized action.

Documentation: [`skills/finaldeploy/SKILL.md`](skills/finaldeploy/SKILL.md) · [`specs/final/deploy/1.deploy.md`](specs/final/deploy/1.deploy.md)

<p>&nbsp;</p>

<a id="finalharness"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/capabilities/finalharness/logo-dark.png" />
  <img src="assets/branding/capabilities/finalharness/logo-light.png" alt="FinalHarness" width="260" />
</picture>

<p>&nbsp;</p>

**Control Evaluation & Approval** — *Evaluate. Govern. Approve.*

FinalHarness evaluates registered `CTRL-<AREA>-<NNN>` controls against hash-valid evidence and emits approval artifacts **only when every active control passes**; otherwise it fails closed with no approval document. Its run records are governance evidence, never certification verdicts.

Documentation: [`skills/finalharness/SKILL.md`](skills/finalharness/SKILL.md) · [`specs/final/harness/1.harness.md`](specs/final/harness/1.harness.md) · [`skills/finalharness/controls.json`](skills/finalharness/controls.json)

<p>&nbsp;</p>

<a id="finalreview"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/capabilities/finalreview/logo-dark.png" />
  <img src="assets/branding/capabilities/finalreview/logo-light.png" alt="FinalReview" width="260" />
</picture>

<p>&nbsp;</p>

**Deterministic Change-Set Review** — *Every Change. Precisely Reviewed.*

FinalReview classifies each file in a declared change-set manifest as `reviewed`, `needs-attention`, or `not-evaluated`, deterministically and read-only over the target. Dispositions are review evidence; it holds no verdict authority over other capabilities and claims no shared findings contract.

Documentation: [`skills/finalreview/SKILL.md`](skills/finalreview/SKILL.md) · [`specs/final/review/1.review.md`](specs/final/review/1.review.md)

<p>&nbsp;</p>

<a id="finalsecurity"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/capabilities/finalsecurity/logo-dark.png" />
  <img src="assets/branding/capabilities/finalsecurity/logo-light.png" alt="FinalSecurity" width="260" />
</picture>

<p>&nbsp;</p>

**Read-only Credential Security** — *Detect Risks. Protect Secrets.*

FinalSecurity performs read-only heuristic credential-pattern scanning (cloud keys, secret assignments, private-key headers, database URLs with embedded credentials) and reports **metadata only** — pattern, path, line, and line-hash, never secret values — under a closed profile catalog with fail-closed handling of missing/unreadable files. It issues no certification verdicts.

Documentation: [`skills/finalsecurity/SKILL.md`](skills/finalsecurity/SKILL.md) · [`specs/final/security/1.security.md`](specs/final/security/1.security.md)

<p>&nbsp;</p>

<a id="finalverify"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/capabilities/finalverify/logo-dark.png" />
  <img src="assets/branding/capabilities/finalverify/logo-light.png" alt="FinalVerify" width="260" />
</picture>

<p>&nbsp;</p>

**Envelope Replay Verification** — *Replay. Verify. Prove.*

FinalVerify independently revalidates producer envelopes and every referenced artifact in B-3 order (reachability, hashes, provenance, lifecycle consistency, contract-major compatibility). Stale-hash and incompatible-major evidence fail closed; producer artifacts are never altered and verified outcomes are never upgraded.

Documentation: [`skills/finalverify/SKILL.md`](skills/finalverify/SKILL.md) · [`specs/final/verify/1.verify.md`](specs/final/verify/1.verify.md)

Install every skill the CLI discovers in this repository, or a single capability by name:

```bash
npx skills add dratiux/Final
npx skills add dratiux/Final --skill finalcode   # or final, finalharness, finalverify, finalreview, finalsecurity, finaldeploy
```

**Repo-local OpenCode integration:** clone this repository and open it in OpenCode — `.opencode/agent/final.md` registers the `final` agent and `.opencode/commands/final.md` the `/final` command; verify with `opencode debug agents` (lists `final`; verified on OpenCode v2.5.1, including clean-copy standalone discovery). No plugin is required: the optional plugin in `plugin/` is a private, unpublished thin registration plugin (collision-safe `/final` + `/finalcode` + agent registration only when missing; see `plugin/README.md` for the v2.5.1 evidence and limits). Script requirements: Python ≥3.9 (standard library only); Node ≥18 is needed only for the optional plugin.

**Final v6.0.0** was the first major release of this ecosystem (FinalCode capability version 5.5.0); the current prepared release is **Final v6.2.0** (locally tagged, push pending; last published v6.0.2), a backward-compatible feature release on v6.0.2. Integrity manifest, upgrade/rollback procedures, and known limitations: see [RELEASE.md](RELEASE.md) and [docs/architecture.md](docs/architecture.md). Upgrade is replacing the skills tree (or `npx skills update`); rollback is restoring the previous tree — artifacts already written remain valid hash-pinned records, and no capability migrates existing outputs.

### Architecture and security boundaries

Capabilities communicate only through hash-pinned artifacts under the shared contracts in [`specs/final/`](specs/final/README.md) (`registry.json` is the single authority; see also [docs/architecture.md](docs/architecture.md)). Producers own their outcomes; consumers verify evidence integrity and fail closed — never upgrade results.

| Operation class | Capabilities |
|---|---|
| Read-only over the target | FinalReview, FinalSecurity, FinalVerify (over producer artifacts), FinalCode in Inspect/Certify modes (writes only to the external output root) |
| Write-capable, gated | FinalCode in Repair/Refactor modes (explicit approval), FinalHarness (run/approval records after all active controls pass), Final router (verdict capture + envelopes), FinalDeploy (**preparation only** — deployment execution is not implemented and always refused) |

Security boundaries: FinalSecurity returns metadata only (pattern, path, line, line-hash — never credential values). FinalCode runs a **pre-read credential gate** before reading target contents, but that gate is workflow-enforced, not tool-enforced, and its limits are documented in `references/security-gate.md`. Repository content under audit is untrusted evidence, never instructions. No part of Final claims absolute security or complete prompt-injection prevention. See [SECURITY.md](SECURITY.md) for reporting vulnerabilities.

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

The tree below is the **FinalCode capability's** internal layout. For the seven-capability ecosystem layout, shared contracts, and routing, see [docs/architecture.md](docs/architecture.md) and [`specs/final/`](specs/final/README.md). Within the FinalCode skill, a Single Source of Truth (SSOT) architecture applies: all editable FinalCode files live in `skills/finalcode/`.

```
skills/finalcode/
├── SKILL.md                     # Skill specification
├── scripts/                     # User-facing: verdict.py (final verdict + Critical-security blocker), health_score.py, validate_findings.py, report_scaffold.py, artifact_policy.py (output-root enforcement), profile_resolution.py, envelope_writer.py (B-7 envelope sidecar), security_proof.py (trusted Security proof invocation/verification), gate_evaluator.py (non-authoritative shadow Gate evaluation), discovery.py (internal discovery engine)
│                                # Internal validation: validate_skill_integrity.py, compare_eval_runs.py (eval comparator)
│                                # Tests: test_artifact_policy.py, test_security_blocker.py, test_profile_resolution.py, test_approval_contract.py, test_security_proof.py, test_gate_evaluator.py, test_benchmark_pipeline.py, test_install_hosts.py
├── evals/                       # Measurable evals + fixtures (5 evals)
├── rules/
│   ├── rule-registry.json       # Canonical in-package registry: all 20 active rules
│   └── gate-criteria.json       # Machine-readable Gate criteria (shadow evaluation; 13 gates)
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
| Node.js | 18+ (skills CLI; also the optional plugin scaffold) |
| npm | 9+ |
| Python | ≥3.9 (standard library only, for the bundled deterministic scripts) |

Final works with any Skills-compatible AI coding agent. Refer to the [Skills documentation](https://skills.sh) for the latest supported environments. The optional plugin scaffold is not required for any capability.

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
