# FinalSecurity — Contract Design (PROPOSAL — FSEC reserved-inactive)

**Status: DESIGN PROPOSAL.** FSEC remains `reserved-inactive`; no implementation authorized.

Approved inputs: B-1 Assessing column [APPROVED]; A-2 profile catalog as candidate
`policy_ref` set [APPROVED]; B-3 fail-closed decision-bearing rules [APPROVED];
FinalCode Security Gate precedent — security evidence never issues certification
(D8.2 decision register) [APPROVED].

Proposed design (all [PROPOSAL]):
- Responsibility: security analysis producing evidence artifacts + envelope; never a
  certification verdict. Running inside FinalCode as gate evidence is a consumer
  relationship, not merged authority.
- `policy_ref`: O per B-1 — present only when the capability adopts profiles;
  catalog adoption decision required at promotion (shared 12-name catalog vs own).
- Permissions: read-only over target by default; any write-mode claim requires
  explicit scoped consent mirroring artifact-policy semantics (content-free reuse
  of the pattern, not code import).
- Activation requirements: FSEC tag promotion (C-3), profile-adoption decision,
  evidence-model fixtures (vulnerable fixture, clean fixture, unavailable-evidence),
  false-positive controls.
