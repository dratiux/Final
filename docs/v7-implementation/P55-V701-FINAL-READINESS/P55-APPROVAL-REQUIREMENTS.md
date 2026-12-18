# P55 Approval Requirements (v7.0.1)

**No approval record was created. The v7.0.0 approvals cannot be reused.**

## 1. Concepts (distinct)

| Concept | State |
|---|---|
| Verification completion | **COMPLETE** — evidence `status: complete`, 16/16 checks pass |
| Verification approval | **ABSENT** — A1 for `final.verification` |
| Delivery approval | **ABSENT** — A1 and A2 for `final.delivery` |
| Final delivery authorization | **ABSENT** — A7 for `final.delivery` |
| Publication authorization | **SEPARATE** owner action after A7 |

## 2. Exact binding

```
release_commit:          5f8382df31a2802192ca14e2f6545b91d9a366ba
release_subject_digest:  sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652
approval subject:        [{"path": "final.release-subject/7.0.1",
                           "sha256": "9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652"}]
subject_digest:          sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632
evidence_digest:         sha256:ec16847343c24cc6206efd43596d2aadc695de9fcd37434e90052eb2f19530e2
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
project_id:              prj_final_repository_release
```

## 3. Required records

| # | Class | Stage | Purpose |
|---|---|---|---|
| 1 | A1 | `final.verification` | Approve the v7.0.1 verification evidence |
| 2 | A1 | `final.delivery` | Approve the v7.0.1 delivery manifest |
| 3 | A2 | `final.delivery` | Approve the delivery transition |
| 4 | A7 | `final.delivery` | Final delivery authorization |

Each is a separate `final.approval/1` record: `approver.identity: owner`, `status: active`, `decision: granted`, `expires_at` owner choice, empty `used_for`, the bindings above, and `invalidated: null`.

## 4. Supported owner operation

There is **no authenticated owner approval interface** in this project. The only implemented governance mechanism is a `final.approval/1` JSON record validated by `governance.py` / `release_evaluator.py`. The agent must not create these records on the owner's behalf (P55 directive §9). The owner authors the records (or provides them through whatever trusted channel they choose) and validates:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest <269-artifact manifest generated at 5f8382d> \
  --evidence <evidence with digest ec168473…> \
  --approvals <owner approval directory> \
  --root . --commit 5f8382df31a2802192ca14e2f6545b91d9a366ba
# expected with all four valid approvals: "decision": "APPROVED", gate "passed"
```

## 5. Enforcement properties

- Expiry, revocation, denial and replay (`used_for`) are enforced.
- A stale subject or any of the five context digests mismatching marks the approval invalid.
- Self-approval and A6 separation violations are refused.
- `A7` is owner-only; an agent-created A7 would be invalid by policy even if structurally well-formed.
