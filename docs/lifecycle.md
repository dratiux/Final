# The eight-stage lifecycle

Final coordinates eight stages. The names, the commands, and the order are
fixed: Discovery, Requirements, Architecture, Design, Planning, Development,
Verification, Delivery. There is no ninth stage; maintenance and evolution
are continuous activities across the lifecycle.

## The stages in order

| # | Stage | Command | Purpose | Output |
|---|---|---|---|---|
| 1 | Discovery | `/final-discovery` | Make sure the problem is understood: the problem, the people it serves, constraints, success signals, unknowns. An existing repository is inspected first. | A confirmed discovery document. |
| 2 | Requirements | `/final-requirements` | Turn the confirmed discovery into what must be true for the work to count as done: prioritized, testable, traceable requirements. | A requirements baseline (requirements with stable IDs and acceptance criteria). |
| 3 | Architecture | `/final-architecture` | Shape the system: components and responsibilities, interfaces, significant technology decisions with reasons, data and integration approach, quality attributes, trust boundaries and risks. | An architecture document. |
| 4 | Design | `/final-design` | Specify the experience and the exposed interfaces: user flows, screens and their states, interface/API contracts with real examples, data model, accessibility. | A design document. |
| 5 | Planning | `/final-planning` | Order the work and define how each piece is proven to work: milestones, tasks with dependencies and definitions of done, a test plan, a risk register, an execution order, rollout and rollback. | A plan. |
| 6 | Development | `/final-development` | Implement the plan and record exactly what happened: the pre-read gate, every test with its real result, deviations from the plan, and a change manifest with content hashes. | A development record and, in git repositories, a change manifest. |
| 7 | Verification | `/final-verification` | Check the work against the requirements: run the real tests, apply the deterministic tools where they apply, check security basics, build the acceptance matrix, route findings, state a verdict. | A verification report (checks, acceptance matrix, findings, verdict, limitations). |
| 8 | Delivery | `/final-delivery` | Package the finished work: release identity, artifacts with content hashes, version sync, a rollback path, the DL-C1..DL-C6 checklist, and the carried-forward limitations. | A delivery manifest. |

Each stage has its own Skill with the full process, boundaries, and output
rules: [final-discovery](../skills/final-discovery/SKILL.md) through
[final-delivery](../skills/final-delivery/SKILL.md).

## How the stages relate

Each stage consumes the outputs of the earlier stages:

- Requirements reads the discovery document.
- Architecture reads the requirements baseline.
- Design reads the requirements baseline and the architecture document.
- Planning reads the design, architecture, and requirements baselines.
- Development works from the plan.
- Verification checks against the requirements baseline, the development
  record, and the change manifest.
- Delivery packages the verification report, the development record, and
  the change manifest.

A stage does not start the next one on its own. After a stage, the agent
reports what was done and the recommended next step, then stops. The owner
decides whether to continue.

## One stage at a time

A stage is run alone. Stage commands (`/final-<stage>`) run one stage only;
`/final` picks the starting stage from the project context and runs stages
one at a time, stopping after each one for the owner to decide.

A stage may be run with less depth for a small project, but the stage itself
is still named and its output is still produced at the right size. Nothing
later is done without the earlier stage's output existing somewhere the
next stage can read.

## Going back is normal

- A finding in Verification may mean an earlier stage was wrong.
- A decision in Architecture may reopen Design.
- A change to requirements means the later stages must be updated.

When you go back, update the earlier output and note the reason. Iteration
within a stage (edit the plan, re-check a design) is equally normal.

## Standalone stage use

Any stage can be run on its own: `/final-verification` on a finished
feature, `/final-architecture` on an existing codebase. A standalone stage
reads whatever upstream context exists and says plainly what it is doing
without.

## Optional session-resume state (`workflow_state.py`)

Markdown-only workflows require no state file. When you want structured
cross-session resume tracking (project sizing, stage statuses, SHA-256 hashes
of recorded artifacts, and non-sensitive owner decisions), use the optional
`final.state/1` helper at `.final/state.json`:

```bash
python3 skills/final/scripts/engines/workflow_state.py init --project my-app --sizing standard
python3 skills/final/scripts/engines/workflow_state.py record-stage --stage discovery --status completed --output docs/discovery.md --root .
python3 skills/final/scripts/engines/workflow_state.py record-decision --id DEC-001 --question "Exclude soft-deleted?" --decision "Yes, by default"
python3 skills/final/scripts/engines/workflow_state.py status --root .
python3 skills/final/scripts/engines/workflow_state.py validate --root .
```

`workflow_state.py` writes atomically, detects artifact hash drift, rejects
obvious secret/token patterns, never auto-advances to the next stage, and
never grants approval authority.
