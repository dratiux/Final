# P45 Manifest Integrity

**Status: VERIFIED.** Manifest regenerated from the frozen release commit and every digest rechecked.

## 1. Generation facts

| Field | Value |
|---|---|
| Manifest builder | `scripts/build-delivery-manifest.py` |
| Source of file set | `git ls-files` filtered by the documented shipped prefixes and exclusions |
| Release commit evaluated | `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb` |
| Candidate commit from P44 | `f61e403092b1d31bae985eac1f222662026afdb9` |
| Final HEAD at audit | `9cfcd81…` (reports committed after evaluation are non-distributable) |

## 2. Artifact set

| Metric | P44 candidate | P45 |
|---|---|---|
| Artifact count | 266 | **266** |
| Added entries | — | **0** |
| Removed entries | — | **0** |
| Changed entries | — | **3**: `skills/final/scripts/governance.py`, `skills/final/scripts/release_evaluator.py`, `specs/final/release/1.release.md` |
| Manifest digest | `sha256:ef14682ae0c81d8c9f8cbc23e62f6d1c02f75ad4e042c0e0ed617501a5464976` | **`sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1`** |

The old digest is superseded. It must not be used for approval.

## 3. Verification checks

| Check | Result |
|---|---|
| `.opencode/` omission correction present | Yes (9 command files + agent are in the manifest) |
| Ignored local files excluded | Yes (`.agents/`, `.finalcode/`, `AGENTS.md`, `AI-CONTEXT.md`, `skills-lock.json`, `__pycache__/`, legacy `skills/finalcode/` + `skills/finalverify/` leftovers) |
| Internal reports excluded where intended | Yes (`docs/v7-implementation/`, `docs/p20/…`, `docs/p32-…`, `docs/internal/`, `archive/`, `benchmarks/`) |
| Required public documentation included | Yes (README, LICENSE, CHANGELOG, CONTRIBUTING, SECURITY, SUPPORT, SUPPORTED, `docs/**` public set) |
| Legal attribution preserved | Yes (`LICENSE` in the manifest, unchanged) |
| Every entry exists | Yes |
| Every digest matches actual bytes | **266/266 verified** |
| Duplicate entries | None |
| Unexpected entries | None |
| Path normalization | Deterministic (relative POSIX paths, sorted) |
| Builder reproducible | Yes — re-running produced the same set and digest on an unchanged tree |

## 4. Excluded local files (deliberately not part of the release)

Ignored/untracked material observed: `.agents/`, `.finalcode/`, `AGENTS.md`, `AI-CONTEXT.md`, `skills-lock.json`, `scripts/__pycache__/`, `skills/final/scripts/__pycache__/`, `skills/finalcode/` (ignored leftovers only), `skills/finalverify/` (ignored `__pycache__` only).

Rationale: these are local agent/runtime artifacts or stale local installs. They are excluded from the manifest and are not installed by any release mechanism. They were not deleted (owner authorization not implied). `AI-CONTEXT.md` and `skills-lock.json` still carry earlier identity locally; they are outside the release and are listed as an owner local-cleanup item.

## 5. Release subject digest

Recomputed with the repository's exact algorithm (`release_evaluator.release_subject_sha`: canonical JSON of release identity, sorted artifact path/digest pairs and version carriers):

```
sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1
```

Cross-check: the same value is recorded in the regenerated evidence (`manifest_digest`) and in the decision's `binding.release_subject_digest`. No value was copied from the previous report.
