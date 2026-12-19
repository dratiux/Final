# P57 Approval Interface

## 1. Investigation of the existing mechanism

| Component | Finding |
|---|---|
| `final.approval/1` | JSON record schema; binding fields validated by governance |
| `final.governance/1` | Action classes A0–A7; owner-only A1–A5/A7; A6 separation; artifact/context binding; replay resistance |
| `governance.py` | `grant_approval(state, record)` validates and appends to Project State; no authentication of who authored the record |
| `release_evaluator.py` | Consumes `final.approval/1` files; never creates them |
| Project State | Digest-chained audit, but a same-user actor can write it |
| Host adapters | No authentication capability |

No supported authenticated owner interaction existed. The earlier records were owner-authorized but not owner-authenticated; P56 correctly blocked on that.

## 2. Implemented interface

`skills/final/scripts/owner_approval.py` + `skills/final/references/owner-policy.json`.

Prerequisites enforced before any record is written:

1. Owner policy `final.owner-policy/1` exists and names the authorized local owner.
2. The OS-resolved user (`getpass.getuser()`, not a flag) matches the policy.
3. stdin and stdout are interactive terminals.
4. The owner types the exact phrase `APPROVE <class> <subject_digest>`.

Behavior: one record per invocation, never batched; the full binding is displayed before confirmation; the record is validated by `governance.validate_approval`; it is written `O_EXCL` with mode `0600` and never overwritten; an append-only `approval-audit.log` records granted/refused outcomes.

## 3. Authentication evidence

`python3 skills/final/scripts/owner_approval.py --check-environment` in this session:

```json
{"terminal": false, "local_user": "dratiux", "policy": "dratiux",
 "owner_matches": true, "ready": false,
 "missing": ["interactive terminal (owner must run this at a TTY)"]}
```

Exit 3. The prerequisite cannot be satisfied in a non-interactive agent session, so no approval record was created.

## 4. Security and adversarial test results (`--self-test`, pass)

| Case | Expected | Result |
|---|---|---|
| Non-interactive | Refuse before any write | Pass |
| Wrong OS user | Refuse | Pass |
| Missing/invalid policy | Refuse | Pass |
| Confirmation phrase mismatch | Refuse, no record | Pass |
| Exact phrase | Create one `0600` record | Pass (test-only fixture) |
| Existing approval ID | Never overwrite | Pass |
| Invalid class / stage / commit / digest / policy | Reject | Pass |
| Audit log | Records granted/refused | Pass |

## 5. Limits (documented, not hidden)

This is a local interactive-owner gate, not a cryptographic identity proof. Any process running as the same OS user with a terminal could satisfy it. No credential, token or secret is read or stored. Stronger authentication (e.g. a hardware-backed key or signed approval) would be a future contract change.

## 6. Exact approval values for candidate `872e393`

```
release_commit:          872e39334f3f93a78ed7e028a43bfcbc36f22b7f
release_subject_digest:  sha256:e2e99f3ea0807602058405b873ddb119193bfc4d8942a0b40ead87dd1fb0b616
approval subject:        [{"path": "final.release-subject/7.0.1",
                           "sha256": "e2e99f3ea0807602058405b873ddb119193bfc4d8942a0b40ead87dd1fb0b616"}]
subject_digest:          sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe
evidence_digest:         sha256:0ee91299c8c6cf760088403210aa01b76698704f25bb34247f0c60bc36b1cc62
controls_digest:         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest:        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version:          final.governance/1
project_id:              prj_final_repository_release
```

## 7. Owner operations (four separate invocations at a terminal)

```bash
COMMON="--version 7.0.1 \
  --release-commit 872e39334f3f93a78ed7e028a43bfcbc36f22b7f \
  --release-subject sha256:e2e99f3ea0807602058405b873ddb119193bfc4d8942a0b40ead87dd1fb0b616 \
  --evidence-digest sha256:0ee91299c8c6cf760088403210aa01b76698704f25bb34247f0c60bc36b1cc62 \
  --controls-digest sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5 \
  --checklist-digest sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43 \
  --out-dir docs/v7-implementation/release/approvals-v7.0.1"

python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.verification
python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.delivery
python3 skills/final/scripts/owner_approval.py $COMMON --class A2 --stage final.delivery
python3 skills/final/scripts/owner_approval.py $COMMON --class A7 --stage final.delivery
```

Each prompts for the exact confirmation phrase and writes exactly one record. Then:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest /tmp/opencode/p57-manifest.json --evidence /tmp/opencode/p57-evidence.json \
  --approvals docs/v7-implementation/release/approvals-v7.0.1 --root . \
  --commit 872e39334f3f93a78ed7e028a43bfcbc36f22b7f
# expected: "decision": "APPROVED", gate "passed"
```
