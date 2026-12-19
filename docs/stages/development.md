# Development stage

**Command:** `/final-development` · **Stage ID:** `final.development` · **Skill:** `final-development`

## Purpose

Implement the approved plan in the repository while preserving its conventions, behind a pre-read credential gate, and record exactly what changed, what was tested and what deviated.

## When to use it

- After Planning is approved and **A3 file-modification approval** is recorded for the approved scope.

## Inputs

- Approved plan, design, architecture and requirements (hash-pinned).
- The target repository at a recorded HEAD and cleanliness state.
- Active A3 approval; A4/A5 when applicable.

## Outputs

- `final.change-manifest/1`: every changed path with kind and before/after hashes, base HEAD, and summary counts.
- `final.development-record/1`: tasks completed or deferred, test results, deviations recorded as scope changes, pre-read gate coverage, blockers and commit references.

## What it does

- Runs the pre-read credential gate before reading target content and records its coverage.
- Implements tasks in plan order with the smallest safe change.
- Runs tests, build and type checks for each coherent unit.
- Verifies the manifest against the actual working tree.

## What it refuses

- Writing outside the approved scope.
- Silent deviations.
- Claiming completion when tests failed or evidence is missing.
- Certifying its own work.

## Approval

A1/A2 plus A3 for writes, A4 for destructive operations and A5 for security-sensitive changes. Development never grants its own approvals.

## Next stage

`/final-verification`
