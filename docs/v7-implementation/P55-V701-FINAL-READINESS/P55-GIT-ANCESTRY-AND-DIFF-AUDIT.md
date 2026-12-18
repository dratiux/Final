# P55 Git Ancestry and Diff Audit

## 1. Ancestry

| Relation | Result |
|---|---|
| `4a0890b` ancestor of `7bf9504` | YES (`git merge-base --is-ancestor` exit 0) |
| `7bf9504` ancestor of `5f8382d` | YES (new candidate descends from it) |
| `9cfcd81` (v7.0.0 release commit) ancestor of HEAD | YES |

## 2. `4a0890b..7bf9504` (P54 evidence commit)

One commit, 14 files, all `docs/v7-implementation/**` (P54 reports, STATUS, RELEASE-CANDIDATE, FINAL report). Classification: internal evidence reports, manifest-excluded. No shipped file changed; the manifest at `4a0890b` and at `7bf9504` is identical (`36600b4a…` reproduced at both).

## 3. `7bf9504..5f8382d` (P55 correction)

One commit: `5f8382d fix(integrity): recognize Git worktree .git files when resolving the repository root`.

| File | Class | Release impact |
|---|---|---|
| `skills/final/scripts/engines/validate_skill_integrity.py` | Shipped engine (internal validation) | Changes integrity checking of references in Git worktrees; no trust/verdict change |

Why it is a real correction: in a linked worktree `.git` is a file; the validator only accepted a directory and therefore could not resolve repo-relative references, producing false broken-reference errors (observed: `T-INTEGRITY: fail` in a fresh worktree). The fix accepts both forms, with a regression assertion in its self-test.

## 4. Candidate decision

The P54 candidate `4a0890b` was valid for its tree, but the defect proves the release tree needed a correction. Per the P55 decision rules, the candidate was **reconsidered and replaced**: manifest rebuilt (`9a3bc8df…`), evidence recollected (`ec168473…`), Delivery reevaluated (`READY_FOR_OWNER_APPROVAL`). No stale approval or evidence was reused (none existed for the new subject).

## 5. Branch state

`release/v7.0.1` is local only. No push, no tag, no release. `v7.0.0` and `v6.2.1` are unchanged.
