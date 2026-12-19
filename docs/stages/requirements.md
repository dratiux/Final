# Requirements stage

**Command:** `/final-requirements` · **Stage ID:** `final.requirements` · **Skill:** `final-requirements`

## Purpose

Turn the approved discovery baseline into requirements engineering can design against: prioritized, testable, traceable and unambiguous.

## When to use it

- After Discovery is approved.
- When requirements changed and the downstream design must be re-evaluated.

## Inputs

- The approved discovery artifact (hash-pinned).
- Project State without stale upstream entries.
- Existing requirement documents, if the project has them.

## Outputs

- `final.requirements-baseline/1`: requirements with stable IDs (`REQ-F-…`, `REQ-N-…`, `REQ-C-…`), type, priority, source, status, and acceptance criteria (`AC-…`).
- Glossary, out-of-scope list and unresolved items with owners.
- Traceability record from discovery decisions to requirements.

## What it checks

- Every requirement traces to a discovery decision, a recorded assumption, or an explicit user statement.
- Every active requirement has at least one testable acceptance criterion.
- No duplicate or contradictory requirements are left unflagged.
- IDs are unique, zero-padded and stable across revisions.
- Unresolved items are explicit, never silently dropped.

## Approval

A1 (output) and A2 (transition). A changed baseline is a new revision and invalidates downstream approvals.

## What it refuses

- Running without an approved discovery baseline.
- Accepting a requirement without acceptance criteria as "active".
- Presenting unresolved items as resolved.

## Next stage

`/final-architecture`
