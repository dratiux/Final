# P72 Release Candidate

**Target version: `v7.0.3`** (determined, not assumed).

## 1. Version determination

| Evidence | Value |
|---|---|
| Latest published release | `v7.0.1` |
| Previous tags | `v7.0.0`, `v6.2.1`, … |
| `v7.0.2` tag | **does not exist** (never published) |
| Current version metadata at entry | `7.0.2` (unreleased) |
| v7.0.2 candidate | `a9e2ccf…`, subject `sha256:4f36c126…`, frozen before branding and README changes |

**Decision: `v7.0.3`.** Reusing `7.0.2` for a different tree would collide with the frozen candidate's documented subject and evidence while never having been published; `7.0.3` keeps every record unambiguous. The v7.0.2 candidate is preserved as historical evidence and will never be tagged.

## 2. Candidate identity

```
candidate commit:       cb7aced1410fb0b4e8de515f7b77cadabf973cd9
artifacts:              262
release subject:        sha256:bd8332a1aa86de49a055a589b6413214f7c42ca2b492a099d3344d708d93a5f8
approval subject:       [{"path": "final.release-subject/7.0.3",
                         "sha256": "bd8332a1aa86de49a055a589b6413214f7c42ca2b492a099d3344d708d93a5f8"}]
subject digest:         sha256:0dd3946f47e235067bde0f7e38f8f0257ba688d2e3e021a7476b575897d16926
evidence digest:        sha256:100c4cf5119ff6d9984d330cb303d5e8352aa7d4f6717f0691e5f922a9b1b176
controls digest:        sha256:0b160ae61f49703afc045e096961a97624f4f9d9538a24e0441de831d2db2df5
checklist digest:       sha256:62968a3105a15cc182c282b97ef2ac82a0619a4a6a9fec4b9393cab8ead66f43
policy version:         final.governance/1
Delivery decision:      READY_FOR_OWNER_APPROVAL (gate refused)
```

## 3. Candidate contents

Consolidated `main` plus `version.json` 7.0.3, nine skill version carriers, the `[7.0.3]` CHANGELOG entry and `docs/releases/v7.0.3.md`. No v7.0.2 approval or binding was reused.

## 4. Validation

44/44 deterministic self-tests; plugin 14/14; integrity; stage registry; single-brand; identity; 72 links; version sync; release docs; host surfaces; spec drift; benchmarks; tiny-app pipeline; release-gate negative tests. Hosted CI: run `50443759687` on `cb7aced` (success) and post-merge `50443894655` (success).

## 5. Not a release

No tag or GitHub Release exists for v7.0.3.
