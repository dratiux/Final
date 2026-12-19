---
name: final-design
description: "Design stage of Final (stage 4 of 8). Specifies UX/UI flows, screens and states, information architecture, design tokens, data model, API contracts and accessibility (`final.design-record/1`). Invoked by /final or independently by /final-design; it never advances to Planning on its own."
---

# Final Design Stage

Version: 7.0.1
Stage ID: `final.design` · Order 4 of 8 · Command `/final-design`
Contract: `specs/final/design/1.design.md`

## Purpose

Bridge architecture and planning with a complete, testable design: what the
user sees and does, and how the system's interfaces and data are shaped in
detail. This is the weakest existing foundation in the repository (P32 §12)
and is treated as a genuine implementation workstream.

## Invocation

- `/final-design` runs only this stage.
- Preconditions: Architecture stage `approved`; architecture record valid and
  not stale.
- Stops after reporting; never starts Planning automatically.

## Process

1. Load Project State, architecture record and requirements baseline.
2. Derive information architecture and user flows from roles and journeys.
3. For every flow, specify screens and their states: default, empty, loading,
   error (or an explicit N/A reason). No state may be silently omitted.
4. Define interaction rules, design tokens, and accessibility checks per
   screen (keyboard, contrast, labels, motion).
5. Detail the data model and typed API contracts with request, response and
   error examples. Examples must validate against their schemas.
6. Reference design assets by hash; never copy binary content into the record.
7. Validate with `scripts/design_stage.py --validate record.json
   [--requirements baseline.json]`.
8. Present for A1/A2 (A5 when authentication, permissions or data exposure
   UX is security-relevant). Then stop and recommend Planning.

## Deterministic helper

```
python3 scripts/design_stage.py --validate record.json [--requirements baseline.json]
python3 scripts/design_stage.py --self-test
```

Checks: unique IDs, screen→flow resolution, state completeness, API example
presence and error entries, entity/relation integrity, accessibility per
screen, and flow coverage of user-facing requirements when supplied.

## Boundaries

- No production code, no task plan, no approval.
- Design examples never contain real secrets; placeholders only.
- Does not write Project State directly.

## Outputs

- `final.design-record/1` (hash-pinned), optional design assets by hash
- Evidence: flow coverage matrix, schema validation, accessibility checklist
- Recommended next stage: `final.planning`
