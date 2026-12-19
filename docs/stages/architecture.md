# Architecture stage

**Command:** `/final-architecture` · **Stage ID:** `final.architecture` · **Skill:** `final-architecture`

## Purpose

Decide how the system is built before detailed design: structure, boundaries, interfaces, technology choices, data and security architecture, and measurable quality attributes.

## When to use it

- After Requirements is approved.
- When a technical decision invalidates downstream design or planning.

## Inputs

- Approved requirements baseline (hash-pinned).
- Repository context for existing systems: actual structure and dependencies.
- Recorded constraints.

## Outputs

- `final.architecture-record/1`: components with responsibilities, interfaces with producers/consumers and contract types, data architecture, integration design, security architecture with trust boundaries and threat seeds, technology decisions, ADRs, quality attributes, dependency inventory and unresolved items.

## What it checks

- Every active requirement maps to a component or an explicit deferral.
- Every significant technology choice has an ADR with context, alternatives and consequences.
- The component dependency graph is acyclic, or a cycle is documented with justification.
- Interface endpoints resolve to real components.
- Security boundaries are named; no security proof is claimed.

## Approval

A1 and A2. A5 applies when security-sensitive boundaries change.

## What it refuses

- Proceeding with blocking unresolved decisions.
- Silent technology decisions without rationale.
- Presenting architecture documents as certification.

## Next stage

`/final-design`
