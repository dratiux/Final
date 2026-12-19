# P71 Release Gate Receipt

**Gate: REFUSED** · **Decision: `READY_FOR_OWNER_APPROVAL`**

```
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

- Candidate: `a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75` (frozen, in `main`).
- All non-owner conditions pass (manifest, evidence, controls, version sync, public consistency, commit binding).
- The only failing conditions are the four approvals (owner-only) and the checklist item DL-C6 that depends on them.
- No file was manually edited to produce `APPROVED`; the gate is the canonical evaluator and it recomputes the decision.

Publication is blocked until the owner approves at a terminal and the protected environment approves the deployment.
