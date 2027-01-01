# Changelog

All notable changes to Final are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.7.0] - 2027-01-01

Simplified release returning Final to its core identity: a focused,
language-agnostic eight-stage workflow Skill with a thin optional plugin.
Release notes: [v0.7.0](docs/releases/v0.7.0.md).

### Removed

- GitHub PR Review Action (`action/final-review/`,
  `.github/workflows/final-review.yml`, `.final.yml`).
- Custom AST / static-analysis engines and tests (`code_review.py`,
  `semantic_map.py`, `import_sarif.py`, `final_config.py`,
  `tests/test_code_review.py`, `tests/test_semantic_map.py`).
- Standalone CLI packaging (`pyproject.toml`) and external network test
  (`tests/readme_example.py`).
- Associated docs (`docs/code-review.md`, `docs/semantic-map.md`,
  `docs/final-review-action.md`).

### Changed

- Updated `README.md`, `skills/final/SKILL.md`,
  `skills/final-verification/SKILL.md`, `docs/`, `scripts/version_carriers.py`,
  `tests/install_smoke.py`, and `.github/workflows/ci.yml` to focus on the
  eight-stage workflow Skill across any language.

## [0.6.0] - 2027-01-01

### Added

- Five new Python security rules (`WU08-SEC-006`..`010`, `RULE_SET_VERSION = "2"`):
  dynamic SQL in `.execute()`, weak MD5/SHA-1 hashes, disabled TLS verification,
  `tempfile.mktemp()`, and unsafe stdlib XML parsing.
- Bounded, auditable inline suppressions (`# final: ignore <RULE_ID> [-- reason]`)
  with blanket-ignore rejection and `validate`/`replay` coverage.
- Optional SARIF 2.1.0 ingestion bridge (`import_sarif.py`, `final.sarif-import/1`)
  and `sarif_inputs` / `external_findings_count` in `action/final-review`.
- Optional `.final/state.json` session-resume helper (`workflow_state.py`, `final.state/1`).
- Standalone zero-dependency `pyproject.toml` (`final-cli`) exposing
  `final-review-cli`, `final-semantic-map`, `final-import-sarif`, and `final-state`,
  tracked by `version_carriers.py`.
- Worked examples (`docs/examples/tiny-project.md`, `docs/examples/standard-project.md`),
  sizing profiles, host-neutral `SKILL_DIR` guidance, `docs/live-host-testing.md`,
  `pull_request` vs `pull_request_target` security guidance, and README Mermaid/PR preview.

### Fixed

- Non-Python source classification (`semantic_map.py`, `ANALYZER_VERSION = "2"`)
  and generalized `NOT REVIEWED` contract across all unsupported source languages.
- `final_review.py`: dynamic `version.json` SARIF driver version, `upsert_comment()`
  pagination (`per_page=100` + `Link: rel="next"`), and explicit `strict_integrity`
  / `integrity_ok` gate.
- Hardened `WU08-SEC-001..005` and `WU08-ERR-001` (aliases, `SafeLoader`/`CSafeLoader`,
  placeholder secret filtering, `...` handlers).
- Host-neutral OpenCode/Gemini skill lookup paths and isolated non-gating
  `readme-example` CI job.

## [0.5.1] - 2026-12-31

Trust fixes to what a stranger reads: the README example now reproduces
exactly as documented, installs non-interactively in one line, and green
runs stay clean. Release notes: [v0.5.1](docs/releases/v0.5.1.md).

### Fixed

- README example digest: removed the hardcoded `sha256:` digest (it binds
  the Python parser version via the semantic-map digest, so it differed
  across Python versions and did not reproduce); the example now states
  the digest is printed and reproduced by `replay`. A new network test
  (`tests/readme_example.py --self-test`) runs the example block exactly
  as written against the public scratch repo and asserts the documented
  output, and fails if a hardcoded digest drifts back in.
- README example used a fixed output path, so a second paste failed with
  "output exists"; it now writes under a fresh `mktemp -d` directory, so
  the block can be pasted twice in a row.
- Installation documented the interactive `npx skills add` form only,
  which needs a TTY; the non-interactive `npx skills add dratiux/Final -y
  --agent '*'` form is now documented with the paths it writes
  (`./.agents/skills/<skill>/SKILL.md` plus host symlinks).
- The Final Review self-test's fork path printed a scary HTTP 403 warning
  on every green run; the skip line is now silent by default and appears
  only with `--verbose` / `FINAL_REVIEW_VERBOSE=1` (skip still asserted).
