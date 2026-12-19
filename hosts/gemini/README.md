# Gemini CLI adapter

The installer manages a `GEMINI.md` managed block (project root or
`~/.gemini/GEMINI.md`), symlinks capability trees into `.gemini/skills/`
(respectively `~/.gemini/skills/`), and copies every TOML command wrapper in
`commands/` (the `/final` orchestrator and the eight stage commands during the
v7 surface) into `.gemini/commands/` (respectively `~/.gemini/commands/`).

Lifecycle caveat (ADR-007 R-9): upstream documentation states Gemini CLI was
replaced by Antigravity CLI for unpaid/Google One users on 2026-06-18. This
adapter targets the documented Gemini CLI conventions; longevity is a
recorded risk. No Gemini runtime is installed here — structural/unit
verification only.
