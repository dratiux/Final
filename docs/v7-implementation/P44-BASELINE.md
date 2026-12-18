# P44 Baseline

**Date:** 2026-12-18 · **Repository:** `/mnt/nubiria/Projects/Final/08_Code`
**Entry HEAD:** `b4a6a05` (`chore(v7): release preparation …`)

## 1. Verified repository facts

| Item | Verified value |
|---|---|
| Branch | `main` |
| HEAD at P44 start | `b4a6a05` |
| Working tree | clean |
| Remote | `origin` = `https://github.com/dratiux/Final.git` |
| `origin/main` | `2d234ac…` (local ahead 12, behind 0) |
| Published tag `v6.2.1` | `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` (unchanged) |
| P31 ancestry | `94bf329` is an ancestor of HEAD; integrated by merge `5b06ec1` |
| Local branches | `main`, `fix/plugin-setup-registration` |
| Toolchain | Python 3.14.10, Node v26.13.1, OpenCode v2.5.1 |

No unexpected remote change was observed. No fetch was performed in P44 (read-only branch state only).

## 2. P33–P43 commit ancestry (verified with `git log`)

`d918dac` (P32 docs) → `5b06ec1` (P31 merge) → `52242b3` (P34) → `a02171d` (P35) → `896ab69` (P36+P37) → `7fa10bd` (P38) → `b3f87d7` (P39) → `c946752` (P40) → `22a6ab5` (P41) → `eb8b97a` (P42) → `b4a6a05` (P43).

All are ancestors of HEAD.

## 3. Documents inspected

- `docs/v7-implementation/FINAL-V7-IMPLEMENTATION-REPORT.md`
- `docs/v7-implementation/release/RELEASE-CANDIDATE.md`
- P33–P43 reports
- `specs/final/registry.json` and the eight stage contracts
- `skills/final/scripts/{project_state,governance,stage_runner,stage_registry}.py`
- `skills/final-delivery/scripts/delivery_stage.py`, `scripts/install-trusted.py`
- host surfaces, version/manifest tooling, rollback/upgrade docs

## 4. Reproduced claims

| Claim from prior reports | Reproduction in P44 | Status |
|---|---|---|
| Tag `v6.2.1` unchanged | `git rev-parse v6.2.1^{}` | CONFIRMED |
| P31 integrated | `git merge-base --is-ancestor 94bf329 HEAD` | CONFIRMED |
| Nothing pushed | `git rev-list --left-right --count origin/main...HEAD` → `0 12` | CONFIRMED |
| Nine SKILL.md files | `ls skills/*/SKILL.md \| wc -l` → 9 | CONFIRMED |
| Version carriers synchronized | `validate-version-sync.py` | CONFIRMED (before P44 edits) |
| Public identity scan clean | `check-public-identity.py` | CONFIRMED |
| Delivery gate refuses the candidate manifest | `delivery_stage.py --validate …` exit 2 | CONFIRMED |

## 5. Discrepancies and gaps found

1. **Governance inconsistency (P44.1).** `RELEASE-CANDIDATE.md` §3 states that Verification stage approval is "not applicable to repository release" and that control evidence was not evaluated. The Delivery contract requires an approved Verification stage and control evidence. This is an unresolved contradiction, not an approved exemption.
2. **No repository-release workflow context.** There is no governed representation of the repository release as a project with Verification evidence; the manifest builder deliberately omits approvals and governance.
3. **A7 alone would not make Delivery pass** (correctly), but there is no deterministic end-to-end evaluator that distinguishes `BLOCKED`, `READY_FOR_OWNER_APPROVAL`, `APPROVED` and `REJECTED`.
4. **TCB live validation** remains unperformed (administrative access).
5. **Nine-command TUI listing** remains unverified (no interactive TUI).
6. **Twelve core knowledge documents** have only family-level dispositions.
7. **Rollback documentation** does not distinguish local-only tags, pushed tags and published releases precisely enough.
8. **GitHub metadata** is prepared but not applied (no repository-settings tool).
9. **Local ignored files** (`AI-CONTEXT.md`, `skills-lock.json`) still carry earlier identity; they are outside the release but must be audited and excluded.
10. P36's report notes its commit-boundary imperfection; prior reports were preserved, not rewritten.

## 6. Pre-existing modifications

None in the tracked tree at P44 start. Ignored local material: `.agents/`, `.finalcode/`, `AGENTS.md`, `AI-CONTEXT.md`, `skills-lock.json`, `__pycache__/`, `skills/finalcode/evals/iteration-2/` (legacy leftovers with no tracked files).
