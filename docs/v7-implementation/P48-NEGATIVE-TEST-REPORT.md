# P48 Negative Test Report

Every case was executed against the real release files (manifest, evidence, approvals), not only fixtures. Copies were used in `/tmp/opencode/p48`; the authoritative records were not modified.

| # | Case | Mutation | Decision | Expected | Result |
|---|---|---|---|---|---|
| 0 | Baseline with all approvals | none | `APPROVED` | `APPROVED` | PASS |
| 1 | Missing approval | A7 record removed | `READY_FOR_OWNER_APPROVAL` | Delivery blocked | PASS |
| 2 | Wrong-subject approval | A7 `subject_digest` replaced | `BLOCKED` | blocked | PASS |
| 3 | Invalid evidence | a mandatory check set to fail | `BLOCKED` | blocked | PASS |
| 4 | Missing control evidence | `CTRL-SEC-001` removed | `BLOCKED` | blocked | PASS |
| 5 | Modified release artifact | one manifest hash changed | `BLOCKED` | blocked | PASS |
| 6 | Policy mismatch | A7 `policy_version` changed | `BLOCKED` | blocked | PASS |
| 7 | Mixed evidence from another subject | evidence `manifest_digest` replaced | `BLOCKED` | blocked | PASS |
| 8 | Evaluator failure | corrupt evidence JSON | CLI exit 2 | fail closed | PASS |

Additional cases covered by `release_evaluator.py --self-test` and `governance.py --self-test`: stale approval after artifact mutation, replay of a consumed approval, self-approval refusal, A6 separation-of-duties violation, expired/revoked/denied approvals, inapplicable control without justification, incomplete checklist, interrupted Project State, concurrent state modification and legacy-namespace write attempts.

## TCB evidence

TCB evidence is not an input of the evaluator (P46-TCB-RELEASE-DEPENDENCY: not a contractual publication condition on current evidence). The "invalid TCB evidence blocks publication when required" case is therefore satisfied by policy: if the live `verify` failed or a trusted component changed, publication would be blocked until the administrator revalidates. It is recorded as a policy condition, not as a test of the gate.

## Summary

All negative cases failed closed. No failure was suppressed or downgraded.
