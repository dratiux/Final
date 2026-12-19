# P70 Owner Approval Reconciliation

**No approval was recorded. No approval was fabricated.**

## 1. Required approvals and current state

| Approval ID | Class | Stage | State |
|---|---|---|---|
| `APR-V702-A1-VERIFICATION` | A1 | `final.verification` | **ABSENT** |
| `APR-V702-A1-DELIVERY` | A1 | `final.delivery` | **ABSENT** |
| `APR-V702-A2-DELIVERY` | A2 | `final.delivery` | **ABSENT** |
| `APR-V702-A7-DELIVERY` | A7 | `final.delivery` | **ABSENT** |

The v7.0.0/v7.0.1 approvals are bound to other subjects and are invalid here (a prior evaluation returned `BLOCKED` for them).

## 2. Exact binding for candidate `a9e2ccf`

```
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

## 3. Why the agent cannot execute them

`owner_approval.py` authenticates the owner through a local interactive terminal plus the owner policy. This agent shell has no TTY (`tty` → "not a tty"; `--check-environment` exits 3 with `interactive terminal (owner must run this at a TTY)`). Writing the records directly would violate the explicit prohibition on fabricating owner approvals.

## 4. Exact owner operation

```bash
cd /mnt/nubiria/Projects/Final/08_Code
COMMON="--version 7.0.2 \
  --release-commit a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75 \
  --release-subject sha256:4f36c12640aa8528a5de1cbf8aac1c94ff956bfef9895ce4024580574bbad07f \
  --evidence-digest sha256:4246ecec1c078fd7e73ba281bb147cb383527a879e2b32ab6378d76fa19ae584 \
  --controls-digest sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5 \
  --checklist-digest sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43 \
  --out-dir docs/v7-implementation/release/approvals-v7.0.2"

python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.verification --approval-id APR-V702-A1-VERIFICATION
python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.delivery     --approval-id APR-V702-A1-DELIVERY
python3 skills/final/scripts/owner_approval.py $COMMON --class A2 --stage final.delivery     --approval-id APR-V702-A2-DELIVERY
python3 skills/final/scripts/owner_approval.py $COMMON --class A7 --stage final.delivery     --approval-id APR-V702-A7-DELIVERY
```

Each prompts: `APPROVE <class> sha256:b10556bc…b19528` (exact text shown by the tool).

## 5. Validation after approval

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest /tmp/opencode/p70-manifest.json --evidence /tmp/opencode/p69-evidence.json \
  --approvals docs/v7-implementation/release/approvals-v7.0.2 --root . \
  --commit a9e2ccf9c3cd06b855d0e1d4be6576f85994cb75
# expected: "decision": "APPROVED", gate "passed"
```
