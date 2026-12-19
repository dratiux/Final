# P65 Environment Validation

Every item is classified by actual execution, never by assumption.

| # | Validation | Status | Evidence | Reason |
|---|---|---|---|---|
| A | Interactive TUI | **NOT_RUN** | `tty` → "not a tty"; `owner_approval.py --check-environment` exit 3 | No interactive terminal in this execution environment |
| B | Non-OpenCode hosts (Claude Code, Cursor, Codex, Gemini) | **NOT_RUN** (structural only) | Installer suite passes for all five hosts; `docs/hosts.md` | No host runtimes installed; no live session evidence claimed |
| C | Privileged TCB reinstall/rollback | **BLOCKED_BY_EXTERNAL_REQUIREMENT** | Existing installation: live `verify` → Class 1, five component digests + interpreter match current sources | Requires administrator privileges; no `sudo` authorized |
| D | Hosted protected integration | **SKIPPED** | GitHub Actions security-integration job: `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` | Hosted runner has no protected installation; must never be counted as pass |
| E | Qualified protected integration (owner host) | **PASS** | `integration/security_proof_live.py` → Class 1, scanner from protected root, caller untrusted, bundle verifies | Executed where the environment genuinely qualifies |
| F | OpenCode agent discovery | **PASS** | Isolated scratch project: `opencode --standalone debug agents` lists `final` (v2.5.1) | Live on the only available host |
| G | Nine-command TUI listing | **NOT_RUN** | Command files resolve to canonical stages | Same TUI limitation as A |
| H | Plugin registration tests | **PASS** | `node --test` 14/14 | Local unit tests with mock host |

The distinction between local, CI, hosted, qualified and interactive environments is preserved: only F and E carry live evidence; the rest are structural, skipped, or not run.
