# Command reference

## `/final`

The main workflow entry point.

```
/final <natural-language request>
```

The text after the command is the request. Words such as inspect or certify
are ordinary request text; no separate repository-mode parser exists.

What it does:

1. Inspects the repository and any existing documents.
2. Establishes intent: if the request is already well covered by existing
   stage outputs, continues from the earliest incomplete stage; otherwise
   starts at Discovery.
3. Selects the starting stage from the project context.
4. Presents the stage plan and stops.

It never runs all stages unattended. Each stage is run one at a time, and
after each stage the agent reports what was done and the recommended next
step, then stops for the owner to decide.

## Stage commands

| Command | Runs | Prerequisites |
|---|---|---|
| `/final-discovery` | Discovery only | none |
| `/final-requirements` | Requirements only | the Discovery output exists |
| `/final-architecture` | Architecture only | the Requirements output exists |
| `/final-design` | Design only | the Architecture and Requirements outputs exist |
| `/final-planning` | Planning only | the Design, Architecture, and Requirements outputs exist |
| `/final-development` | Development only | the Plan exists |
| `/final-verification` | Verification only | the Development record exists |
| `/final-delivery` | Delivery only | the Verification report exists |

Each stage command:

- executes only its own stage;
- reads the upstream outputs that exist and validates the prerequisites;
- produces the stage outputs and evidence;
- reports completion, incomplete work, blockers, and evidence;
- recommends the next stage and stops.

## Passing arguments

The text after the command is the request or stage argument, for example:

```
/final-design Focus on the checkout flow and the error states
/final-verification Verify the current change set against the approved requirements
```

## Host limitations

Command files exist on hosts that support them (OpenCode, Gemini CLI). On
Claude Code the skills are exposed as `/<skill>`; Cursor and Codex use rules
or a managed instruction block instead. See [hosts.md](hosts.md).

## Behavior when a stage cannot run

The command reports the exact missing prerequisite (missing upstream
output, unresolvable contradiction, failed upstream check) and stops. It
never starts a dependent stage anyway.
