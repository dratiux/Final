---
name: final-planning
description: "Planning stage of Final (stage 5 of 8). Turns the approved design into an executable plan: milestones, dependency-ordered tasks with acceptance and test links, a test plan, a risk register, and a rollout/rollback strategy. Invoked by /final or independently by /final-planning."
---

# Planning — in what order, and how will we know each piece worked
Version: 0.6.0

Planning is the fifth stage of Final. Design said *what exists*; Planning
says *in what order it gets built, how each piece is proven to work, and what
we do when something goes wrong*. A good plan is one a cautious person can
pick up cold and execute without guessing what depends on what.

Its output is a **plan** — one file by default, Markdown, saved where the
project lives.

## What you are producing

1. **Milestones** (`MS-NNN`). Small, reviewable checkpoints, each with a
   concrete *outcome* — "login works end-to-end", not "phase 1".
2. **Tasks** (`TASK-NNN`). The actual units of work. Each has:
   - a title and a one-paragraph description;
   - the milestone it belongs to;
   - **dependencies** on other tasks (what must exist before this can start);
   - the **requirements** it implements;
   - the **acceptance criteria** it satisfies;
   - a **definition of done** — what "finished" means concretely;
   - an honest **estimate** with its basis, or an explicit "unknown" with the
     reason (a guess is fine if it's labelled a guess);
   - the **tests** that will prove it.
3. **A test plan** (`TEST-NNN`). Each test: what kind (unit, integration,
   e2e, manual, performance), and which acceptance criteria it covers. Every
   task maps to at least one test — a task with no test and no explicit
   justification for a manual check is a gap.
4. **A risk register** (`R-NNN`). Each real risk with its likelihood
   (low/medium/high), its impact, and a concrete mitigation or an explicit
   decision to live with it.
5. **An execution strategy.** The topological order tasks can run in, which
   groups can go in parallel, how work rolls out (branching strategy,
   feature flags, staging), and how it rolls back if a release goes wrong.

## How to run the stage

1. **Read the design, architecture, and requirements.** The plan is
   derived, not invented. Every active requirement should be covered by at
   least one task, or explicitly deferred with a reason.
2. **Define the milestones** as checkpoints an owner can review.
3. **Break the work into tasks.** Small enough to finish and verify in one
   sitting; large enough to not be trivia. Give each its dependencies,
   requirement links, acceptance links, tests, and a definition of done.
4. **Build the test plan and wire it to the tasks.** If a task genuinely
   can't have an automated test, say why and name the manual check.
5. **Record the risks** you actually see — not a template list. A risk
   register with "scope creep" and no follow-through is worse than none.
6. **Lay out the execution order** and check it respects the dependencies.
   Identify what can be done in parallel.
7. **Define rollout and rollback.** "Revert the commit" is a real answer for
   a small project; a production service needs more.
8. **Review with the owner.** Confirm the milestone outcomes, the risks,
   and the rollout/rollback approach.

If the environment has Python 3, a deterministic structural check verifies the
plan's shape: unique milestone/task/test/risk IDs, a task graph with no
cycles, the execution order listing every task exactly once and respecting
dependencies, every active requirement covered by a task (when the baseline
is supplied), every task linked to at least one known test, and rollout and
rollback present. It checks structure, not whether the plan is good; that
stays a human review.

```
python3 "${CLAUDE_SKILL_DIR}/scripts/planning_stage.py" --validate plan.json [--requirements baseline.json]
python3 "${CLAUDE_SKILL_DIR}/scripts/planning_stage.py" --self-test
```

## Boundaries

- Planning does not implement. A plan is a promise with a test plan attached,
  not shipped work.
- It does not hide uncertainty. Unknown estimates are labelled unknown; a
  risk nobody believes in should be removed, not carried.
- It keeps the plan proportional. A one-file script needs a two-line plan,
  not a milestone-and-rollback ceremony.

## Result

- The confirmed **plan** (stable name, e.g. `plan.md`, plus JSON only if the
  structural check was run).
- A short report to the owner: the milestones, the execution order, the test
  coverage, the risks, and the recommended next stage: **Development**.
- The plan is the gate before Development writes code: Development works from
  it, and a scope change in Development means a change to the plan, recorded.
- Then stop. Planning never starts Development on its own.
