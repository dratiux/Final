# Final v7.0.0 Release Candidate

**Status: `READY_FOR_OWNER_APPROVAL`.** Nothing was tagged, pushed or published.
**Final release commit (frozen):** `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`
**Release subject digest:** `sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1`
**Superseded digest:** `sha256:ef14682a…` (P44; no longer authoritative)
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
| Manifest builder | `scripts/build-delivery-manifest.py` | Verified |
| Evidence collector | `scripts/collect-release-evidence.py` | Verified (16/16 checks) |
| Release evaluator | `skills/final/scripts/release_evaluator.py` | Verified (P45 context binding) |
| Candidate manifest | Generated at evaluation (266 artifacts) | Not committed; refused until owner approval |
| Rollback plan | § 6 below and `docs/upgrading.md` | Prepared and validated |
| Integrity audit | `docs/v7-implementation/P45-REPORT.md` | Complete |

## 3. Governance state

- Decision: **`READY_FOR_OWNER_APPROVAL`**.
- Verification evidence: complete; controls evaluated.
- Missing and owner-only: A1 `final.verification`; A1, A2, A7 `final.delivery`, each bound to:

```
release_commit:          9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb
release_subject_digest:  sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1
evidence_digest:         sha256:915e3dffcbf717d71b856bc214346d69a9ffca6cb1307a0c666a90aec06c7d93
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
subject_digest:          sha256:c3eb25e6df411c15393ed796c62b460608e37300d92b0f6f4d8e38ac6a930fbb
```

- Delivery gate: refused for exactly those four approvals.
- External blockers reported separately: privileged TCB reinstall/rollback; host live sessions.

## 4. Owner actions before publication

1. Review `P45-REPORT.md` and this document.
2. Create the four approvals (§3 bindings) as `final.approval/1` records and validate them with `release_evaluator.py --approvals DIR`. No approval exists yet.
3. Optional: validate the protected TCB reinstall (`P45-TCB-STATUS.md` § 3) and host live sessions.
4. Apply the GitHub description/topics (`P45-REPORT.md`).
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

   Rollback rules for each publication point: `docs/upgrading.md` § Rollback.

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
