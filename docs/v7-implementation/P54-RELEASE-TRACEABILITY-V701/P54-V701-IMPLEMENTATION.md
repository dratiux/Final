# P54 v7.0.1 Implementation

**Candidate release commit:** `4a0890ba61a186269200359441efb72877476eb9`
**Version:** `7.0.1` (`version.json`), 11/11 carriers synchronized.

## 1. Justification

Patch release per Semantic Versioning: backward-compatible security-diagnostics correction (scanner discovery), hermetic test correction, CI architecture correction, and reproducible release identity. No feature or architecture change.

## 2. Changes since the P53 branch base (`89ff6bd..4a0890b`, 22 files)

| Area | Files |
|---|---|
| Version authority | `version.json` |
| Version carriers | 9 × `skills/*/SKILL.md` |
| Changelog / notes | `CHANGELOG.md`, `docs/releases/v7.0.1.md` |
| Public docs | `docs/verification.md` (test categories), `docs/architecture.md` (release identity) |
| Canonical identity | `skills/final/scripts/engines/artifact_identity.py` (new), `skills/final/references/engines.md` |
| Release tooling | `scripts/build-delivery-manifest.py`, `scripts/collect-release-evidence.py`, `skills/final/scripts/release_evaluator.py`, `skills/final-delivery/scripts/delivery_stage.py` |
| Contract | `specs/final/release/1.release.md` §13 |
| CI | `.github/workflows/ci.yml` |

## 3. Design decisions

- One authoritative identity implementation; all release tools import it (no drifting copies).
- Identity v1 = committed blob bytes + sorted POSIX paths + SHA-256 subject over release/artifacts/version carriers.
- Modes are a documented v1 limitation (all v7.0.0 files were regular `100644`; a committed mode-only change does not alter the subject).
- The deterministic security test never consults the host installation; a guard enforces it.
- Qualified integration is separated and reports a skip honestly.

## 4. Public documentation

- CHANGELOG begins with `[7.0.1] - Unreleased` above the preserved `[7.0.0]` entry (the historical entry was not modified).
- Release notes: `docs/releases/v7.0.1.md`.
- No fabricated release date.
- The historical v7.0.0 release notes were not altered.

## 5. Migration notes

None required for users: no command, contract or artifact format changes. Existing Project State and artifacts remain valid.
