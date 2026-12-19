# P58 CI and PR Governance

## CI on the exact candidate

| Field | Value |
|---|---|
| Run ID | 50406989845 |
| URL | https://github.com/dratiux/Final/actions/runs/50406989845 |
| Head SHA | `872e39334f3f93a78ed7e028a43bfcbc36f22b7f` (the candidate) |
| Deterministic job | SUCCESS |
| Protected integration | Job success; protected step **SKIPPED_ENVIRONMENT_NOT_QUALIFIED** (never a pass) |
| Aggregate | `PASS_WITH_INTEGRATION_SKIPPED` |
| PR checks | All three SUCCESS |

## PR #2

| Field | Value |
|---|---|
| URL | https://github.com/dratiux/Final/pull/2 |
| State | OPEN |
| Mergeable | MERGEABLE |
| Merge state | CLEAN |
| Head | `872e393` |
| Reviews | None (`reviewDecision` empty) |
| Merged | **No** |

## Merge prerequisites

| Condition | Status |
|---|---|
| Four owner approvals valid | **NO** (none exist) |
| Delivery `APPROVED` | **NO** (`READY_FOR_OWNER_APPROVAL`, gate refused) |
| Required CI checks | YES |
| PR mergeable | YES |
| Required reviews | Not satisfied (none) |
| Final PR commit = approved candidate | YES (`872e393`) |

Merge was not performed. No branch protection or review requirement was bypassed, and no source change was needed in P58.
