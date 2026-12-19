---
name: final-planning
description: "Planning stage of Final (stage 5 of 8). Produces the executable implementation plan: milestones, dependency-ordered tasks, acceptance and test mapping, risk register, rollout and rollback (`final.plan/1`). Invoked by /final or independently by /final-planning; it never advances to Development on its own."
---

# Final Planning Stage

Version: 7.0.2
Stage ID: `final.planning` · Order 5 of 8 · Command `/final-planning`
Contract: `specs/final/planning/1.planning.md`

## Purpose

Turn approved design, architecture and requirements into an executable plan:
what will be done, in which order, with which acceptance evidence and tests,
and how a risky change is rolled out and rolled back.

## Invocation

- `/final-planning` runs only this stage.
- Preconditions: Design stage `approved`; upstream artifacts valid and not
  stale.
- Stops after reporting; never starts Development automatically.

## Process

1. Load Project State and the approved design, architecture and requirements.
2. Derive milestones with outcomes.
3. Break work into tasks (`TASK-NNN`) with dependencies, requirement links,
   acceptance links, test links and a definition of done.
4. Build the test plan (`TEST-NNN`, kind, covered criteria) and map every task
   to at least one test, or justify a manual check explicitly.
5. Record risks with likelihood, impact and mitigation.
6. Define the execution strategy: topological order, parallelizable groups,
   rollout and rollback.
7. Validate with `scripts/planning_stage.py --validate plan.json
   [--requirements baseline.json]`.
8. Present for A1 approval and A2 transition. Plan approval is the gate before
   any Development write (A3). Then stop and recommend Development.

## Deterministic helper

```
python3 scripts/planning_stage.py --validate plan.json [--requirements baseline.json]
python3 scripts/planning_stage.py --self-test
```

Checks: unique milestone/task/test/risk IDs, dependency DAG, topological order
validity, task acceptance and DoD, test references and coverage, requirement
coverage when supplied, rollout/rollback presence.

## Boundaries

- Plans work; performs none. No file writes to the target in this stage.
- Estimates are marked with their basis or `unknown`; never fabricated.
- Does not write Project State directly.

## Outputs

- `final.plan/1` (hash-pinned)
- Evidence: coverage matrix, DAG validation, test mapping
- Recommended next stage: `final.development`
