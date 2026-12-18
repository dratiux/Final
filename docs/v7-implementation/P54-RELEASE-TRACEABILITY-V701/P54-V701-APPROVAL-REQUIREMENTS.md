# P54 v7.0.1 Approval Requirements

**No approval record was created. These are the exact requirements for the owner.**

## 1. Distinctions

| Concept | v7.0.1 state |
|---|---|
| Verification completion | **COMPLETE**: evidence `status: complete`, 16/16 checks pass |
| Verification approval | **MISSING**: A1 for `final.verification` |
| Delivery approval | **MISSING**: A1, A2 for `final.delivery` |
| Final delivery authorization | **MISSING**: A7 for `final.delivery` |
| Publication authorization | **SEPARATE owner action** after A7; not an approval record in the evaluator |

Technical completion is not approval. The evaluator returns `READY_FOR_OWNER_APPROVAL`, not `APPROVED`.

## 2. Exact binding values

```
release_commit:          4a0890ba61a186269200359441efb72877476eb9
release_subject_digest:  sha256:36600b4ab7ee6c8c3391f41be21458034689b5aac4753a3ff7db1bce2d9c435a
approval subject:        [{"path": "final.release-subject/7.0.1",
                           "sha256": "36600b4ab7ee6c8c3391f41be21458034689b5aac4753a3ff7db1bce2d9c435a"}]
subject_digest:          sha256:0a8e5adfe463c9458ad0a34a335e836822af633694ad73a06722fbef4d970e08
evidence_digest:         sha256:5b30ecc8c3327174ba1015ebca8a0ea67b0a0ef6fc8c1c807ce17b087283bb11
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
project_id:              prj_final_repository_release
```

## 3. Required approval records

All are owner-only (approver identity `owner`), `status: active`, `decision: granted`, with the bindings above. Each is a separate `final.approval/1` record.

| # | Class | Stage | Meaning |
|---|---|---|---|
| 1 | A1 | `final.verification` | Accept the v7.0.1 verification evidence |
| 2 | A1 | `final.delivery` | Accept the v7.0.1 delivery manifest |
| 3 | A2 | `final.delivery` | Approve the delivery transition |
| 4 | A7 | `final.delivery` | Final delivery authorization |

## 4. Supported operation

There is no interactive owner approval UI. The supported mechanism is an owner-authored `final.approval/1` record consumed by:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest <the 269-artifact manifest generated at 4a0890b> \
  --evidence <the evidence collected at 4a0890b> \
  --approvals <owner approval directory> \
  --root . --commit 4a0890ba61a186269200359441efb72877476eb9
```

Expected after all four valid approvals: `"decision": "APPROVED"`, gate `passed`.

## 5. Explicitly not done

- No v7.0.0 approval was reused.
- No approval was inferred, backdated or simulated.
- No tag or release exists for v7.0.1.
