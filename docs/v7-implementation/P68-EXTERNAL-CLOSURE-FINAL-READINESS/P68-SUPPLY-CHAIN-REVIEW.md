# P68 Supply-Chain Review

| Action | Pinned SHA | Intended version | Latest upstream | Decision |
|---|---|---|---|---|
| `actions/checkout` | `11d5960a326750d5838078e36cf38b85af677262` | v4 | v7.0.1 | **RETAINED** |
| `actions/setup-python` | `a26af69be951a213d495a4c3e4e4022e16d87065` | v5 | v7.1.0 | **RETAINED** |
| `actions/setup-node` | `49933ea5288caeca8642d1e84afbd3f7d6820020` | v4 | v7.2.0 | **RETAINED** |

## Evidence-based decision

- Every reference is a full immutable commit SHA from the official repository, with a version comment; there are no mutable tags or branches.
- The latest upstream majors are several versions ahead; major upgrades change runtime requirements and behavior and cannot be verified as compatible from metadata alone.
- The current pins execute successfully in hosted CI (latest runs `50428231715`, `50430563117`).
- No security advisory specific to the pinned versions was established in this review.

## Recommendation for future maintenance

Upgrade one action at a time in a dedicated PR, with the exact upstream SHA verified at that time, and revert any action that changes behavior. No speculative upgrade was made merely because a newer major exists.

## Permissions

`ci.yml`: `contents: read`. `release-gate.yml`: `contents: read`; `contents: write` only in the protected `release` publish job. No change.
