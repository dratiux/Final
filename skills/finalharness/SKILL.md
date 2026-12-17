---
name: finalharness
description: FinalHarness — evaluates registered CTRL controls against evidence and records approval evaluations as governed run records. Procedural baseline; no lifecycle-managed findings in v1.
---

# FinalHarness

FinalHarness governs execution conditions: it evaluates registered controls
(`CTRL-<AREA>-<NNN>` in `controls.json`) against supplied evidence artifacts
and records each evaluation as a `final.envelope` run record.

## Run

```
python3 skills/finalharness/scripts/harness.py --target <repo> \
  [--mode evaluate|approve] \
  [--evidence CTRL-SEC-001=path/to/evidence ...] \
  [--expected-sha CTRL-SEC-001=<sha256> ...] [--out-dir <dir>]
```

- `evaluate` (default): records per-control results; missing evidence is a
  recorded limitation (`not-evaluated`), never silently passed.
- `approve`: additionally emits an approval artifact **only if every active
  control passes** on hash-valid evidence; otherwise fails closed (exit 3,
  no approval document).

## Boundaries

- No verdict authority: harness records control evaluations, it does not
  certify, deploy, or approve releases by itself. Human authorization
  remains an external governance act.
- No findings lifecycle and no `FHN` identifiers in v1 (Issue 6 decision):
  procedural non-conformances are control references + run records.
- Design contract: `specs/final/harness/1.harness.md` (design-active v0.1).
