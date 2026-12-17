# Contributing to FinalCode

## Development Workflow

1. Fork the repository and create a feature branch from `main`
2. Make changes in the capability you are changing (`skills/<capability>/`); shared-contract changes go in `specs/final/` (see `specs/final/README.md`)
3. Verify the skill structure is valid
4. Open a pull request with a clear description of the change

### File Structure

```
skills/finalcode/
├── SKILL.md                     # Main skill specification (router)
├── core/                        # Core engine layer (full set in SKILL.md Docs Index)
│   ├── decision-engine.md
│   ├── policy-engine.md
│   ├── rule-registry.md
│   ├── report-engine.md
│   └── certification-engine.md
├── plugins/                     # Plugin layer
│   ├── sdk.md
│   ├── profiles.md
│   └── marketplace.md
├── references/                  # Reference documentation (full set in SKILL.md Docs Index)
├── rules/                       # Machine-readable rule registry (CI-locked to benchmarks/)
│   └── rule-registry.json
├── scripts/                     # Deterministic stdlib-only Python helpers, each with --self-test
└── evals/                       # Trial fixtures, run log store, results
```

## Coding Standards

### Source Files

- Use Markdown with consistent heading levels
- Use tables for structured data
- Use code blocks for commands and configuration examples
- Keep lines under 120 characters where practical

### Terminology

Use consistent terms throughout all documentation:

| Use | Do Not Use |
|-----|------------|
| FinalCode | Final Gate |
| Skills ecosystem | OpenCode-only |
| Inspect, Repair, Refactor, Certify | Inspect Mode, Repair Mode, etc. (use bare names) |
| Policy Engine | Engineering Policy Engine |
| Plugin SDK | plugin SDK |
| Explainability Engine | Explainability |

### Writing Style

- Write in technical English
- Prefer concise explanations over long feature lists
- Do not use marketing language or superlatives
- Do not use emojis
- Do not use artificial verbosity
- Every paragraph must provide actionable information

## Documentation Standards

- Each document must have a unique responsibility
- Avoid duplicating explanations across files
- Link to other documents instead of repeating content
- Reference specific files when linking: `[skills/finalcode/references/gates.md](skills/finalcode/references/gates.md)` not "the gates documentation"
- Update the changelog when adding or changing features

## Local Verification

Run all of these deterministic checks before opening a pull request. CI runs the same checks on every push and PR:

```bash
python3 skills/finalcode/scripts/validate_skill_integrity.py
for script in skills/*/scripts/*.py; do python3 "$script" --self-test; done
python3 benchmarks/scripts/validate-regression.py --output <temp-results.json>
python3 specs/final/scripts/validate-specs.py
python3 specs/final/scripts/validate-specs.py --fail-drill
```

All three must exit 0. The first also exits 0 with informational outdated-version warnings; broken references or orphaned documents fail the run.

## Pull Request Expectations

Before submitting a pull request:

1. **Verify skill structure** -- ensure all files are in the changed capability's `skills/<capability>/` directory (and `specs/final/` for shared contracts) with correct layout
2. **Check cross-references** -- ensure all file links point to existing files
3. **Verify terminology** -- use the correct terms from the table above
4. **Update CHANGELOG.md** -- add a section for your change under the appropriate version
5. **Keep PRs focused** -- one logical change per pull request

### PR Description

Include:

- What changed and why
- Which files were modified
- Whether behavior changed or only documentation
- Whether backward compatibility is maintained

## Releasing

Releases are cut from `main` only, after all checks pass. The FinalCode-era process dates to v3.2.0; ecosystem releases (v6.0.0+) follow the product scheme below.

1. **Version declaration (one commit on `main`)** — for an ecosystem product release (`Final vX.Y.Z`), declare the version in a `## [X.Y.Z] - YYYY-MM-DD` section in `CHANGELOG.md` (Keep a Changelog format) and in `RELEASE.md`; capability, contract, and schema versions change only under their own rules (for a FinalCode-only release, bump `skills/finalcode/SKILL.md`, the `version` field in `skills/finalcode/rules/rule-registry.json`, `skills/finalcode/core/rule-registry.md`, and `skills/finalcode/references/architecture.md` as before).
2. **Tag** — `vX.Y.Z` (semver, lowercase `v`, no suffixes), created as part of the release step below, targeting the release commit.
3. **Release title** — `Final vX.Y.Z` for ecosystem releases (v6.0.0 used the bare title; append ` — <theme>` only when the theme is stated in that version's CHANGELOG headline — never invented). Pre-6.0 releases used `FinalCode vX.Y.Z — <theme>`.
4. **Release notes** — mirror the CHANGELOG section structure (Added / Changed / Fixed / Removed) and end with a `## Verification` section listing the pre-release check results (`validate_skill_integrity.py`, all `--self-test` runs, `validate-regression.py`).

Create the tag and release together, so the tag exists at the moment the release is published:

```bash
gh release create vX.Y.Z --target main --title "Final vX.Y.Z" --notes-file <notes.md>
```

### Release anti-patterns (do not do these)

- **Never rename or delete a published tag.** Tags are referenced by commits, releases, and external links; renaming breaks all of them. If the release *title* is wrong, fix the title only: `gh release edit vX.Y.Z --title "..."`.
- **Never cut a release before the version-bump commit is on `main`** — the tag must point at a commit whose SKILL.md, registry, and CHANGELOG already agree on the version.
- **Never omit the product prefix** (`Final` for ecosystem releases; `FinalCode` for pre-6.0 releases — both were missing in pre-5.3.1 releases and had to be repaired in place).

## Review Checklist

When reviewing a pull request:

- [ ] Changes are scoped to the intended capability (`skills/<capability>/`) and, for shared contracts, `specs/final/`
- [ ] Skill structure is valid
- [ ] No broken cross-references between documents
- [ ] Terminology is consistent
- [ ] No marketing language or filler text
- [ ] No duplicated content across files
- [ ] CHANGELOG.md updated
- [ ] Backward compatibility maintained

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md).

## Questions

Open a [GitHub Discussion](https://github.com/dratiux/Final/discussions) or contact dratiux@gmail.com.
