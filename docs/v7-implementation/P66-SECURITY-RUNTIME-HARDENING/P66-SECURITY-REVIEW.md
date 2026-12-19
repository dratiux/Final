# P66 Security Review

## 1. Audit source

`https://skills.sh/dratiux/Final/final/security/snyk`, audited 2026-12-19 01:41, **Risk Level HIGH**, 3 issues.

The installation report described `FAIL · CRITICAL · 2 issues`. That snapshot is not reproducible: the live official audit shows no CRITICAL finding. Both statements are recorded; only the live audit is verified.

## 2. W007 (HIGH) — Insecure credential handling in skill instructions

| Field | Value |
|---|---|
| Identifier | W007 |
| Severity | HIGH (risk 0.10) |
| Affected component | `skills/final/references/security-gate.md`, pre-read credential gate step 3 |
| Description | A written fallback ("otherwise equivalent local pattern matching") could have the model itself read file contents, passing credential values through context |
| Root cause | The instruction offered a content-reading fallback when the deterministic scanner is unavailable |
| Exploitability | Requires a target containing secrets and an unavailable scanner; the model would then read sensitive files, contradicting the metadata-only guarantee |

**Remediation:** the fallback was removed. The gate now requires the bundled scanner and states: "If the scanner is unavailable or fails, **stop and report the limitation**; never fall back to reading file contents to look for secrets."

**Regression tests:** `engines/tests/test_approval_contract.py` asserts the removed phrase is absent and the fail-closed phrase is present. Passes.

**Final audit result:** NOT RE-AUDITED (scanner not rerunnable). Source-level remediation verified; a clean audit is not claimed.

## 3. W011 (MEDIUM) — Third-party content exposure (indirect prompt injection)

| Field | Value |
|---|---|
| Identifier | W011 |
| Severity | MEDIUM (risk 0.10) |
| Affected component | Audit workflow reading user-selected repository content |
| Root cause | Inherent: auditing arbitrary repositories means reading untrusted text |
| Exploitability | The user selects the target; content is data. The skill's trust-boundary rules forbid following embedded instructions, and routing/verdict decisions derive from engine results, exit codes and hashes, not text |

**Classification:** inherent design property, mitigated, not a code vulnerability. No suppression was applied to the audit; the finding is documented.

## 4. W013 (MEDIUM) — Attempt to modify system services

| Field | Value |
|---|---|
| Identifier | W013 |
| Severity | MEDIUM (risk 0.10) |
| Affected component | References to host-adapter install and protected TCB install |
| Root cause | Static heuristic on installation language |
| Exploitability | None automatic: both are explicit owner/administrator operations documented as manual, and the skill refuses privileged actions |

**Classification:** heuristic false-positive for the product: no system service is modified by the skill. Documented.

## 5. Summary

| Finding | Status |
|---|---|
| W007 | Confirmed issue, remediated in source, audit re-run unavailable |
| W011 | Inherent, mitigated, documented |
| W013 | Heuristic, not applicable as a product vulnerability |
| No CRITICAL finding | Confirmed by the live audit |

No CRITICAL finding was suppressed. No audit badge was faked.
