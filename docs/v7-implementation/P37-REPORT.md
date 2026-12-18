# P37 Report — Eight Official Stages

**Status: VERIFIED** (stage skills, commands and contracts implemented; legacy identity retirement is P40)

## 1. Delivered

| Stage | Skill | Command surface | Contract | Deterministic helper | Self-test |
|---|---|---|---|---|---|
| Discovery | `skills/final-discovery/SKILL.md` | `/final-discovery` | `specs/final/discovery/1.discovery.md` | `discovery_stage.py` | pass |
| Requirements | `skills/final-requirements/SKILL.md` | `/final-requirements` | `specs/final/requirements/1.requirements.md` | `requirements_stage.py` | pass |
| Architecture | `skills/final-architecture/SKILL.md` | `/final-architecture` | `specs/final/architecture/1.architecture.md` | `architecture_stage.py` | pass |
| Design | `skills/final-design/SKILL.md` | `/final-design` | `specs/final/design/1.design.md` | `design_stage.py` | pass |
| Planning | `skills/final-planning/SKILL.md` | `/final-planning` | `specs/final/planning/1.planning.md` | `planning_stage.py` | pass |
| Development | `skills/final-development/SKILL.md` | `/final-development` | `specs/final/development/1.development.md` | `development_stage.py` | pass |
| Verification | `skills/final-verification/SKILL.md` | `/final-verification` | `specs/final/verification/1.verification.md` | `verification_stage.py` | pass |
| Delivery | `skills/final-delivery/SKILL.md` | `/final-delivery` | `specs/final/delivery/1.delivery.md` | `delivery_stage.py` | pass |

Every SKILL.md states: the stage runs only itself, validates prerequisites, produces outputs and evidence, stops and recommends the next stage, and never approves itself.

## 2. Command generation

- `specs/final/registry.json` now carries `product` (Final identity) and per-stage `description` + `script`.
- `scripts/generate-host-surfaces.py` renders 27 files from that registry: 9 OpenCode commands (repo-local + host mirror) and 9 Gemini TOML commands. `--check` is clean.
- No second stage/command table: the generator and `stage_registry.py` both read the registry.
- `scripts/install-hosts.py` now installs commands by enumerating the shipped surface directories, not a hard-coded list.

## 3. Verification evidence

| Check | Result |
|---|---|
| Eight stage helper self-tests | 8/8 pass |
| `stage_registry.py --validate` | `stage registry OK: 8 stages` |
| `generate-host-surfaces.py --check` | `host surfaces OK (27 files)` |
| Installer suite (`test_install_hosts.py`) | pass (mirror parity, dry-run, conflicts, managed blocks, rollback, uninstall, engine parity, CLI) |
| Full Python self-test loop | 38 scripts, 0 failures |

## 4. Honest boundaries

- Stage helpers validate artifacts and enforce domain rules; they do not perform agent reasoning (the interview, design authoring, implementation, etc. remain agent procedures governed by SKILL.md and the contracts).
- Discovery's adaptive interview engine still ships with the legacy capability until P40 migrates it into `final-discovery`; the stage contract and artifact validation are already owned here.
- `/finalcode` still exists as a transitional internal command; it is removed in P40.
- Host installation of the new commands is structurally verified through the installer suite; live host discovery for the nine-command surface is P39/P42 evidence.
