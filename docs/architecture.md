# Architecture

This page describes the repository as implemented. The normative behavior
for each stage lives in that stage's Skill; this page is orientation.

## Layers

- **Skills (user-facing).** Nine Skills: the parent `final` and one per stage
  (`final-discovery` … `final-delivery`). Each stage Skill has a `SKILL.md`
  with the stage's purpose, process, boundaries, and outputs, plus a
  deterministic helper script (where the stage has an artifact to validate)
  and, where useful, a references file.
- **Shared helpers.** Under `skills/final/scripts/engines/`: `code_review.py`
  (diff-aware bounded Python rule review), `semantic_map.py` (repository
  structure map), `artifact_identity.py` (canonical bounded hashing),
  `validate_findings.py` (finding schema), and `validate_skill_integrity.py`
  (skill layout checks). These are optional cross-checks; they never create
  any workflow state by themselves.
- **Stage helper scripts.** One per stage under `skills/final-<stage>/scripts/`,
  used to validate that stage's artifacts (baseline, record, report,
  manifest). Each has a `--self-test`.
- **Host adapters.** `hosts/` and `.opencode/` carry thin host-native
  registration (command files, managed blocks, skill exposure). They contain
  no capability logic and no authority.
- **Repository scripts.** `scripts/` holds repo hygiene and install tools:
  `check-branding.py`, `check-doc-links.py`, `check-public-identity.py`,
  `generate-host-surfaces.py`, `install-hosts.py`, `sync_version.py`,
  `validate-version-sync.py`, `version_carriers.py`.
- **Docs.** `docs/` is the product documentation; the root `README.md`
  summarizes it.

## Repository layout

```
skills/            nine skills: parent final + eight stages
hosts/            per-host registration notes (opencode, gemini, claude-code, cursor, codex)
plugin/           optional OpenCode registration plugin (private, unpublished)
scripts/          repo hygiene and install scripts
docs/            product documentation
assets/          logo variants
.opencode/       OpenCode repo-local registration (agent and commands)
```

Version carriers (for example `version.json`) are kept in sync by
`scripts/sync_version.py`; `scripts/validate-version-sync.py` verifies it.
