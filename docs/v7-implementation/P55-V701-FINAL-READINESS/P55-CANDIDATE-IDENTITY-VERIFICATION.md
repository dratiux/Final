# P55 Candidate Identity Verification

**Candidate:** `5f8382df31a2802192ca14e2f6545b91d9a366ba`

## 1. Single implementation

`grep -rn "cat-file.*blob" skills scripts` → only
`skills/final/scripts/engines/artifact_identity.py`.

Consumers verified to import it: `build-delivery-manifest.py`,
`release_evaluator.py`, `final-delivery/scripts/delivery_stage.py`,
`collect-release-evidence.py`.

## 2. Reproducibility on the actual candidate

| Environment | Artifact count | Release subject |
|---|---|---|
| Fresh Git worktree at `5f8382d` (LF checkout) | 269 | `sha256:9a3bc8df…556652` |
| Clone with `core.autocrlf=true` at `5f8382d` (CRLF checkout; confirmed CRLF files present) | 269 | `sha256:9a3bc8df…556652` |
| Repeated runs in the same tree | 269 | identical |

The LF and CRLF checkouts produce the **same** canonical identity.

## 3. Verified properties

| Property | Result |
|---|---|
| Artifact hashes against Git blob bytes | 269/269 (collector `T-MANIFEST`) |
| Path ordering | POSIX, sorted by code point |
| File modes | All shipped files regular; modes not part of identity v1 (documented) |
| Symlinks | None shipped; target-bytes semantics tested |
| Binary files | Raw bytes (tested) |
| Exclusions | Internal reports, archive, benchmarks, ignored locals absent |
| Dirty shipped tree | Refused (builder self-test and dirty guard) |
| Deterministic serialization | `sort_keys`, fixed separators, UTF-8 |

No mismatch was found. The algorithm was not changed to preserve any earlier digest.
