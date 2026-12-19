# Final v7.0.0 Release Candidate

**Status: `APPROVED` by the canonical Delivery gate. Release ready for publication authorization.**
**Nothing was tagged, pushed or published.**

**Release commit and tag target:** `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`
**Release subject digest:** `sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1`
**Version authority:** `version.json` (`7.0.0`)
**Rollback baseline:** `v6.2.1` @ `2d234ac…` (unchanged)

## 1. Release identity and bindings

```
product:                  Final
version:                  7.0.0
release commit:           9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb
release subject digest:   sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1
approval subject digest:  sha256:c3eb25e6df411c15393ed796c62b460608e37300d92b0f6f4d8e38ac6a930fbb
evidence digest:          sha256:915e3dffcbf717d71b856bc214346d69a9ffca6cb1307a0c666a90aec06c7d93
controls digest:          sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist digest:         sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy version:           final.governance/1
```

## 2. Delivery decision

| Item | Result |
|---|---|
| Verification evidence | complete, 16/16 checks pass |
| Controls | `CTRL-SEC-001` pass, `CTRL-REL-001` pass, `CTRL-ENV-001` pass, `CTRL-LEG-001` retired-justified |
| Checklist DL-C1…DL-C6 | all pass |
| Owner approvals | A1 `final.verification`; A1, A2, A7 `final.delivery` — active and bound |
| Delivery gate | **passed** |
| Decision | **`APPROVED`** |

Approval records: `docs/v7-implementation/release/approvals/`. They were recorded at the owner's explicit direction through the implemented `final.approval/1` mechanism; no cryptographic identity proof is claimed.

## 3. Candidate contents

Final product identity; eight stage skills; `/final` orchestrator; Project State; governance; internal engines; `final` runtime namespace; rewritten public documentation; 11/11 synchronized version carriers.

## 4. Publication (not performed)

Publication requires the owner's explicit authorization for this exact release subject. The exact plan, abort conditions and rollback rules are in `P52-PUBLICATION-PLAN.md` and `docs/upgrading.md` § Rollback.

## 5. Known limitations

- Privileged TCB reinstall/rollback not executed (administrator); not a publication blocker on current evidence.
- OpenCode TUI command listing and non-OpenCode host sessions not live-verified.
- Project State and approval records are integrity-bound, not cryptographically authenticated.
- GitHub description/topics: owner-applied.
- Release date in CHANGELOG is set only at publication.

## 6. Rollback

| Point | Rule |
|---|---|
| Before a tag exists | Ordinary corrective commits; `v6.2.1` untouched. |
| Local tag only | Remove only after `git ls-remote --tags origin v7.0.0` prints nothing. |
| Tag pushed | Immutable; corrective patch release. |
| GitHub Release published | Preserve history; corrective release. |
| Project State | Backup before migration; quarantine corrupt heads; restore as a new revision; never fabricate approvals. |
| Trusted installation | Installer rollback metadata, then `verify`, preserve audit output. |

Full procedure: `docs/upgrading.md` § Rollback · Policy record: `P44-ROLLBACK-CORRECTION.md`.

---

# v7.0.1 Candidate (P54) — next release

**Status: `READY_FOR_OWNER_APPROVAL`.** Not tagged, not pushed, not published.

| Field | Value |
|---|---|
| Version | `7.0.1` |
| Candidate commit | `4a0890ba61a186269200359441efb72877476eb9` |
| Artifact count | 269 |
| Release subject digest | `sha256:36600b4ab7ee6c8c3391f41be21458034689b5aac4753a3ff7db1bce2d9c435a` |
| Approval subject digest | `sha256:0a8e5adfe463c9458ad0a34a335e836822af633694ad73a06722fbef4d970e08` |
| Evidence digest | `sha256:5b30ecc8c3327174ba1015ebca8a0ea67b0a0ef6fc8c1c807ce17b087283bb11` |
| Controls digest | `sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5` |
| Checklist digest | `sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43` |
| Policy | `final.governance/1` |
| Delivery decision | `READY_FOR_OWNER_APPROVAL` (gate refused: four owner approvals absent) |

Required approvals and their exact bindings: `docs/v7-implementation/P54-RELEASE-TRACEABILITY-V701/P54-V701-APPROVAL-REQUIREMENTS.md`.

The v7.0.0 section above remains the historical record and was not modified.

---

## P55 supersession (2026-12-19) — current v7.0.1 candidate

The P54 values above are **superseded** by a fresh-worktree correction (the integrity validator did not recognize a Git worktree `.git` file). See `docs/v7-implementation/P55-V701-FINAL-READINESS/P55-FINAL-REPORT.md`.

| Field | Superseded (P54) | Current (P55) |
|---|---|---|
| Candidate commit | `4a0890b` | **`5f8382df31a2802192ca14e2f6545b91d9a366ba`** |
| Release subject | `sha256:36600b4a…` | **`sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652`** |
| Approval subject | `sha256:0a8e5adf…` | **`sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632`** |
| Evidence digest | `sha256:5b30ecc8…` | **`sha256:ec168473…`** |
| Controls / checklist | `0b160ae6…` / `62968a31…` | unchanged |
| Delivery decision | `READY_FOR_OWNER_APPROVAL` | `READY_FOR_OWNER_APPROVAL` (gate refused: four owner approvals absent) |

GitHub Actions on the corrected branch: **NOT_RUN** (push authorization required). No v7.0.1 tag or release exists.

---

## P57 supersession (2026-12-19) — current v7.0.1 candidate

Supersedes the P55 values (single-brand correction + owner approval interface).

| Field | Current |
|---|---|
| Candidate commit | **`872e39334f3f93a78ed7e028a43bfcbc36f22b7f`** |
| Artifacts | **256** |
| Release subject | **`sha256:e2e99f3ea0807602058405b873ddb119193bfc4d8942a0b40ead87dd1fb0b616`** |
| Approval subject | **`sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe`** |
| Evidence digest | **`sha256:0ee91299…`** |
| Controls / checklist | `sha256:0b160ae6…` / `sha256:62968a31…` |
| CI on the exact candidate | Run 50406989845, success, `PASS_WITH_INTEGRATION_SKIPPED` |
| Delivery decision | `READY_FOR_OWNER_APPROVAL` (gate refused: four owner approvals absent) |

Owner approval operation and exact values: `docs/v7-implementation/P57-SINGLE-BRAND-AND-OWNER-APPROVAL/P57-APPROVAL-INTERFACE.md`. No `v7.0.1` tag or release exists.
