# Tool usage examples

These examples were checked against the current tool CLIs. Nothing here
modifies the Final repository; the map and review artifacts are written
to an explicit output path.

Every skill-helper command below resolves from `${CLAUDE_SKILL_DIR}`, the
directory containing the installed skill's `SKILL.md` (Claude Code sets it
automatically; outside Claude Code, set it to the absolute path of the
installed `final` skill, e.g. `~/.claude/skills/final`). No command depends
on the current working directory for finding its script.

## Semantic map

```bash
tmp=$(mktemp -d)
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" build --root . --output "$tmp/map.json"
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" validate --map "$tmp/map.json" --root .
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" impact --map "$tmp/map.json" --file "${CLAUDE_SKILL_DIR}/SKILL.md"
```

Expected: the map validates, and the impact query reports the files and
symbols affected by a change to that path. Only Python files are
analyzed; other languages are recorded as unsupported.

## Code review

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" review --root . \
  --base HEAD --working-tree --output "$tmp/review.json"
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" validate --artifact "$tmp/review.json" --root .
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" replay --artifact "$tmp/review.json" --root .
```

Expected: a review artifact is produced (outside the reviewed
repository), and validate/replay confirm its structure and identity.

## Skill integrity

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/validate_skill_integrity.py"
```

Expected: one result per skill (name/description frontmatter, Version
line, no broken or orphaned file references). Add a skill root to
check a single skill.

## Stage helper self-tests

```bash
for s in "$(dirname "${CLAUDE_SKILL_DIR}")"/final-*/scripts/*.py; do python3 "$s" --self-test; done
```

Expected: each stage helper self-test passes. This includes the stage
helpers (discovery, requirements, architecture, design, planning,
development, verification, delivery) and the discovery CLI.

## Engine self-tests

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/tests/test_code_review.py" --self-test
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/tests/test_semantic_map.py" --self-test
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/validate_skill_integrity.py" --self-test
```

Expected: the engine self-tests pass.

The remaining commands are repository-maintenance scripts shipped in the
Final source checkout (not installed as skills); run them from that
checkout's root.

## Dry-run an adapter installation

```bash
python3 scripts/install-hosts.py --host opencode
```

Expected: a planned artifact list; nothing is written without `--apply`.

## Repo hygiene checks

```bash
python3 scripts/check-branding.py
python3 scripts/check-doc-links.py
python3 scripts/check-public-identity.py
python3 scripts/validate-version-sync.py
```

Expected: all report OK (exit 0).
