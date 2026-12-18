---
description: Final Verification stage (7 of 8) - run only this stage, then stop for approval
---

Run only the Final Verification stage for this request.

1. Load the shared Project State when present (`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it records.
2. Validate prerequisites: `final.development` approved and valid.
3. Follow `skills/final-verification/SKILL.md` and the contract `specs/final/verification/1.verification.md`.
4. Produce the stage outputs and evidence; validate them with `skills/final-verification/scripts/verification_stage.py`.
5. Report the stage result, outputs, evidence, blockers, Project State changes and the recommended next stage.
6. Stop. Never start the next stage; it requires explicit user approval.

Request: $ARGUMENTS
