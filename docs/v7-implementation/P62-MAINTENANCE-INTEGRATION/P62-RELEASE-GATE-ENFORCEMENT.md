# P62 Release-Gate Enforcement

## 1. Architecture

```
workflow_dispatch (version, release_commit, evidence_dir)
        │
        ▼
verify-release-gate  [contents: read, no environment]
  ├─ validate inputs (semver, 40-hex, repo-relative dir, required files)
  └─ release_gate.py
        manifest + evidence + approvals + decision
        recompute decision independently
        require APPROVED + gate passed + exact binding + commit + version
        │  (job must succeed)
        ▼
publish  [environment: release, contents: write]
  ├─ revalidate release_gate.py immediately before publication
  ├─ refuse existing local/remote tag; create annotated tag; push
  └─ refuse existing release; gh release create --latest --notes-file
```

## 2. Enforcement points

| Point | Enforcement |
|---|---|
| Release preparation vs publication | Separate workflow and jobs; publication only after verification |
| Required tests | The decision's evidence requires 16/16 mandatory checks |
| Skipped mandatory checks | A mandatory check not `pass` blocks the decision (release_gate self-test) |
| Manifest/evidence validation | Rebuilt and bound by digest |
| Approval subject matching | `subject_digest` + commit/evidence/controls/checklist/policy binding |
| Owner approvals | All four required, validated |
| Stale approvals | Rejected (binding mismatch) |
| A7 boundary | Owner-only; never generated |
| Failed/missing gate | `publish` has `needs: verify-release-gate` and revalidates |
| Manual dispatch bypass | Dispatch runs the same gate; a forged decision is refused |
| Direct tag/release | Remains an owner operation outside the workflow — documented boundary |

## 3. Negative-path results (`release_gate.py --self-test`, pass)

| Case | Result |
|---|---|
| Evaluator decision not APPROVED (missing approvals) | REFUSED |
| Evaluator BLOCKED (stale approval after manifest change) | REFUSED |
| Missing approval (A7) | REFUSED |
| Stale approval subject | REFUSED |
| Mandatory test failed | REFUSED |
| Mandatory test skipped/not evaluated | REFUSED |
| Evidence incomplete | REFUSED |
| Manifest digest mismatch | REFUSED |
| Candidate commit differs from the approved commit | REFUSED |
| Unauthorized path: forged APPROVED decision over blocked evidence | REFUSED |
| Decision binding tampered | REFUSED |
| Decision with a failing condition | REFUSED |
| Version mismatch / invalid commit value | REFUSED |
| Fully valid fixture | PASS |

## 4. Platform configuration

Owner-configured GitHub settings required for end-to-end enforcement (not applied by the agent):

1. Environment **`release`** with **required reviewers** (owner) and a deployment branch/tag policy limited to `main`/`v*`.
2. A **tag ruleset** restricting creation of `v*` tags to the release workflow / owner.
3. Optional: require the CI checks on `main`.

Until these exist, the workflow enforces the gate whenever it is used, but a repository owner can still create a tag or release directly. This is the documented boundary.

## 5. Remaining owner actions

- Configure the environment and ruleset.
- Provide an evidence directory (manifest, evidence, decision, approvals) under `docs/v7-implementation/release/` for a future release dispatch.

## 6. Not claimed

The `release-gate.yml` workflow was not dispatched remotely (no release is being published in P62, and the protected environment is not configured). It is validated structurally and through the gate script's executed tests.
