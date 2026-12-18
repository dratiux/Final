# P44 Host Validation

**Status: VERIFIED to the limit of available runtimes. No host is claimed beyond its evidence.**

## 1. Evidence matrix

| Host | Runtime version | Adapter | Validation type | Exact test performed | Result | Evidence | Remaining limitations |
|---|---|---|---|---|---|---|---|
| OpenCode | v2.5.1 | `.opencode/` + `hosts/opencode/` + plugin | **Live** (agent) / structural (commands) | Isolated scratch project (`HOME`/`XDG_*` overrides, `--standalone`): `opencode debug agents` | `final` agent listed | Command output in this session; `P44-REPORT.md` §hosts | No interactive TUI available: command listing and invocation cannot be exercised headlessly |
| OpenCode | v2.5.1 | generated command files | Structural | Nine command files enumerated and each resolved through `stage_registry.py` | All nine resolve to their canonical stage; no retired command | This session | File presence is not TUI discovery |
| OpenCode | v2.5.1 | plugin | Unit | `node --test plugin/final.test.mjs` | 14/14 pass (registration, collision, idempotency, malformed host, registry consistency) | Test output | Mock host, not the real TUI |
| Claude Code | not installed | skills symlinks | Structural/unit | Installer suite installs/uninstalls skill links | pass | `test_install_hosts.py` | No live session; commands unsupported (`/<skill>` only) |
| Cursor | not installed | pointer rules + managed block | Structural/unit | Installer suite | pass | same | No runtime |
| Codex CLI | binary present, no session | `AGENTS.md` managed block | Structural/unit | Installer suite | pass | same | No live session |
| Gemini CLI | not installed | skills + TOML commands | Structural/unit | Installer suite; all TOMLs generated and installed | pass | same | Upstream lifecycle risk |

## 2. OpenCode specifics

Verified live:

- Agent `final` is discovered in a clean isolated configuration (no repo-local Final files beyond the scratch project's `.opencode`).

Verified structurally:

- Nine command files exist (`.opencode/commands/`), mirrored in `hosts/opencode/commands/`, and each maps 1:1 to a canonical stage in the registry.
- The generated surface equals the registry (`generate-host-surfaces.py --check`).
- No retired command file exists.
- Plugin registration is collision-safe, idempotent and fail-safe (unit tests).

Not verified:

- The TUI slash-command listing for the nine commands (no interactive terminal in this environment). P31 recorded TUI listing evidence for the earlier two-command surface only.
- Command invocation end-to-end in the TUI.

## 3. Rules applied

- Structural tests never justify a live claim.
- The advertised support level equals the evidence.
- No runtime was simulated as present.
