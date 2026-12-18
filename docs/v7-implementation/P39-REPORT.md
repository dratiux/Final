# P39 Report — Plugin and Host Adapters

**Status: VERIFIED with recorded host limitations**

## 1. Plugin

`plugin/final.js` now registers the v7 surface: agent `final` and nine commands
(`/final` + eight stage commands), with no retired standalone command. The P31
`setup(app)` structure is preserved: additive `agent.transform`/`command.transform`
registries, existing definitions win, once-per-registry command additions,
idempotent repeats, fail-safe no-op on malformed host APIs, and the config hook
retained for hosts that instantiate the server factory.

`plugin/final.test.mjs` was rewritten: **14/14 pass**, including a test that the
plugin command table equals the canonical registry (`product` + eight
`command_name`s) and that `finalcode` is not registered.

## 2. Host validation matrix

| Host | Unit-tested | Structurally validated | Live-tested | Blocked / unsupported |
|---|---|---|---|---|
| OpenCode | plugin mocks 14/14 | commands, mirrors, installer | **Agent discovery**: `opencode --standalone debug agents` in an isolated scratch project lists `final` (v2.5.1) | Command-listing live check: no headless surface available |
| Claude Code | — | skills symlinks via installer suite | No | Live session: no runtime claim |
| Cursor | — | pointer rules + managed block | No | Live session: no Cursor runtime |
| Codex CLI | — | `AGENTS.md` managed block | No | Live session: no runtime claim |
| Gemini CLI | — | `GEMINI.md` block, skill symlinks, all TOMLs | No | Live session: no Gemini runtime; lifecycle risk R-9 |

No host is claimed live-tested beyond the recorded OpenCode agent discovery.

## 3. Installer

`scripts/install-hosts.py` now installs commands by enumerating the shipped
surface directories instead of a hard-coded name list, so the nine-command
surface (and the eventual retirement of `/finalcode`) needs no second mapping.
The installer suite passes with 67 artifacts installed and verified for five
hosts.

## 4. Documentation

`plugin/README.md`, `hosts/README.md` (with the validation matrix) and
`hosts/gemini/README.md` were updated to the v7 surface and to the exact
evidence status.

## 5. Honest limitations

- Interactive TUI command discovery for the nine-command surface was not run in
  this environment; only agent discovery is live evidence here. P31's TUI
  evidence covered the earlier two-command surface.
- Non-OpenCode host adapters remain structural/unit-verified only.
- The plugin remains private/unpublished; version stays independent (0.2.0)
  pending the owner's publication decision.
