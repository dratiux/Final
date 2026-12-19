# P69 Supply-Chain Review

| Action | Pinned SHA | Version | Latest upstream | Decision |
|---|---|---|---|---|
| `actions/checkout` | `11d5960a326750d5838078e36cf38b85af677262` | v4 | v7.0.1 | RETAINED |
| `actions/setup-python` | `a26af69be951a213d495a4c3e4e4022e16d87065` | v5 | v7.1.0 | RETAINED |
| `actions/setup-node` | `49933ea5288caeca8642d1e84afbd3f7d6820020` | v4 | v7.2.0 | RETAINED |

## Justification

- Every reference is a full immutable SHA from the official repository with a version comment.
- Current pins execute successfully in hosted CI (runs `50430563117`, `50434870124`, `50436239778`).
- Newer majors change runtime requirements and behavior; verifying compatibility needs a dedicated PR with the full CI matrix, not a speculative bump during release preparation.
- No known advisory specific to the pinned versions was established here.

## Runtime dependencies

- Python: standard library only (verified by AST import scan; the only non-stdlib import is a non-executed eval fixture that imports its own sibling `config`).
- Node/plugin: no dependencies, no install scripts, no network access.
- No lockfiles needed.

## Recommendation

Upgrade one action at a time in a future maintenance PR, verifying the exact upstream SHA at that time. No unresolved supply-chain vulnerability is claimed or concealed.
