# P61 Remediation Report

All remediations are on `maintenance/p61-post-release-audit`. They do not alter any published release, tag or history.

## Remediated findings

### F-01 · P3 · Eval fixture layout (commit `9e5d717`)

- Problem: the P40 migration flattened `evals/fixtures/tiny-app/{app.py,config.py,README.md}` into `fixtures-tiny-app*` files, so `app.py`'s `import config` no longer resolved. The fixture is not executed by shipped code, but it was internally incoherent.
- Change: restored `skills/final-verification/evals/fixtures/tiny-app/{app.py,config.py,README.md}` with `git mv` (contents unchanged).
- Verification: the import target exists again; no test regressions.

### F-02 · P3 · CI token permissions (commit `9e5d717`)

- Problem: `.github/workflows/ci.yml` had no `permissions` block, so the job token used the repository default.
- Change: added top-level `permissions: contents: read`.
- Verification: YAML parses; jobs need only read access (checkout, tests).

### F-03 · P2 · Changelog dates (commit `9e5d717`)

- Problem: `## [7.0.1] - Unreleased` and `## [7.0.0] - Unreleased` remained after both versions were published.
- Change: both headings now carry the recorded publication date `2026-12-18` (GitHub `publishedAt`: 17:04Z for v7.0.0, 23:50Z for v7.0.1). No fabricated date.
- Verification: version-sync validator still passes; no historical release body was altered.

### F-04 · P2 · Owner-policy portability (commit `9e5d717`)

- Problem: `owner_approval.py` read a shipped policy hard-coded to one local user, so other owners could not use the interface without editing a release artifact.
- Change: resolution precedence `--policy` > `$FINAL_OWNER_POLICY` > `~/.config/final/owner-policy.json` > shipped default; new `--policy` argument; regression assertions.
- Verification: `owner_approval.py --self-test` passes; in this session `--check-environment` still exits 3 (no TTY), preserving the owner boundary.

### F-14 · P1 · Three stage skills uninstallable (commit `b2e809a`)

- Problem: `skills/final-{planning,development,delivery}/SKILL.md` had unquoted `": "` in the YAML `description`, so the skills CLI skipped them. `npx skills add dratiux/Final --list` reported *Found 6 skills* with explicit YAML parse errors. Three of the eight official stages could not be installed.
- Change: every `description` in the nine `SKILL.md` files is now a quoted YAML scalar (values unchanged).
- Verification:
  - All nine frontmatters parse with a YAML parser (name + description present).
  - `npx skills add . --list` → **Found 9 skills**: `final`, `final-discovery`, `final-requirements`, `final-architecture`, `final-design`, `final-planning`, `final-development`, `final-verification`, `final-delivery`.
  - The integrity validator now rejects unquoted colon-space values and name/directory mismatches.

### F-15 · P3 · Flaky Unicode self-test (commit `b2e809a`)

- Problem: ecosystem detection scanned every sibling of the fixture's parent, so unrelated `/tmp` skill trees leaked into the Unicode scan and could fail the test depending on the machine.
- Change: an ecosystem is recognized only when the package lives in a directory actually named `skills`; otherwise it is standalone.
- Verification: `validate_skill_integrity.py --self-test` passes repeatedly; repository run passes.

## Open findings (not remediated)

| ID | Severity | Reason |
|---|---|---|
| F-05 | P2 | Automated release-gate enforcement needs a new protected-environment workflow; it is a separate governed change affecting release automation. Recommendation recorded. |
| F-06 | P3 | Action SHA pinning requires verified upstream commit SHAs; no blind change was made. |
| F-07 | INFO | Upstream Node-runtime deprecation annotations. |
| F-16 | P2 | skills.sh catalog cleanup requires platform/owner action (`P61-SKILLS-SH-CATALOG.md`). |

## Regression evidence after remediation

- 42/42 deterministic self-tests pass.
- Skill integrity: 0 errors across 9 skills (frontmatter, references, orphans, Unicode).
- Plugin 14/14; installer suite; benchmarks and tiny-app pipeline; spec drift 25/25; identity, branding, links (65) and version sync validators pass.
- Maintenance-branch release subject (informational): `sha256:4f8db8a4…` (recomputed after `b2e809a`; reports are excluded from the subject).
