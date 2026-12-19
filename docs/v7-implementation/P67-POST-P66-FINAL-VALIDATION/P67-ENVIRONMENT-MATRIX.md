# P67 Environment Matrix

| Environment | Version / availability | Test | Result | Classification |
|---|---|---|---|---|
| OpenCode | v2.5.1 | Repository-context agent discovery (`debug agents`) | `final` listed | **PASS (live)** |
| OpenCode | v2.5.1 | Global skill discovery of the installed `final` skill | Discovered | **PASS (live)** |
| OpenCode | v2.5.1 | Neutral-project behavior | Skill resolves its packaged registry; the `final` agent is repo-local and correctly absent outside the repository | **PASS** |
| OpenCode | v2.5.1 | `/final` + eight command files resolve to stages | 9/9 | **PASS (structural)** |
| OpenCode | v2.5.1 | Interactive TUI | `tty` → not a tty | **NOT_RUN_NO_TTY** |
| Claude Code | 2.1.352 (installed) | Live skill session | Not executed | **NOT_RUN** - launching a nested autonomous agent with repository write access is not a safe validation step here |
| Claude Code | 2.1.352 | Adapter structure | Installer suite | **PASS (structural)** |
| Codex CLI | codex-cli 0.178.0 (installed) | Live session | Not executed | **NOT_RUN** - same safety reason |
| Codex CLI | 0.178.0 | Adapter structure (`AGENTS.md` block) | Installer suite | **PASS (structural)** |
| Cursor | not installed | Live session | — | **NOT_RUN** (runtime absent) |
| Gemini CLI | not installed | Live session | — | **NOT_RUN** (runtime absent; upstream lifecycle risk) |
| Hosted protected integration | GitHub Actions | Integration job | `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` | **SKIPPED** (never a pass) |
| Qualified protected integration | Owner host, Class 1 | `integration/security_proof_live.py` | PASS | **PASS (live)** |
| Privileged TCB reinstall | Administrator | `sudo … install --upgrade` / `verify` | Not executed | **BLOCKED_BY_ENVIRONMENT** (administrator required) |

## Summary

- Live validated: OpenCode skill/agent discovery, qualified protected integration on the owner host.
- Structural/unit only: all host adapters, OpenCode command mapping.
- Not run: TUI, Claude Code/Codex live sessions, Cursor/Gemini (absent), privileged TCB.

No unavailable test is reported as passed.
