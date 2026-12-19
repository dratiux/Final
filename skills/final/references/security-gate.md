# FinalCode — Security Gate 2.0 (Full Checklist)

## Execution Metadata

| Field | Value |
|-------|-------|
| Purpose | Defines the exhaustive security checklist for Gate 9 |
| Execution Stage | ANALYSIS |
| Loaded By | Decision Engine, Rule Registry |
| Dependencies | None (standalone) |
| Outputs | Security findings with CVE category, attack vector, impact, mitigation |
| Consumers | Decision Engine, Report Engine |
| Applies To | Security Gate (Gate 9) |

This is the exhaustive checklist for the Security Gate (Gate 9). The Phase 2 table in SKILL.md gives the condensed summary; use this file for the full audit.

Every discovered vulnerability must report: **Severity**, **CVE Category** (if applicable), **Affected Files**, **Attack Vector**, **Potential Impact**, **Recommended Mitigation**, **Verification Method** — in addition to the standard Finding Format fields (Classification will always be "Security Vulnerability").

## Pre-Read Credential Gate (mandatory before content inspection)

Report redaction does not prevent secrets from entering the model context, so the audit begins — **before Phase 1 content inspection** (filenames/metadata only until the gate has run) and re-affirmed at Phase 2 — with a deterministic gate **before any target file is read**:

1. Honor `.finalcodeignore` / `ignorePaths` exclusions first (recorded under "Files Ignored").
2. Inventory filenames only (listing/metadata, not contents) and classify sensitive paths: `.env*` files; private keys (`*.pem`, `*.key`, `*.p12`, `id_rsa*`, `id_ed25519*`); credential files (`credentials*`, `*secret*`, `kubeconfig`, cloud-provider credential/config files); database/connection configuration. Filenames alone are **not** sufficient — a secret can exist in an ordinary source file.
3. Run deterministic local secret-pattern detection over the target with the bundled FinalSecurity scanner (`scripts/engines/final_security.py`) **before reading contents**. If the scanner is unavailable or fails, **stop and report the limitation**; never fall back to reading file contents to look for secrets. Patterns cover cloud key shapes, secret assignments, private-key headers, and database connection URLs with embedded credentials. The scanner may read bytes internally; the agent receives **metadata only** — pattern name, file path, line number, line hash, severity. Never print or pass detected credential values or matching lines into the conversation, findings, or reports.
4. Exclude every flagged file and every sensitive-named file (step 2) from subsequent agent reads. Continue auditing all non-sensitive content normally.
5. Record coverage in the report, distinguishing: fully inspected files; secret-bearing files excluded from model reading; files excluded by `.finalcodeignore`; unreadable files; files not scanned; and pattern-scan limitations. Never silently skip a sensitive file; never weaken criteria because content was excluded.

**Limit of this gate:** it is workflow-enforced, not tool-enforced. It protects only when the scan precedes any read of target contents; if sensitive content was already exposed in this run, disclose that in the coverage report rather than claiming prevention. Pattern matching is heuristic — no matches is not proof that no secret exists (e.g. high-entropy values without recognizable shape, or files outside scanned extensions such as `.env`, which step 2 excludes by name).

## Authentication
- Session handling
- Password handling
- MFA support
- Account enumeration
- Session expiration
- Session fixation

## Authorization
- Role validation
- Permission boundaries
- Privilege escalation
- IDOR (Insecure Direct Object Reference)
- Route protection

## Session Management
- Session token security
- Session timeout configuration
- Concurrent session handling
- Session data storage security
- CSRF protection for session transitions

## Input Validation
- SQL Injection
- XSS (Cross-Site Scripting)
- CSRF (Cross-Site Request Forgery)
- SSRF (Server-Side Request Forgery)
- Command Injection
- Path Traversal
- Open Redirect
- File upload validation

## Secrets Management
- API keys
- Tokens
- Credentials
- Environment variables
- Secret leakage
- Hardcoded secrets

**Severity anchor:** a credential committed to source is **Critical** — it is exposed to everyone with read access to the repository, not just to production attackers. Downgrade only with evidence the value is fake, revoked, or unreachable. A finding that remains **Confirmed + Critical + Security** at verdict time is a non-overridable release blocker under every profile: `skills/final/scripts/engines/verdict.py` forces NOT READY (exit 2) and names the blocker IDs, regardless of profile, severity/classification overrides, or policy settings. The only legitimate escape is evidence-based reclassification *before* the final layer (fake/revoked/unreachable, recorded in the finding), never a profile or override. A `security_exception` is not authorization: the available owner mechanism is a local TTY confirmation whose written record cannot be verified at consumption time, so the verdict refuses exceptions and scanner dispositions rather than trusting a JSON authentication block. There is no READY TO SHIP through a bypass.

## Dependency Security
- Known vulnerable packages
- Deprecated packages
- Supply-chain risks
- Version security

## API Security
- Authentication
- Authorization
- Rate limiting
- CORS
- Security headers
- Input validation
- Output sanitization

## Frontend Security
- `dangerouslySetInnerHTML` (or framework equivalent)
- Unsafe HTML
- DOM injection
- CSP (Content Security Policy) compatibility

## Backend Security
- Error leakage
- Stack traces exposed to clients
- Logging of sensitive information
- Secure defaults

## Deployment Security
- Production configuration
- HTTPS enforcement
- Debug mode left enabled
- Environment separation (dev/staging/prod)
- Security headers
- Hosting-platform configuration (e.g. Cloudflare/Vercel settings, when applicable)

## Cloud Configuration
- IAM roles and permissions
- Storage bucket policies
- Database access controls
- Network security groups
- Encryption at rest and in transit

## Rate Limiting
- API rate limiting configuration
- Brute force protection
- DDoS mitigation measures
- Throttling policies

## Security Headers
- Content-Security-Policy
- X-Frame-Options
- X-Content-Type-Options
- Strict-Transport-Security
- X-XSS-Protection
- Referrer-Policy
- Permissions-Policy

## Environment Configuration
- Environment variable validation
- Secret rotation policies
- Debug mode in production
- Logging level configuration
- Feature flags security

---

## Security Evidence Rules

Never report a category as **clean** unless objective evidence exists to support that conclusion.

Differentiate between **Verified** and **Assumed** security status:

- If dependency scanners were not executed, state: "Dependency vulnerability scan not executed. Static repository inspection found no obvious vulnerable patterns."
- If runtime security testing was not performed, state it explicitly.
- Never claim a clean security posture without evidence.

---

## Security Summary Ratings

Every report's Security Summary rates each of the fourteen categories below as **clean** or **N findings**, then assigns an overall Security Rating:

- Authentication
- Authorization
- Session Management
- Input Validation
- Secrets
- Dependencies
- API Security
- Frontend Security
- Backend Security
- Deployment Security
- Cloud Configuration
- Rate Limiting
- Security Headers
- Environment Configuration

**Overall Security Rating scale:** `A+` `A` `B` `C` `D` `F`

Base the rating on the severity and count of confirmed Security Vulnerabilities found across all fourteen categories — e.g. any unresolved Critical vulnerability caps the rating at `D` or `F`; a clean sweep with no findings earns `A+`. Never assign the rating arbitrarily; it should be traceable to the findings listed in the Security Summary and the FINDINGS section.
