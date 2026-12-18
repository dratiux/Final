# P51 Release Manifest Report

## 1. Manifest

| Field | Value |
|---|---|
| Builder | `scripts/build-delivery-manifest.py` |
| Artifact count | **266** |
| Release subject digest | **`sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1`** |
| Version carriers | 11/11 (`version.json`, `CHANGELOG.md`, 9 × `skills/*/SKILL.md`) |
| Reproducible | Yes: identical set and digest across repeated builds at the release commit and at current HEAD |

## 2. Inclusion checks

| Check | Result |
|---|---|
| Intended distributable set | `skills/`, `specs/`, `hosts/`, `plugin/`, `scripts/`, `assets/`, public `docs/`, `.opencode/`, and the public root files (`README`, `CHANGELOG`, `CONTRIBUTING`, `SECURITY`, `SUPPORT`, `SUPPORTED`, `CODE_OF_CONDUCT`, `LICENSE`, `version.json`) |
| Credentials or secrets | None (secret scan; one documented fake-credential evaluation fixture, justified) |
| Local state | Excluded (`AI-CONTEXT.md`, `skills-lock.json`, `.agents/`, `.finalcode/`, `AGENTS.md`, caches) |
| Temporary/test outputs | Excluded (all runs write to `/tmp/opencode/`)
| Internal reports that must stay private | Excluded (`docs/v7-implementation/`, `docs/p20/`, `docs/p32-…`, `docs/internal/`) |
| Untracked or ignored files required for a valid release | None: the shipped set is fully tracked at the release commit; the only untracked items now are internal reports and approval records |
| Required distributable file accidentally excluded | None found: the tracked-file diff against the manifest was audited in P44; internal/historical exclusions are explicit |
| Legal notices | `LICENSE` included and unchanged |

## 3. Hash verification

Every entry was recomputed from actual bytes: 266/266 match. Paths are relative POSIX, unique and sorted.

## 4. Note on later commits

The approvals and P46-P52 reports are internal (`docs/v7-implementation/`) and excluded. Their commits cannot change the manifest; this was confirmed by rebuilding the manifest after each report batch (same digest).
