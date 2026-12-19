<div align="center">

<a href="https://github.com/dratiux/Final">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/final-logo-dark.png" />
    <img src="assets/final-logo-light.png" alt="Final" width="468" />
  </picture>
</a>

<p>&nbsp;</p>

**Final — The AI-Powered Project Workflow Orchestrator**

*Governed by Evidence.*

Useful by Default. Extensible by Design. Governed by Evidence.

[![Release](https://img.shields.io/github/v/release/dratiux/Final?style=flat)](https://github.com/dratiux/Final/releases)
[![License](https://img.shields.io/badge/License-MIT-1A2332?style=flat)](https://github.com/dratiux/Final/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/dratiux/Final/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/dratiux/Final/actions/workflows/ci.yml)

[Repository](https://github.com/dratiux/Final) · [Releases](https://github.com/dratiux/Final/releases) · [Documentation](docs/README.md) · [Security](SECURITY.md)

</div>

---

**Final** is the parent product and workflow orchestrator for the complete
project lifecycle. It orchestrates a governed lifecycle across eight official
stages — Discovery, Requirements, Architecture, Design, Planning, Development,
Verification and Delivery — with one canonical Project State, evidence-bound
approvals, and deterministic verification.

Final is built for people and teams who want an AI-assisted workflow that
keeps its promises checkable: every stage produces artifacts, every
consequential action needs approval, and every claim is either backed by
evidence or labelled as a limitation.

## The eight stages

| # | Stage | Command | What it establishes |
|---|---|---|---|
| 1 | Discovery | `/final-discovery` | Problem, stakeholders, constraints, success signals, unknowns |
| 2 | Requirements | `/final-requirements` | Prioritized, testable, traceable requirements |
| 3 | Architecture | `/final-architecture` | Components, interfaces, technology decisions, security boundaries |
| 4 | Design | `/final-design` | UX/UI flows and states, data model, API contracts, accessibility |
| 5 | Planning | `/final-planning` | Milestones, tasks, dependencies, tests, rollout and rollback |
| 6 | Development | `/final-development` | The approved plan implemented behind a pre-read credential gate |
| 7 | Verification | `/final-verification` | Tests, audit gates, security proof, replay, review, acceptance matrix |
| 8 | Delivery | `/final-delivery` | Release manifest, rollback plan, release notes, final approval |

Maintenance and evolution are continuous activities, not a ninth stage.

## How `/final` works

`/final` establishes intent first: if you already have sufficiently defined
requirements it starts at the right later stage; if not, it guides Discovery.
It inspects existing Project State and repository context, never re-asks what
is already recorded, presents a stage plan, and runs **one stage at a time**.
After each stage it reports outputs, evidence, limitations, blockers and the
next recommendation, then waits for your explicit approval.

## Independent stage commands

Each `/final-<stage>` command runs only its own stage: it reads the shared
Project State, validates its prerequisites, produces that stage's outputs and
evidence, updates state when permitted, reports the result, and recommends the
next stage. It never starts the next stage automatically, and no stage can
approve its own output.

## Shared Project State

One canonical, versioned `final.project-state/1` artifact records project
identity, current and completed stages, execution history, approved outputs,
decisions, assumptions, requirements, constraints, dependencies, evidence,
approvals, blockers, impact analysis, reopened stages and invalidated
downstream artifacts. It is digest-chained, single-writer, atomically
persisted, and resumable after interruption. See
[docs/project-state.md](docs/project-state.md).

## Governance and approvals

Approvals are risk-proportional: routine analysis needs none; stage outputs,
transitions, file changes, destructive actions, security-sensitive actions,
verification decisions and final delivery each have their own gate. Approval
records are bound to exact artifact digests and are invalidated when those
artifacts change. Final Delivery fails closed without complete governance
evidence. See [docs/governance.md](docs/governance.md).

## Installation

```bash
npx skills add dratiux/Final
```

Then restart your agent and run:

```
/final
```

`skills.sh` installs the discovered skills to the location your agent scans.
Manual installation, the multi-host installer, host-specific limitations and
requirements are documented in [docs/installation.md](docs/installation.md).

## Supported hosts

| Host | Status |
|---|---|
| OpenCode | Agent discovery verified on v2.5.1; commands via repo-local files; optional plugin |
| Claude Code | Skills exposed as `/<skill>`; adapter provided; live session not verified |
| Cursor | Pointer rules + managed block; no slash commands |
| Codex CLI | `AGENTS.md` managed block; no slash commands |
| Gemini CLI | Managed block, skills and TOML commands; upstream lifecycle risk |

No host is claimed live-tested beyond recorded evidence. Details:
[docs/hosts.md](docs/hosts.md).

## Quick start

1. Install Final.
2. Run `/final` and describe what you want to build or fix.
3. Answer only the questions Final actually needs.
4. Approve consequential work when asked.
5. Review each stage's evidence before approving the next stage.

## Project principles

- **Useful by default** — works without configuration.
- **Extensible by design** — stages and engines have explicit contracts.
- **Governed by evidence** — no unsupported claims of certification, trust, or successful execution.
- **Explicit contracts** — inputs, outputs, preconditions and postconditions are specified.
- **Persistent project state** — work resumes from artifacts, never assumed memory.
- **Risk-proportional approvals** — the more consequential the action, the stronger the gate.
- **Deterministic and verifiable execution** — engine results are reproducible and hash-pinned.

## Documentation

The documentation index is [docs/README.md](docs/README.md). Highlights:

- [Product overview](docs/overview.md)
- [The eight-stage lifecycle](docs/lifecycle.md)
- [Command reference](docs/commands.md)
- [Project State](docs/project-state.md)
- [Governance and approvals](docs/governance.md)
- [Verification and evidence](docs/verification.md)
- [Architecture](docs/architecture.md)
- [Installation](docs/installation.md)
- [Hosts](docs/hosts.md)
- [Upgrading from an earlier release](docs/upgrading.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

See [SECURITY.md](SECURITY.md) for responsible disclosure. Final performs read-only analysis by default; write-capable stages require explicit approval.

## License

Software components in this repository are distributed under the MIT License.
See [LICENSE](LICENSE) for the complete terms.

## Copyright and Attribution

Copyright © 2026 Abdullah K. All rights reserved for original Final project
materials, including project documentation, original branding, visual identity,
and first-party assets, except where otherwise stated.

This repository distinguishes the following categories:

- **Original Final project materials.** The lifecycle architecture, stage
  contracts, orchestration and governance engines, release tooling and
  documentation were created for this project by its author.
- **Original branding and visual identity.** The Final name and the logo
  variants (`assets/final-logo-dark.png`, `assets/final-logo-light.png`) are
  original project branding. Including them does not grant trademark rights
  beyond the terms in [LICENSE](LICENSE).
- **First-party documentation and assets.** Text, diagrams and reference
  material authored for this project.
- **Software distributed under the repository license.** First-party source
  code under `skills/`, `scripts/`, `plugin/` and `hosts/` is distributed under
  the MIT License in [LICENSE](LICENSE).
- **Third-party software, libraries, trademarks and externally sourced
  materials.** These remain the property of their respective owners and are
  subject to their own licenses and attribution requirements. This repository
  has no third-party runtime dependencies: the Python tooling uses only the
  standard library, and the OpenCode plugin declares no npm dependencies.
  References to other products, agents, platforms or frameworks are for
  identification and compatibility only and do not imply affiliation or
  endorsement.

This section records provenance and attribution. It does not modify, extend or
override the [MIT License](LICENSE); where it and the license differ, the
license governs. Any upstream notices introduced with third-party material must
be preserved.

---

<p align="center">
  © 2026 <a href="https://github.com/dratiux">Abdullah K.</a>
</p>
