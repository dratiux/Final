# Documentation index

This directory holds the documentation for the Final Skill: a practical
eight-stage workflow expressed as Skills.

| Page | Contents |
|---|---|
| [Overview](overview.md) | What Final is, who it is for, what makes it different. |
| [The eight-stage lifecycle](lifecycle.md) | The eight stages in order, how they relate, and how to move between them. |
| [Commands](commands.md) | The command surface: `/final` and the eight stage commands. |
| [Installation](installation.md) | Requirements and installation paths (human-facing). |
| [AI agent installation guide](installation/AI-INSTALLATION.md) | The authoritative environment-detection, install, verification, and removal procedure an AI agent follows; the README's copy-ready prompt points here. |
| [Hosts](hosts.md) | Host support and its verified limits. |
| [Live-host testing checklist](live-host-testing.md) | Repeatable manual protocol and evidence template for verifying hosts live. |
| [Worked example: tiny project](examples/tiny-project.md) | End-to-end 8-stage walkthrough for a 1-file Python CLI (`tiny` profile). |
| [Worked example: standard project](examples/standard-project.md) | End-to-end 8-stage walkthrough for a paginated web API (`standard` profile). |
| [Architecture](architecture.md) | The repository as implemented. |
| [Verification](verification.md) | What the Verification stage checks and reports. |
| [Code review](code-review.md) | The deterministic diff-aware code review tool. |
| [Final Review Action](final-review-action.md) | The GitHub Action: install snippet, inputs/outputs, tags (`v1` moving, `vX.Y.Z` fixed), annotations and SARIF. |
| [Semantic map](semantic-map.md) | The repository semantic map tool. |
| [Host workflow examples](host-examples.md) | Runnable examples for the tools and installers. |

The stage substance lives in the stage Skills: [final-discovery](../skills/final-discovery/SKILL.md),
[final-requirements](../skills/final-requirements/SKILL.md),
[final-architecture](../skills/final-architecture/SKILL.md),
[final-design](../skills/final-design/SKILL.md),
[final-planning](../skills/final-planning/SKILL.md),
[final-development](../skills/final-development/SKILL.md),
[final-verification](../skills/final-verification/SKILL.md), and
[final-delivery](../skills/final-delivery/SKILL.md). The parent skill is
[final](../skills/final/SKILL.md).
