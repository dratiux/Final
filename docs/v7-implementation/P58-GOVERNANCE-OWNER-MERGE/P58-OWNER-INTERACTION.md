# P58 Owner Interaction

## 1. Can the interface run here?

No. This agent shell has no controlling terminal:

```
$ tty
not a tty
$ python3 skills/final/scripts/owner_approval.py --check-environment
{"terminal": false, "local_user": "dratiux", "policy": "dratiux",
 "owner_matches": true, "ready": false,
 "missing": ["interactive terminal (owner must run this at a TTY)"]}
# exit 3
```

## 2. What was not done (prohibited)

No pseudo-TTY automation, no `expect`, no injected confirmation strings, no manual approval JSON, no modification of the confirmation checks, no reuse of v7.0.0 approvals.

## 3. Genuine owner path (direct and usable)

The owner must run these at a real terminal in `/mnt/nubiria/Projects/Final/08_Code`. Each invocation prompts for one phrase.

```bash
COMMON="--version 7.0.1 \
  --release-commit 872e39334f3f93a78ed7e028a43bfcbc36f22b7f \
  --release-subject sha256:e2e99f3ea0807602058405b873ddb119193bfc4d8942a0b40ead87dd1fb0b616 \
  --evidence-digest sha256:0ee91299c8c6cf760088403210aa01b76698704f25bb34247f0c60bc36b1cc62 \
  --controls-digest sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5 \
  --checklist-digest sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43 \
  --out-dir docs/v7-implementation/release/approvals-v7.0.1"

python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.verification --approval-id APR-V701-A1-VERIFICATION
python3 skills/final/scripts/owner_approval.py $COMMON --class A1 --stage final.delivery     --approval-id APR-V701-A1-DELIVERY
python3 skills/final/scripts/owner_approval.py $COMMON --class A2 --stage final.delivery     --approval-id APR-V701-A2-DELIVERY
python3 skills/final/scripts/owner_approval.py $COMMON --class A7 --stage final.delivery     --approval-id APR-V701-A7-DELIVERY
```

At each prompt type exactly (case, spacing and `sha256:` prefix matter):

| Approval | Exact phrase |
|---|---|
| A1 `final.verification` | `APPROVE A1 sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe` |
| A1 `final.delivery` | `APPROVE A1 sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe` |
| A2 `final.delivery` | `APPROVE A2 sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe` |
| A7 `final.delivery` | `APPROVE A7 sha256:50fd79733c7892fd62f30f70cae73b6b6f9c40a192792dfce7675feea3d64ebe` |

Then validate:

```bash
python3 skills/final/scripts/release_evaluator.py \
  --manifest /tmp/opencode/p57-manifest.json --evidence /tmp/opencode/p57-evidence.json \
  --approvals docs/v7-implementation/release/approvals-v7.0.1 --root . \
  --commit 872e39334f3f93a78ed7e028a43bfcbc36f22b7f
# expected: "decision": "APPROVED", gate "passed"
```

## 4. After approval

Merge PR #2 through normal governance, then stop: tagging and publishing are outside this phase.
