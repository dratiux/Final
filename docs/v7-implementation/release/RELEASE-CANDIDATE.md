# Final v7.0.0 Release Candidate

**Status: `READY_FOR_OWNER_APPROVAL`.** Nothing was tagged, pushed or published.
**Candidate commit:** `f61e403` (subsequent commits are evidence reports only and change no shipped artifact).
**Release subject digest:** `sha256:ef14682ae0c81d8c9f8cbc23e62f6d1c02f75ad4e042c0e0ed617501a5464976`
**Version authority:** `version.json` (`7.0.0`).
**Rollback baseline:** published tag `v6.2.1` at `2d234ac…` (never moved).

## 1. Candidate contents

| Area | State |
|---|---|
| Product identity | Final only; nine skills (`final` + eight `final-<stage>`) |
| Lifecycle | Eight stages with contracts, skills, commands and validators |
| Orchestrator | `/final` with entry selection, one-stage execution, skips, resume |
| Project State | `final.project-state/1` engine with migration |
| Governance | `final.approval/1` engine; Delivery gate fails closed |
| Engines | Under `skills/final/scripts/engines/` |
| Runtime namespace | `final` (legacy namespace read-only fallback, never auto-migrated) |
| Public docs | Rewritten; identity scan clean; 63 links checked |
| Version carriers | 11/11 synchronized |

## 2. Prepared release artifacts

| Artifact | Location | State |
|---|---|---|
| Release notes | `docs/releases/v7.0.0.md` | Drafted |
| Changelog entry | `CHANGELOG.md` (`[7.0.0] - Unreleased`) | Drafted; date set at publication |
| Version authority + validator | `version.json`, `scripts/validate-version-sync.py` | Verified |
| Delivery manifest builder | `scripts/build-delivery-manifest.py` | Verified |
| Release evidence collector | `scripts/collect-release-evidence.py` | Verified (16/16 checks) |
| Release evaluator | `skills/final/scripts/release_evaluator.py` | Verified |
| Candidate manifest | Generated at evaluation time (266 artifacts) | Not committed; refused until owner approval |
| Rollback plan | § 6 below and `docs/upgrading.md` | Prepared and validated |
| Validation reports | `docs/v7-implementation/P44-*.md`, `P44-REGRESSION-REPORT.md` | Complete |
| Known limitations | § 5 | Recorded |

## 3. Governance state

- Decision: **`READY_FOR_OWNER_APPROVAL`**.
- Verification evidence: complete (all 16 checks passed, controls evaluated).
- Missing and owner-only: A1 `final.verification`; A1, A2, A7 `final.delivery`, bound to the release subject digest.
- Delivery gate: refused for exactly those reasons. No approval was fabricated.
- External blockers reported separately: privileged TCB reinstall/rollback; host live sessions.

## 4. Owner actions before publication

1. Review `P44-REPORT.md` and this document.
2. Grant the four approvals bound to `sha256:ef14682a…` through governance. Publication is not authorized until they exist.
3. Optional: validate the protected TCB reinstall (`P44-TCB-VALIDATION.md` § 4) and host live sessions.
4. Apply the GitHub description/topics (`P44-REPORT.md` § 13).
5. Only then:

   ```bash
   # Preconditions: A7 approval recorded; clean tree; full validation green.
   git push origin main
   git tag -a v7.0.0 -m "Final v7.0.0"
   git ls-remote --tags origin v7.0.0        # must print nothing before pushing
   git push origin v7.0.0
   gh release create v7.0.0 --repo dratiux/Final --title "Final v7.0.0" \
     --notes-file docs/releases/v7.0.0.md --latest
   ```

   Rollback rules for each publication point: `docs/upgrading.md` § Rollback
   (summarized below).

## 5. Known limitations

- Protected TCB privileged reinstall/rollback pending (administrator).
- Nine-command TUI listing and non-OpenCode host sessions not live-verified.
- Project State and approvals are integrity-bound, not cryptographically authenticated.
- Legacy knowledge documents are internal references, excluded from live-doc checks.
- GitHub metadata applied by the owner.

## 6. Rollback

| Point | Rule |
|---|---|
| Before a tag exists | Ordinary corrective commits; the `v6.2.1` baseline is untouched. |
| Local tag only | Remove the local tag only after `git ls-remote --tags origin v7.0.0` prints nothing; fix and re-tag. |
| Tag pushed | Immutable: never delete, move or recreate. Use a corrective patch release. |
| GitHub Release published | Preserve tag and release history; publish a corrective release documenting affected versions. |
| Project State | Back up before migration; corrupt heads are quarantined and restored as a new revision; never fabricate approvals. |
| Trusted installation | Use installer rollback metadata, then `verify` and preserve the audit output. |
| Installed skills | Restore the previous tree; existing artifacts remain valid. |

Full procedure: `docs/upgrading.md` § Rollback. Policy record:
`docs/v7-implementation/P44-ROLLBACK-CORRECTION.md`.