- Explained the Snyk Medium (W013) alert on skills.sh in the README: a
  low-confidence (0.10) heuristic on the documented, opt-in `plugin/` and
  `hosts/` integration text, not a finding in executed code.

## [0.5.0] - 2026-12-31

This release adds the three things a stranger needs to use Final in CI:
the GitHub Review Action, the `.final.yml` configuration file, and
skill-relative command paths — and fixes what blocked trusting or
installing it. Release notes: [v0.5.0](docs/releases/v0.5.0.md).

### Added

- **GitHub Review Action** (`action/final-review/`): runs the deterministic
  review on a pull request, posts one edited comment, emits an inline
  `::warning` annotation per finding, and writes SARIF 2.1.0
  (`final.sarif`) for the Security tab. This repository uses the local
  path `./action/final-review`; other repositories use the moving major
  tag `dratiux/Final/action/final-review@v1` (`v1` advances with each
  release; `v0.5.0` stays fixed).
- **`.final.yml` configuration** (`skills/final/scripts/engines/final_config.py`):
  per-repository `ignore` globs, per-rule on/off, `fail_on_severity`, and
  `max_findings`, documented in the README's Configuration section.
- **Skill-relative command paths**: documented commands resolve scripts via
  `${CLAUDE_SKILL_DIR}` (and sibling-skill relative paths), never the
  current working directory.

### Changed

- Default `fail_on_severity` raised from Critical to **High**: a High
  `eval()` finding now fails the check (deliberate; documented next to the
  setting in the README and the action page).
- Test directories and fixtures are excluded from review by default, and
  `except …: pass` inside a `tests/` path is Informational at most.
- Unsupported-language-only diffs (e.g. JavaScript) are **NOT REVIEWED**,
  never a clean pass: Python-only is stated at the top of the README, in
  the action description, and as the first line of the review comment.
- The action page (`docs/final-review-action.md`) documents install,
  inputs/outputs, tags, annotations, and SARIF.

### Fixed

- This repository's Final Review workflow used a remote tag predating the
  action folder and failed at "Set up job"; it now uses the local action.
- README example now runs against the real public
  `dratiux/final-review-scratch` repository (previously a 404).
- Corrected the v0.4.0 source SHA in this file to `8352414`, the commit
  tag `v0.4.0` points at.
- Removed `final_evidence/`, which contained stale paths and references
  to the then-missing scratch repository.

## [0.4.0] - 2026-12-25

Final is a practical AI Skill and optional plugin that guides projects
through a structured eight-stage lifecycle (Discovery → Requirements →
Architecture → Design → Planning → Development → Verification →
Delivery), from initial discovery to final delivery. The current product:
the nine Skills below, host command surfaces, the optional OpenCode
plugin, and the deterministic helper tools.
Release notes: [v0.4.0](docs/releases/v0.4.0.md); source tag `v0.4.0`
(`8352414`).

### Changed

- The nine Skills (the parent `final` plus the eight stages) are rewritten
  in plain natural language, with proportional stage outputs instead of
  ceremony. (`skills/final*/SKILL.md`)
- The parent Skill coordinates stage selection, one-stage-at-a-time
  execution, backward returns, and owner decision points; each stage stops
  and reports after producing its output. (`skills/final/SKILL.md`)
- Authentication and credentials are described explicitly: stages reuse
  the host's existing credentials (SSH agent/keys, git credential helpers,
  a CLI that is already logged in — for GitHub remotes, `gh auth login`
  plus `gh auth setup-git`, with the token in the OS keyring), report auth
  status honestly, and never store or echo secrets, re-prompt for an
  unchanged credential, or work around branch protection and required
  reviews. A session that cannot reach the keyring's D-Bus socket fills no
  credential; that limit is reported, not worked around.
  (`skills/final*/SKILL.md`, `docs/`)
- The README and documentation set are rebuilt around the eight-stage
  Skill, with host-specific evidence levels stated honestly: OpenCode has
  recorded live evidence; Claude Code, Cursor, Codex CLI, and Gemini CLI
  are structural/unit validated only, and Gemini CLI carries an upstream
  replacement risk note. (`README.md`, `docs/`)
- CI validates the actual Skill: skill integrity, script self-tests, host
  surface parity, branding, documentation links, public identity, version
  synchronization, and the plugin test suite. (`.github/workflows/ci.yml`)

### Added

- Host command surfaces for OpenCode, Claude Code, Cursor, Codex CLI, and
  Gemini CLI, generated by one script and checked for byte parity.
  (`scripts/generate-host-surfaces.py`, `hosts/`, `.opencode/`)
