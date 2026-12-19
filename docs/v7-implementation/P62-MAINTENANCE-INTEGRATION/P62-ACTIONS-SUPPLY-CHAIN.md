# P62 Actions Supply Chain

## 1. Inventory and pins

| Action | Previous | Pinned commit SHA | Intended version | Source |
|---|---|---|---|---|
| `actions/checkout` | `@v4` | `11d5960a326750d5838078e36cf38b85af677262` | v4 | https://github.com/actions/checkout |
| `actions/setup-python` | `@v5` | `a26af69be951a213d495a4c3e4e4022e16d87065` | v5 | https://github.com/actions/setup-python |
| `actions/setup-node` | `@v4` | `49933ea5288caeca8642d1e84afbd3f7d6820020` | v4 | https://github.com/actions/setup-node |

Each reference carries an adjacent `# vN` comment. The SHAs were read from the official repositories' `git/ref/tags/vN` through the GitHub API in this session; none was invented or copied from a third party.

## 2. Files

- `.github/workflows/ci.yml` (all three actions).
- `.github/workflows/release-gate.yml` (checkout, setup-python).

## 3. Permission review

- `ci.yml`: top-level `permissions: contents: read`. No job needs more.
- `release-gate.yml`: top-level `contents: read`; only the `publish` job requests `contents: write`, and only inside the protected `release` environment.
- No workflow uses `pull_request_target`, secrets, or write permissions in test jobs.

## 4. Transitive implications

Pinning fixes the action code to an immutable commit; Dependabot/renovation is now an explicit owner decision rather than silent tag drift. The pinned commits correspond to the same major versions that were previously used, so functionality is preserved; the remote CI run on PR #3 executed them successfully (`50417549137`).

## 5. Remaining exceptions

| Item | Status |
|---|---|
| `github/codeql`-style extra actions | none present |
| Docker/container actions | none |
| Reusable third-party workflows | none |
| Automated dependency updates for pinned SHAs | not configured (future maintenance) |

No action remains unpinned in the repository's workflows.
