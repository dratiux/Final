# P63 GitHub Governance

**Status: ACTIVE AND INDEPENDENTLY VERIFIED.**

## 1. Authenticated context

`gh auth status` → logged in to github.com as **dratiux** (repository owner), token scopes include `repo` and `workflow`. No credential is reproduced here.

## 2. Environment `release`

Created/updated via the documented REST API and read back:

| Field | Verified value |
|---|---|
| Environment ID | `31361253121` |
| Required reviewer | **dratiux** (user ID `94575209`) |
| `prevent_self_review` | `false` (single-owner project; the environment still forces an explicit approval before the publish job runs) |
| `can_admins_bypass` | **false** |
| Custom deployment policies | `main` (branch), `v*` (tag) |

The `main` branch policy is required because the governed publication workflow is dispatch-driven and runs from `main`; tag-only would block the legitimate path. The `v*` policy covers tag-context deployments. Required reviewers remain the owner gate.

## 3. Tag ruleset

| Field | Verified value |
|---|---|
| Ruleset ID | `29955500` |
| Name | `release-tags-immutable` |
| Target | `tag` |
| Enforcement | `active` |
| Ref condition | `refs/tags/v*` |
| Rules | `deletion`, `update`, `non_fast_forward` |
| Bypass actors | none (`current_user_can_bypass: never`) |

Consequence: existing `v*` tags (including `v6.2.1`, `v7.0.0`, `v7.0.1`) cannot be moved or deleted by anyone, including the owner. Creating new tags remains possible, so the governed publication path is preserved.

## 4. Effective permissions

Environment reviewer gate + tag immutability + workflow `contents: read` (verify) / `contents: write` only in the protected publish job. No secret is required.

## 5. Owner actions

None remaining for the protections themselves. The owner must still approve a deployment when a release workflow runs (by design).

## 6. Platform limitations

- GitHub does not allow the reviewer to be the deployment initiator in some configurations; `prevent_self_review` is set to false to keep a single-owner project operable.
- Ruleset immutability means a mistaken tag can no longer be moved; corrections must be a new patch release (documented policy).
