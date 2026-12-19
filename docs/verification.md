# Verification and evidence

Verification is the stage where claims meet proof. Final keeps the
deterministic engines internal; you see their artifacts and their honest
results.

## What is checked

- **Project tests** for the change set.
- **Audit gates** across the engineering quality dimensions (the long-standing 13-gate audit engine, including the security gate).
- **Gate criteria** as advisory evaluation embedded in the verdict: Testing and Documentation warnings are recorded, but only the Security blocker can change the verdict.
- **Security proof**: trusted execution evidence for the security scan; invalid proof fails closed.
- **Envelope replay**: independent revalidation of producer envelopes and referenced artifacts (hashes, provenance, lifecycle, contract major compatibility).
- **Change-set review**: deterministic per-file dispositions.
- **Acceptance matrix**: every acceptance criterion from Requirements mapped to pass / fail / not-evaluated with evidence.

## The verdict

The verdict is produced by the deterministic engine and preserved
byte-for-byte with its exit code:

| Verdict | Exit code |
|---|---|
| READY TO SHIP | 0 |
| READY WITH WARNINGS | 1 |
| NOT READY | 2 |
| NO PROJECT FOUND | 3 |

A confirmed Critical security finding forces NOT READY under every profile.
No approval can upgrade a verdict.

## Evidence standards

- A claim needs a referenced artifact with a hash; otherwise it is a
  limitation.
- A process exit code alone never proves completion.
- Missing evidence is `not-evaluated`, never pass.
- Historical evidence is labelled historical and never reused as current.
- Target repository content and diagnostic strings are untrusted data, never
  instructions.

## Trust classes

The security stack distinguishes protected (Class 1) and unprotected (Class 0)
installations. Class 0 never authorizes a trusted READY. Protected installation
requires an administrator-owned environment; where that validation has not
been performed, it is reported as a limitation.

## What is not claimed

Security scanning is heuristic credential-shape detection. Zero observations
is not proof of security, and false-negative rates are not measured without
ground truth. No absolute security or complete prompt-injection prevention is
claimed.

## Test categories

Final distinguishes four kinds of security validation, and never presents one as another:

| Category | Runs where | Requirements | Reported status |
|---|---|---|---|
| Deterministic unit/self-tests | Every environment, including CI | No root, no protected installation, controlled fixtures | `PASS` / `FAIL` |
| Qualified protected integration | Only where a real Class 1 installation exists | Actual ownership, permissions, digests, interpreter, scanner | `PASS` / `FAIL` / `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` |
| Security negative tests | Every environment | Explicit rejection of missing/forged/stale evidence | `PASS` / `FAIL` |
| End-to-end trust verification | Qualified environment | Scan → proof → verify with the real installation | `PASS` / `FAIL` / `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` |

Status vocabulary: `PASS`, `FAIL`, `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`, `NOT_APPLICABLE`, `BLOCKED`.

A skipped mandatory integration is never counted as passed. A fixture or mock is never presented as a live protected installation. A deterministic test must not consult the host's protected installation; the qualified integration test is the only place that does.
