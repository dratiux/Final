# P64 Validation Matrix

| Test | Environment | Result | Evidence | Reason if not executed |
|---|---|---|---|---|
| Deterministic self-tests (43 scripts) | Local (Python 3.14.10) | **PASS** | Self-test loop output, this session | — |
| Plugin registration tests | Local (Node 26) | **PASS** 14/14 | `node --test plugin/final.test.mjs` | — |
| Installer suite | Local | **PASS** | `test_install_hosts.py --self-test` | — |
| Skills CLI discovery | Local | **PASS** | `npx skills add . --list` → Found 9 skills | — |
| Skill integrity validator | Local | **PASS** | `validate_skill_integrity.py` | — |
| Stage registry | Local | **PASS** | `stage_registry.py --validate` → 8 stages | — |
| Specification drift + drill | Local | **PASS** | `validate-specs.py`, 25/25 drill | — |
| Public identity scan | Local | **PASS** | 0 retired identities | — |
| Branding check | Local | **PASS** | single canonical logo | — |
| Documentation links | Local | **PASS** | 65 relative links | — |
| Version synchronization | Local | **PASS** | 7.0.1, 11/11 carriers | — |
| Benchmark regression | Local | **PASS** | `validate-regression.py` | — |
| Tiny-app pipeline | Local | **PASS** | `--pipeline` | — |
| Release evaluator tests | Local | **PASS** | `release_evaluator.py --self-test` | — |
| Release gate tests | Local | **PASS** | `release_gate.py --self-test` | — |
| Release gate hosted negative path | GitHub Actions | **PASS** | Run 50423601633: REFUSED, verify failed closed, publish skipped | — |
| Release gate hosted positive path | GitHub Actions | **NOT_RUN** | — | Requires a genuine release candidate and four real owner approvals; P64 may not create a release |
| Hosted protected integration | GitHub Actions | **SKIPPED** | `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` | Hosted runner has no protected installation (never counted as pass) |
| Interactive TUI command listing | Local host | **NOT_RUN** | — | No interactive terminal in this environment |
| Claude Code / Cursor / Codex / Gemini sessions | Other hosts | **NOT_RUN** | — | Runtimes not installed |
| Privileged TCB reinstall/rollback | Administrator | **BLOCKED_BY_EXTERNAL_REQUIREMENT** | Existing installation verified Class 1 | Needs administrator access |
| Historical tag/release integrity | Live GitHub | **PASS** | v7.0.1, v7.0.0, v6.2.1 tags and releases unchanged | — |
| Governance configuration | Live GitHub API | **PASS** | Environment `release` + ruleset `29955500` read back | — |
| Catalog: nine current entries | Live skills.sh | **PASS** | All nine listed | — |
| Catalog: obsolete entry removal | Live skills.sh | **PENDING** | Six entries remain | Requires platform/owner action; no documented mechanism |
| P64 pull-request CI | GitHub Actions | **PASS** | Run 50425504013 on `bb65de7`, aggregate `PASS_WITH_INTEGRATION_SKIPPED` | — |

Skipped or unexecuted checks are never reported as passed.
