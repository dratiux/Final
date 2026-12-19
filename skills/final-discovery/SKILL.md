---
name: final-discovery
description: "Discovery stage of Final (stage 1 of 8). Frames the problem, stakeholders, constraints, success signals and unknowns, and produces the approved discovery baseline (`final.discovery-spec/1`). Invoked by /final or independently by /final-discovery; it never advances to Requirements on its own."
---

# Final Discovery Stage

Version: 7.0.2
Stage ID: `final.discovery` · Order 1 of 8 · Command `/final-discovery`
Contract: `specs/final/discovery/1.discovery.md`

## Purpose

Turn an incomplete idea (or an existing repository) into an explicit, approved
baseline: what is being built, for whom, under which constraints, with which
success signals and which open questions. Assumptions are never presented as
user-confirmed decisions.

## Invocation

- `/final-discovery` runs only this stage.
- `/final` selects it when the project has no approved discovery baseline, or
  when an existing baseline is reopened.
- It reads Project State if present, validates prerequisites, produces the
  artifact, and stops. It never starts Requirements automatically.

## Process

1. Inspect available context: Project State, repository files, existing docs.
   Never re-ask information already recorded.
2. Classify the project type and interview in small related groups, adapting to
   answers (protocol: `references/discovery.md` and the discovery contract).
3. Record every decision with an explicit status: `confirmed`,
   `recommended_default`, `pending_user_decision`, `deferred`,
   `not_applicable`. Delegated technical choices are recorded as
   recommended defaults, never as confirmed.
4. Fill all 20 mandatory sections of `final.discovery-spec/1`.
5. Detect contradictions and resolve or record them.
6. Run the completion gate. Only a complete spec may be presented for approval.
7. On owner approval, bind the immutable baseline digest. Post-approval edits
   are refused; scope changes require `changes_requested`/`rejected` → edit →
   re-approve.
8. Report the stage result, evidence, blockers and the recommended next stage
   (Requirements), then stop.

## Deterministic helper

```
python3 scripts/discovery_stage.py --validate spec.json
python3 scripts/discovery_stage.py --gate spec.json
python3 scripts/discovery_stage.py --self-test
```

`--validate` checks artifact identity, all 20 sections, decision statuses, and
the approval baseline digest. `--gate` reports whether the spec is complete
enough for approval (exit 1 when incomplete).

## Boundaries

- Produces a specification artifact only; it implements no application code and
  makes no verification claims.
- Holds no verdict or approval authority: the approval is recorded by
  governance after the owner's explicit decision.
- Does not write Project State directly; state changes go through the state
  engine.

## Outputs

- `final.discovery-spec/1` (hash-pinned)
- `final.stage-record/1` (via the orchestrator stage runner)
- Recommended next stage: `final.requirements`
