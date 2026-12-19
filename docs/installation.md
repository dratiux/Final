# Installation

## Requirements

| Requirement | Minimum | Needed for |
|---|---|---|
| Python | 3.9 (standard library only) | All deterministic scripts |
| Node.js | 18 | Optional OpenCode plugin and skills CLI |
| npm | 9 | Installing through the skills CLI |

Final works with any Skills-compatible AI coding agent. Host support and its
verified limits are in [hosts.md](hosts.md).

## Install with the skills CLI

```bash
npx skills add dratiux/Final          # project scope by default
npx skills add dratiux/Final -g       # global (all projects)
npx skills add dratiux/Final -y       # non-interactive
npx skills add dratiux/Final --list   # list without installing
```

Update and list:

```bash
npx skills update
npx skills list
```

Then restart your agent and run `/final`.

The installed `final` skill is self-contained: it ships its stage registry
under `references/stage-registry.json`, so the workflow and stage tools work
from any project directory without a repository checkout. A repository
checkout is used automatically when one is present; `--repo DIR` (or
`$FINAL_STAGE_REGISTRY`) selects one explicitly.

## Manual installation

1. Clone this repository or download an archive.
2. Copy the skill directories you need (`skills/final/` and `skills/final-<stage>/`) into a Skills directory your agent scans, keeping the `<skill-id>/SKILL.md` form.
3. Restart or reload the agent and confirm discovery.

OpenCode discovery paths (per its documentation): global
`~/.config/opencode/skills/`, project `.opencode/skills/`, plus compatibility
sources `~/.claude/skills/`, `~/.agents/skills/`, `.claude/skills/` and
`.agents/skills/`.

## Multi-host installer

```bash
python3 scripts/install-hosts.py --host opencode --host claude-code --host cursor --host codex --host gemini
python3 scripts/install-hosts.py --host opencode --apply        # write
python3 scripts/install-hosts.py --uninstall --apply            # remove owned files
python3 scripts/install-hosts.py --verify                       # check integrity
```

Dry-run is the default. The installer writes only journal-owned files, aborts
on conflicts before any write, preserves user content outside managed blocks,
and rolls back a failed run.

## OpenCode registration

Repo-local files are the verified path:

- `.opencode/agent/final.md` registers the `final` agent.
- `.opencode/commands/*.md` register `/final` and the eight stage commands.
- The optional plugin in `plugin/` registers the same surface when those files
  are absent. It is private/unpublished and never required.

Check with:

```bash
opencode debug agents
```

## First run

```
/final Build me a small task tracker with accounts and a REST API
```

or, if you already know what you want at a later stage:

```
/final-architecture Review the proposed event-driven design
```

## Troubleshooting

- Skill not discovered: restart the agent; confirm the skills directory and the `<skill-id>/SKILL.md` layout.
- Command missing: your host may not support command files (see [hosts.md](hosts.md)); invoke the skill instead.
- Python errors: confirm `python3 --version` is 3.9+.
- State problems: `python3 skills/final/scripts/project_state.py --state-dir DIR validate --chain`.
