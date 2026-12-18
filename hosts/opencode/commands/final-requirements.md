---
description: Final Requirements stage (2 of 8) - run only this stage, then stop for approval
---

Run only the Final Requirements stage for this request.

1. Load the shared Project State when present (`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it records.
2. Validate prerequisites: `final.discovery` approved and valid.
3. Follow `skills/final-requirements/SKILL.md` and the contract `specs/final/requirements/1.requirements.md`.
4. Produce the stage outputs and evidence; validate them with `skills/final-requirements/scripts/requirements_stage.py`.
5. Report the stage result, outputs, evidence, blockers, Project State changes and the recommended next stage.
6. Stop. Never start the next stage; it requires explicit user approval.

Request: $ARGUMENTS
