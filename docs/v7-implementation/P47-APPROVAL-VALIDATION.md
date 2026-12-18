# P47 Approval Validation

**Status: VALID** for the authoritative release subject.

## 1. Per-approval validation

Each record was read back and checked with `governance.validate_approval` plus the release-context binding checks.

| Approval | Class/stage match | Subject digest | Commit | Evidence | Controls | Checklist | Policy | Expiry/revocation | Result |
|---|---|---|---|---|---|---|---|---|---|
| `APR-V7-VERIFY-A1` | A1 / `final.verification` | match | match | match | match | match | `final.governance/1` | active, no expiry | VALID |
| `APR-V7-DELIVERY-A1` | A1 / `final.delivery` | match | match | match | match | match | same | active | VALID |
| `APR-V7-DELIVERY-A2` | A2 / `final.delivery` | match | match | match | match | match | same | active | VALID |
| `APR-V7-DELIVERY-A7` | A7 / `final.delivery` | match | match | match | match | match | same | active | VALID |

Common subject digest `sha256:c3eb25e6…c6a930fbb`; release commit `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`; release subject `sha256:e69464e7…80688df1`.

## 2. Re-evaluated gate

```
$ python3 skills/final/scripts/release_evaluator.py … --approvals docs/v7-implementation/release/approvals …
{
  "decision": "APPROVED",
  "gate": "passed",
  "manifest_digest": "sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1",
  "failed": []
}
```

Delivery gate: `{"status": "passed", "reason": "all Delivery approvals active"}`. Checklist DL-C1…DL-C6: all `pass`.

## 3. Audit trail

- Approval records: `docs/v7-implementation/release/approvals/APR-V7-*.json` (immutable once recorded; invalidation would be an appended event).
- Decision artifact: `/tmp/opencode/p47/release-decision.json` (regenerable; not part of the release tree).
- The records bind to `9cfcd81`; later commits are internal reports only and cannot change the release subject.

## 4. Honest boundaries

- No cryptographic identity verification exists; the approver field is a declared identity.
- The approvals are valid only while every bound digest matches. Any shipped-artifact change invalidates them and requires full regeneration.
- `APPROVED` is a Delivery-gate decision, not publication.
