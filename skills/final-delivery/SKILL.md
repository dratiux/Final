---
name: final-delivery
description: "Delivery stage of Final (stage 8 of 8). Prepares and validates the release: version synchronization, hash-pinned delivery manifest, rollback plan, release notes, governance revalidation and final delivery approval (`final.delivery-manifest/1`). Invoked by /final or independently by /final-delivery. Deployment execution is not implemented and is always refused."
---

# Final Delivery Stage

Version: 7.0.2
Stage ID: `final.delivery` · Order 8 of 8 · Command `/final-delivery`
Contract: `specs/final/delivery/1.delivery.md`

## Purpose

Aggregate the evidence of the whole lifecycle into a release candidate that is
verifiably complete: synchronized versions, a hash-pinned manifest, a
rollback plan, accurate release notes and a governance-validated final
approval. The stage **prepares**; it never publishes.

## Invocation

- `/final-delivery` runs only this stage.
- Preconditions: Verification accepted; all required approvals active; no
  blockers; version synchronization validated.
- Ends by reporting the release candidate and requesting the owner's final
  approval (A7). Publication is an owner action outside the stage.

## Process

1. Load Project State, the accepted verification report and verdict.
2. Synchronize version metadata across every carrier; validate with the
   version-sync check.
3. Generate the delivery manifest: every shipped artifact with SHA-256.
4. Verify every hash against the actual files.
5. Revalidate the approval chain. Missing, stale, revoked, expired or
   unavailable governance evidence blocks Delivery. There is no bypass through
   stage commands, plugin, host adapters or direct engine invocation.
6. Prepare the rollback plan referencing the previous manifest and procedure.
7. Prepare release notes from evidence only; no unsupported claim.
8. Produce the checklist and delivery report. `--execute` always refuses.
9. Present for A1/A2 and the final A7 approval. Then stop.

## Deterministic helper

```
python3 scripts/delivery_stage.py --validate manifest.json [--root .]
python3 scripts/delivery_stage.py --execute
python3 scripts/delivery_stage.py --self-test
```

Manifest checks: release identity, unique artifacts with valid hashes (and
actual file verification under `--root`), version-sync carriers all ok,
active A7 approval present, governance verdict valid, rollback plan resolvable,
checklist complete, no blockers. `--execute` exits 3 with a refusal.

## Boundaries

- No deployment execution, ever (exit 3).
- No publication, tagging or pushing.
- No self-approval: A7 comes from governance after the owner's explicit
  decision.

## Outputs

- `final.delivery-manifest/1`, `final.delivery-report/1`
- Evidence: hash verification log, approval revalidation, version-sync report,
  release notes source references
- No next stage: the lifecycle ends here; the owner decides publication.
