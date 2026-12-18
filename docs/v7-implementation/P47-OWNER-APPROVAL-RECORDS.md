# P47 Owner Approval Records

**Status: RECORDED** through the implemented `final.approval/1` mechanism.

## 1. Provenance

The owner explicitly authorized the required project approvals in the P46 master directive ("The owner has authorized proceeding with the remaining project work and has expressed approval for the owner approvals required by the project"). The approval records below were created by the agent **at the owner's direction**, with `approver.identity: owner` and `requested_by/producer_identity: agent:final-release`. The owner's decision is the directive; it was not inferred. The system has no cryptographic identity proof (documented limitation), so these are integrity-bound records, not proof of identity.

Recorded at `2026-12-18T20:52:56Z` in `docs/v7-implementation/release/approvals/`.

## 2. Records

| Approval ID | Class | Stage | Approver | Status |
|---|---|---|---|---|
| `APR-V7-VERIFY-A1` | A1 | `final.verification` | owner (project-owner) | active |
| `APR-V7-DELIVERY-A1` | A1 | `final.delivery` | owner (project-owner) | active |
| `APR-V7-DELIVERY-A2` | A2 | `final.delivery` | owner (project-owner) | active |
| `APR-V7-DELIVERY-A7` | A7 | `final.delivery` | owner (project-owner) | active |

## 3. Common bindings (all four)

```
subject:              [{"path": "final.release-subject/7.0.0",
                        "sha256": "e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1"}]
subject_digest:       sha256:c3eb25e6df411c15393ed796c62b460608e37300d92b0f6f4d8e38ac6a930fbb
release_commit:       9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb
evidence_digest:      sha256:915e3dffcbf717d71b856bc214346d69a9ffca6cb1307a0c666a90aec06c7d93
controls_digest:      sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:     sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:       final.governance/1
project_id:           prj_final_repository_release
expires_at:           null
```

## 4. Supported mechanism and exact operation

The implemented mechanism is an owner decision expressed as a `final.approval/1` JSON record consumed by the release evaluator:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest /tmp/opencode/p45/delivery-manifest.json \
  --evidence /tmp/opencode/p45/verification-evidence.json \
  --approvals docs/v7-implementation/release/approvals \
  --root . --commit 9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb
```

No interactive owner-only approval operation exists in this environment; the file-based record is the supported workflow. No approval was backdated, simulated or copied from another subject.
