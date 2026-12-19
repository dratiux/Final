# P64 Governance Status

**Status: PROTECTIONS ACTIVE AND RE-VERIFIED FROM THE LIVE API (not from prior reports).**

## 1. Environment `release`

| Field | Live value |
|---|---|
| Environment ID | `31361253121` |
| Name | `release` |
| Required reviewer | `dratiux` |
| `prevent_self_review` | `false` |
| `can_admins_bypass` | **false** |
| Deployment policies | `main` (branch), `v*` (tag) |

## 2. Tag ruleset `release-tags-immutable`

| Field | Live value |
|---|---|
| Ruleset ID | `29955500` |
| Target | `tag` |
| Enforcement | `active` |
| Ref condition | `refs/tags/v*` |
| Rules | `deletion`, `update`, `non_fast_forward` |
| Bypass actors | none |
| `current_user_can_bypass` | `never` |

## 3. Operational implications (documented, not changed)

- **No one, including the owner, can move or delete a matching `v*` tag** through ordinary Git operations. A mistyped or defective release tag cannot be corrected in place.
- Recovery for a defective release must be a **new patch release**, never a tag move - consistent with `docs/upgrading.md` § Rollback.
- A local-only tag has not been pushed yet and is outside the remote ruleset; it can still be corrected before pushing.
- If the owner ever needs to delete a mistakenly pushed tag, an explicit governance change (temporarily disabling or amending the ruleset) would be required, with its own authorization and audit.

## 4. Consistency with intended governance

The immutable-tag policy is consistent with the project's release policy (published tags are immutable; corrections are patch releases). No design concern requires a change now.

## 5. Owner decisions that would be needed to change it

Only if the owner wants a different recovery model: e.g., allow repository admins to bypass the ruleset. That is a deliberate governance decision, not something this phase may do on its own. The existing protection was preserved.

## 6. Repository metadata

Current and accurate - no change was needed:

```
description: "Final — the parent product and workflow orchestrator for the eight-stage project lifecycle: Discovery, Requirements, Architecture, Design, Planning, Development, Verification, Delivery."
homepageUrl: "https://www.skills.sh/dratiux/final"
topics: agentic-workflows, ai-agents, ai-development, developer-tools,
        software-engineering, project-lifecycle, skills, workflow-orchestration
```
