# Verification stage

**Command:** `/final-verification` · **Stage ID:** `final.verification` · **Skill:** `final-verification`

## Purpose

Independently establish whether the change set satisfies the requirements and engineering standards, with evidence: automated tests, QA, security analysis, deterministic review, envelope replay, gate evaluation and regression analysis.

## When to use it

- After Development outputs are complete (or explicitly partial with a rationale).
- Before any Delivery approval.

## Inputs

- `final.change-manifest/1` and `final.development-record/1` (hash-pinned).
- Approved requirements/design/plan for the acceptance matrix.
- All evidence artifacts referenced by Development.

## Outputs

- `final.verification-report/1`: checks with kind, command, result and evidence; the acceptance matrix; verdict (artifact path, exit code, verdict name, security state); critical security blockers; findings routed back; limitations.
- The preserved verdict artifact of record and its envelope sidecar.

## What it checks

- Every acceptance criterion has a result with evidence.
- The verdict is produced by the deterministic engine and preserved byte-for-byte.
- Security evidence is valid or the limitation is recorded; invalid evidence never yields READY.
- A confirmed critical security blocker forces NOT READY.
- Replay and review dispositions are recorded.
- Every FAIL is routed to Development with an owner.

## Approval

A1 and A2, plus **A6** for accepting FAILs/limitations or waiving a criterion. A6 must come from someone other than the verifying run. No A6 can turn a FAIL verdict into a PASS.

## What it refuses

- Self-approval.
- Upgrading or downgrading the verdict.
- Treating missing evidence as success.

## Next stage

`/final-delivery`
