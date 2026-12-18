# P54 Release Digest Reproducibility Specification

**Normative contract:** `specs/final/release/1.release.md` §13
(`final.release-identity/1`).
**Single implementation:** `skills/final/scripts/engines/artifact_identity.py`.

## 1. Definition summary

| Element | Rule |
|---|---|
| Authoritative tree | The Git tree of the release commit; artifact bytes are Git blobs, never checkout files |
| Path normalization | Repository-relative POSIX, no `./`, sorted by Unicode code point |
| Included | Tracked files selected by the manifest policy (skills, specs, hosts, plugin, scripts, assets, public docs, `.opencode/`, public root files) |
| Excluded | `archive/`, `benchmarks/`, `docs/internal/`, `docs/p20/`, `docs/p32/`, `docs/v7-implementation/`, ignored/untracked local files |
| Symlinks | Blob content = target path, hashed as bytes (none currently shipped) |
| Executable modes | Not part of identity v1 (documented limitation; mode-only committed change does not change the subject) |
| Binary files | Raw bytes |
| Blob read | `git cat-file blob :<path>`; file fallback only without Git |
| Ordering | Artifacts sorted by path; version carriers sorted by path |
| Manifest serialization | JSON `indent=2`, `sort_keys=True`, UTF-8, trailing newline |
| Hashing | SHA-256; display `sha256:<hex>` |
| Subject | Canonical `{release, artifacts[{path,sha256}], version_sync[{path,value}]}` |
| Subject digest | SHA-256 over canonical JSON (sorted keys, `(",", ":")`, UTF-8) |
| Cross-platform | Git bytes + POSIX paths + explicit sorting ⇒ identical on Linux/macOS/Windows with any `core.autocrlf` |

## 2. Determinism acceptance cases (actual outcomes)

| # | Case | Expected | Observed |
|---|---|---|---|
| 1 | Repeated generation | Same digest | Same (multiple rebuilds; two identical evidence runs) |
| 2 | Fresh checkout | Same digest | Pass (builder clone test) |
| 3 | CRLF checkout | Same digest | Pass (identity + builder tests) |
| 4 | Non-CRLF checkout | Same digest | Pass |
| 5 | Different working directories | Same digest | Pass (clone) |
| 6 | Different enumeration orders | Same digest | Pass (explicit sort; subject order test) |
| 7 | Dirty shipped file | Refused | Pass (builder refuses) |
| 8 | Added shipped file | Included after commit; refused when dirty | Pass (policy + dirty guard) |
| 9 | Removed shipped file | Removed from manifest; digest changes | Defined; exercised by `shipped_paths` policy and the P44 audit |
| 10 | Changed file mode | Identity unchanged (v1); refused if uncommitted and observable | Pass (`core.fileMode=false` here; committed mode change identity-stable) |
| 11 | Symlink change | Target bytes change the digest; unstaged change is not published | Pass (`artifact_identity` self-test) |
| 12 | Missing required artifact | Hash verification fails; release blocked | Pass (`release_evaluator` manifest check, mutated-manifest negative case) |

## 3. Versioning

`final.release-identity/1` is the current identity version. Any change to the algorithm (e.g. including file modes) requires a new version, a contract revision, and regeneration of all dependent evidence and approvals.
