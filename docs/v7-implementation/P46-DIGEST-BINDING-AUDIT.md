# P46 Digest Binding Audit

**Status: VERIFIED.** Both reported digests were reproduced from the canonical implementation and their roles are fully explained.

## 1. The two digests

| Digest | Value | What it is |
|---|---|---|
| Release subject digest | `sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1` | SHA-256 of the canonical release subject |
| Approval `subject_digest` | `sha256:c3eb25e6df411c15393ed796c62b460608e37300d92b0f6f4d8e38ac6a930fbb` | `subject_digest()` of the approval subject list, which references the release subject |

They are **not** supposed to be identical. The second is derived from the first.

## 2. Canonical release subject

`release_evaluator.release_subject(manifest)` = canonical JSON (`sort_keys`, compact separators, UTF-8) of:

```json
{"release":  {"product": "Final", "version": "7.0.0", "tag": "v7.0.0"},
 "artifacts": [{"path": "...", "sha256": "<64 hex>"}] sorted by path,   // 266 entries
 "version_sync": [{"path": "...", "value": "7.0.0"}]}                  // 11 carriers
```

- Algorithm: `sha256` over that canonical byte string.
- `release_subject_sha()` returns 64 hex; `release_subject_digest()` returns it with the `sha256:` prefix.
- It is independent of evidence, approvals and checklist, which is why binding approvals to it has no circular dependency.
- Reproduced: `e69464e7…80688df1`.

## 3. Approval subject

`release_evaluator.approval_subject(manifest)`:

```json
[{"path": "final.release-subject/7.0.0",
  "sha256": "e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1"}]
```

`project_state.subject_digest(subject)` sorts entries by `(path, sha256)` and hashes their canonical JSON with SHA-256:

- Result: `sha256:c3eb25e6…c6a930fbb`.
- Every `final.approval/1` record must carry this exact `subject_digest` (plus the release commit, evidence, controls and checklist digests).

## 4. What each consumer compares

| Consumer | Compares |
|---|---|
| `governance.delivery_gate` | approval `subject_digest` vs digest of the delivery subject passed by the caller (`c3eb25e6…` in the release context) |
| `release_evaluator` | approval `subject_digest` vs `c3eb25e6…`, **and** `release_commit` vs evidence commit, `evidence_digest`, `controls_digest`, `checklist_digest`, `policy_version` |
| Manifest/artifact verification | each artifact path + SHA-256 against actual bytes; release subject digest against the evidence's `manifest_digest` |

Current binding values (release commit `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`):

```
release_subject_digest  sha256:e69464e7…80688df1
approval subject_digest sha256:c3eb25e6…c6a930fbb
evidence_digest         sha256:915e3dffcbf717d71b856bc214346d69a9ffca6cb1307a0c666a90aec06c7d93
controls_digest         sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist_digest        sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy_version          final.governance/1
```

## 5. Binding consistency

Commit, evidence set, controls, checklist, release subject and policy are all bound:
- commit: `release_commit` field, checked against the evidence commit and (with `--root`) ancestor-of-HEAD;
- evidence: semantic digest over manifest digest, status, per-check results and per-control results (stable across re-runs);
- controls and checklist: their own digests;
- subject: the approval subject digest above;
- policy: `final.governance/1`.

Any mismatch or missing field marks the approval `invalid` and the decision cannot be `APPROVED`.

## 6. Regression coverage (`release_evaluator.py --self-test`, passing)

| Case | Expected | Covered |
|---|---|---|
| Missing digest fields | blocked | yes (`evidence_digest` removed → `BLOCKED`) |
| Incorrect commit binding | blocked | yes (`release_commit` mismatch → `BLOCKED`) |
| Incorrect evidence digest | blocked | yes |
| Incorrect controls digest | blocked | yes |
| Incorrect checklist digest | blocked | yes |
| Incorrect policy version | blocked | yes (governance self-test + evaluator validation) |
| Superseded subject | blocked | yes (stale subject case) |
| Mixed evidence from different subjects | blocked | yes (evidence `manifest_digest` mismatch) |
| Replay against a different subject | blocked | yes (governance replay tests + subject mismatch) |
| Bound artifact mutated after approval | blocked | yes (stale approval after artifact modification) |

Every invalid or incomplete case fails closed.
