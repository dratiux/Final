# Gemini CLI adapter

The installer manages a `GEMINI.md` managed block (project root or
`~/.gemini/GEMINI.md`), symlinks capability trees into `.gemini/skills/`
(respectively `~/.gemini/skills/`), and copies TOML command wrappers
(`commands/final.toml`, `commands/finalcode.toml` here) into
`.gemini/commands/` (respectively `~/.gemini/commands/`).

Lifecycle caveat (ADR-007 R-9): upstream documentation states Gemini CLI was
replaced by Antigravity CLI for unpaid/Google One users on 2026-06-18. This
adapter targets the documented Gemini CLI conventions; longevity is a
recorded risk. No Gemini runtime is installed here — structural/unit
verification only.
