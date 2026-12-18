# P55 Canonical Manifest Results

**Candidate:** `5f8382df31a2802192ca14e2f6545b91d9a366ba`

| Field | Value |
|---|---|
| Artifact count | **269** |
| Release subject digest | **`sha256:9a3bc8dfaa491541766f05ae2629da31804efc84d6354f020c7cfd7586556652`** |
| Version carriers | 11/11 at `7.0.1` |
| Artifact hash verification | 269/269 against Git blob bytes |
| Identity implementation | `skills/final/scripts/engines/artifact_identity.py` (only implementation) |
| LF worktree digest | `9a3bc8df…` |
| CRLF clone digest | `9a3bc8df…` (identical) |
| Repeated-run digest | identical |

## Supersession

| Value | Status |
|---|---|
| P54 candidate `4a0890b`, subject `sha256:36600b4a…`, approval subject `sha256:0a8e5adf…`, evidence `sha256:5b30ecc8…` | **SUPERSEDED** by the P55 worktree fix |
| P55 candidate `5f8382d`, subject `sha256:9a3bc8df…`, approval subject `sha256:4e4eaa65…`, evidence `sha256:ec168473…` | Current |

Reason: the fresh-worktree execution exposed the `.git`-file defect; the correction changed a shipped file, which necessarily changes the manifest. The P54 digest was not adjusted by hand.

## Exclusions

Internal reports (`docs/v7-implementation/`), the P32 blueprint, P20 records, `docs/internal/`, `archive/`, `benchmarks/` and all ignored local files are excluded. The shipped tracked-file diff was audited.
