# P68 Multi-Skill Security Review

Every finding is reported individually. Installation success is not a security clearance.

## 1. `final-architecture` - W013 MEDIUM (1 finding)

| Field | Value |
|---|---|
| Identifier | W013 - "Attempt to modify system services in skill instructions" |
| Severity | MEDIUM (risk level of the skill: MEDIUM) |
| Audit timestamp | 2026-12-18 23:56 |
| Affected source | `skills/final-architecture/references/plugin-sdk/marketplace.md` (describes `finalcode install-plugin` copying files to `~/.config/opencode/plugins/`) |
| Reported behavior | Documentation of operations that could change the local agent environment |
| Root cause | Historical plugin-SDK reference documenting an install command that **does not exist** |
| Reproducible in current source | The text was present; no executable command exists |
| Present in installed copy | Yes (full skill package installed) |
| Classification | **Heuristic; not a vulnerability.** No automatic system modification exists |
| Remediation (P68) | The stale `finalcode install-plugin` command was replaced with an explicit statement that no install command is implemented and installation is an owner operation outside the skill |
| Fresh audit | Not available (platform has not rescanned) |

## 2. `final-verification` - W007 HIGH

| Field | Value |
|---|---|
| Identifier | W007 - "Insecure credential handling detected in skill instructions" |
| Severity | HIGH (skill risk level HIGH) |
| Audit timestamp | 2026-12-18 23:56 |
| Affected source | `skills/final-verification/SKILL.md` (verification engines incl. Security Proof and scanner) |
| Reported behavior | Presence of security-proof/scanner instructions near credential concepts |
| Root cause | Static heuristic over security-tooling instructions |
| Reproducible in current source | It is a description, not an executable defect |
| Present in installed copy | Yes; installed `SKILL.md` is byte-identical to the repository |
| Classification | **Heuristic; no credential value is read, printed or written.** Output rules forbid recording one; the scanner returns metadata only |
| Remediation | None warranted at source: no unsafe behavior identified. Documented. |

## 3. `final-verification` - W011 MEDIUM

| Field | Value |
|---|---|
| Identifier | W011 - "Third-party content exposure detected (indirect prompt injection risk)" |
| Severity | MEDIUM |
| Audit timestamp | 2026-12-18 23:56 |
| Affected source | `references/audit/pr-review.md` change-set review of a user-selected PR |
| Root cause | Inherent: reviewing external content means reading it |
| Classification | **Inherent, mitigated, documented.** Content is untrusted data; dispositions derive from deterministic review, not instructions in the text |
| Remediation | None required beyond the existing trust-boundary rules |

## 4. Parent `final` (unchanged audit)

| Finding | Disposition |
|---|---|
| W007 HIGH | Source remediated (P66); audit not re-run |
| W011 MEDIUM | Inherent, mitigated, documented |
| W013 MEDIUM | Heuristic, not applicable as a product vulnerability |

## 5. Honest status

No finding was suppressed. No fresh audit is available for any skill. Source-level remediation exists only where a real defect was found (parent W007; architecture stale command). No skill is described as secure merely because its installation succeeded.
