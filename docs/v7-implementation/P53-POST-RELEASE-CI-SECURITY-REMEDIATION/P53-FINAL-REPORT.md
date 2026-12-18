# P53 Final Report

**Classification: `P53_COMPLETE_WITH_ENVIRONMENT_LIMITATIONS`**

## Confirmed facts

- The published v7.0.0 release is intact: tag `v7.0.0` → `9cfcd81…`, GitHub Release published and Latest, `v6.2.1` unchanged at `2d234ac…`. No published ref was modified.
- The CI failure was caused by two defects: a deterministic unit test that required a privileged protected installation, and a sibling-scanner path left stale by the v7 migration.
- A third defect was confirmed during release-integrity verification: the manifest hashed checkout bytes, so the recorded v7.0.0 subject is not reproducible from a fresh checkout.

## Root cause

1. `security_proof.self_test()` called `run_scan()` without an injected protected root, so it depended on `/usr/local/lib/final-trusted`.
2. `_sibling_scanner()` resolved `skills/final/finalsecurity/scripts/final_security.py`, which no longer exists.
3. `build-delivery-manifest.py` hashed working-tree bytes, which differ from committed blobs for CRLF checkouts (`LICENSE`, `assets/finalcode-logo.svg`).

## Corrective changes (commit `6bc5262`, branch `fix/p53-ci-security-test-isolation`)

- Scanner resolves from the engines directory.
- Self-test is hermetic: injected root, host-root guard, explicit negative cases, cleanup failure does not mask errors.
- Qualified integration test with `PASS` / `FAIL` / `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`.
- CI split into deterministic, qualified-integration and aggregate jobs with explicit status semantics.
- Manifest hashing is canonical (Git blob), and a dirty shipped tree is refused.
- Manifest verification in the evaluator, delivery stage and collector uses canonical bytes.

## Tests executed and passed

- 40/40 deterministic self-tests.
- Qualified integration test (this host): PASS.
- Plugin 14/14; installer suite; stage registry; stage contracts; Project State; Governance; release evaluator; host surfaces; identity scan; links; version sync; benchmark regression; tiny-app pipeline; spec drift + 25/25 drill.
- Release evidence collector at `6bc5262`: `status: complete`, 16/16 checks pass.
- Corrected candidate subject: `sha256:26d96249229cd060786e84090ca3c59de8e86ab888b76526755f01a87611bca0`; decision `READY_FOR_OWNER_APPROVAL` with the Delivery gate refused only for the four (new) owner approvals.

## Tests failed

None.

## Tests skipped

- **GitHub Actions workflow execution on the corrected branch** (`WORKFLOW: NOT RUN`): no push authorization and no GitHub runner in this environment.
- Protected-integration on a hosted runner: `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` by design (no protected installation there).
- Corrective patch release: not prepared (requires new owner approvals and publication authorization).

## Environment limitations

The actual hosted CI execution cannot be performed here; the workflow was validated structurally (valid YAML, three jobs) and all its steps were executed locally except the hosted-runner qualification path. No claim is made that the GitHub Actions run passes until it actually runs.

## Remaining risks

- The workflow's first real run may reveal further runner-specific assumptions; the deterministic job now has no protected-root dependency, which was the observed failure.
- The published v7.0.0 recorded digest cannot be corrected in the immutable release; consumers should use the tag/commit identity (`9cfcd81…`), and the canonical subject `d06c61d5…` for reproducibility checks.
- The scanner-path fix changes the release subject; any future release needs fresh approvals.

## Release impact

Patch release `v7.0.1` is warranted (security-diagnostics fix + release tooling). It is not prepared; next actions are in `P53-RELEASE-IMPACT.md` §5.

## Required next actions

1. Owner: authorize a v7.0.1 patch release and new approvals.
2. Owner: push the maintenance branch (or merge it) so GitHub Actions executes the corrected workflow.
3. Administrator: optional protected TCB reinstall (not a blocker on current evidence).

## Evidence package

`docs/v7-implementation/P53-POST-RELEASE-CI-SECURITY-REMEDIATION/`: baseline, failure reproduction, root-cause analysis, security test architecture, implementation, CI workflow audit, regression tests, validation results, release impact, this report.
