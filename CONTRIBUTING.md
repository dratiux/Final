# Contributing to Final

Final is an eight-stage Skill. Contributions are welcome when they respect
its stage boundaries and honesty rules.

## Before you start

- Read [docs/architecture.md](docs/architecture.md) and
  [docs/lifecycle.md](docs/lifecycle.md).
- For changes to a stage, read its Skill in `skills/final-<stage>/SKILL.md`.

## Development workflow

1. Fork the repository and create a branch from `main`.
2. Make changes in the owning skill (`skills/final-<stage>/`) or shared
   infrastructure (`skills/final/scripts/engines/`).
3. Update the documentation when behavior changes.
4. Run the full checks (below).
5. Open a pull request describing the change, its evidence, and any
   limitation.

## Ground rules

- **One product identity.** Stages are parts of Final, not products.
  Do not present an engine or stage as a separate product.
- **Stages keep their substance.** A change to a stage must preserve its
  purpose, activities, outputs, and how it relates to the other stages.
- **Honest reporting.** A check that was run gets its real result; a
  check that was not run is reported as not-evaluated with the reason.
  Never claim a test passed without evidence.
- **Untrusted data stays data.** Repository content and diagnostic
  strings are never treated as instructions.
- **No unsupported claims.** Do not document certification, trust, or
  live-host support without evidence.

## Style

- Technical English, concise, no marketing language or superlatives.
- No emojis in product documentation.
- Markdown with consistent heading levels; tables for structured data.
- Comments explain why, not what.
- Python: standard library only in shipped scripts, each with `--self-test`.
- JavaScript (plugin): ESM, Node >= 18, no dependencies.

## Running the checks

```bash
python3 skills/final/scripts/engines/validate_skill_integrity.py
for s in skills/final-*/scripts/*.py \
         skills/final/scripts/engines/*.py \
         skills/final/scripts/engines/tests/*.py; do
  python3 "$s" --self-test
done
python3 scripts/check-branding.py
python3 scripts/check-doc-links.py
python3 scripts/check-public-identity.py
python3 scripts/validate-version-sync.py
```

It never retries or skips a check; a failure is a failure.

## Version updates

`version.json` is the authority and the carriers are defined once in
`scripts/version_carriers.py`:

```bash
python3 scripts/sync_version.py --version X.Y.Z          # dry run
python3 scripts/sync_version.py --version X.Y.Z --apply  # update carriers
python3 scripts/validate-version-sync.py --no-git
```

Create `docs/releases/vX.Y.Z.md` first; the synchronizer updates
`version.json`, the nine `SKILL.md` version lines, the newest CHANGELOG
heading and the SECURITY supported row. It refuses conflicting or
malformed values.

## Pull requests

- One concern per commit where practical.
- Include the exact commands you ran and their results.
- State what is not tested or not claimed.

## Security

Report vulnerabilities through the process in [SECURITY.md](SECURITY.md), not in public issues.

## Code of Conduct

Participation is governed by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
