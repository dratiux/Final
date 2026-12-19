# P60 Report — Final v7.0.1 Release Publication & Independent Verification

**Classification: `P60_COMPLETE_AND_PUBLICATION_VERIFIED`**

## A. Git state

| Field | Value |
|---|---|
| Repository / origin | `/mnt/nubiria/Projects/Final/08_Code` / `https://github.com/dratiux/Final.git` |
| Branch / local HEAD (at start) | `release/v7.0.1` / `7b90ad61e622f735072da33591f3d3412b51e9b7` |
| `origin/main` / local `main` | `488d7eaf708e6a75ec0cf6fc1ac500c62fdfffc4` |
| Merge commit | `488d7eaf708e6a75ec0cf6fc1ac500c62fdfffc4` |
| Release target commit | **`872e39334f3f93a78ed7e028a43bfcbc36f22b7f`** |
| Target tree SHA | `bf794c6cbd229bcef4e792f1f8f8d5ffdc1fd15b` |
| Tag object SHA | **`373bfc6e84e4ed12720c97e0315b66d24925d916`** |
| Annotated tag verification | `git cat-file -t v7.0.1` → `tag`; message contains product, version, target, date and manifest digest |
| Signature | **Unsigned** — no GPG signing key is configured (`tag.gpgsign` unset). No signature is claimed. |
| Local/remote sync | Remote tag object identical; remote `main` = `488d7ea` |

**Tag-target policy:** the release contract and P52/P59 records bind approvals to the release commit (`872e393`), and the directive requires the approved candidate as target. The tag was therefore placed on `872e393`, not on `main` or the merge commit. The candidate is an ancestor of the merge commit (`git merge-base --is-ancestor` exit 0).

## B. Governance

| Item | Result |
|---|---|
| Evaluator decision | **`APPROVED`** |
| Gate | **`passed`** ("all Delivery approvals active") |
| Manifest digest | `sha256:e2e99f3ea0807602058405b873ddb119193bfc4d8942a0b40ead87dd1fb0b616` |
| Approval subject digest | `sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe` |
| A1 `final.verification` | pass (`APR-V701-A1-VERIFICATION`) |
| A1 `final.delivery` | pass (`APR-V701-A1-DELIVERY`) |
| A2 `final.delivery` | pass (`APR-V701-A2-DELIVERY`) |
| A7 `final.delivery` | pass (`APR-V701-A7-DELIVERY`) |
| DL-C1…DL-C6 | all pass |
| Failed conditions | none |

The evaluator was re-run in this phase against the exact candidate; the historical report was not relied on.

## C. Quality and CI

| Run | Scope | Result |
|---|---|---|
| 50406989845 | candidate `872e393` (PR) | SUCCESS; deterministic PASS; integration `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`; aggregate `PASS_WITH_INTEGRATION_SKIPPED` |
| 50410555361 | merge commit `488d7ea` (push to main) | SUCCESS |
| 50404114004 | prior tree `f91a4cd` | SUCCESS |

- Branding: `check-branding.py` PASS (single canonical logo, no `branding/`).
- Security: all deterministic security suites pass; qualified protected integration PASS in the owner's Class 1 environment.
- Skipped/unavailable: the hosted protected-integration step (correctly skipped, never reported as pass). Interactive TUI and non-OpenCode host sessions remain not run.
- Open critical security findings/blockers: none recorded in the release evidence.

## D. Publication

| Field | Value |
|---|---|
| GitHub Release ID | `RE_kwDOTRmCG84dH5tB` |
| URL | https://github.com/dratiux/Final/releases/tag/v7.0.1 |
| Title | `Final v7.0.1` |
| Tag | `v7.0.1` |
| Status | Published (`isDraft: false`, `isPrerelease: false`) |
| Published at | `2026-12-18T23:50:39Z` |
| Latest | **Yes** (`releases/latest` → `v7.0.1`) |
| Tag target | `872e39334f3f93a78ed7e028a43bfcbc36f22b7f` (verified via `git ls-remote` and the GitHub tag API) |
| Assets | **None** (the release manifest requires no binary assets) |
| Notes | Body byte-equal to `docs/releases/v7.0.1.md` (modulo trailing newline) |
| Push mechanism | `git push --atomic origin main refs/tags/v7.0.1` (exit 0; no force) |

`targetCommitish` metadata reads `main` (GitHub's field when creating a release from an existing tag); the tag object itself resolves to `872e393`, which is the authoritative target.

## E. Historical integrity

| Release | Tag target | Release state |
|---|---|---|
| `v7.0.0` | `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb` | Unchanged, published |
| `v6.2.1` | `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` | Unchanged, published |

No unrelated tag or release was modified; no history was rewritten; no force-push occurred.

## F. Final classification

### `P60_COMPLETE_AND_PUBLICATION_VERIFIED`

The v7.0.1 release was published from the approved, governance-approved release candidate and independently verified through the GitHub API. The only non-blocking limitations are the previously recorded ones (hosted protected integration skipped by design; interactive TUI and non-OpenCode host sessions not run; the tag is unsigned because no signing key is configured).
