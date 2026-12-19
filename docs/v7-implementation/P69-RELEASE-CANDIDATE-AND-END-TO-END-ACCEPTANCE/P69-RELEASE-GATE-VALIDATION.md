# P69 Release Gate Validation

## 1. Live GitHub governance (read this session)

| Item | Verified value |
|---|---|
| Environment `release` | ID `31361253121`, reviewer `dratiux`, `can_admins_bypass: false` |
| Deployment policies | `main` (branch), `v*` (tag) |
| Ruleset `release-tags-immutable` | ID `29955500`, target `tag`, `refs/tags/v*`, enforcement active |
| Rules | `deletion`, `update`, `non_fast_forward` |
| Bypass actors | none |

## 2. Gate implementation validation

`release_gate.py --self-test` → PASS. It verifies:

1. Recomputed release decision (canonical evaluator).
2. Exact decision schema (`final.release-decision/1`, APPROVED, gate passed, all conditions pass).
3. Candidate commit identity (evidence commit, bound commit, ancestry).
4. Release subject digest.
5. Evidence-set digest.
6. Controls and checklist digests.
7. Policy version.
8. Four genuine owner approvals.
9. Stale approvals rejected.
10. Forged approval/decision artifacts rejected.
11. Missing or mismatched evidence rejected.
12. Fail-closed behavior on invalid inputs.

Negative cases covered: missing approvals, stale subject, failed/skipped mandatory test, incomplete evidence, manifest mismatch, candidate-commit mismatch, forged `APPROVED` decision, binding tamper, version mismatch, invalid commit.

## 3. Hosted evidence

- Negative path: run `50423601633` (P63) - gate `REFUSED`, verification job failed closed, publication job skipped, no tag or release.
- Positive path: **NOT_RUN**. It requires a genuine release candidate with real owner approvals for the exact subject. It was not simulated, and no dummy release was created.

## 4. Current v7.0.2 candidate

The decision for `sha256:4f36c126…` is `READY_FOR_OWNER_APPROVAL`; the gate correctly refuses because the four owner approvals do not exist for this subject. The v7.0.0 approvals are bound to a different subject and are invalid here.

## 5. Governance status

ACTIVE and unchanged. No protection was weakened in P69.
