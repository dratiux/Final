---
name: finalsecurity
description: FinalSecurity — read-only heuristic credential scanning with redacted, hash-bound observations. Never issues certification verdicts.
---

# FinalSecurity

Scans a target tree for credential-shaped patterns and records redacted
observations (pattern, file, line, line-hash — never secret values) plus
its own `final.envelope` record.

```
python3 skills/finalsecurity/scripts/final_security.py --target <repo> \
  [--profile <catalog-name>] [--out-dir <dir>]
```

Security evidence for consumers (e.g. FinalCode's Security Gate); holding
no certification authority. Contract: `specs/final/security/1.security.md`.
