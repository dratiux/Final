# P68 Governance Validation

## 1. Live configuration (GitHub API, this session)

| Item | Verified value |
|---|---|
| Environment `release` | ID `31361253121`, required reviewer `dratiux`, `can_admins_bypass: false` |
| Deployment policies | `main` (branch), `v*` (tag) |
| Ruleset `release-tags-immutable` | ID `29955500`, target `tag`, `refs/tags/v*`, enforcement `active` |
| Rules | `deletion`, `update`, `non_fast_forward` |
| Bypass actors | none |

## 2. Release-gate behavior

| Property | Evidence |
|---|---|
| Decision recomputation | `release_gate.py` calls the canonical evaluator |
| Exact schema validation | artifact ID, APPROVED, gate passed, all conditions pass |
| Candidate/evidence/control/checklist/policy binding | six-field binding equality |
| Genuine owner approvals required | four `final.approval/1` records |
| Missing/stale/forged/mismatched approvals rejected | `release_gate.py --self-test`: 13 refusal cases (PASS) |
| Fail-closed on incomplete evidence | mandatory-check and status validation |

## 3. Positive path

**NOT_RUN.** It requires a real future candidate with genuine owner approvals. It was not simulated, and no dummy release was created.

## 4. Governance status

ACTIVE and verified. Immutable tags mean corrections require a new patch release; this matches the documented policy. No governance setting was changed in P68.
