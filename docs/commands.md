# Command reference

## `/final`

The main workflow entry point.

```
/final <natural-language request>
/final inspect|certify|repair|refactor      # repository mode argument
```

What it does:

1. Loads and validates Project State when one exists.
2. Inspects repository context.
3. Establishes whether you already have sufficiently defined requirements or need guided Discovery.
4. Selects the starting stage from the canonical registry.
5. Presents the stage plan and requests approval.
6. Runs one stage at a time, reporting evidence and waiting for approval between stages.
7. Resumes interrupted work from artifacts.

It never runs all stages unattended.

## Stage commands

| Command | Runs | Typical prerequisite |
|---|---|---|
| `/final-discovery` | Discovery only | none |
| `/final-requirements` | Requirements only | Discovery approved |
| `/final-architecture` | Architecture only | Requirements approved |
| `/final-design` | Design only | Architecture approved |
| `/final-planning` | Planning only | Design approved |
| `/final-development` | Development only | Planning approved + A3 write approval |
| `/final-verification` | Verification only | Development outputs complete |
| `/final-delivery` | Delivery only | Verification accepted |

Each stage command:

- executes only its own stage;
- reads the shared Project State and validates prerequisites;
- produces the stage outputs and evidence;
- updates Project State only through the state engine;
- reports completion, incomplete work, blockers and evidence;
- recommends the next stage and stops.

## Passing arguments

The text after the command is the request or stage argument, for example:

```
/final-design Focus on the checkout flow and the error states
/final-development Implement tasks TASK-001 to TASK-004 from the approved plan
```

## Host limitations

Command files exist on hosts that support them (OpenCode, Gemini CLI). On Claude Code the skills are exposed as `/<skill>`; Cursor and Codex use rules or a managed instruction block instead. See [hosts.md](hosts.md).

## Behavior when a stage cannot run

The command reports the exact missing prerequisite (unapproved upstream stage, open blocker, stale artifact, missing approval) and stops. It never starts a dependent stage anyway.
