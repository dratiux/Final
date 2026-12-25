# Codex CLI adapter

The installer manages a single `AGENTS.md` managed block
(`<!-- final:begin -->` … `<!-- final:end -->`): project scope at the
repository root, global scope at `~/.codex/AGENTS.md`. The block only
instructs Codex to use the shared skills under `skills/` and preserve
verdicts; it implements no logic. Duplicate/malformed markers abort before
any write; uninstall restores the exact pre-install bytes outside the block
(or removes a file the installer created). Structural/unit verification
only; no live Codex session was run.
