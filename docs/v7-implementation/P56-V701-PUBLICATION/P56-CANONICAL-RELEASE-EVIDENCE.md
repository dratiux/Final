# P56 Canonical Release Evidence

**Candidate:** `5f8382df31a2802192ca14e2f6545b91d9a366ba`

## 1. Chain

| Element | Value |
|---|---|
| Release commit | `5f8382d…` |
| Canonical manifest | 269 artifacts, every digest verified against Git blobs |
| Release subject | `sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652` |
| Evidence set | `final.release-verification/1`, `status: complete`, 16/16 checks pass |
| Evidence digest | `sha256:ec16847343c24cc6206efd43596d2aadc695de9fcd37434e90052eb2f19530e2` |
| Controls digest | `sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5` |
| Checklist digest | `sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43` |
| Governance policy | `final.governance/1` |
| Approval subject | `sha256:4e4eaa65b16f3e66008646eeeafd7c7d8ca9d1d30b10178208c154f481ff9632` |
| Delivery decision | `READY_FOR_OWNER_APPROVAL` (gate refused: four owner approvals absent) |

## 2. Repeated runs

Two independent evidence collections at the candidate produced the identical semantic evidence digest (`sha256:ec168473…`) and controls digest. No unexplained difference.

## 3. CI evidence and run identity

CI run `50404114004` (https://github.com/dratiux/Final/actions/runs/50404114004) on head `f91a4cd`, aggregate `PASS_WITH_INTEGRATION_SKIPPED`.

CI identity is recorded **alongside** the release subject, not inside it: the subject is content-addressed over the shipped Git tree, and an external run ID is not part of the tree. Binding it inside would make every re-run invalidate approvals for no artifact change. The approval context therefore records the CI run ID and URL, and the release freeze report lists them together.

## 4. Manifest

The manifest was rebuilt at HEAD; the release subject is unchanged from the approved candidate (`9a3bc8df…`), proving no shipped file changed after it.
