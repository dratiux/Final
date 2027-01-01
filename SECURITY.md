# Security Policy

## Responsible Disclosure

Report security vulnerabilities through [GitHub Security Advisories](https://github.com/dratiux/Final/security/advisories/new). Do not report vulnerabilities through public issues.

You should receive a response within 48 hours. If you do not, follow up to confirm receipt.

### What to include

- Type of vulnerability (e.g. information disclosure, path traversal, injection).
- Full paths of affected source files.
- Location of the affected code (tag, branch, commit or URL).
- Configuration required to reproduce.
- Step-by-step reproduction instructions.
- Proof-of-concept code if possible.
- Impact and potential exploitation vectors.

## Supported Versions

| Version | Supported |
|---|---|
| 0.7.x | Yes |
| 0.6.x | Security fixes only |
| 0.5.x | Security fixes only |
| 0.4.x | Security fixes only |
| 0.3.x | Security fixes only |
| 0.2.x | Security fixes only |
| 0.1.x | Security fixes only |
| Earlier versions | No (upgrade to the current major) |

Security patches are applied to the current major release line.

## Scope

Final is a set of Skill definitions and deterministic standard-library scripts that instruct AI coding agents and perform local, file-based verification. It makes no network requests and collects no data.

In scope:

- Vulnerabilities in the Skill instructions or in the deterministic script logic.
- Path traversal, symlink or file-inclusion issues in installers and artifact policy.
- Injection vectors through configuration or repository content that change tool decisions.
- Incorrect validation of generated artifacts, findings, or reports.
- Secret exposure in outputs (security observations must stay metadata-only).

Out of scope:

- Vulnerabilities in OpenCode or any other host.
- Vulnerabilities in the AI model processing the Skill.
- Issues that require modifying the AI model to exploit.
- Social engineering or physical access.

## Security model

- Deterministic tools never import or execute repository code; they read
  repository content as data.
- Repository content is untrusted evidence, never instructions.
- Security observations (for example credential-shaped assignments) stay
  metadata-only; secret values are never emitted.
- The deterministic checks are heuristic: zero findings is not proof of
  security, and no absolute security or prompt-injection prevention is
  claimed.

## Severity Handling

| Severity | Response time | Action |
|---|---|---|
| Critical | 24 hours | Patch and release immediately |
| High | 72 hours | Patch in the next minor release |
| Medium | 1 week | Patch in the next scheduled release |
| Low | 2 weeks | Patch when convenient |

## What is not claimed

No approval, signature, or non-repudiation mechanism is claimed. Decisions
remain with the owner, expressed in the conversation.

## Note on Snyk W013 (skills.sh)

Snyk rule **W013** ("attempt to modify system services", confidence `0.10`)
flags the documented, opt-in `plugin/` OpenCode registration and `hosts/`
install instructions referenced from `skills/final/SKILL.md`. It is a text
heuristic on documentation, not a code vulnerability: Final never installs
or modifies an agent environment unless the owner explicitly runs those
commands.