- An optional OpenCode plugin (independent version, not a product-version
  carrier) exposing `/final` and the eight stage commands. (`plugin/`)
- Deterministic helper tools per stage and shared engines (diff-aware code
  review, semantic map, artifact identity, findings validation, skill
  integrity validation), each with a `--self-test` entry point.
  (`skills/final/scripts/engines/`, `skills/final-*/scripts/`)

### Superseded by this release

The product form published in v0.3.0 and earlier versions is superseded
by the Skill-based product released here. Their release notes and history
remain preserved as the record of those published forms.

### Known limitations

- Deployment execution is not implemented and is always refused.
- Host support for Claude Code, Cursor, Codex CLI, and Gemini CLI is
  structural/unit validated only; no live session on those hosts is
  claimed.
- Keyring-backed GitHub credentials require D-Bus reachability; a session
  without it cannot authenticate and is reported as such.

## [0.3.0] - 2026-12-23

Owner-key operations, a hardened Git boundary, reconciled specifications
and enforced CI on `main`. Every claim below is attributable to the
surviving release notes [v0.3.0](docs/releases/v0.3.0.md) — the only
0.3.0 record in this repository. No `v0.3.0` git tag or source tree is
published here, so no source-file paths are asserted for this version.

### Recorded in `docs/releases/v0.3.0.md`

- **Owner-key rotation executor** (`key_operations.py` in that release):
  executes only an existing dual-signed `final.key-rotation/1` authorization
  bound to an explicit authority epoch, with recoverable transaction,
  proof-gated rollback, separate retirement evidence, and refused
  unsupported recovery (WU-13).
- **Git boundary hardening**: Git identity reads neutralize fsmonitor
  hooks, hook paths and clean filters (including `.git/info/attributes`,
  submodule recursion and racy index entries), with adversarial regression
  tests and bounded memory capture.
- **A6 reviewer-only decisions**: the authority validator refuses
  owner-shaped or non-reviewer A6 records; Verification accepts only the
  `reviewer-policy` authority source (owner decision O-02).
- **Specification reconciliation**: owner decisions O-01..O-04 keep
  `DESIGNED` as a design lifecycle status, make A6 reviewer-only, clarify
  the D-γ per-run layout as inactive while deferred, and retain registry
  H's RESOLVED record with corrected subordinate text.
- **CI enforcement**: branch protection on `main` requires the
  `Aggregate result` check, applies to administrators, and blocks force
  pushes and deletions; protected security integration runs only on a
  qualified installation.
- **Deterministic engines**: a reviewed test inventory (90 suites) and
  canonical artifacts across lifecycle, verification, semantic-map,
  code-review, host-conformance and specification-reconciliation engines.
- **Compatibility and limits**: no change to the Trust Anchor, owner
  policy, A7 process or `v0.2.0` release; no sandbox (engines run with
  the invoking user's privileges); unkeyed digests provide integrity, not
  authenticity; recovery for a compromised owner key remains blocked.

Release notes: [v0.3.0](docs/releases/v0.3.0.md).

## [0.1.0] – [0.2.0] (pre-Skill published forms) - 2026-12-19 – 2026-12-20

The published 0.1.0, 0.1.1 and 0.2.0 forms were superseded by v0.4.0.
This repository's Git history begins at `afb59f0` (the v0.4.0 Skill
product); no `v0.1.0`, `v0.1.1` or `v0.2.0` tags, source trees or
release-note files exist here. Detailed per-file claims for those versions
are therefore **not reproduced** rather than attributed to files that are
not in this repository. For the successor product and its release
evidence, see [v0.4.0](docs/releases/v0.4.0.md) and tag `v0.4.0`
(`8352414`); for the last pre-Skill release notes that are present, see
[v0.3.0](docs/releases/v0.3.0.md).

## Traceability

| Version | Evidence in this repository |
|---|---|
| `0.5.1` | tag `v0.5.1` (this release), moving major tag `v1`, `docs/releases/v0.5.1.md`, `tests/readme_example.py` |
| `0.5.0` | tag `v0.5.0` (`bf59cc2`), moving major tag `v1`, `docs/releases/v0.5.0.md`, `action/final-review/`, `.final.yml` |
| `0.4.0` | tag `v0.4.0` (`8352414`), `docs/releases/v0.4.0.md`, `skills/`, `.github/workflows/ci.yml` |
| `0.3.0` | `docs/releases/v0.3.0.md` (release notes only; no tag or source tree) |
| `0.1.0`–`0.2.0` | no tags, source trees, or release-note files in this repository |

There are no release-tag links for versions without tags; every link in
this file resolves within the repository.
