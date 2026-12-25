# Final host adapters

Thin adapters expose the shared Final skills to host runtimes. They contain
no verdict, approval, or scoring logic: all decisions remain in
`skills/*/SKILL.md` files. Adapters only link or
copy skill trees and install host-native pointer/command/managed-block files.

## Installer

```
python3 scripts/install-hosts.py --host <host> [--host <host> ...] \
    [--scope project|global] [--target DIR] [--repo DIR]
python3 scripts/install-hosts.py --uninstall [--target DIR] [--apply]
python3 scripts/install-hosts.py --verify [--target DIR]
```

- **Dry-run by default**: without `--apply`, a plan is printed and nothing is
  written (not even the journal).
- **Conflicts abort before any write** (exit 2): differing user-owned files,
  retargeted symlinks, user-modified journal-owned files, duplicate or
  malformed managed-block markers.
- **Journal**: `<root>/.final-host-install.json` records owned artifacts.
  Mid-install failure rolls back this run's creations and restores modified
  files. Uninstall removes only journal-owned artifacts and restores
  pre-install managed-block bytes; user content outside managed blocks is
  preserved byte-for-byte.
- **Idempotent**: re-running with identical inputs is a no-op.

Exit codes: 0 ok · 1 verify mismatch / rolled-back apply failure · 2 conflict
or usage error (no writes).

## Hosts

| Host | Project scope | Global scope | Validation |
|---|---|---|---|
| OpenCode | `.opencode/agent/final.md`, `.opencode/commands/*.md`, `.opencode/skills/<cap>` symlinks | `~/.config/opencode/{agents,commands,skills}` | Agent discovery **live-verified** (v2.5.1); plugin `setup(app)` entrypoint verified in P31; command discovery structural |
| Claude Code | `.claude/skills/<cap>` symlinks (invoked as `/<cap>`) | `~/.claude/skills/<cap>` symlinks | Structural/unit only (binary present, no live session claimed) |
| Cursor | `.cursor/rules/final-<cap>.mdc` pointers + root `AGENTS.md` managed block | `~/.cursor/rules/final-<cap>.mdc` | Structural/unit only (no Cursor runtime installed) |
| Codex CLI | Root `AGENTS.md` managed block | `~/.codex/AGENTS.md` managed block | Structural/unit only (binary present, no live session claimed) |
| Gemini CLI | `GEMINI.md` managed block, `.gemini/skills/<cap>` symlinks, `.gemini/commands/*.toml` | `~/.gemini/GEMINI.md` block, `~/.gemini/skills`, `~/.gemini/commands` | Structural/unit only (no Gemini runtime installed; upstream replaced by Antigravity — lifecycle risk R-9) |

Tool usage examples: `docs/host-examples.md`.

## Host validation matrix

| Status | Meaning | Hosts |
|---|---|---|
| Live-tested | Actually executed in the host runtime | OpenCode (agent discovery only) |
| Structurally validated | Files, mirrors, installer and unit tests | OpenCode, Claude Code, Cursor, Codex CLI, Gemini CLI |
| Unit-tested | Plugin mocks and engine parity | OpenCode plugin |
| Blocked | Runtime or environment unavailable | Claude Code, Cursor, Codex CLI, Gemini CLI live sessions |
| Unsupported | No adapter exists | none |

`hosts/opencode/` files are byte-mirrors of the repo-local `.opencode/`
registration files, checked by test. Managed-block markers:
`<!-- final:begin -->` … `<!-- final:end -->`.
