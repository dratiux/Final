# P53 Failure Reproduction

## 1. Reported failure (GitHub Actions)

- Step: `Run deterministic script self-tests`
- Script: `skills/final/scripts/engines/security_proof.py`
- Assertion: `assert result["proof_path"] and result["valid"], result`
- Actual: `valid: false`, `trusted: false`, `trust_class: unprotected`
- Reasons: protected root missing (`/usr/local/lib/final-trusted`), scanner unavailable, scanner unavailable: fail closed.

## 2. Controlled reproduction

The host protected installation cannot be removed (and must not be). The pre-fix conditions were reconstructed in a throwaway process by injecting a non-existent protected root and the pre-migration sibling path:

```python
sp.DEFAULT_PROTECTED_ROOT = tmp / "missing-protected-root"
sp._sibling_scanner = lambda: tmp / "old-layout" / "finalsecurity" / "scripts" / "final_security.py"
r = sp.run_scan(repo, tmp / "out")
```

Actual output:

```json
{
  "valid": false,
  "trusted": false,
  "trust_class": "unprotected",
  "reasons": [
    "protected root missing: /tmp/…/missing-protected-root",
    "scanner unavailable",
    "scanner unavailable: fail closed"
  ],
  "proof_path": null
}
OLD ASSERTION WOULD FAIL: True
```

The reason strings are produced by the same code paths as the CI log; only the root path differs because the real `/usr/local/lib/final-trusted` was not touched.

## 3. Why it passed locally

On this machine `classify_installation(/usr/local/lib/final-trusted)` returns `protected`, so `resolve_scanner` returned the protected scanner and the assertion held. The test therefore depended on a privileged host installation.

## 4. Why it failed on CI

A GitHub-hosted runner has no protected installation, and the Class 0 fallback path pointed at `skills/final/finalsecurity/scripts/final_security.py`, which does not exist after the v7 migration. Both the host dependency and the stale path contributed.

## 5. Classification

More than one cause: an improperly isolated unit test **and** a scanner-discovery defect. Both are corrected (see `P53-IMPLEMENTATION.md`).
