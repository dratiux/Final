---
description: Final Planning stage (5 of 8) - run only this stage, then stop for approval
---

Run only the Final Planning stage for this request.

1. Load the shared Project State when present (`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it records.
2. Validate prerequisites: `final.design` approved and valid.
3. Follow `skills/final-planning/SKILL.md` and the contract `specs/final/planning/1.planning.md`.
4. Produce the stage outputs and evidence; validate them with `skills/final-planning/scripts/planning_stage.py`.
5. Report the stage result, outputs, evidence, blockers, Project State changes and the recommended next stage.
6. Stop. Never start the next stage; it requires explicit user approval.

Request: $ARGUMENTS
