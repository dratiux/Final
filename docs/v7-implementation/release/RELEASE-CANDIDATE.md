# Final v7.0.0 Release Candidate

**Status: PREPARED, NOT RELEASED.** No tag, release, push or publication was performed.
**Version authority:** `version.json` (`7.0.0`).
**Baseline for rollback:** published tag `v6.2.1` at `2d234ac…` (never moved).

## 1. What is in the candidate

| Area | State |
|---|---|
| Product identity | Final only; nine skills (`final` + eight `final-<stage>`) |
| Lifecycle | Eight stages with contracts, skills, commands and validators |
| Orchestrator | `/final` with entry selection, one-stage execution, skips, resume |
| Project State | `final.project-state/1` engine with migration |
| Governance | `final.approval/1` engine; Delivery gate fails closed |
| Engines | Migrated into `skills/final/scripts/engines/` |
| Runtime namespace | `final` (legacy namespace read-only fallback, never auto-migrated) |
| Public docs | Rewritten; identity scan clean; 63 links checked |
| Version carriers | 11/11 synchronized |

## 2. Release artifacts prepared

| Artifact | Location | State |
|---|---|---|
| Release notes | `docs/releases/v7.0.0.md` | Drafted |
| Changelog entry | `CHANGELOG.md` (`[7.0.0] - Unreleased`) | Drafted; date set at publication |
| Version authority + validator | `version.json`, `scripts/validate-version-sync.py` | Verified |
| Delivery manifest builder | `scripts/build-delivery-manifest.py` | Verified (248 artifacts hashed) |
| Candidate manifest (not committed) | `/tmp/opencode/p43/delivery-manifest.json` | Generated; **refused by the Delivery gate** (no A7, governance missing, checklist not evaluated) |
| Rollback plan | This document §6 and `docs/upgrading.md` | Prepared |
| Validation report | `docs/v7-implementation/P42-REPORT.md` | Complete |
| Known limitations | §5 and `docs/releases/v7.0.0.md` | Recorded |
| Evidence index | `docs/v7-implementation/FINAL-V7-IMPLEMENTATION-REPORT.md` §12-13 | Complete |

## 3. Governance state (deliberately incomplete)

- A7 final delivery approval: **NOT GRANTED**.
- Verification stage approval in a real project: not applicable to repository release; the release uses the repository test evidence.
- Control evidence evaluation: not run for this repository.
- The delivery gate correctly refuses the candidate manifest (exit 2).

No approval was fabricated. The release cannot be tagged until the owner grants A7.

## 4. Owner actions required before publication

1. Review `FINAL-V7-IMPLEMENTATION-REPORT.md` and the P33-P42 reports.
2. Validate the protected TCB installation (administrator environment):
   ```bash
   sudo python3 scripts/install-trusted.py install
   sudo python3 scripts/install-trusted.py verify
   # expected: exit 0; five component digests + interpreter digest verified;
   #           Class 1 protected; metadata under /usr/local/lib/final-trusted
   sudo python3 scripts/install-trusted.py rollback   # only on failure
   ```
3. Optionally run live host checks (OpenCode TUI command listing; other hosts per `docs/hosts.md`) and record results.
4. Apply the GitHub repository description/topics (`P41-REPORT.md` §4).
5. Grant explicit A7 approval.
6. Only then:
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

- Protected TCB live validation pending (owner/admin).
- Nine-command TUI listing not live-verified in this environment.
- Claude Code, Cursor, Codex and Gemini live sessions not verified.
- Project State is not cryptographically authenticated (same-user rewriting possible).
- Approval records are integrity-bound, not signed.
- Legacy knowledge documents are preserved internally and excluded from live-doc checks.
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
