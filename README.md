<div align="center">

<a href="https://github.com/dratiux/Final">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/final-logo-dark.png" />
    <img src="assets/final-logo-light.png" alt="Final" width="420" />
  </picture>
</a>

<p><strong>The AI-Powered Project Workflow Orchestrator</strong></p>

*Governed by Evidence.*

[![Release](https://img.shields.io/github/v/release/dratiux/Final?style=flat)](https://github.com/dratiux/Final/releases)
[![License](https://img.shields.io/badge/License-MIT-1A2332?style=flat)](https://github.com/dratiux/Final/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/dratiux/Final/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/dratiux/Final/actions/workflows/ci.yml)

[Repository](https://github.com/dratiux/Final) · [Releases](https://github.com/dratiux/Final/releases) · [Documentation](docs/README.md) · [Security](SECURITY.md)

</div>

---

**Final** orchestrates a governed project lifecycle for AI-assisted software
work. You describe the outcome you want; Final decides where in the lifecycle
to start, coordinates the stages, and keeps the project in one canonical
Project State.

- **One orchestrator, eight stages.** `/final` is the comprehensive entry
  point; each `/final-<stage>` command runs a single stage independently and
  never advances without explicit approval.
- **Persistent Project State.** Decisions, assumptions, requirements, artifacts,
  evidence and approvals survive across sessions; interrupted work resumes from
  recorded artifacts rather than conversation memory.
- **Evidence-based governance.** Consequential actions are gated by
  risk-proportional owner approvals bound to exact artifact digests, and the
  Delivery gate fails closed without complete governance evidence.
- **Planning, execution, verification and delivery stay distinct.** Stages
  produce plans and artifacts, Development changes code, Verification
  independently evaluates it, and Delivery prepares a release while refusing to
  execute a deployment.

The lifecycle runs Discovery → Requirements → Architecture → Design → Planning →
Development → Verification → Delivery. Maintenance and evolution remain
continuous activities rather than a ninth stage.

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

Final's software components are distributed under the MIT License, subject to the terms and conditions stated in [LICENSE](LICENSE).

See [LICENSE](LICENSE) for the complete license text.

## Copyright, Ownership & Attribution

Copyright © 2026 Abdullah K. All rights reserved except for the rights expressly granted under the applicable licenses.

Final is an independently developed project. Its original architecture, workflow orchestration model, lifecycle specifications, governance mechanisms, verification systems, development tooling, documentation, visual identity, and first-party creative materials are attributed to their respective authors and copyright holders.

The following ownership and licensing distinctions apply throughout this repository:

- **Original Project Materials.** Final's product architecture, eight-stage lifecycle, stage contracts, Project State model, orchestration logic, governance framework, verification mechanisms, release processes, and original implementation materials are original project work. Copyright ownership remains with their respective authors, subject to the permissions granted by the applicable license.

- **Brand Identity and Visual Assets.** The Final name, original logo designs, visual identity, and first-party branding assets are project-identifying materials. Their inclusion in this repository does not grant any trademark rights, imply endorsement, or authorize misleading use of the Final identity.

- **Documentation and Creative Works.** Original written documentation, architectural descriptions, diagrams, specifications, examples, and other first-party creative materials are attributed to their respective authors. Their use and redistribution remain subject to the applicable license terms and any specific notices accompanying those materials.

- **First-Party Software.** Original software components, including materials under `skills/`, `scripts/`, `plugin/`, and `hosts/`, are distributed under the MIT License as specified in [LICENSE](LICENSE), unless a component contains a separate licensing notice.

- **Third-Party Materials.** External software, libraries, tools, trademarks, references, and other third-party materials remain the property of their respective owners. Their use, redistribution, and attribution are governed by their respective licenses, permissions, and applicable terms. Any required copyright notices, license texts, and attribution statements must be preserved.

- **Independent Development and Affiliation.** References to external platforms, AI systems, development environments, frameworks, and other products are provided solely for identification, interoperability, and compatibility purposes. Such references do not establish ownership, partnership, sponsorship, or endorsement.

This notice identifies project ownership and attribution; it does not create additional licensing restrictions, replace third-party licenses, or modify the permissions and obligations established by the MIT License.

Where a specific component or asset carries its own license, copyright notice, or attribution requirements, those terms take precedence for that material. All applicable third-party notices and license conditions must remain intact.

For the complete software licensing terms, see [LICENSE](LICENSE).
