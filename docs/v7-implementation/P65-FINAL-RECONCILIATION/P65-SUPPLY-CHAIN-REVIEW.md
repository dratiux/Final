# P65 Supply-Chain Review

## 1. Inventory of external actions

| Workflow | Action | Pinned SHA | Version comment |
|---|---|---|---|
| `ci.yml`, `release-gate.yml` | `actions/checkout` | `11d5960a326750d5838078e36cf38b85af677262` | v4 |
| `ci.yml`, `release-gate.yml` | `actions/setup-python` | `a26af69be951a213d495a4c3e4e4022e16d87065` | v5 |
| `ci.yml` | `actions/setup-node` | `49933ea5288caeca8642d1e84afbd3f7d6820020` | v4 |

No reusable third-party workflows, Docker actions or unpinned references exist.

## 2. Upstream verification (GitHub API, this session)

| Action | Official repo | Pinned SHA = current `vN` ref? | Latest upstream release |
|---|---|---|---|
| checkout | actions/checkout | **Yes** (`v4` → `11d5960…`) | `v7.0.1` |
| setup-python | actions/setup-python | **Yes** (`v5` → `a26af69…`) | `v7.1.0` |
| setup-node | actions/setup-node | **Yes** (`v4` → `49933ea…`) | `v7.2.0` |

The pins are immutable commit SHAs from the official repositories; they are not floating tags.

## 3. Findings

- **No security advisory affecting the pinned versions was identified** from the inspected official repository metadata. This is not a full advisory audit: no Dependabot/GHSA scan was run.
- Upstream majors have advanced substantially (v7.x). Major upgrades can change runtime requirements (Node 24) and behavior (credentials handling in checkout, caching in setup-*).
- The current pins execute successfully in hosted CI (runs `50417549137`, `50424245313`, `50425504013`).
- The Node 20 deprecation annotation is a warning; GitHub forces Node 24 execution and the jobs pass.

## 4. Update policy decision

**No update was performed in P65.** Reasons:

1. A three-major jump across three actions is not a routine update and cannot be verified as compatible from metadata alone.
2. The existing pins are verified, immutable, least-privilege compatible and currently working.
3. The directive forbids speculative dependency changes to complete a checklist.

## 5. Recommendation (future maintenance)

Open a dedicated PR upgrading one action at a time to its latest stable major, using the official release SHA, running the full workflow, and reverting any action that changes behavior. Candidate versions: `checkout v7.0.1`, `setup-python v7.1.0`, `setup-node v7.2.0` (verify each SHA at that time).

## 6. Permissions review

`ci.yml`: `contents: read`. `release-gate.yml`: `contents: read`, `contents: write` only in the protected publish job. No change required.
