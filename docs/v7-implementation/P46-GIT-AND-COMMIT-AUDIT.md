# P46 Git and Commit Audit

**Status: VERIFIED.** Read-only inspection; no fetch, reset, rebase or rewrite.

## 1. Actual state

| Item | Verified value |
|---|---|
| Branch | `main` |
| HEAD | `452c461c0494f564734ceee0cfef9b088309dbf8` (P45 completion commit) |
| Working tree | clean |
| `origin/main` (local tracking ref) | `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` |
| Ahead/behind | 16 / 0 |
| Published tag `v6.2.1` | `2d234ac…` (unchanged) |
| Tag at HEAD | none |

## 2. Ancestry

| Claim | Command | Result |
|---|---|---|
| `452c461` is the P45 completion commit | `git rev-parse 452c461` → `452c461…` | CONFIRMED |
| `9cfcd81…` is the release commit | `git rev-parse 9cfcd81…` | CONFIRMED (exists, P45 correction commit) |
| `f61e403` is an ancestor of the release commit | `git merge-base --is-ancestor f61e403 9cfcd81` | exit 0 |
| The release commit is an ancestor of HEAD | `git merge-base --is-ancestor 9cfcd81 452c461` | exit 0 |

Linear topology: `… → f61e403 → 12d3aeb → 9cfcd81 → 452c461`.

## 3. Changes after the release commit (`9cfcd81..452c461`)

One commit (`452c461 docs(v7): P45 final release integrity audit …`), 9 files, all under `docs/v7-implementation/`:

- `FINAL-V7-IMPLEMENTATION-REPORT.md` (M)
- `P45-GIT-INTEGRITY.md`, `P45-COMMIT-DIFF-AUDIT.md`, `P45-MANIFEST-INTEGRITY.md`, `P45-DELIVERY-REEVALUATION.md`, `P45-TCB-STATUS.md`, `P45-REPORT.md` (A)
- `STATUS.md`, `release/RELEASE-CANDIDATE.md` (M)

Classification: **5 Internal implementation report** for all nine. Impact: none on release artifacts, manifest entries, hashes, release subject, delivery policy, approval requirements, release notes, public identity or version synchronization. This is not asserted merely because they are documentation: `docs/v7-implementation/` is an explicit manifest exclusion, and the release subject digest was independently recomputed at HEAD as `sha256:e69464e7…`, identical to the value at the release commit.

## 4. Tracked / ignored / untracked changes since P45

- Tracked: none (clean tree).
- Untracked: none.
- Ignored local material (unchanged category): `.agents/`, `.finalcode/`, `AGENTS.md`, `AI-CONTEXT.md`, `skills-lock.json`, `__pycache__/`, legacy `skills/finalcode/` and `skills/finalverify/` leftovers. None is distributable or in the manifest.

## 5. Release commit determination

The release commit remains **`9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`**: it is the last commit that changed a distributable artifact. Every later commit is internal-report-only and provably leaves the release subject unchanged. If any P46-P52 work changes a shipped artifact, this determination is void and all dependent evidence and approvals must be regenerated (see `P46-REPORT.md` §5).
