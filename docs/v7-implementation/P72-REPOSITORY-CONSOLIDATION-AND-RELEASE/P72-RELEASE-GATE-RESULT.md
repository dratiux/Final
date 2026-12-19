# P72 Release Gate Result

**Decision: `READY_FOR_OWNER_APPROVAL`** · **Gate: refused**

```json
{
  "decision": "READY_FOR_OWNER_APPROVAL",
  "gate": "refused",
  "manifest_digest": "sha256:bd8332a1aa86de49a055a589b6413214f7c42ca2b492a099d3344d708d93a5f8",
  "failed": [
    "approval:final.verification:A1",
    "approval:final.delivery:A1",
    "approval:final.delivery:A2",
    "approval:final.delivery:A7",
    "checklist"
  ]
}
```

- Candidate `cb7aced` is an ancestor of `main` (`052cdb1`).
- All non-owner conditions pass: manifest (262/262 hashes), evidence (16/16 checks), controls (3 pass, 1 retired-justified), version sync, public consistency, commit binding.
- Only the four owner approvals and DL-C6 fail.
- The gate was not manually edited; it recomputes the decision.
- `release_gate.py --self-test` passes all 13 refusal cases.

Publication is blocked until genuine owner approvals exist.
