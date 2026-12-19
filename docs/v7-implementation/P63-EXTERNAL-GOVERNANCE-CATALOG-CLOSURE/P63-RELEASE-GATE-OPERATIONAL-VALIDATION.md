# P63 Release-Gate Operational Validation

## 1. Workflow architecture (inspected)

`.github/workflows/release-gate.yml`:

| Property | Verified |
|---|---|
| Verify job permissions | `contents: read` (top-level), no environment |
| Publish job dependency | `needs: verify-release-gate`, `if: result == 'success'` |
| Protected environment | `environment: release` (required reviewer dratiux, admin bypass disabled) |
| Publish job permissions | `contents: write` only in that job |
| Exact candidate commit | `--commit` input compared to evidence and approval binding; ancestry checked |
| Decision recomputation | `release_gate.py` recomputes with `release_evaluator.evaluate` |
| Manifest/evidence binding | Recomputed binding compared field by field |
| Owner approvals | All four required and validated |
| Stale approvals | Rejected |
| Missing/skipped mandatory checks | Blocked |
| Manual dispatch bypass | Same gate runs for dispatch |
| Tag/release paths | Refuse existing tag/release; no force |

## 2. Hosted negative-path validation (executed)

- Run: **50423601633** on `maintenance/p63-external-governance-catalog-closure`, head `3c0022143e3c6c62d584e1a6f422b7e68d80f07b`, event `workflow_dispatch`.
- Inputs: `version=7.0.1`, `release_commit=b11943a…`, `evidence_dir=docs/v7-implementation/release/gate-test`.
- Fixture: no approval records, plus a deliberately forged `"decision": "APPROVED"` / `"gate": "passed"`.
- Observed:
  - Job `Verify release decision (fail closed)`: **FAILED** at `Enforce release gate`.
  - Job `Publish release (protected environment)`: **SKIPPED**.
  - Gate output: `"gate": "REFUSED"`; errors included `recomputed decision is BLOCKED, not APPROVED`, the exact missing A1/A2/A7 subjects, `supplied decision has non-passing conditions`, and all four `required owner approval is not valid`.
- No tag was created and no release was published.

This proves the hosted workflow executes, the forged decision is rejected, the mandatory checks fail closed, and the publication job cannot run after a failed verification.

## 3. Positive-path validation

**NOT RUN.** A genuine positive path requires four authentic owner approvals for a real candidate. None exists for a test subject, and the directive forbids fabricating them. The local fixture test in `release_gate.py --self-test` proves the PASS logic in memory only.

## 4. Publication safety verification

- The publish job requires a successful verify job.
- It requires the `release` environment's owner review.
- It refuses pre-existing tags/releases.
- It never force-pushes.
- The dispatch test could not reach publication.

## 5. Remaining untested paths

- Positive-path hosted dispatch with real approvals and a protected environment review.
- Release creation through the workflow (not attempted; no release is authorized).

## 6. Environment protection results

Environment `release` exists with the owner as required reviewer and admin bypass disabled; the tag ruleset blocks moving/deleting `v*` tags. The publish job in the test run was skipped before reaching the environment.
