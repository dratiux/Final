# Design stage

**Command:** `/final-design` · **Stage ID:** `final.design` · **Skill:** `final-design`

## Purpose

Bridge architecture and planning with a complete, testable design: the user experience (flows, screens, states) and the detailed technical design (data model, typed API contracts, accessibility).

## When to use it

- After Architecture is approved.
- When UX or interface contracts change.

## Inputs

- Approved architecture record and requirements baseline (hash-pinned).
- Optional design assets supplied by you, referenced by hash.

## Outputs

- `final.design-record/1`: information architecture, user flows, screens with default/empty/loading/error states, interaction rules, design tokens, data model, API contracts with request/response/error examples, accessibility checks per screen, and referenced assets.

## What it checks

- Every user-facing requirement has a flow.
- Every screen declares all applicable states (or an explicit N/A reason).
- Every API has method, path, examples and at least one error entry.
- Data-model relations resolve to declared entities.
- Every screen has accessibility checks.
- Example payloads are structured and validatable.

## Approval

A1 and A2. A5 applies when authentication, permissions or data exposure UX is security-relevant.

## What it refuses

- Untyped interfaces.
- Missing states presented as complete.
- Real secrets in examples (placeholders only).

## Next stage

`/final-planning`
