# P71 Owner Approval Receipt

**Status: NOT ISSUED - no owner approval exists.**

| Required approval | Class | Stage | State |
|---|---|---|---|
| `APR-V702-A1-VERIFICATION` | A1 | `final.verification` | **ABSENT** |
| `APR-V702-A1-DELIVERY` | A1 | `final.delivery` | **ABSENT** |
| `APR-V702-A2-DELIVERY` | A2 | `final.delivery` | **ABSENT** |
| `APR-V702-A7-DELIVERY` | A7 | `final.delivery` | **ABSENT** |

## Frozen binding (verified)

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
```

## Why no receipt can be issued

The approvals must be created by the owner through an interactive terminal. This session has no TTY, and the mandate prohibits the agent from writing the records or imitating the owner.

## Exact owner operation

`bash docs/v7-implementation/release/request-v7.0.2-approvals.sh` at a terminal (see `P71-EXECUTION-REPORT.md` §6). Each prompt requires typing `APPROVE <class> sha256:b10556bc…b19528`.

No v7.0.0, v7.0.1 or other earlier approval is valid for this candidate.
