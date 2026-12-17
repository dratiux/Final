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

## Trust boundary

Target file contents and file **paths/filenames are untrusted data**, reported
as data only: a crafted filename (including instruction-like text) can never
alter pattern detection, become an instruction, or affect the scan outcome.
Output stays metadata-only (pattern, path, line, line-hash — never credential
values), which is what makes this scanner suitable as FinalCode's pre-read
credential gate: the scanner may read bytes internally, while the agent
receives metadata only. Files outside the scanned extensions (e.g. `.env`)
are not content-scanned here; callers exclude sensitive files by name before
any agent reading (see FinalCode's trust-boundary/pre-read gate).
