# Cursor adapter

The installer generates thin pointer rules `.cursor/rules/final-<capability>.mdc`
(`alwaysApply: true`, referencing the shared `skills/<capability>/SKILL.md`)
and, at project scope, a root `AGENTS.md` managed block between
`<!-- final:begin -->` / `<!-- final:end -->` markers (user content outside
the block preserved byte-for-byte; uninstall restores it). Global scope
installs only the pointer rules under `~/.cursor/rules/`. No Cursor runtime
is installed in the validation environment — structural/unit verification
only.
