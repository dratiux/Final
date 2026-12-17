---
name: finalreview
description: FinalReview — deterministic change-set review producing per-file dispositions and a review envelope. No shared findings contract is claimed.
---

# FinalReview

Reviews a declared change set (manifest of files with optional expected
hashes) and classifies each file `reviewed` / `needs-attention` /
`not-evaluated`, emitting a report plus its own `final.envelope` record.

```
python3 skills/finalreview/scripts/final_review.py --target <repo> \
  --manifest changes.json [--out-dir <dir>]
```

Read-only over the target; dispositions are report content, never a
verdict over other capabilities. Contract: `specs/final/review/1.review.md`.
