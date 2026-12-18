# P56 Owner Approval Verification

**Status: OWNER ACTION REQUIRED. No v7.0.1 approval record exists.**

## 1. Actual state

| Approval | Stage | Record | Result |
|---|---|---|---|
| A1 | `final.verification` | absent | pending |
| A1 | `final.delivery` | absent | pending |
| A2 | `final.delivery` | absent | pending |
| A7 | `final.delivery` | absent | pending |

## 2. Reuse of v7.0.0 approvals: refused

Evaluating the existing v7.0.0 approval records against the v7.0.1 subject returned:

```
decision: BLOCKED
approvals: final.verification:A1 invalid, final.delivery:A1 invalid,
           final.delivery:A2 invalid, final.delivery:A7 invalid
```

They are bound to a superseded subject and are correctly rejected.

## 3. Exact required values

```
release_commit:          5f8382df31a2802192ca14e2f6545b91d9a366ba
release_subject:         sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652
approval subject:        [{"path": "final.release-subject/7.0.1",
                           "sha256": "9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652"}]
subject_digest:          sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632
evidence_digest:         sha256:ec16847343c24cc6206efd43596d2aadc695de9fcd37434e90052eb2f19530e2
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
project_id:              prj_final_repository_release
CI run:                  50404114004 (https://github.com/dratiux/Final/actions/runs/50404114004)
```

## 4. Why the agent stopped here

The project has **no authenticated owner approval interface**. The only implemented mechanism is a `final.approval/1` record validated by `governance.py`, and the P56 directive explicitly prohibits the agent from writing these records on the owner's behalf or fabricating owner identity. The owner's publication authorization is a decision, not an approval record, and the two are not interchangeable.

## 5. Exact owner operation

1. Author each of the four `final.approval/1` records with the values in §3 (`approver.identity: owner`, `status: active`, `decision: granted`, `used_for: []`, `invalidated: null`, `expires_at` as desired).
2. Place them in a directory and validate:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest <269-artifact manifest generated at 5f8382d> \
  --evidence <evidence with digest ec168473…> \
  --approvals <approval directory> \
  --root . --commit 5f8382df31a2802192ca14e2f6545b91d9a366ba
# expected with all four: "decision": "APPROVED", gate "passed"
```

After that, the owner can authorize the merge, tag and publication described in `P56-PUBLICATION-RESULT.md`.
