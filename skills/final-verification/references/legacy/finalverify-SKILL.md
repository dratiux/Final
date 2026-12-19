---
name: finalverify
description: FinalVerify — independently revalidates producer envelopes and referenced evidence (hashes, provenance, lifecycle consistency) without altering producer artifacts or verdicts.
---

# FinalVerify

FinalVerify replays verification over another capability's envelope: it
recomputes every reference hash over the exact artifact bytes, checks
lifecycle consistency (`completed` requires a valid `outcome_ref`), and
checks contract-major compatibility against its declared `supported` list.

```
python3 skills/finalverify/scripts/final_verify.py \
  --envelope <producer-envelope.json> [--out-dir <dir>] \
  [--supported-majors 1] [--registry specs/final/registry.json]
```

Outcomes per reference follow B-2/B-3 (`valid`, `missing`, `unavailable`,
`stale-hash`, `malformed`, `incompatible`); decision-bearing failures fail
closed. The verifier emits its own envelope (Verifying column) and a
verification report; it never rewrites producer evidence and holds no
verdict authority over producers. Contract: `specs/final/verify/1.verify.md`.
