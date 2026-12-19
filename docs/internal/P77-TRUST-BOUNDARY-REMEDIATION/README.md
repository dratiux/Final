# P77 trust-boundary remediation evidence

This directory records actual executions for the remediation of the P76 review
findings. It is an engineering record, not a security certification.

## Identity

- Baseline / original P75 head: `64885ed6bf907d0bc1f8f12ba5aa9787795be966`
  (PR #17 before P77).
- P77 pre-fix baseline (PR #17 head):
  `64885ed6bf907d0bc1f8f12ba5aa9787795be966`. PR base `main`:
  `11088f6bf9dcb1b09dee69e94b695e8cf39f5d33`.
- Branch: `p75/security-gate-integrity`.

## Pre-fix reproductions

Captured in `pre-fix-reproductions.json` against the code installed in
`/usr/local/lib/final-trusted` (the PR #17 head) and the repository code:

| Finding | Observed before |
|---|---|
| P76-01 | A caller-written proof with zero observations verified `trusted: true` and the protected verdict returned `READY TO SHIP` (exit 0). The same target genuinely returns `NOT READY` with a blocker. |
| P76-02 | A self-written A5 approval plus `FINAL_OWNER_POLICY` downgraded a real `aws-access-key-id` observation to `accepted-risk` and returned `READY TO SHIP`. |
| P76-03 | A genuine proof from a different repository was consumed without `--target` and returned `READY TO SHIP`. |
| P76-04 | An empty repository with no detection evidence accepted `--profile Library` (Optional Security) with no justification. |
| P76-05 | An authenticated-exception record did not produce `BYPASSED`; with trusted proof the result was `PASS`/`READY TO SHIP` and the exception was recorded but ineffective. |
| P76-06 | Findings `[1]` crashed with an `AttributeError` traceback (exit 1). |
| P76-07 | A relative `--security-out-dir` produced `INVALID_EVIDENCE: scanner output unparseable` (exit 3). |

## Post-remediation results

Captured in `after-reproductions.json` against the remediated repository code:

| Finding | Observed after |
|---|---|
| P76-01 | A caller-written proof is never a trusted PASS: `NOT READY`, exit 2, `UNTRUSTED_EVIDENCE`. Only in-process protected execution can set `proof_authenticated`. |
| P76-02 | `--scan-disposition` and `--security-exception-approval` are refused (exit 3): owner identity cannot be verified from a written record. |
| P76-03 | `--security-proof` without `--target` is refused (exit 3). |
| P76-04 | Inconclusive detection refuses every Optional-Security profile; Mandatory-Security profiles remain selectable with the reason recorded. |
| P76-05 | Explicitly unsupported through the CLI (exit 3); no bypass state is presented as executable. |
| P76-06 | Exit 3 with a controlled JSON error (`index 0: finding must be a JSON object, got int`). |
| P76-07 | The scan runs for relative and space-containing out-dirs; the verdict is `NOT READY` (exit 2) rather than an input error. |

## Trust architecture as implemented

- **Integrity** (hashes, digest chain, run binding, manifest) is verified but is
  not authenticity.
- **Authenticity** is only established when the protected component executes the
  scan itself. In this architecture there is no key, signing service or platform
  attestation that the agent cannot also use, so a caller-written proof file is
  diagnostic, never trusted. The trusted path consumes in-memory scan evidence,
  not writable files.
- **Authorization/identity**: a local TTY confirmation cannot be verified from a
  JSON record. No cryptographic owner identity exists, so written approvals and
  dispositions are refused instead of being treated as authorization.
- **Freshness/replay**: trusted evidence is produced per invocation; file proofs
  require `--target` (T4 reconciliation) and a freshness bound.

## Limitations and unverified items

- The protected installation still contains the pre-P77 code: upgrading it
  requires an administrator and was not performed in this session. The
  installed-path pre-fix bypasses are recorded, but the installed-path
  post-remediation behavior could not be re-executed. The P77 unit regression
  proves the deciding input (`proof_authenticated`); the installed trusted-path
  re-test remains pending an administrator upgrade.
- No live owner TTY approval was performed; the interactive gate is not
  exercisable in this session and its human identity is unverifiable by design.
- No cryptographic owner identity is implemented.
- Tampering with the real protected root was not attempted.
