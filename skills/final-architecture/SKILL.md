---
name: final-architecture
description: "Architecture stage of Final (stage 3 of 8). Defines system structure, components, interfaces, technology decisions (ADRs), data and security architecture, and quality attributes (`final.architecture-record/1`). Invoked by /final or independently by /final-architecture; it never advances to Design on its own."
---

# Final Architecture Stage

Version: 0.1.0
Stage ID: `final.architecture` · Order 3 of 8 · Command `/final-architecture`
Contract: `specs/final/architecture/1.architecture.md`

## Purpose

Decide how the system is built before detailed design: components and their
responsibilities, interfaces and contracts, data and integration architecture,
security boundaries and threat seeds, technology choices recorded as ADRs,
and measurable quality attributes.

## Invocation

- `/final-architecture` runs only this stage.
- Preconditions: Requirements stage `approved`; requirements baseline valid and
  not stale.
- Stops after reporting; never starts Design automatically.

## Process

1. Load Project State, requirements baseline and repository context (for an
   existing system, inspect its actual structure and dependencies first).
2. Derive components from cohesive responsibilities; map every active
   requirement to at least one component or an explicit deferral.
3. Define interfaces with producer, consumers and contract type.
4. Record every significant technology choice as an ADR with context,
   alternatives and consequences.
5. Model the data architecture and integration design.
6. Name trust boundaries, threats and controls; do not claim security proof.
7. Validate with `scripts/architecture_stage.py --validate record.json
   [--requirements baseline.json]`.
8. Present for A1 approval and A2 transition (A5 if security boundaries
   change). Then stop and recommend Design.

## Deterministic helper

```
python3 scripts/architecture_stage.py --validate record.json [--requirements baseline.json]
python3 scripts/architecture_stage.py --self-test
```

Checks: artifact identity, unique IDs, interface endpoints resolve to
components, ADR completeness, quality attributes, component dependency DAG
(no cycles), and requirement coverage when a requirements baseline is given.

## Boundaries

- Architecture decisions are proposals with rationale, not approval.
- No implementation code. No certification claim.
- Does not write Project State directly.

## Outputs

- `final.architecture-record/1` (hash-pinned)
- Evidence: coverage matrix, ADR index, dependency-graph validation output
- Recommended next stage: `final.design`
