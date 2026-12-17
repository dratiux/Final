---
name: finaldeploy
description: FinalDeploy — release preparation and authorization verification only. Deployment execution is not implemented or authorized in this build.
---

# FinalDeploy

Prepares releases: hash-pinned manifests gated on a valid FinalHarness
approval artifact, plus rollback plans referencing prior manifests.
`--execute` always refuses — actual deployment is an owner-operated,
separately authorized action outside this capability.

```
python3 skills/finaldeploy/scripts/final_deploy.py --prepare \
  --release-dir <dir> --approval <approval.json> [--run-record <run.json>] \
  [--target <repo>] [--out-dir <dir>]
```

Namespace per H resolution (D8.34): shared D-β root, capability dir
`finaldeploy`. Contract: `specs/final/deploy/1.deploy.md`.
