# P38 Report — Final Workflow Orchestrator

**Status: VERIFIED**

## 1. Delivered

| Component | Path | Behavior |
|---|---|---|
| Orchestrator skill | `skills/final/SKILL.md` (rewritten) | Final identity, eight stages, proportionate routing, entry behavior, one-stage-at-a-time execution, independent stage commands, Project State and governance references, authority boundaries, failure semantics |
| Stage runner | `skills/final/scripts/stage_runner.py` | `--plan` entry selection (state + request classification), `--check` prerequisites, `--begin`, `--finish` (never approves), `--skip` with A2 approval bound to the exact justification, `--next`, `--resume`, `--self-test` |
| Agent prompt | `.opencode/agent/final.md` + `hosts/opencode/agent/final.md` (mirror) | v7 orchestrator prompt; no auto-advance, no self-approval, no verdict reinterpretation |
| Command template | `.opencode/commands/final.md` + host mirrors (generated) | Entry behavior steps identical to the skill's orchestration |
| Goal-based routing | `workflow.py` classification reused by `stage_runner.select_entry` | Explanation → answer directly; lightweight fix → proposed skips pending approval; discovery for new/existing projects |

## 2. Orchestration behavior implemented

1. Load state (or none), 2. resolve the canonical registry, 3. select the entry stage, 4. validate prerequisites, 5. begin the stage (`in_progress`), 6. finish it into `awaiting_approval` with a validated stage record, 7. resume/next inspection. Approval is written only by `governance.py`, so the orchestrator cannot transition a stage to `approved` itself.

Skips are recorded in Project State (`lifecycle.skipped_stages`) with reason, justification and approval ID. The A2 approval must be bound to the SHA-256 of the exact justification text; a different justification is refused.

## 3. Verification evidence

| Check | Command | Result |
|---|---|---|
| Stage runner self-test | `stage_runner.py --self-test` | pass (entry selection, prerequisites, begin/finish without approval, skip binding, resume, record validation) |
| Project state regression | `project_state.py --self-test` | pass |
| CLI smoke | `/tmp/opencode/p38`: init → plan → begin → finish → resume | plan starts at Discovery; revisions 2-3; resume reports "request approval" |
| Approval contract text test | `test_approval_contract.py --self-test` | pass (router terminology restored) |
| Full self-test loop | 39 scripts | pass after restoring the pinned "verdict artifact of record" terminology |
| Host surface drift | `generate-host-surfaces.py --check` | 27 files OK |
| Plugin regression | `node --test final.test.mjs` | 13/13 |

## 4. Honest boundaries

- The legacy `workflow.py` state machine still exists as a migration aid; the v7 lifecycle authority is `project_state.py` + `stage_runner.py`. Its retirement is part of P40.
- `final_router.py` remains the transitional routed-certify path until P40.
- Live OpenCode invocation of the nine-command surface is not claimed here; P39 covers host integration, and any live claim needs recorded evidence.
- Skips require an owner A2 approval created through governance; no skip can be self-authorized.
