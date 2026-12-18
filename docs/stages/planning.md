# Planning stage

**Command:** `/final-planning` · **Stage ID:** `final.planning` · **Skill:** `final-planning`

## Purpose

Turn the approved design into an executable plan: what will be done, in what order, with which acceptance evidence and tests, and how a risky change is rolled out and rolled back.

## When to use it

- After Design is approved.
- When the plan must be revised after a design or scope change.

## Inputs

- Approved design, architecture and requirements (hash-pinned).
- Project State without stale upstream entries.

## Outputs

- `final.plan/1`: milestones with outcomes, tasks with dependencies, requirement links, acceptance links, test links and definitions of done, a test plan, a risk register, and an execution strategy (order, parallelizable groups, rollout, rollback).

## What it checks

- Every active requirement maps to at least one task and one test.
- The task dependency graph is acyclic and the execution order is a valid topological order.
- No task lacks acceptance links or a definition of done.
- Every task maps to an existing test, or has an explicit manual justification.
- Estimates carry their basis or are marked unknown.
- Rollout and rollback are defined.

## Approval

A1 and A2. Plan approval is the gate before any Development write (A3).

## What it refuses

- Starting Development work without an approved plan.
- Fabricated estimates or coverage.
- Executing the plan (planning performs no work).

## Next stage

`/final-development`
