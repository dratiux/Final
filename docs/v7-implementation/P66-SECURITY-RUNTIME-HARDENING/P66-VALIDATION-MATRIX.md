# P66 Validation Matrix

| Test | Environment | Command | Expected | Actual | Evidence | Status |
|---|---|---|---|---|---|---|
| Deterministic self-tests (43) | Local repo | self-test loop | all pass | all pass | this session | **PASS** |
| Plugin registration | Local repo | `node --test plugin/final.test.mjs` | 14 pass | 14 pass | this session | **PASS** |
| Skill integrity | Local repo | `validate_skill_integrity.py` | 0 errors | 0 errors | this session | **PASS** |
| Identity scan | Local repo | `check-public-identity.py` | 0 hits | 0 hits | this session | **PASS** |
| Branding | Local repo | `check-branding.py` | OK | OK | this session | **PASS** |
| Documentation links | Local repo | `check-doc-links.py` | 0 broken | 65 links OK | this session | **PASS** |
| Version sync | Local repo | `validate-version-sync.py` | 7.0.1 | 7.0.1 | this session | **PASS** |
| Stage registry | Local repo | `stage_registry.py --validate` | 8 stages, packaged copy identical | OK | this session | **PASS** |
| Spec drift | Local repo | `validate-specs.py` | PASS | PASS | this session | **PASS** |
| Benchmarks | Local repo | `validate-regression.py` | PASS | PASS | this session | **PASS** |
| Tiny-app pipeline | Local repo | `--pipeline` | PASS | PASS | this session | **PASS** |
| PR CI | GitHub Actions | Run 50428231715 | success | success | https://github.com/dratiux/Final/actions/runs/50428231715 | **PASS** |
| Standalone plan outside repo | Simulated global layout (`/tmp/opencode/p66-global/final`) | `stage_runner --state-dir state --plan` | exit 0 | exit 0 | this session | **PASS** |
| Explicit `--repo` override | Same | `--repo /mnt/…/08_Code --plan` | exit 0 | exit 0 | this session | **PASS** |
| Eight-stage registry | Same | `stage_registry.py --list` | 8 | 8 | this session | **PASS** |
| Project State init/validate | Same | `project_state.py init` + `validate --chain` | valid | valid | this session | **PASS** |
| Missing registry | Same | `FINAL_STAGE_REGISTRY=/tmp/opencode/nope.json` | clear error, non-zero | error, exit 2 | this session | **PASS (fail closed)** |
| Invalid manifest | Same | corrupt `stage-registry.json` | clear error, non-zero | parse error, exit 2 | this session | **PASS (fail closed)** |
| No unintended execution | Same | `--plan` | no stage record | no stage record | this session | **PASS** |
| Governance check | Installed skill | `owner_approval.py --check-environment` | refuse without TTY | exit 3 | this session | **BOUNDARY (not a pass)** |
| Installed registry resolution | `~/.agents/skills/final` | `stage_registry.py --list` / `--validate` | 8 stages | 8 stages | this session | **PASS** |
| Installed plan outside repo | Installed skill | `stage_runner --plan` from `/tmp/opencode/p66-project` | exit 0 | exit 0 | this session | **PASS** |
| Installed project state | Installed skill | init + validate | valid | valid | this session | **PASS** |
| Installed W007 rule | Installed skill | grep security-gate.md | fail-closed phrase present | present | this session | **PASS** |
| Skill discovery by runtime | OpenCode v2.5.1 | runtime skill availability after install | discovered | discovered | harness skill update | **PASS** |
| Agent `final` discovery | OpenCode, repository | `opencode --standalone debug agents` | listed | listed | earlier live run; agent file unchanged | **PASS (repo context)** |
| Agent `final` outside repo | OpenCode, neutral dir | same | not registered | not listed | this session | **NOT APPLICABLE** (agent registration is repository-local; the skill is discovered as a skill) |
| Snyk re-audit | skills.sh | audit page | clean | audit not rerunnable | this session | **NOT RUN** |
| Hosted protected integration | GitHub Actions | integration job | qualified or skipped | `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` | prior runs | **SKIPPED** |
| Qualified protected integration | Owner host (Class 1) | `integration/security_proof_live.py` | PASS | PASS | this session | **PASS** |
| Interactive TUI | Local | TUI session | run | no TTY | — | **NOT RUN** |
| Non-OpenCode hosts | Other runtimes | host sessions | run | not installed | — | **NOT RUN** |
| Privileged TCB reinstall | Administrator | `sudo … install --upgrade` | run | no admin access | — | **BLOCKED BY ENVIRONMENT** |

Skipped, blocked and not-run items are never counted as passed.
