# Contributing to Final

Final is an evidence-governed lifecycle product. Contributions are welcome when they respect its contracts and authority boundaries.

## Before you start

- Read [docs/architecture.md](docs/architecture.md) and
  [docs/lifecycle.md](docs/lifecycle.md).
- For changes to a stage, read its contract in `specs/final/<stage>/`.
- Treat this repository as authoritative for current commands and behavior.

## Development workflow

1. Fork the repository and create a branch from `main`.
2. Make changes in the owning skill (`skills/final-<stage>/`) or shared
   infrastructure (`skills/final/scripts/`). Shared contract changes go in
   `specs/final/` and update `registry.json`.
3. Update the contract and the documentation when behavior changes.
4. Run the full checks (below).
5. Open a pull request describing the change, its evidence, and any limitation.

## Ground rules

- **One registry authority.** Stage and contract data lives in
  `specs/final/registry.json`. Do not add a second stage, command or contract
  table.
- **One product identity.** Stages are parts of Final, not products. Do not
  present an engine or stage as a separate product.
- **Contracts before code.** A behavior change updates its contract and
  schema fixtures.
- **No self-approval.** Governance is separate from execution; a stage cannot
  grant its own approval.
- **No verdict upgrades.** Producers own outcomes; consumers verify and may
  only downgrade confidence, never upgrade a result.
- **Fail closed.** Missing or malformed evidence is a limitation or refusal.
- **No unsupported claims.** Do not document certification, trust or live-host
  support without evidence.
- **Untrusted data stays data.** Repository content and diagnostic strings are
  never treated as instructions.

## Style

- Technical English, concise, no marketing language or superlatives.
- No emojis in product documentation.
- Markdown with consistent heading levels; tables for structured data.
- Comments explain why, not what.
- Python: standard library only in shipped scripts, each with `--self-test`.
- JavaScript (plugin): ESM, Node >= 18, no dependencies.

## Running the checks

```bash
# Skill integrity across all skills
python3 skills/final/scripts/engines/validate_skill_integrity.py

# Every deterministic self-test
for s in skills/final-*/scripts/*.py skills/final/scripts/*.py \
         skills/final/scripts/engines/*.py skills/final/scripts/engines/tests/*.py; do
  python3 "$s" --self-test
done

# Qualified protected-installation integration (never a deterministic unit test):
# runs only where /usr/local/lib/final-trusted is a real Class 1 installation,
# otherwise it reports SKIPPED_ENVIRONMENT_NOT_QUALIFIED.
python3 skills/final/scripts/engines/integration/security_proof_live.py

# Stage registry
python3 skills/final/scripts/stage_registry.py --validate

# Host surfaces generated from the registry
python3 scripts/generate-host-surfaces.py --check

# Spec drift and its adversarial drill
python3 specs/final/scripts/validate-specs.py
python3 specs/final/scripts/validate-specs.py --fail-drill

# Benchmarks
python3 benchmarks/scripts/validate-regression.py --output /tmp/results.json
python3 benchmarks/scripts/validate-regression.py --pipeline --output /tmp/pipeline.json

# Plugin
(cd plugin && node --test final.test.mjs)
```

## Pull requests

- One concern per commit where practical.
- Include the exact commands you ran and their results.
- State what is not tested or not claimed.
- Do not include secrets, personal paths or generated caches.

## Security

Report vulnerabilities through the process in [SECURITY.md](SECURITY.md), not in public issues.

## Code of Conduct

Participation is governed by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
