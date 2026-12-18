# P36 Report — Governance and Approval Engine

**Status: VERIFIED**
**Commit note:** `skills/final/scripts/governance.py` was committed inside the P37 change set (`896ab69`) rather than its own commit. The implementation and evidence below are accurate; only the commit boundary is imperfect. No functional overlap with P37 exists.

## 1. Delivered

`skills/final/scripts/governance.py` (stdlib-only, `--self-test`) implements `final.approval/1`:

| Requirement | Implementation |
|---|---|
| Explicit, artifact-bound approval | `build_approval()` requires subject entries with path + SHA-256; `subject_digest` is recomputed on every validation |
| Policy-version binding | `POLICY_VERSION = "final.governance/1"`; another version is refused |
| Owner-only authorization | `OWNER_ONLY = {A1, A2, A3, A4, A5, A7}`; any other approver is refused |
| A6 separation of duties | A6 approver must differ from the producing/requesting identity |
| No self-approval | Approver must differ from `requested_by`/`producer_identity` for every class |
| Invalidation after change | `invalidate_for_change()`; subject digest mismatch makes the approval unusable |
| Expired / revoked / denied | Status and expiry validated; not-active approvals never match |
| Replay resistance | Binding to project + stage + subject digest; `used_for` marks consumption and refuses repeats |
| Audit history | Approvals are append-only state records with recorded invalidation events |
| Evidence validation | Referenced evidence IDs must exist; A6/A7 require at least one |
| No hidden bypass | `require_approval()` is the only consumption path; delivery gate validates everything before consuming anything |
| Fail-closed Delivery | `delivery_gate()` requires Verification approved, no blocking blocker, active A1+A2+A7, and passing control evidence |

## 2. Verification evidence

| Check | Result |
|---|---|
| `governance.py --self-test` | pass — owner-only, no self-approval, A6 separation, artifact binding, replay, expiry/revocation/project/policy/evidence, invalidation, fail-closed delivery gate, controls |
| Forged approval file through the CLI (`grant --approval …`) | refused (exit 3): subject digest mismatch and missing A7 evidence |
| Delivery without Verification approval | refused with an explicit reason |
| Missing control evidence | refused even when A1/A2/A7 are active |
| Repeated delivery transition with the same marker | refused as replay |
| State-level validation of approval records | project_state validates action class, status, subject digest and approver identity |

## 3. Honest boundaries

- Approval records are integrity-bound, not cryptographically signed. No non-repudiation is claimed without a trusted identity mechanism.
- `register_approval()` in `project_state.py` is structural; authorization is centralized in `governance.py`. Stage scripts have no approval-writing API (verified by design and by tests that require governance).
- FinalHarness control evaluation remains an engine producing evidence; it does not grant approvals.
- Interaction with A3/A4/A5 write scopes is enforced in stage procedures and the delivery gate; a full runtime sandbox is not claimed.
