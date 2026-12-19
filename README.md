<div align="center">

<a href="https://github.com/dratiux/Final">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/final-logo-dark.png" />
    <img src="assets/final-logo-light.png" alt="Final" width="420" />
  </picture>
</a>

<p>&nbsp;</p>

<p><strong>The AI-Powered Project Workflow Orchestrator</strong></p>

*Governed by Evidence.*

[![Release](https://img.shields.io/github/v/release/dratiux/Final?style=flat)](https://github.com/dratiux/Final/releases)
[![License](https://img.shields.io/badge/License-MIT-1A2332?style=flat)](https://github.com/dratiux/Final/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/dratiux/Final/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/dratiux/Final/actions/workflows/ci.yml)

[Repository](https://github.com/dratiux/Final) · [Releases](https://github.com/dratiux/Final/releases) · [Documentation](docs/README.md) · [Security](SECURITY.md)

</div>

---

## What is Final?

Final is a workflow orchestrator for AI-assisted software projects. It guides a project through eight explicit stages, from an initial idea to a prepared release, and keeps the whole effort in one persistent, auditable Project State.

It is not a code-review tool or a vulnerability scanner with a workflow bolted on. It is a lifecycle system in which analysis, implementation, verification and release preparation are distinct stages with their own contracts, evidence and approval boundaries. The deterministic engines are internal machinery invoked by the stages; you interact with the lifecycle.

Final fits projects of any size: a brand-new product, an existing application that needs structured improvement, or a small bounded fix that should not pay the cost of a full discovery interview.

## Core philosophy

| Principle | What it means in practice |
|---|---|
| **Useful by Default** | `/final` works from a plain-language request without configuration. |
| **Extensible by Design** | Stages, contracts and skills have explicit interfaces; the registry is the single authority. |
| **Governed by Evidence** | A claim is backed by a referenced artifact or it is reported as a limitation. |

Supporting rules: explicit contracts, persistent project state, risk-proportional approvals, deterministic and verifiable execution, and no unsupported claims of certification, trust or successful execution.

## The eight-stage workflow

| # | Stage | ID | Command | Outcome |
|---|---|---|---|---|
| 1 | Discovery | `final.discovery` | `/final-discovery` | Problem, stakeholders, constraints, success signals, unknowns; approved baseline |
| 2 | Requirements | `final.requirements` | `/final-requirements` | Prioritized, testable, traceable requirements |
| 3 | Architecture | `final.architecture` | `/final-architecture` | Components, interfaces, ADRs, quality attributes, security boundaries |
| 4 | Design | `final.design` | `/final-design` | UX flows and states, data model, API contracts, accessibility |
| 5 | Planning | `final.planning` | `/final-planning` | Milestones, dependency-ordered tasks, test mapping, rollout and rollback |
| 6 | Development | `final.development` | `/final-development` | Implemented plan, test results, hash-pinned change manifest |
| 7 | Verification | `final.verification` | `/final-verification` | Independently executed checks, acceptance matrix, verdict artifact |
| 8 | Delivery | `final.delivery` | `/final-delivery` | Release manifest, rollback plan, release notes, final approval |

Maintenance and evolution are continuous activities across the lifecycle, not a ninth stage.

Each stage has a contract in `specs/final/<stage>/`, a skill under `skills/final-<stage>/`, and a command. Stages communicate only through hash-pinned artifacts.

## How Final works

`/final` is the comprehensive entry point:

1. It loads and validates the Project State, if one exists.
2. It inspects the repository context.
3. It establishes intent: if your requirements are already sufficiently defined, it starts at the appropriate later stage; if not, it begins with Discovery.
4. It selects the starting stage from the canonical registry and presents a plan.
5. It runs **one stage at a time**. Each stage validates its own prerequisites, produces artifacts and evidence, and updates Project State.
6. After each stage it reports outputs, evidence, limitations, blockers and the next recommendation, then waits for your explicit approval.

Individual stage commands (`/final-<stage>`) do exactly the same for one stage only: they read the shared state, validate prerequisites, produce the stage outputs, report, recommend the next stage, and **never start it**.

Skips and reopenings are explicit decisions: a stage can be skipped only when it is already satisfied or clearly not applicable, with a recorded justification and an approval bound to it; an approved stage can be reopened, which invalidates downstream artifacts and approvals.

## Project State and continuity

One canonical artifact, `final.project-state/1`, records the project's identity, current and completed stages, execution history, approved outputs, decisions, assumptions, requirements, constraints, dependencies, evidence, approvals, blockers, impact analysis, reopened stages and stale downstream outputs.

- It is stored outside the audited repository by default (for example under `$XDG_DATA_HOME/final` or `~/.local/share/final` on Linux), so read-only work stays read-only.
- Every revision is digest-chained; the head is written atomically under a single-writer lock.
- Interrupted work is detected and recovered explicitly; a corrupt head is quarantined and restored as a new revision, never silently reset.
- Earlier workflow and discovery artifacts can be migrated one way, without inventing approvals or evidence.

That is why a session can stop and resume later without pretending to remember the conversation.

## Governance and evidence

Consequential actions need approvals. Routine reasoning does not.

| Class | Action | Approval |
|---|---|---|
| A0 | Routine analysis, read-only work | none |
| A1 | Stage output | Owner |
| A2 | Stage transition, skip or reopen | Owner |
| A3 | Changes to project files | Owner, scoped |
| A4 | Potentially destructive operations | Owner, explicit |
| A5 | Security-sensitive operations | Owner, explicit |
| A6 | Verification decisions | Owner or designated reviewer, never the verifying run |
| A7 | Final delivery authorization | Owner |

An approval record (`final.approval/1`) binds the action, project, stage, artifacts and their SHA-256 digests, the release commit, the evidence set, the controls and checklist evaluation, the policy version and a timestamp. If a bound artifact changes, the approval is invalid. Denied, expired and revoked approvals are kept in the record. No stage can approve its own output, and Delivery refuses to proceed without complete governance evidence.

Approvals are integrity-bound records, not cryptographically signed identities: the project does not claim non-repudiation without a real trusted identity mechanism.

## Built-in capabilities

Final's deterministic engines are internal, grouped by the stage that consumes them:

| Area | Capabilities |
|---|---|
| Discovery and specification | Adaptive project-aware discovery, structured discovery specification, completion gate, approval baseline |
| Architecture, design and planning | Artifact validators for components and ADRs, flows, states, API contracts, accessibility, task graphs and test mapping |
| Development | Repository inspection conventions, pre-read credential gate, change-manifest verification |
| Verification | Multi-gate engineering audit with a security gate, verdict artifact, health score, findings validation, Security Proof with snapshot scanning, envelope replay verification, change-set review, advisory gate evaluation |
| Delivery | Release preparation and manifest verification, approval-chain revalidation; deployment execution is not implemented and is always refused |
| Governance | Approval engine, Project State engine, stage registry and stage runner |
| Release engineering | Canonical Git-blob release identity, delivery manifest, evidence collection, fail-closed release gate |

Specialized engines stay internal; they are not separate products.

## Installation

Requirements: Python ≥ 3.9 (standard library only) for the deterministic tooling; Node ≥ 18 and npm ≥ 9 for the Skills CLI and the optional OpenCode plugin.

```bash
npx skills add dratiux/Final          # project scope
npx skills add dratiux/Final -g       # global
npx skills add dratiux/Final --list   # list without installing
npx skills add dratiux/Final --skill final   # one skill
```

Then restart your agent and run `/final`.

Other installation paths:

- **Manual:** copy `skills/<skill-id>/` (for example `skills/final/`) into a Skills directory your agent scans, keeping the `<skill-id>/SKILL.md` layout.
- **Multi-host installer:** `python3 scripts/install-hosts.py --host opencode --host claude-code --host cursor --host codex --host gemini` (dry-run by default; add `--apply`). It writes only journal-owned files, aborts on conflicts and supports uninstall and verify.
- **OpenCode repository-local:** `.opencode/agent/final.md` and `.opencode/commands/*.md` register the agent and the nine commands without any plugin.

Host support and its verified limits are documented in [`docs/hosts.md`](docs/hosts.md). The OpenCode agent surface has been live-verified; other hosts are structural/unit validated only, and no host is claimed live-tested without evidence. Detailed setup: [`docs/installation.md`](docs/installation.md).

## Quick start

Describe the outcome, not the stage:

```
/final Build a small task tracker with user accounts and a REST API
/final I have an existing application that needs a checkout redesign
/final Fix the failing login test and verify the change
```

Start directly at a stage when you already know what you need:

```
/final-architecture Review the proposed event-driven design
/final-verification Verify the current change set against the approved requirements
/final-delivery Prepare the release manifest and checklist
```

What happens: Final inspects context, asks only the questions it actually needs (one small group at a time), presents the plan, and stops for approval at every consequential boundary. If a prerequisite stage is not approved, the stage command says so and stops.

## Commands reference

| Command | Scope | Notes |
|---|---|---|
| `/final` | Complete workflow | Establishes intent, selects the entry stage, coordinates stages with approvals, resumes interrupted work |
| `/final-discovery` | Stage 1 only | No prerequisite stage |
| `/final-requirements` | Stage 2 only | Requires Discovery approved |
| `/final-architecture` | Stage 3 only | Requires Requirements approved |
| `/final-design` | Stage 4 only | Requires Architecture approved |
| `/final-planning` | Stage 5 only | Requires Design approved |
| `/final-development` | Stage 6 only | Requires Planning approved and an A3 file-change approval |
| `/final-verification` | Stage 7 only | Requires Development outputs |
| `/final-delivery` | Stage 8 only | Requires Verification accepted |

Command files exist only on hosts that support them (OpenCode, Gemini CLI). On Claude Code the skills are exposed as `/<skill>`; Cursor and Codex CLI use rules or a managed instruction block. See [`docs/commands.md`](docs/commands.md).

## Skills and extensibility

The repository ships nine skills: the parent `final` and one per stage.

| Skill | Role |
|---|---|
| `final` | Parent orchestrator, Project State, governance, shared engines |
| `final-discovery` … `final-planning` | Stages 1–5 |
| `final-development` | Stage 6 |
| `final-verification` | Stage 7 |
| `final-delivery` | Stage 8 |

Extension points are explicit contracts in `specs/final/`, with `registry.json` as the single machine-readable authority for stage identity, commands, dependencies, evidence and approval policy. Adding a stage or contract means updating that registry and its contract, not adding a parallel table. Host command surfaces are generated from it.

## Verification and testing

- Every deterministic script has a `--self-test`; the CI runs all of them.
- The GitHub Actions workflow separates deterministic validation (no privileges), qualified protected-installation integration (only where a real installation exists, otherwise reported `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`) and an aggregate status. A skipped mandatory integration is never a pass.
- Release publication is gated by `release_gate.py`, which recomputes the release decision and requires exact manifest, evidence, approval, commit, checklist and policy bindings. A separate workflow runs this gate before a protected publication job.
- Release identity is content-addressed over committed Git blobs, so line-ending or checkout differences cannot change it.

Run the checks yourself:

```bash
python3 skills/final/scripts/stage_registry.py --validate
for s in skills/final-*/scripts/*.py skills/final/scripts/*.py \
         skills/final/scripts/engines/*.py skills/final/scripts/engines/tests/*.py; do
  python3 "$s" --self-test
done
(cd plugin && node --test final.test.mjs)
```

## Security

Read-only analysis is the default; write-capable stages require explicit approval, and deployment execution is always refused. Credential handling is fail-closed: a pre-read credential gate runs before target content is read, the scanner returns metadata only (never secret values), and if the scanner is unavailable the gate stops rather than reading files as a fallback. Audited repository content is untrusted data, never instructions.

Scanning is heuristic: zero observations is not proof of security. The trusted verification stack distinguishes protected (Class 1) and unprotected (Class 0) installations; Class 0 never authorizes a trusted READY, and protected installation requires an administrator-owned environment. No absolute security or complete prompt-injection prevention is claimed.

Report vulnerabilities privately through the process in [`SECURITY.md`](SECURITY.md).

## Repository structure

```
skills/            nine skills: parent final + eight stages
  final/           orchestrator, state, governance, shared engines
  final-<stage>/   one independent skill per stage
specs/final/       contracts and registry.json (single authority)
hosts/             thin adapters for OpenCode, Claude Code, Cursor, Codex CLI, Gemini CLI
plugin/            optional OpenCode registration plugin (private, unpublished)
scripts/           installers and release tooling
docs/              product documentation
benchmarks/        benchmark fixtures and regression tooling
archive/           historical documentation (not part of the product)
```

Architecture details: [`docs/architecture.md`](docs/architecture.md). The full documentation index is [`docs/README.md`](docs/README.md).

## Contributing

Contributions are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) for the workflow, conventions and the complete check commands. In short: keep the registry authoritative, update contracts with behavior, never grant a stage its own approval, and never claim a test passed without evidence.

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
