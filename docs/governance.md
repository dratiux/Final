# Governance and approvals

Final distinguishes routine work from consequential actions. The more
consequential the action, the stronger the gate.

## Action classes

| Class | Action | Approval |
|---|---|---|
| A0 | Routine reasoning and read-only analysis | None |
| A1 | Stage output approval | Owner |
| A2 | Transition, skip or reopen a stage | Owner |
| A3 | Changes to project files | Owner, scoped |
| A4 | Potentially destructive operations | Owner, explicit |
| A5 | Security-sensitive operations | Owner, explicit |
| A6 | Verification decisions (accepting FAILs, waiving criteria) | Owner or designated reviewer, never the verifying run |
| A7 | Final Delivery approval | Owner |

## Rules

- **Explicit.** Approvals come from your explicit decision. The agent never
  infers consent, and delegated technical choices are recorded as
  recommendations, not approvals.
- **Artifact-bound.** An approval names the exact artifacts and their SHA-256
  digests. If the artifact changes, the approval is invalid.
- **Policy-bound.** Approvals record the governance policy version.
- **Time-bound where needed.** Approvals can expire.
- **Auditable.** Denied, expired and revoked approvals are kept.
- **No self-approval.** The run that produced the subject cannot approve it.
- **No bypass.** Stage commands, the plugin, host adapters and direct engine
  invocation all go through the same governance validation.

## Approval record

`final.approval/1` contains: approval ID, action class, stage, scope, subject
artifacts with hashes, subject digest, decision, status, approver identity and
role, requester/producer identity, timestamps, expiry, conditions, evidence
references, policy version, project ID and invalidation history.

## Authentication evidence

Owner-only approvals created by `owner_approval.py` carry an
`authentication` block: `mechanism` (`local-interactive-tty`), `os_user`
and `authenticated_at`. The block is validated in executable code
(`approval_auth.py`, used by `governance.py`): the mechanism must be the
supported one, the OS user must equal the authorized owner in the owner
policy, and the timestamps must be consistent and not in the future. A bare
`authenticated: true` claim is ignored, and malformed or incomplete evidence
is rejected.

This is a local interactive-owner gate, not a cryptographic identity proof.
Any process running as the same OS user with a terminal could satisfy it; no
non-repudiation is claimed. Validation of a written record can only check its
shape and its claimed OS user against the owner policy; it cannot prove that
the interactive event happened. At consumption the owner policy is therefore
read from a fixed owner-controlled location, never from `FINAL_OWNER_POLICY`
or another caller-selected path.

Because a written approval cannot be authenticated, the verdict does not
accept `security_exception` or scanner dispositions as authorization, even
with a well-formed A5 record. Findings are remediated or evidenced; they are
not downgraded by a JSON authentication block.

## Invalidation

An approval is invalidated when its subject changes, when an upstream revision
invalidates the subject, on expiry, on revocation, or when superseded. The
impact analysis records the cascade.

## Delivery gate

Final Delivery is blocked unless all of the following hold:

- Verification stage approved.
- No blocking blocker.
- Active A1, A2 and A7 approvals bound to the delivery subject.
- Passing control evidence for every required control.

Missing, invalid, stale or unavailable governance evidence blocks Delivery.
There is no alternate path through a stage command, plugin, host adapter or
direct engine call.

## What is not claimed

Approval records are integrity-bound, not cryptographically signed. No
non-repudiation is claimed without a real trusted identity mechanism.
