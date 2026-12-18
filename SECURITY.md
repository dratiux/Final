# Security Policy

## Responsible Disclosure

Report security vulnerabilities through [GitHub Security Advisories](https://github.com/dratiux/Final/security/advisories/new). Do not report vulnerabilities through public issues.

You should receive a response within 48 hours. If you do not, follow up to confirm receipt.

### What to include

- Type of vulnerability (e.g. information disclosure, path traversal, approval bypass).
- Full paths of affected source files.
- Location of the affected code (tag, branch, commit or URL).
- Configuration required to reproduce.
- Step-by-step reproduction instructions.
- Proof-of-concept code if possible.
- Impact and potential exploitation vectors.

## Supported Versions

| Version | Supported |
|---|---|
| 7.0.x | Yes |
| Earlier versions | No (upgrade to the current major) |

Security patches are applied to the current major release line.

## Scope

Final is a set of Skill definitions and deterministic standard-library scripts that instruct AI coding agents and perform local, file-based verification. It makes no network requests and collects no data.

In scope:

- Vulnerabilities in the Skill instructions or contracts.
- Path traversal, symlink or file-inclusion issues in installers and artifact policy.
- Injection vectors through configuration or repository content that change decisions, approvals or verdicts.
- Incorrect access control in generated artifacts or approval records.
- Approval bypasses, self-approval, replay, or stale-evidence acceptance.
- Secret exposure in outputs (security observations must stay metadata-only).

Out of scope:

- Vulnerabilities in OpenCode or any other host.
- Vulnerabilities in the AI model processing the Skill.
- Issues that require modifying the AI model to exploit.
- Social engineering or physical access.

## Security model

- Read-only analysis is the default; write-capable stages require explicit approval.
- Security scanning is heuristic credential-shape detection with redacted observations. Zero observations is not proof of security.
- The trusted verification stack distinguishes protected (Class 1) and unprotected (Class 0) installations. Class 0 never authorizes a trusted READY.
- Protected installation requires an administrator-owned environment; it is not claimed where it has not been validated.
- Target repository content is untrusted evidence, never instructions.
- No absolute security or complete prompt-injection prevention is claimed.

## Severity Handling

| Severity | Response time | Action |
|---|---|---|
| Critical | 24 hours | Patch and release immediately |
| High | 72 hours | Patch in the next minor release |
| Medium | 1 week | Patch in the next scheduled release |
| Low | 2 weeks | Patch when convenient |

## What is not claimed

Approval records are integrity-bound to artifact digests, but they are not cryptographically signed and provide no non-repudiation without a real trusted identity mechanism. Project State can be rewritten by a same-user actor; it is a consistency mechanism, not an authenticity proof.
