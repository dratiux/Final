# P69 End-to-End Acceptance

## 1. Scope

`skills/final/scripts/engines/tests/test_end_to_end_workflow.py` drives a controlled fixture project through the complete lifecycle:

`Discovery → Requirements → Architecture → Design → Planning → Development → Verification → Delivery`

using the real `project_state`, `stage_runner`, `stage_registry` and `governance` engines in an isolated temporary directory. All approvals in it are TEST-ONLY fixtures in a temporary state directory; they are never owner approvals for a release.

## 2. Verified behavior

### Parent orchestration
- Explanatory request → `answer-directly` (no lifecycle ceremony).
- New product request → entry at Discovery.
- Small fix → `run-with-proposed-skips`.
- Existing repository → discovery route grounded in the repository.
- With state, the entry stage is the first incomplete stage; when all are approved the action is `complete`.

### Stage independence
- `finish` leaves the stage `awaiting_approval`; it never approves.
- The next stage cannot begin until the upstream is approved (`prerequisite_errors` reports it).

### Governance
- Each transition is authorized by active A1/A2 approvals bound to the stage subject.
- Approving without an `approved_baseline` is refused.

### Project State
- Initialization, validation (`--chain`), persistence and reload across every stage.
- Cross-stage continuity: all eight stages reach `approved`; `completed_stages` lists all eight.
- Tampered state is rejected (`StateCorrupt`).

### Impact analysis
- Reopening Discovery (with an A2 approval) followed by `invalidate_downstream` marks Requirements…Delivery invalidated.

### Delivery
- Delivery remains the final stage with its own script; no publication is claimed by the test.

## 3. Defect found and corrected

The acceptance test exposed that `set_stage_status` set the new status and appended history **before** rejecting an `approved` transition without a baseline. After the exception, the in-memory state showed `approved` even though the transition was refused.

Correction: the baseline is validated before any mutation, with a regression assertion in `project_state.self_test()`. This is a state-integrity defect (P2), not a security bypass, and it was fixed rather than worked around.

## 4. Result

`python3 skills/final/scripts/engines/tests/test_end_to_end_workflow.py --self-test` → PASS.

## 5. Limit

This is a deterministic fixture acceptance, not a live host session. It does not claim interactive TUI behavior.
