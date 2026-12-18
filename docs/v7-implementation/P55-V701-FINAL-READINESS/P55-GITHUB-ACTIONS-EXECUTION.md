# P55 GitHub Actions Execution

**Status: `NOT_RUN`.**

## 1. Why

`release/v7.0.1` exists only locally. `origin` has `main` only. Pushing the maintenance branch requires explicit push authorization, which this phase does not grant. No GitHub runner is available in this environment.

## 2. Exact requirements to execute it

| Item | Value |
|---|---|
| Branch to push | `release/v7.0.1` |
| Commit | The branch tip after the P55 evidence commit; the release candidate is `5f8382df31a2802192ca14e2f6545b91d9a366ba` and the evidence commit changes no shipped artifact |
| Remote | `origin` (`https://github.com/dratiux/Final.git`) |
| Event required | **A pull request**: the workflow triggers on `push` only for `main` and on `pull_request` for any branch. A plain push of the maintenance branch does NOT trigger it. |
| Workflow | `.github/workflows/ci.yml` (`deterministic`, `security-integration`, `aggregate`) |
| Remaining authorization | Push the branch and open a PR (or authorize both). Then optionally set `FINAL_SECURITY_RUNNER` / `FINAL_SECURITY_INTEGRATION_REQUIRED` repository variables. |

## 3. What must be verified once it runs

- Run ID, workflow name, branch, commit SHA = the branch tip, event = `pull_request`.
- `deterministic` job: all steps pass (41 self-test scripts, manifest tooling, integrity, registry, surfaces, identity, links, version, release docs, plugin, benchmarks, pipeline, gate, drift).
- `security-integration`: `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` on a hosted runner (expected), or `PASS` on a qualified runner.
- `aggregate`: `PASS_WITH_INTEGRATION_SKIPPED` (accepted for this patch per the recorded policy) or `PASS`; never a false green.
- Full logs and test counts recorded.

## 4. What is NOT claimed

No GitHub Actions result is claimed. Local workflow-equivalent runs are not remote CI evidence.
