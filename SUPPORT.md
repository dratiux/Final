# Support and troubleshooting

## Resources

- [README](README.md) — product overview and quick start
- [Documentation index](docs/README.md)
- [Installation](docs/installation.md)
- [Host support](docs/hosts.md)
- [Commands](docs/commands.md)
- [Project State](docs/project-state.md)
- [Governance](docs/governance.md)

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

The reported prerequisite is real: an upstream stage is not approved, an
artifact is stale, a blocker is open, or an approval is missing. Read the
message; it names the exact condition.

### Approval is not accepted

Approvals are bound to exact artifact digests. If the artifact changed after
approval, re-request it. Check status with the governance engine.

### Project State problems

```bash
python3 skills/final/scripts/project_state.py --state-dir DIR validate --chain
python3 skills/final/scripts/project_state.py --state-dir DIR recover
```

A corrupt state is quarantined and restored from the last valid revision; it is
never silently reset.

### Verification result is NOT READY

Review the routed findings and the acceptance matrix in the verification
report. A confirmed critical security blocker cannot be waived.

## What support does not promise

Live support on hosts that have not been validated, deployment execution, or
any certification of your project. See [docs/hosts.md](docs/hosts.md) for
verified host status.
