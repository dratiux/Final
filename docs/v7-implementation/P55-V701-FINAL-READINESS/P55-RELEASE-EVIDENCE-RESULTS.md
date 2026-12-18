# P55 Release Evidence Results

**Candidate:** `5f8382df31a2802192ca14e2f6545b91d9a366ba`
**Environment:** local workstation (Python 3.14.10, Node v26.13.1), executed from a fresh worktree of the candidate.

## 1. Evidence chain

| # | Element | Result |
|---|---|---|
| 1 | Release commit | `5f8382d…` |
| 2 | Canonical manifest | 269 artifacts |
| 3 | Artifact hashes | 269/269 verified (Git blobs) |
| 4 | Evidence set | `final.release-verification/1`, `status: complete`, 16/16 checks pass |
| 5 | Controls | `CTRL-SEC-001` pass, `CTRL-REL-001` pass, `CTRL-ENV-001` pass, `CTRL-LEG-001` retired-justified |
| 6 | Delivery checklist | DL-C1…DL-C5 pass; DL-C6 fails (owner approvals absent) |
| 7 | Verification result | Complete; **not approved** (A1 owner approval absent) |
| 8 | Governance policy | `final.governance/1` |
| 9 | Approval subject | `sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632` |
| 10 | Delivery decision | `READY_FOR_OWNER_APPROVAL`; gate refused |

## 2. Digests

```
release_commit:          5f8382df31a2802192ca14e2f6545b91d9a366ba
release_subject_digest:  sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652
approval_subject_digest: sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632
evidence_digest:         sha256:ec16847343c24cc6206efd43596d2aadc695de9fcd37434e90052eb2f19530e2
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
```

## 3. Determinism

Two independent evidence collections at `5f8382d` produced the identical semantic digest `sha256:ec168473…` and identical controls digest. No unexplained difference.

## 4. Limitations

- The GitHub-hosted execution is `NOT_RUN` (P55-GITHUB-ACTIONS-EXECUTION).
- The qualified integration was executed in the owner's local environment (PASS), not in the hosted workflow.
- No approval exists for this subject; the decision is not `APPROVED`.
