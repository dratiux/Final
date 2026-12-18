# P45 Commit Difference Audit

## 1. `f61e403..12d3aeb` (P44 evidence reports)

`git log --oneline f61e403..12d3aeb` → one commit: `12d3aeb docs(v7): P44 release governance closure …`.

| File | Class | Can affect release artifact / manifest / digest / policy / approvals / notes / identity / version? |
|---|---|---|
| `docs/v7-implementation/FINAL-V7-IMPLEMENTATION-REPORT.md` (M) | 5 Internal implementation report | **No** — excluded by the manifest policy (`docs/v7-implementation/` is non-distributable) |
| `docs/v7-implementation/P44-GOVERNANCE-CLOSURE.md` (A) | 5 Internal implementation report | No |
| `docs/v7-implementation/P44-REGRESSION-REPORT.md` (A) | 5 Internal implementation report | No |
| `docs/v7-implementation/P44-REPORT.md` (A) | 5 Internal implementation report | No |
| `docs/v7-implementation/STATUS.md` (M) | 5 Internal implementation report | No |
| `docs/v7-implementation/release/RELEASE-CANDIDATE.md` (M) | 5 Internal implementation report | No |

Evidence: `docs/v7-implementation/` is in the manifest builder's explicit `EXCLUDED` list and was never an entry. The release subject digest was recomputed after these changes and was identical (`sha256:ef14682a…` at that time) before and after the report commit, proving they cannot affect the release subject.

No change in this range touches manifest-generation logic, governance, tests, public documentation, versions or identity. No file was classified "irrelevant merely because it is documentation": the classification rests on the manifest policy and the digest reproduction.

## 2. `12d3aeb..9cfcd81` (P45 corrections)

| File | Class | Effect |
|---|---|---|
| `skills/final/scripts/governance.py` (M) | 3 Governance/approval implementation | Adds format validation for the new approval binding fields; self-test extended |
| `skills/final/scripts/release_evaluator.py` (M) | 2 Release manifest/evaluation logic | Binds approvals to commit, evidence, controls and checklist; new regression cases |
| `specs/final/release/1.release.md` (M) | 1 Release contract | Documents the exact binding fields and validity policy |

Because the release evaluation logic and contract changed, a **full reevaluation** was mandatory and was performed: the manifest was regenerated (266 artifacts), all evidence checks re-executed (16/16 pass), controls reevaluated, and the decision regenerated. The previous digest (`sha256:ef14682a…`) is superseded and is no longer authoritative.

## 3. Summary

- Total files changed across both ranges: 9 (6 reports, 3 release-integrity files).
- Files that can affect the release subject: the 3 in §2 → digest changed from `sha256:ef14682a…` to `sha256:e69464e7…`.
- Files that cannot: the 6 reports → proven by identical digest before/after.
