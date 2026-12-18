# P44 Governance Closure

**Status: CLOSED for every non-owner prerequisite. A7 remains owner-only.**

## 1. Problem and resolution

The prior release candidate said Verification approval was "not applicable" to a repository release and that control evidence was not evaluated. That was an unresolved governance inconsistency, not an exemption.

Resolution: the repository release is now a governed workflow context with a stable project identity (`prj_final_repository_release`), represented in `specs/final/release/1.release.md` and evaluated deterministically by `skills/final/scripts/release_evaluator.py` against evidence collected by `scripts/collect-release-evidence.py`.

No repository-release exemption from Verification or Governance exists.

## 2. Model

| Requirement | Implementation |
|---|---|
| Stable project context | `project_id: prj_final_repository_release`, Verification → Delivery |
| Exact release artifact set + digest | `release_subject_sha` over release identity, sorted artifact paths/digests and version carriers |
| Verification represented | `final.release-verification/1` + an A1 approval for `final.verification` |
| Evidence for Verification complete | 16 executed checks (all mandatory), 3 applicable controls passing, 1 retired control justified, environment boundary, manifest digest |
| Completion distinct from approval | Evidence `status: complete` is deterministic; approval is a separate owner record |
| Owner-governed approval | A1 (verification), A1/A2/A7 (delivery), all owner-only and artifact-bound |
| Controls evaluated | `CTRL-SEC-001`, `CTRL-REL-001`, `CTRL-ENV-001` = pass; `CTRL-LEG-001` retired with justification |
| Delivery checklist explicit | `DL-C1`…`DL-C6` (contract §9) |
| A0–A7 preserved | Same classes, same owner-only set, same A6 separation |
| Artifact-bound invalidation | Any shipped artifact change changes the release subject digest and invalidates approvals |
| Separation of duties | A6 still requires an approver different from the producing run |
| Replay resistance | Approval binding + governance `used_for`; delivery gate consumes only after all checks |
| Fail closed | Missing/stale/revoked/expired/invalid evidence → blocked |

## 3. Decision vocabulary

`BLOCKED` · `READY_FOR_OWNER_APPROVAL` · `APPROVED` · `REJECTED`.

Current authoritative evaluation (candidate commit `f61e403`, 266 artifacts):

- Decision: **`READY_FOR_OWNER_APPROVAL`**
- Manifest/release subject digest: `sha256:ef14682ae0c81d8c9f8cbc23e62f6d1c02f75ad4e042c0e0ed617501a5464976`
- Delivery gate: **refused** (correct)
- Gate reasons: Verification stage not approved; no active A1 approval for `final.delivery`; no active A2 approval; no active A7 approval.
- External blockers reported separately: protected TCB privileged reinstall/rollback; host live sessions.

`APPROVED` is reachable only if the owner grants the four approvals bound to that exact digest. The evaluator never creates them.

## 4. Required test cases

| Case | Result |
|---|---|
| Repository release with complete Verification evidence | `READY_FOR_OWNER_APPROVAL` (gate refused pending owner) |
| Missing Verification evidence | `BLOCKED` |
| Verification completed but not approved | never `APPROVED`; verification A1 pending; gate refused |
| Missing control evidence | `BLOCKED` |
| Failed control evidence | `BLOCKED` |
| Inapplicable control with documented justification | accepted; without justification `BLOCKED` |
| Missing A1/A2 | `READY_FOR_OWNER_APPROVAL`; gate refused |
| Missing A7 | `READY_FOR_OWNER_APPROVAL`; gate refused |
| Stale approval after artifact modification | invalid owner condition; never `APPROVED` |
| Manifest digest mismatch | `BLOCKED` |
| Attempted Delivery bypass | failing mandatory check claimed complete → `BLOCKED`; `--execute` refused |
| Invalid or incomplete checklist | `BLOCKED` |

All are in `release_evaluator.py --self-test`, which passes. The self-test also proves a fully approved fixture reaches `APPROVED` in memory and that a revoked approval yields `REJECTED`; those approvals are marked TEST-ONLY and are never written to disk.

## 5. What remains owner-only

The four approvals, because granting them is the owner's authority (A7 explicitly). The agent cannot and does not simulate, infer or fabricate them.
