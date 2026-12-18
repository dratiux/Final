---
description: Final Development stage (6 of 8) - run only this stage, then stop for approval
---

Run only the Final Development stage for this request.

1. Load the shared Project State when present (`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it records.
2. Validate prerequisites: `final.planning` approved and valid.
3. Follow `skills/final-development/SKILL.md` and the contract `specs/final/development/1.development.md`.
4. Produce the stage outputs and evidence; validate them with `skills/final-development/scripts/development_stage.py`.
5. Report the stage result, outputs, evidence, blockers, Project State changes and the recommended next stage.
6. Stop. Never start the next stage; it requires explicit user approval.

Request: $ARGUMENTS
