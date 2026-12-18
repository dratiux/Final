# P45 Git Integrity

**Status: VERIFIED.** Read-only audit; no fetch, reset, rebase or rewrite.

## 1. Recorded state

| Item | Value |
|---|---|
| Branch | `main` |
| Starting HEAD (P45 entry) | `12d3aeb48546c3d4b2e1e4f421dd41f1849d8c5c` |
| `origin/main` (local tracking ref, not fetched) | `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` |
| Published tag `v6.2.1` | points to `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` |
| Working tree at entry | clean |
| Ahead/behind | ahead 14 / behind 0 at entry |

## 2. Commit metadata

- `f61e403092b1d31bae985eac1f222662026afdb9` — `feat(v7): repository-release governance context, delivery evaluator, evidence collector and rollback policy validation` (2026-12-18 22:14:45 +0200).
- `12d3aeb48546c3d4b2e1e4f421dd41f1849d8c5c` — `docs(v7): P44 release governance closure …` (2026-12-18 22:20:14 +0200).

## 3. Required ancestry result

`git merge-base --is-ancestor f61e403 12d3aeb` → **exit 0: YES, `f61e403` is an ancestor of `12d3aeb`.**

Topology is linear on `main`: `… → b4a6a05 → f61e403 → 12d3aeb → 9cfcd81` (P45 corrections). No branch, merge or rewrite was involved.

## 4. P45 corrections

One commit was added locally after the audit: `9cfcd81` `fix(v7): bind owner approvals to release commit, evidence set, controls and checklist evaluation` (3 files). It is a descendant of `12d3aeb`. No history was rewritten.

## 5. Tag integrity

`v6.2.1` still points at `2d234ac…`. `git tag --points-at HEAD` is empty: no `v7.0.0` tag exists. No tag was moved, deleted or created.

## 6. Remote

Nothing was pushed. `origin/main` remains at `2d234ac…` (local tracking ref; no fetch was performed, so no claim is made about the live remote beyond the unchanged local ref).
