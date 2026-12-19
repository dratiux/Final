# P70 Release Gate Result

**Gate: REFUSED (correct, before owner approvals)**
**Decision: `READY_FOR_OWNER_APPROVAL`**

## Exact evaluator output

```json
{
  "decision": "READY_FOR_OWNER_APPROVAL",
  "gate": "refused",
  "manifest_digest": "sha256:4f36c12640aa8528a5de1cbf8aac1c94ff956bfef9895ce4024580574bbad07f",
  "failed": [
    "approval:final.verification:A1",
    "approval:final.delivery:A1",
    "approval:final.delivery:A2",
    "approval:final.delivery:A7",
    "checklist"
  ]
}
```

Gate reason: Verification stage not approved; no active A1, A2 or A7 approval for the delivery subject derived from the v7.0.2 release subject.

## Independently recomputed (not manually supplied)

- Manifest: 260 artifacts at candidate `a9e2ccf`; subject reproduced exactly.
- Evidence: `4246ecec…` (collected at the candidate).
- Controls: `0b160ae6…`; checklist: `62968a31…`.
- Policy: `final.governance/1`.

## Release gate implementation

`release_gate.py --self-test` passes its 13 refusal cases (missing/stale/forged approvals, failed or skipped mandatory tests, incomplete evidence, manifest/commit/version mismatch, binding tamper). No positive-path simulation was performed.

## Conclusion

Publication is blocked solely by the four missing genuine owner approvals. No control was weakened to change this result.
