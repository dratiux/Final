# P44 Rollback Documentation Correction

**Status: APPLIED AND VALIDATED**

## 1. Problem

The previous rollback text treated "a tag" as one thing. It did not distinguish a local-only tag from a pushed tag or a published GitHub Release, which could lead an operator to delete or move a published tag.

## 2. Corrected policy

| Situation | Policy |
|---|---|
| Before tag creation | No release tag exists; use ordinary corrective commits. The published `v6.2.1` baseline is never touched. |
| Local tag only | May be removed after proving it is absent from the remote (`git ls-remote --tags origin v7.0.0` prints nothing); then fix and re-tag. |
| Tag pushed | Immutable. Never delete, move or recreate. Use a corrective patch release. |
| GitHub Release published | Preserve tag and release history; publish a corrective release documenting affected versions and migration implications. |
| Runtime / Project State | Keep the pre-migration backup; quarantine corrupt heads; restore through the supported recovery path as a new revision; never fabricate approvals. |
| Trusted installation | Use recorded installer rollback metadata; re-verify; preserve audit evidence. |
| Installed skills | Restore the previous tree; existing artifacts remain valid. |

## 3. Files updated

- `docs/upgrading.md` § Rollback (public; full procedure).
- `docs/v7-implementation/release/RELEASE-CANDIDATE.md` § 4 and § 6 (publication command pre-checks and rollback summary).

## 4. Validation

`scripts/validate-release-docs.py` checks that:

- every publication phase is documented;
- forbidden history-rewriting instructions (`push --force`, `push -f`, `tag -f`, `force-push`, `git reset --hard`) are absent;
- the release candidate references the policy and this record.

Evidence: `validate-release-docs.py --self-test` pass; repository check `release rollback documentation OK (all publication phases, no history rewriting)`.

## 5. What is not claimed

Rolling back a real published release was not performed (there is none for v7). The rules are documented and mechanically validated; the TCB rollback path is covered by P44-TCB-VALIDATION.
