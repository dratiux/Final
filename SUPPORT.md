# Support and troubleshooting

## Resources

- [README](README.md) — product overview and quick start
- [Documentation index](docs/README.md)
- [Installation](docs/installation.md)
- [Host support](docs/hosts.md)
- [Commands](docs/commands.md)
- [Lifecycle](docs/lifecycle.md)

## Contact

- [GitHub Issues](https://github.com/dratiux/Final/issues) — bug reports and feature requests
- [GitHub Discussions](https://github.com/dratiux/Final/discussions) — questions and ideas
- dratiux@gmail.com

## Installation issues

### Skill not appearing after installation

1. Restart your AI coding agent.
2. Verify the install completed without errors.
3. Confirm the `<skill-id>/SKILL.md` layout in your agent's skills directory.
4. Check that your agent supports Skills.

### Node.js not found

The deterministic scripts need only Python 3.9+. Node 18+ is required for the skills CLI and the optional OpenCode plugin:

```bash
node --version
```

## Stage and command issues

### `/final-<stage>` is missing

Your host may not support command files. On Claude Code the skills appear as
`/<skill>`; Cursor and Codex use rules or a managed block. See
[docs/hosts.md](docs/hosts.md).

### A stage refuses to start

The reported prerequisite is real: a required upstream output is missing,
for example the Requirements baseline is required for Architecture. Read
the message; it names the exact condition.

### A stage stops on authentication

The agent reports what it checked and what it found. Note which kind of gap
it named: a missing credential, a credential without the needed permission,
or a decision only the owner can make. A missing credential usually needs
the host's standard one-time setup (for example `gh auth login`, a git
credential helper, or loading the SSH agent); the agent offers it once and
re-checks. It never re-prompts for an unchanged credential, and it never
writes secrets into stage documents, logs, or commit history.

### A check result is not what you expected

Results are reported exactly as observed: pass, fail, or
not-evaluated (with the reason it could not be run). A check that was
never run is never reported as pass.

### Verification result is NOT READY

Review the routed findings and the acceptance matrix in the verification
report. A confirmed critical security blocker cannot be waived.

## What support does not promise

Live support on hosts that have not been validated, deployment execution,
or any certification of your project. See [docs/hosts.md](docs/hosts.md) for
verified host status.
