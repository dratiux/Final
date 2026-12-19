# P57 Baseline Reconciliation

## 1. Git state (verified)

| Ref | Full SHA |
|---|---|
| Local branch | `release/v7.0.1` |
| Local HEAD at entry | `a1e6a4c4c296f9c6d1d802604709545e50c8e2bc` |
| `origin/release/v7.0.1` | `f91a4cd78e980b2283d373e5a6df883374b95a1e` |
| `origin/main` | `0d54bbaafb92b3b656c386545ef2f0e0fef4fb85` |
| Approved candidate | `5f8382df31a2802192ca14e2f6545b91d9a366ba` |
| `v7.0.0` (local/remote) | `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb` |
| `v6.2.1` (local/remote) | `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` |

Ancestry: `5f8382d ⊂ f91a4cd ⊂ a1e6a4c`.

## 2. Changes after the approved candidate

`5f8382d..a1e6a4c` contained only internal reports under `docs/v7-implementation/` (P55 and P56 evidence, STATUS, RELEASE-CANDIDATE). None affects release artifacts, governance policy, approval subjects, evidence, controls, checklist, release docs or branding assets. The canonical release subject was unchanged (`9a3bc8df…`) at entry.

## 3. Working tree at entry

One untracked file: `assets/final-logo-dark.png` (the owner-provided canonical logo). Preserved and adopted, not discarded.

## 4. PR and CI at entry

PR #2 (`release/v7.0.1` → `main`), CI run `50404114004` on `f91a4cd`: deterministic PASS; integration skipped-not-qualified; aggregate `PASS_WITH_INTEGRATION_SKIPPED`.

## 5. Final state after P57

| Item | Value |
|---|---|
| New candidate | **`872e39334f3f93a78ed7e028a43bfcbc36f22b7f`** |
| Reason | Branding correction + owner approval interface + branding CI check |
| Remote branch | `872e393` (pushed) |
| CI on the exact candidate | Run `50406989845`: success |
| PR #2 | OPEN, MERGEABLE, CLEAN, head `872e393` |
| `v7.0.1` tag/release | None |

Previous reports (P33–P56) are preserved; nothing was reset or rewritten.
