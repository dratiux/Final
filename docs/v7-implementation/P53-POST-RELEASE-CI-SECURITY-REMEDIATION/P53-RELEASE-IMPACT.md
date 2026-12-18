# P53 Release Impact

## 1. Nature of the changes

| Change | Category | Affects |
|---|---|---|
| Self-test isolation + host-root guard | CI/test infrastructure | Developer and CI validation only |
| Sibling scanner path | **Product runtime security diagnostics** | Class 0 scanner discovery; no trust change |
| Integration test + CI job split | CI/test infrastructure | Validation reporting |
| Canonical manifest hashing + dirty-tree refusal | **Release tooling** | Manifest reproducibility and release integrity |
| Canonical verification in evaluator/delivery | Release tooling | Hash verification |

## 2. Versioning policy

The repository follows Semantic Versioning with patch releases for backward-compatible fixes. The scanner-path correction fixes a real security-diagnostics defect in a released line, and the manifest correction fixes release tooling. A **patch release `v7.0.1` is warranted**.

## 3. Preparation state

A v7.0.1 release was **not** prepared in P53:

- No version bump (`version.json` and the nine skill version lines remain `7.0.0`).
- No CHANGELOG entry was added (the published 7.0.0 entry was not modified).
- No new release notes, manifest or approvals exist for v7.0.1.

Reason: preparing an approval-bound release requires a new owner approval round and a publication authorization that P53 does not grant. Creating approvals for the new subject would exceed the authorized scope.

## 4. Digests

| Subject | Value | Status |
|---|---|---|
| Published v7.0.0 recorded subject | `sha256:e69464e7…80688df1` | Superseded, **not reproducible** (CRLF defect) |
| Canonical subject at the v7.0.0 release commit | `sha256:d06c61d5…2209db50` | Reproducible from a clean checkout |
| P53 corrected candidate subject | `sha256:26d96249…611bca0` | Includes the P53 changes; requires new approvals |

The old v7.0.0 digest must never be used for a new release.

## 5. Required next actions

1. Owner reviews and authorizes a `v7.0.1` patch-release task.
2. Bump versions, add the changelog entry, rebuild the manifest, re-run the release evaluation, and obtain new A1/A2/A7 approvals bound to the new subject.
3. Push the maintenance branch and let GitHub Actions run (the workflow itself has not been executed here).
4. Publish only after explicit authorization.
