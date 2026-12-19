# P57 CI Results

## Run on the exact candidate

| Field | Value |
|---|---|
| Run ID | **50406989845** |
| URL | https://github.com/dratiux/Final/actions/runs/50406989845 |
| Workflow | CI |
| Event | `pull_request` (PR #2) |
| Head SHA | **`872e39334f3f93a78ed7e028a43bfcbc36f22b7f`** (the release candidate itself) |
| Conclusion | **success** |
| Aggregate | `{"deterministic": "PASS", "security_integration": "SKIPPED_ENVIRONMENT_NOT_QUALIFIED", "integration_required": false, "overall": "PASS_WITH_INTEGRATION_SKIPPED"}` |

## Jobs

| Job | Conclusion | Details |
|---|---|---|
| Deterministic validation (no privileges) | success | Every step passed, including the new single-brand check and all 42 self-test scripts |
| Protected security integration | success | Qualification step ran; protected test **skipped** (no protected installation on the hosted runner), announced as `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` |
| Aggregate result | success | `PASS_WITH_INTEGRATION_SKIPPED` |

## Annotations

Non-blocking: Node.js 20 deprecation notices for `actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4` (forced to run on Node 24). No failure. A future maintenance item may bump the action versions.

## PR state

PR #2: OPEN, `MERGEABLE`, merge state `CLEAN`, head `872e393`, all three checks SUCCESS.

## Prior run

`50404114004` on `f91a4cd`: also success with the same aggregate. It validated the previous tree; the new run validates the exact candidate.

## Not run

- Interactive TUI command listing.
- Non-OpenCode host sessions.
- Protected integration on a hosted runner (correctly skipped; it passed in the owner's Class 1 environment).
