# Tool usage examples

These examples were checked against the current helper CLIs. Nothing here
modifies the Final repository.

Every skill-helper command below resolves from `${CLAUDE_SKILL_DIR}`, the
directory containing the installed skill's `SKILL.md` (Claude Code sets it
automatically; outside Claude Code, set it to the absolute path of the
installed `final` skill, e.g. `~/.claude/skills/final`). No command depends
on the current working directory for finding its script.

## Skill integrity

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/validate_skill_integrity.py"
```

Expected: one result per skill (name/description frontmatter, Version
line, no broken or orphaned file references). Add a skill root to
check a single skill.

## Workflow state helper (optional)

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/workflow_state.py" --self-test
```

Expected: self-test passes (init, stage update, no auto-advance, backward
revisit, owner decisions, secret guard, hash drift, schema check).

## Stage helper self-tests

```bash
for s in "$(dirname "${CLAUDE_SKILL_DIR}")"/final-*/scripts/*.py; do python3 "$s" --self-test; done
```

Expected: each stage helper self-test passes. This includes the stage
helpers (discovery, requirements, architecture, design, planning,
development, verification, delivery) and the discovery CLI.

## Shared helper self-tests

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/artifact_identity.py" --self-test
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/validate_findings.py" --self-test
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/validate_skill_integrity.py" --self-test
```

Expected: the shared helper self-tests pass.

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
