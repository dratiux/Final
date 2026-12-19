---
description: Final Delivery stage (8 of 8) - run only this stage, then stop for approval
---

Run only the Final Delivery stage for this request.

1. Load the shared Project State when present (`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it records.
2. Validate prerequisites: `final.verification` approved and valid.
3. Follow `skills/final-delivery/SKILL.md` and the contract `specs/final/delivery/1.delivery.md`.
4. Produce the stage outputs and evidence; validate them with `skills/final-delivery/scripts/delivery_stage.py`.
5. Report the stage result, outputs, evidence, blockers, Project State changes and the recommended next stage.
6. Stop. Never start the next stage; it requires explicit user approval.

Request: $ARGUMENTS
