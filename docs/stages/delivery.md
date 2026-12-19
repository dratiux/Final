# Delivery stage

**Command:** `/final-delivery` · **Stage ID:** `final.delivery` · **Skill:** `final-delivery`

## Purpose

Aggregate the lifecycle evidence into a release candidate that is verifiably complete: synchronized versions, hash-pinned manifest, rollback plan, accurate release notes and a governance-validated final approval.

## When to use it

- After Verification is accepted.
- Only when all required approvals are active and no blockers remain.

## Inputs

- Accepted verification (verdict + acceptance matrix), hash-pinned.
- Project State with active approvals.
- Release metadata and the previous delivery manifest for rollback.
- Governance evidence, including control evaluations when a control profile applies.

## Outputs

- `final.delivery-manifest/1`: release identity, artifact list with SHA-256, version-sync carriers, bound approvals, governance verdict, rollback plan, checklist and blockers.
- `final.delivery-report/1`: human-readable summary and the next owner action.

## What it checks

- Every artifact hash matches the actual file.
- Every version carrier agrees.
- The A7 approval is active and bound to the delivery subject.
- Governance evidence is valid; missing, stale or unavailable evidence blocks.
- The rollback plan resolves to a prior manifest and procedure.
- The checklist passes and no blockers are open.

## Approval

A1, A2 and **A7 final delivery approval** by the owner. A4/A5 apply when the release touches destructive or security-sensitive operations.

Publication (tag, release, push) is an owner action outside this stage.

## What it refuses

- Deployment execution: always refused.
- Publishing, tagging or pushing.
- Proceeding without valid governance evidence, through any command, plugin, host adapter or direct engine invocation.

## Next stage

None. The lifecycle ends here; you decide whether and when to publish.
