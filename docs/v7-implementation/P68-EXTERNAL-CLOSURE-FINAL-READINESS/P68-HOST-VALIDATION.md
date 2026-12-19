# P68 Host Validation

| Host | Version | Test performed | Result | Classification |
|---|---|---|---|---|
| OpenCode | v2.5.1 | Repository-context agent discovery (`opencode --standalone debug agents`) | `final` listed | **PASS (live)** |
| OpenCode | v2.5.1 | Global `final` skill discovery (installed at `~/.agents/skills/final`) | Discovered | **PASS (live)** |
| OpenCode | v2.5.1 | Packaged runtime resolution from a neutral project | Packaged registry used; 17/17 standalone tests from P67 still valid (installed copy unchanged) | **PASS** |
| OpenCode | v2.5.1 | `/final` + eight stage command mappings | 9/9 resolve to canonical stages | **PASS (structural)** |
| OpenCode | v2.5.1 | Interactive TUI (`tty`) | "not a tty" | **NOT_RUN_NO_TTY** |
| Claude Code | 2.1.352 | Skill discovery / command loading / read-only smoke | Not executed | **NOT_RUN** - a live nested agent session is not a safe, isolated test here |
| Claude Code | 2.1.352 | Adapter structure via installer suite | PASS | **STRUCTURAL PASS** |
| Codex CLI | 0.178.0 | Live smoke | Not executed | **NOT_RUN** - same safety limitation |
| Codex CLI | 0.178.0 | `AGENTS.md` adapter structure | PASS | **STRUCTURAL PASS** |
| Cursor | not installed | — | — | **NOT_INSTALLED** |
| Gemini CLI | not installed | — | — | **NOT_INSTALLED** |
| Privileged TCB | administrator | Reinstall/verify | Not executed | **BLOCKED_BY_ENVIRONMENT** |

## Notes

- The `final` *agent* is repository-local registration; the installed skill is discovered as a skill. Neutral projects correctly show no `final` agent.
- No host was installed merely to increase coverage, and no nested autonomous agent was launched with repository write access.
- Cross-host compatibility beyond structural validation is not claimed.
