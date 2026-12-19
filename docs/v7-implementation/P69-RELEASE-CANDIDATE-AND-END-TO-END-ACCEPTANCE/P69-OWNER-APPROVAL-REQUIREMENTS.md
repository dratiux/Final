# P69 Owner Approval Requirements

**No approval record was created. No v7.0.0 or v7.0.1 approval is valid for this candidate.**

## Exact binding for candidate `a9e2ccf`

```
action classes:          A1 final.verification (verify)
                         A1 final.delivery (verify)
                         A2 final.delivery (verify)
                         A7 final.delivery (verify)
release_commit:          a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75
release_subject_digest:  sha256:4f36c12640aa8528a5de1cbf8aac1c94ff956bfef9895ce4024580574bbad07f
approval subject:        [{"path": "final.release-subject/7.0.2",
                           "sha256": "4f36c12640aa8528a5de1cbf8aac1c94ff956bfef9895ce4024580574bbad07f"}]
subject_digest:          sha256:b10556bcf0de81ab8f5c4d19e5935be2b7aff2f94a3e8036ccaddbb061b19528
evidence_digest:         sha256:4246ecec1c078fd7e73ba281bb147cb383527a879e2b32ab6378d76fa19ae584
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
project_id:              prj_final_repository_release
```

## Distinctions

| Concept | State |
|---|---|
| Verification completion | COMPLETE (16/16 checks) |
| Verification approval | ABSENT (A1) |
| Delivery approval | ABSENT (A1, A2) |
| Final delivery authorization | ABSENT (A7) |
| Publication authorization | A separate owner action after A7 |

## Supported owner operation

At an interactive terminal:

```bash
COMMON="--version 7.0.2 \
  --release-commit a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75 \
  --release-subject sha256:4f36c12640aa8528a5de1cbf8aac1c94ff956bfef9895ce4024580574bbad07f \
  --evidence-digest sha256:4246ecec1c078fd7e73ba281bb147cb383527a879e2b32ab6378d76fa19ae584 \
  --controls-digest sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5 \
  --checklist-digest sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43 \
  --out-dir docs/v7-implementation/release/approvals-v7.0.2"

python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.verification
python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.delivery
python3 skills/final/scripts/owner_approval.py $COMMON --class A2 --stage final.delivery
python3 skills/final/scripts/owner_approval.py $COMMON --class A7 --stage final.delivery
```

Each prompts for `APPROVE <class> <subject_digest>` and refuses outside a TTY. Then:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest docs/v7-implementation/P69-RELEASE-CANDIDATE-AND-END-TO-END-ACCEPTANCE/P69-CANDIDATE-MANIFEST.json \
  --evidence <evidence collected at a9e2ccf> \
  --approvals docs/v7-implementation/release/approvals-v7.0.2 \
  --root . --commit a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75
# expected: "decision": "APPROVED", gate "passed"
```

## Why the agent stopped

There is no authenticated owner interface in this environment and the directive prohibits the agent from writing approval records on the owner's behalf. The four approvals are the exact remaining blocker.
