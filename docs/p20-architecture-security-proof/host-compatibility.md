# P20 — Host Compatibility Matrix & Adapter Contract (Workstream G)

Evidence basis: official documentation fetched 2026-12-17 (URLs below). “Supported” here
means *documented convention verified*; no host integration beyond OpenCode repo-local
registration is claimed implemented today.

## Compatibility matrix

| Host | Official docs | Skill/convention location | Commands / invocation | Expected adapter form (thin) |
|---|---|---|---|---|
| OpenCode (v2.4.5 local; current docs = V2 API) | https://opencode.ai/docs/agents/ · /docs/commands/ · /docs/build/plugins/server (accessed 2026-12-17) | `.opencode/agents/<name>.md` (current docs; repo's legacy singular `.opencode/agent/` verified working on local 2.4.5), `.opencode/commands/*.md`, plugins via `plugins` config or `.opencode/plugins/` | `/final`, `/finalcode` commands; agent files | `hosts/opencode/{agents,commands}` + plugin server part using `ctx.agent.transform` / `ctx.command.transform` when available (feature-detect vs legacy config hook — ADR-006) |
| Claude Code | https://code.claude.com/docs/en/skills | `~/.claude/skills/<name>/SKILL.md`, project `.claude/skills/<name>/SKILL.md`; plugin skills namespaced `/plugin:skill` | `/<skill-name>` (folder or `name:` frontmatter); commands merged into skills | `hosts/claude-code/` linking/copying the seven `skills/*/SKILL.md` trees into `.claude/skills/` (symlink supported per docs) + optional plugin manifest later |
| Cursor | https://cursor.com/docs/rules | Agents Window: `.cursor/rules/*.mdc` (frontmatter `description`/`globs`/`alwaysApply`); AGENTS.md read by both surfaces; TUI also reads `.grok/rules/*.md` | Rules auto/manual by type; no skill commands per se | `hosts/cursor/` with thin `.mdc` pointers (alwaysApply pointer to Final SKILL files) + root `AGENTS.md` managed block |
| Codex CLI | https://developers.openai.com/codex/agent-configuration/agents-md | `AGENTS.md` chain: `~/.codex/AGENTS.md` → repo root → cwd (`AGENTS.override.md` precedence, 32 KiB default cap) | Prompt-time instruction files (no skill commands in fetched docs) | `hosts/codex/AGENTS.md` managed block (`final:begin/end`) instructing Codex to invoke shared skill scripts by path |
| Gemini CLI | https://geminicli.com/docs/cli/gemini-md/ · /docs/cli/custom-commands/ · /docs/cli/tutorials/skills-getting-started/ | `GEMINI.md` (project root + `~/.gemini/GEMINI.md`); skills at `.gemini/skills/<name>/SKILL.md` + `~/.gemini/skills/`; custom commands as TOML under `.gemini/commands/` or `~/.gemini/commands/` | `/<skill-name>`; TOML commands by filename path | `hosts/gemini/` with `GEMINI.md` managed block + skill links + optional TOML command wrappers |

**Lifecycle caveat (FACT):** the Gemini CLI docs banner states Gemini CLI was replaced by
Antigravity CLI on 2026-06-18 for unpaid/Google One users. The adapter targets the
documented Gemini CLI conventions as requested; host longevity is a recorded risk (R-9).

## Minimal adapter contract (all hosts)

An adapter MAY: expose host-native instruction/command/agent registrations that *reference*
the shared skills; link or copy `skills/<capability>/` trees into host skill locations;
pass user requests to the shared scripts; install/uninstall only its own artifacts.
An adapter MUST NOT: implement verdict/approval logic; modify verdict or envelope
artifacts; skip or fake FinalSecurity execution; change contracts; or introduce a second
authority for any outcome. All decisions remain in the shared engine (`skills/*/scripts/*`
+ `specs/final/`), invoked identically regardless of host.

## Installer safety model (design for `scripts/install-hosts.py`, P24)

- Modes: `--host {opencode,claude-code,cursor,codex,gemini}` (repeatable), `--scope
  project|global`, `--dry-run` (default-off mutations listed, writes nothing).
- Skill linking: symlink capability dirs into host locations where supported (Claude Code
  documents symlinked skill folders; OpenCode skills CLI already lands in shared
  `~/.agents/skills` — installer detects existing links and reuses them), copy as fallback.
- Managed blocks (Codex `AGENTS.md`, Gemini `GEMINI.md`, Cursor pointer rules):
  markers `<!-- final:begin -->` / `<!-- final:end -->`; content outside markers preserved
  byte-for-byte; re-runs replace only the block; duplicate/malformed markers → abort with
  error, no writes; empty/absent files created only inside the managed block + heading.
- Conflict safety: refuse to overwrite host files/dirs not owned by Final (ownership via
  the install journal, below); never delete user content; stop on ambiguity.
- Journal & rollback: each run writes `<scope>/.final-host-install.json` recording created
  paths/links/block digests; on mid-install failure, roll back only paths created by that
  run; uninstall removes only journal-owned artifacts and blocks.
- Idempotency: second run with identical inputs is a no-op (verified by tests).

## Host-isolation tests (P24 acceptance)

Per host: install → run shared chain (certify→route→verify→security probe) → assert
verdict bytes/exit codes identical to engine-direct runs; malformed-marker and
conflicting-file fixtures abort without mutation; uninstall restores byte-identical
pre-install user files outside managed blocks.
