# P54 Baseline

**Entry state (independently verified):**

| Item | Value |
|---|---|
| Current branch | `fix/p53-ci-security-test-isolation` @ `89ff6bd` |
| `main` | `dc0abab` (local), `origin/main` = `0d54bba` |
| Working tree | clean |
| P53 commits | `6bc5262` (implementation), `89ff6bd` (evidence) — both exist |
| `v7.0.0` | tag object → **`9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`** (local and remote) |
| `v6.2.1` | → `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` (local and remote) |
| Releases | `Final v7.0.0` (Latest), `Final v6.2.1`, `v6.0.2`, `v6.0.1` present |
| Release commit ancestry | `9cfcd81` is an ancestor of HEAD |
| P53 evidence package | `docs/v7-implementation/P53-POST-RELEASE-CI-SECURITY-REMEDIATION/` (10 documents) |

## Branch

`release/v7.0.1`, created from `89ff6bd`.

## Commits in this phase

| Commit | Content |
|---|---|
| `87e9a60` | v7.0.1 candidate: canonical Git-blob release identity, single shared implementation, version sync, test-category docs |
| `4a0890b` | Fix: manifest build uses the shared artifact identity function |

Candidate release commit: `4a0890ba61a186269200359441efb72877476eb9`.

## Discrepancy audit (reported vs actual)

| Reported | Actual | Status |
|---|---|---|
| P53 branch `fix/p53-ci-security-test-isolation` with `6bc5262`, `89ff6bd` | Present unchanged | CONFIRMED |
| v7.0.0 digest `e69464e7…` | Reproduces only from a CRLF checkout; canonical Git-tree digest is `d06c61d5…` | CORRECTED (documented, published release untouched) |
| v7.0.0 tag → `9cfcd81` | Same locally and remotely | CONFIRMED |
| v6.2.1 unchanged | Same locally and remotely | CONFIRMED |

No unrelated working-tree changes existed; nothing was reset or discarded.
