---
description: Final Architecture stage (3 of 8) - run only this stage, then stop for approval
---

Run only the Final Architecture stage for this request.

1. Load the shared Project State when present (`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it records.
2. Validate prerequisites: `final.requirements` approved and valid.
3. Follow `skills/final-architecture/SKILL.md` and the contract `specs/final/architecture/1.architecture.md`.
4. Produce the stage outputs and evidence; validate them with `skills/final-architecture/scripts/architecture_stage.py`.
5. Report the stage result, outputs, evidence, blockers, Project State changes and the recommended next stage.
6. Stop. Never start the next stage; it requires explicit user approval.

Request: $ARGUMENTS
