# Claude Code adapter

The installer symlinks each shared capability tree into the Claude Code
skills location (`.claude/skills/<capability>/` project scope,
`~/.claude/skills/<capability>/` global scope), where Claude Code discovers
`SKILL.md` files and exposes them as `/<capability>` skills. No files are
copied and no logic is duplicated: the symlink targets are the canonical
`skills/` trees. Uninstall removes only the journal-owned symlinks.
Verified structurally/unit-wise only; no live Claude Code session was run.
