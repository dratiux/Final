# P55 CI Workflow Audit

Workflow: `.github/workflows/ci.yml` at the candidate. Triggers: `push` to `main`, `pull_request`. No tag, release, schedule or manual-dispatch workflow exists in the repository.

## 1. Deterministic job (`deterministic`)

Runs on `ubuntu-latest`, unprivileged, no protected TCB. Steps: checkout, Python 3.x, Node 20, skill integrity, stage registry, manifest-tooling self-test, deterministic self-test loop (41 scripts), host surfaces, identity scan, link check, version sync, release docs, plugin tests, benchmark regression, tiny-app pipeline, candidate gate, spec drift.

The loop excludes `engines/integration/` by glob, so a privileged test cannot be collected. Every step was executed locally with the same command (P54/P55 regression).

## 2. Qualified integration job (`security-integration`)

Checks `/usr/local/lib/final-trusted` before running; sets a `qualified` output; runs `integration/security_proof_live.py` only when qualified. Statuses: `PASS`, `FAIL`, `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`. The candidate's integration test was executed on this qualified host: **PASS** (Class 1, scanner from the protected root).

## 3. Aggregate job (`aggregate`)

Emits `PASS` / `PASS_WITH_INTEGRATION_SKIPPED` / `FAIL` / `BLOCKED`:
- deterministic failure → `FAIL`;
- integration failure → `FAIL`;
- integration skipped and `FINAL_SECURITY_INTEGRATION_REQUIRED=true` → `BLOCKED` (workflow fails);
- integration skipped and not required → `PASS_WITH_INTEGRATION_SKIPPED`;
- all pass → `PASS`.

A skipped mandatory deterministic test cannot produce a green aggregate because the deterministic job itself fails.

## 4. Release policy on `PASS_WITH_INTEGRATION_SKIPPED`

Explicit policy for v7.0.1 (recorded, not assumed):

- Qualified protected integration is a **release requirement satisfied in the owner environment**, where a Class 1 installation exists. It was executed there and passed.
- The GitHub-hosted workflow will normally report `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`; that is acceptable for this patch **only because** the same check passes in the qualified owner environment and no protected-installation or trust-classification code changed in v7.0.1 (the security-proof change is Class 0 scanner discovery; trust rules are untouched).
- If a future change touches trust classification or protected installation code, the integration becomes mandatory on a qualified runner and `PASS_WITH_INTEGRATION_SKIPPED` is **not** acceptable.

## 5. Findings

No structural defect remains in the workflow. The one defect found in P55 was outside the workflow file (the integrity validator's worktree handling), corrected in `5f8382d`.
