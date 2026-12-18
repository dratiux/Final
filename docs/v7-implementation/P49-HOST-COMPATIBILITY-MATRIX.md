# P49 Host Compatibility Matrix

**Rule:** the advertised support level never exceeds the evidence. Structural validation is not live validation.

| Host | Runtime | Adapter | Validation type | Exact test performed | Result | Evidence | Remaining limitations |
|---|---|---|---|---|---|---|---|
| OpenCode | v2.5.1 | `.opencode/` + `hosts/opencode/` + plugin | **LIVE** (agent) | Isolated scratch project (`HOME`/`XDG_*`, `--standalone`): `opencode debug agents` | `final` agent listed | This session | Interactive TUI not available |
| OpenCode | v2.5.1 | generated commands | Structural | 9 command files; each resolves via `stage_registry` to its canonical stage; no retired command | pass | This session | File presence ≠ TUI slash listing |
| OpenCode | v2.5.1 | plugin | Unit | `node --test` | 14/14 pass | This session | Mock host |
| OpenCode | v2.5.1 | HTTP API | **NOT RUN / inconclusive** | `GET /api/command`, `GET /api/agent` | Returned empty sets while `debug agents` found the agent | This session | API is not a reliable discovery proxy; no claim made |
| Claude Code | not installed | skills symlinks | Structural/unit | Installer suite install/uninstall | pass | `test_install_hosts.py` | No live session; `/<skill>` only, no command files |
| Cursor | not installed | pointer rules + managed block | Structural/unit | Installer suite | pass | same | No runtime |
| Codex CLI | binary present, no session | `AGENTS.md` managed block | Structural/unit | Installer suite | pass | same | No live session |
| Gemini CLI | not installed | skills + TOML commands | Structural/unit | Installer suite; 9 TOMLs generated and installed | pass | same | Upstream lifecycle risk R-9; no runtime |

## Summary by status

- **Live validated:** OpenCode agent discovery.
- **Structurally validated:** all five hosts' installer surfaces; OpenCode command files; plugin unit tests.
- **Not validated:** nine-command TUI listing; Claude Code, Cursor, Codex, Gemini live sessions.
- **Unsupported:** none (all have adapters).

## Public documentation

`docs/hosts.md` states exactly these levels: agent discovery verified for OpenCode, others structural only, TUI command listing not claimed. No overstatement was found in P50's audit.
