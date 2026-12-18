# P55 Baseline

**Entry state (independently verified):**

| Item | Value |
|---|---|
| Branch | `release/v7.0.1` |
| HEAD at P55 entry | `7bf9504` |
| Working tree | clean |
| `origin/main` | `0d54bba` (nothing of the release branch is remote) |
| Remote branches | `origin/main`, `origin/HEAD` only |
| `v7.0.0` | → `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb` (local and remote) |
| `v6.2.1` | → `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` (local and remote) |
| P54 candidate | `4a0890b` |
| P54 subject | `sha256:36600b4a…9c435a` |

## Candidate reconciliation

`4a0890b` **is an ancestor** of `7bf9504`. The only commit between them (`7bf9504`) changed 14 files, all under `docs/v7-implementation/` (internal reports), which the canonical manifest excludes. The P54 candidate tree was therefore still the correct release tree at entry.

## Final state after P55

| Item | Value |
|---|---|
| Branch | `release/v7.0.1` |
| New candidate | **`5f8382df31a2802192ca14e2f6545b91d9a366ba`** |
| Reason for replacement | A real CI-equivalent defect was found (worktree `.git` file) and fixed in a new commit |
| New release subject | **`sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652`** |
| New evidence digest | `sha256:ec16847343c24cc6206efd43596d2aadc695de9fcd37434e90052eb2f19530e2` |
| New approval subject | `sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632` |
| Superseded P54 values | candidate `4a0890b`, subject `36600b4a…`, approval subject `0a8e5adf…`, evidence `5b30ecc8…` |

The P54 reports are preserved as historical records; they are superseded for approval purposes.
