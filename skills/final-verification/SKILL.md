---
name: final-verification
description: "Verification stage of Final (stage 7 of 8). Runs deterministic verification engines (tests, audit gates, security proof, replay, change-set review, gate evaluation) and produces the verdict artifact plus an acceptance matrix (`final.verification-report/1`). Invoked by /final or independently by /final-verification; it never advances to Delivery on its own and never approves its own output."
---

# Final Verification Stage

Version: 7.0.1
Stage ID: `final.verification` · Order 7 of 8 · Command `/final-verification`
Contract: `specs/final/verification/1.verification.md`

## Purpose

Independently establish whether the change set satisfies the requirements and
the engineering standards, with evidence: automated tests, QA, security
analysis, deterministic review, envelope replay, gate evaluation, regression
analysis and readiness assessment. Specialized engines stay internal.

## Invocation

- `/final-verification` runs only this stage.
- Preconditions: Development outputs complete or explicitly `partial` with a
  rationale; no stale upstream; verification engines available.
- Stops after reporting; never starts Delivery automatically.

## Process

1. Load Project State, the change manifest/record, and the approved
   requirements/design/plan for the acceptance matrix.
2. Execute the verification engines in a deterministic order: project tests,
   the engineering audit gates, gate-criteria shadow evaluation, Security Proof and
   scanner, envelope replay, change-set review.
3. Capture every result with its evidence reference. A process exit code alone
   never proves completion; missing evidence is `not-evaluated`, never pass.
4. Preserve the verdict artifact byte-for-byte with its exit code. Never
   reinterpret, upgrade or downgrade it.
5. Build the acceptance matrix: every acceptance criterion gets
   `pass|fail|not-evaluated` with evidence.
6. Route every FAIL as a finding back to Development with an owner.
7. Validate with `scripts/verification_stage.py --validate report.json
   [--requirements baseline.json]`.
8. Present for A1/A2 and, for accepting FAILs or limitations, A6 by someone
   other than the verifying run. Then stop and recommend Delivery.

## Deterministic helper

```
python3 scripts/verification_stage.py --validate report.json [--requirements baseline.json]
python3 scripts/verification_stage.py --self-test
```

Checks: unique check IDs, result vocabulary, evidence required for pass, verdict
and exit-code consistency, security-state vocabulary, non-overridable critical
security blocker, routed findings, and complete acceptance coverage when a
requirements baseline is supplied.

## Boundaries

- Never modifies the implementation under test.
- Never approves its own output; A6 separation of duties is enforced by
  governance.
- No evidence is fabricated or upgraded.

## Internal references

- `references/README.md` — ownership index for preserved verification knowledge.
- `references/audit-core/`, `references/audit/`, `references/legacy/` — internal
  reference material; not public product documentation.

## Outputs

- `final.verification-report/1`, preserved verdict artifact + `final.envelope`
- Evidence: test logs, verdict bytes/exit code, security proof class, scanner
  manifest, replay results, review dispositions, gate shadow results
- Recommended next stage: `final.delivery`
