# P72 Owner Approval Receipt

**Status: NOT ISSUED - no v7.0.3 owner approval exists.**

| Required approval | Class | Stage | State |
|---|---|---|---|
| `APR-V703-A1-VERIFICATION` | A1 | `final.verification` | **ABSENT** |
| `APR-V703-A1-DELIVERY` | A1 | `final.delivery` | **ABSENT** |
| `APR-V703-A2-DELIVERY` | A2 | `final.delivery` | **ABSENT** |
| `APR-V703-A7-DELIVERY` | A7 | `final.delivery` | **ABSENT** |

## Binding

The owner records must bind to:

```
release_commit:         cb7aced1410fb0b4e8de515f7b77cadabf973cd9
release_subject:        sha256:bd8332a1aa86de49a055a589b6413214f7c42ca2b492a099d3344d708d93a5f8
subject_digest:         sha256:0dd3946f47e235067bde0f7e38f8f0257ba688d2e3e021a7476b575897d16926
evidence_digest:        sha256:100c4cf5…b1b176
controls_digest:        sha256:0b160ae6…
checklist_digest:       sha256:62968a31…
policy_version:         final.governance/1
```

Earlier approvals (v7.0.1, v7.0.2-era records) are bound to different subjects and are invalid here.

## Owner operation

There is no authenticated owner interface in this environment; the supported mechanism is `skills/final/scripts/owner_approval.py` at an interactive terminal (the same mechanism used for the genuine v7.0.1 approvals). The agent cannot create these records and did not.

Exact commands are produced from the values above in the same form as `P71`/`P70`:

```bash
COMMON="--version 7.0.3 \
  --release-commit cb7aced1410fb0b4e8de515f7b77cadabf973cd9 \
  --release-subject sha256:bd8332a1aa86de49a055a589b6413214f7c42ca2b492a099d3344d708d93a5f8 \
  --evidence-digest sha256:100c4cf5119ff6d9984d330cb303d5e8352aa7d4f6717f0691e5f922a9b1b176 \
  --controls-digest sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5 \
  --checklist-digest sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43 \
  --out-dir docs/v7-implementation/release/approvals-v7.0.3"
python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.verification
python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.delivery
python3 skills/final/scripts/owner_approval.py $COMMON --class A2 --stage final.delivery
python3 skills/final/scripts/owner_approval.py $COMMON --class A7 --stage final.delivery
```

Then validate: `release_evaluator.py --approvals docs/v7-implementation/release/approvals-v7.0.3` (expect `APPROVED`).
