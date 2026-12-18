# Discovery stage

**Command:** `/final-discovery` · **Stage ID:** `final.discovery` · **Skill:** `final-discovery`

## Purpose

Frame the project before anything is designed or built: the problem, the people it serves, constraints, success signals and unknowns. Discovery is also where an existing repository is inspected so later stages are grounded in what actually exists.

## When to use it

- A new idea that is not yet a specification.
- An existing application that needs structured improvement.
- Reopening a project whose scope changed.

## Inputs

- Your request, in ordinary language.
- Project State, when a project already exists.
- Repository context: code, dependencies and documentation of the target, when applicable.

## Outputs

- A discovery baseline (`final.discovery-spec/1`) with all 20 mandatory sections: product overview, scope, functional and non-functional requirements, roles, journeys, UX, frontend/backend/database/API/auth architecture, integrations, security, deployment, testing, acceptance criteria, implementation plan, risks, unresolved decisions.
- An evidence record: interview decisions, repository inspection summary, completion-gate result and the approval baseline digest.

## What it checks

- Every material decision has an explicit status: confirmed, recommended default, pending, deferred or not applicable.
- Assumptions are never recorded as user-confirmed.
- Contradictions are resolved or recorded.
- The completion gate passes before approval is possible.
- After approval, the baseline is immutable: edits fail closed and scope changes require a new approval.

## Approval

The stage output (A1) and the transition (A2) are approved by you. The stage never approves itself.

## What it refuses

- Approving an incomplete specification.
- Silently editing an approved baseline.
- Claiming repository facts it did not inspect.

## Next stage

`/final-requirements`
