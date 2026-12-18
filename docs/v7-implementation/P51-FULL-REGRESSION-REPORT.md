# P51 Full Regression Report

Two complete executions are recorded. Neither result was reused from an earlier report.

## 1. Release-commit execution

- Commit: `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`
- Command: `python3 scripts/collect-release-evidence.py --manifest <manifest> --output <evidence>`
- Environment: local workstation; Python 3.14.10; Node v26.13.1; OpenCode v2.5.1; no administrator access; no interactive host runtimes.
- Result: `status: complete`, **16/16 checks pass**, controls `CTRL-SEC-001` pass, `CTRL-REL-001` pass, `CTRL-ENV-001` pass, `CTRL-LEG-001` retired-justified.
- Evidence digest: `sha256:915e3dff…`; location `/tmp/opencode/p45/`.

## 2. Current-HEAD execution (P51)

- Commit: `452c461c0494f564734ceee0cfef9b088309dbf8`
- Same command into `/tmp/opencode/p51/`.
- Exit code 0; `status: complete`; 16/16 checks pass.
- Manifest digest identical (`sha256:e69464e7…`).
- Controls digest equal; **semantic evidence digest equal** (`sha256:915e3dff…`).
- Interpretation: no regression since the release commit; the commit field differs only because HEAD advanced through report-only commits.

## 3. Individual suites

| Group | Command | Exit | Result | Evidence |
|---|---|---|---|---|
| 40 deterministic scripts | `for s in …; do python3 "$s" --self-test; done` | 0 | 40/40 pass | collector `T-SELFTESTS` |
| Stage registry | `stage_registry.py --validate` | 0 | 8 stages | `T-STAGE-REGISTRY` |
| Skill integrity (9 skills) | `validate_skill_integrity.py` | 0 | 0 errors | `T-INTEGRITY` |
| Spec drift | `validate-specs.py` | 0 | PASS | `T-SPEC-DRIFT` |
| Drift drill | `validate-specs.py --fail-drill` | 0 | 25/25 detected | `T-SPEC-DRILL` |
| Plugin | `node --test plugin/final.test.mjs` | 0 | 14/14 | `T-PLUGIN` |
| Installer | `test_install_hosts.py --self-test` | 0 | pass | `T-SELFTESTS` |
| Host surfaces | `generate-host-surfaces.py --check` | 0 | 27 files | `T-SURFACES` |
| Identity scan | `check-public-identity.py` | 0 | 0 hits | `T-IDENTITY` |
| Links | `check-doc-links.py` | 0 | 63 links | `T-LINKS` |
| Version sync | `validate-version-sync.py` | 0 | 7.0.0 | `T-VERSION` |
| Rollback docs | `validate-release-docs.py` | 0 | pass | `T-RELEASEDOCS` |
| Benchmarks | `validate-regression.py` | 0 | PASS | `T-BENCHMARKS` |
| Tiny-app pipeline | `validate-regression.py --pipeline` | 0 | PASS | `T-PIPELINE` |
| Candidate gate | `compare_eval_runs.py --gate candidate` | 0 | NO CANDIDATE | `T-GATE` |
| Secrets | secret scan over shipped artifacts | 0 | 1 documented fake fixture, justified | `T-SECRETS` |
| Manifest hashes | 266 files | 0 | 266/266 | `T-MANIFEST` |

## 4. Workflow behavior

End-to-end `/final` behavior is covered by `stage_runner.py --self-test` (entry selection, prerequisites, begin/finish, skip binding, resume, record validation) and `project_state.py --self-test` (transitions, reopening, invalidation, interrupted recovery). Independent stage invocation is covered by the stage-command resolution check and each stage validator's self-test. Interactive `/final` TUI execution was not run (no TUI available) and is not claimed.

## 5. Limitations

- OpenCode TUI interaction and non-OpenCode host sessions: NOT RUN.
- Privileged TCB install/rollback: NOT RUN (administrator).
- Everything else above: PASS.
