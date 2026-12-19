# P67 Governance Validation

## 1. Live configuration (read from the GitHub API in this session)

| Item | Verified value |
|---|---|
| Environment | `release` (ID `31361253121`) |
| Required reviewer | `dratiux` |
| `can_admins_bypass` | `false` |
| Deployment policies | `main` (branch), `v*` (tag) |
| Ruleset | `release-tags-immutable` (ID `29955500`), target `tag`, `refs/tags/v*` |
| Rules | `deletion`, `update`, `non_fast_forward` |
| Bypass actors | none |
| Enforcement | `active` |

## 2. Release-gate integrity

| Property | Evidence |
|---|---|
| Recomputes the release decision | `release_gate.py` calls `release_evaluator.evaluate` |
| Requires the exact decision schema | artifact id, APPROVED, gate passed, binding equality, all conditions pass |
| Validates candidate/evidence/control/checklist/policy bindings | six-field binding comparison |
| Requires genuine owner approvals | four `final.approval/1` records validated |
| Rejects missing/stale/mismatched/forged approvals | `release_gate.py --self-test` (13 refusal cases) and `release_evaluator.py --self-test` |
| Fails closed on incomplete evidence | mandatory-check and status validation |

Safe negative-path tests were executed locally (`release_gate.py --self-test`, PASS). The hosted negative path remains the P63 run `50423601633` (gate REFUSED, publish skipped).

## 3. Positive publication path

**NOT_RUN.** It requires a genuine future release candidate with real owner approvals. No dummy release was created, and no approval was fabricated.

## 4. Immutable-tag consequences

Release tags cannot be moved or deleted by anyone. Corrections must be new patch releases. This matches `docs/upgrading.md` § Rollback and remains unchanged by P67.

## 5. Remaining owner decisions

None required now. Changing the ruleset bypass or environment policy would be a separate explicit governance decision.
