# P32-F — Governance and Approval Architecture

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Status:** PROPOSAL. Existing mechanisms: `skills/final/scripts/workflow.py` approval gate (AWAITING_APPROVAL → IMPLEMENTATION_PLANNING requires recorded approval) and `skills/finalharness/scripts/harness.py` (control evaluation, fail-closed approval artifacts). Neither is a complete v7 governance model.

## 1. Principles (APPROVED principles, PROPOSAL mechanics)

- Risk-proportional: routine analysis needs no approval; consequential actions do.
- Evidence-bound: an approval binds to exact artifact digests, not to prose.
- No self-approval: the run that produces a subject cannot approve it.
- Separation of duties: governance is authoritative and separate from stage execution.
- Fail closed: missing, stale, expired, revoked or mismatched approval blocks the action.
- Explicit: no inferred, automated, or delegated-to-agent approvals. Delegated technical decisions are recorded as recommendations, never as user-confirmed approvals (existing discovery rule).

## 2. Action classes and risk-proportional gates (PROPOSAL)

| Class | Action | Examples | Approval required | Approver |
|---|---|---|---|---|
| **A0** | Routine internal reasoning/analysis | Reading repo files, classifying a request, computing a plan, running read-only engines | None | — |
| **A1** | Stage output approval | Accepting a discovery baseline, requirements baseline, architecture record, design, plan, development record, verification report, delivery report | Yes, per output revision | Owner |
| **A2** | Transition to next stage (or skip/reopen) | Discovery → Requirements; reopening an approved stage | Yes | Owner |
| **A3** | Changes to project files | Implementation writes, refactors, doc rewrites, file moves/renames in the target | Yes, scoped to an approved plan | Owner |
| **A4** | Potentially destructive operations | Deleting files, rewriting history, reset/force operations, bulk overwrite | Yes, explicit and narrow | Owner |
| **A5** | Security-sensitive operations | Changing the TCB install, trust policy, security engine, scanner patterns, protected paths, credentials handling | Yes, explicit and narrow | Owner |
| **A6** | Verification decisions | Accepting FAIL/limitations, overriding a security blocker, waiving an acceptance criterion | Yes, by someone other than the verifying run | Owner (governance validates separation) |
| **A7** | Final Delivery approval | Authorizing a v7 release package as delivered | Yes, after A1–A6 state is clean | Owner |

Risk proportionality within stages: e.g. a read-only Verification run needs no A3; a Development run that writes needs A3 first; a Delivery run that only prepares a manifest needs A1/A2, while publishing remains outside the stage and owner-only.

## 3. Stage approval matrix (PROPOSAL)

| Stage | A1 output | A2 transition | A3 writes | A4 destructive | A5 security | A6 verification | A7 delivery |
|---|---|---|---|---|---|---|---|
| Discovery | ● | ● | ○ | ○ | ○ | ○ | ○ |
| Requirements | ● | ● | ○ | ○ | ○ | ○ | ○ |
| Architecture | ● | ● | ○ | ○ | ◐ if security architecture changes | ○ | ○ |
| Design | ● | ● | ○ | ○ | ◐ | ○ | ○ |
| Planning | ● | ● | ○ | ○ | ○ | ○ | ○ |
| Development | ● | ● | ● | ◐ when planned | ◐ when planned | ○ | ○ |
| Verification | ● | ● | ○ | ○ | ◐ | ● | ○ |
| Delivery | ● | ● | ○ | ◐ | ◐ | ○ | ● |

● always · ◐ only when the action occurs · ○ not applicable. `/final` itself never grants approval; it requests and records them through governance.

## 4. Approval record `final.approval/1` (PROPOSAL)

```json
{
  "artifact": "final.approval/1",
  "schema_version": 1,
  "approval_id": "APR-0007",
  "action_class": "A2",
  "stage": "final.architecture",
  "scope": "transition final.architecture -> final.design",
  "subject": [{"path": "…/architecture-record.json", "sha256": "…"}],
  "subject_digest": "sha256:…",
  "decision": "granted",
  "status": "active",
  "approver": {"identity": "owner", "role": "project-owner"},
  "requested_by": "run:<run_id>",
  "granted_at": "2026-12-18T00:00:00Z",
  "expires_at": null,
  "conditions": ["…"],
  "evidence_refs": ["EV-…"],
  "invalidated": null,
  "parent_approval": null,
  "notes": "…"
}
```

Rules: `subject_digest` is computed over canonical subject entries (sorted path + sha256); an approval is valid only while every subject hash matches and the record is `active`; `status ∈ {active, invalidated, revoked, expired, denied, superseded}`; records are immutable once written — invalidation creates an append-only event referencing the approval ID.

## 5. Who or what can grant approval (PROPOSAL)

- A0: no approver.
- A1/A2/A3/A4/A5/A7: the project owner (human) only. An agent may *request* and *record* an owner's decision, but the decision text must originate from the owner in the conversation; the agent must not infer consent.
- A6: the owner (or an explicitly designated reviewer), and never the identity that produced the verification run. Governance enforces `approver.identity != run.producer_identity`.
- Controls-based approvals (`CTRL-*`) from FinalHarness remain evidence: they can gate a delivery manifest (`final_deploy.py` already refuses stale approvals), but a control pass is not an A7 approval by itself.

## 6. How approval is recorded and validated (PROPOSAL)

1. Stage completes and emits its record with `approvals_required`.
2. `/final` (or the stage command) presents the subject summary and requests approval.
3. On owner grant, `governance.py` writes `final.approval/1`, indexes it in Project State, and updates the stage to `approved` only if A1 and A2 are both active.
4. Validation at every consumption point: artifact exists, hashes match, status active, not expired, scope matches, approver authorized, separation of duties holds.
5. Rejected/denied: recorded with reason; no state transition; stage returns to `in_progress` or stays `awaiting_approval` per the chosen path.

## 7. What evidence approval binds to (PROPOSAL)

- The exact bytes of each subject artifact (SHA-256), the stage record, and (for A3) the approved plan + the allowed file scope.
- Evidence references used to justify the decision (tests, scans, reports) by ID and hash.
- Any change to a subject after approval changes its digest → approval becomes invalid automatically; the state engine marks it `invalidated` with the new digest recorded.

## 8. Invalidation, denial and revocation (PROPOSAL)

| Event | Effect |
|---|---|
| Subject artifact revised | Approval `invalidated`; downstream stages `invalidated`; transition blocked until re-approval |
| Upstream stage invalidated | Transitive invalidation of approvals on downstream subjects |
| Expiry (`expires_at`) | `expired`; blocked |
| Owner revokes | `revoked`; running stage must stop at its next checkpoint; state `blocked` |
| Request denied | `denied` record; no transition; reasons preserved |
| Superseded by newer approval | `superseded`; newest active approval wins |

Denied or revoked approvals are never deleted; they remain auditable history.

## 9. Preventing self-approval and bypass (PROPOSAL)

- Only `governance.py` writes approvals; stage scripts have no approval API and are tested to fail if they attempt to.
- Producer identity is recorded in every stage record; the validator refuses an approval whose approver identity equals the producer.
- A6 is validated by separation of duties, not by stage assertion.
- Approval requests must reference existing evidence; a "granted" record without a matching subject digest fails validation.
- Replay protection: approvals cannot be copied to a new subject (digest mismatch) or a different project (project_id check).
- Tamper tests: forged approval file, edited subject, expired approval, cross-project replay, self-approval, approval of a later stage, revoked approval → all must be refused (exit non-zero).

## 10. Relationship to existing mechanisms (PROPOSAL)

| Existing | v7 disposition |
|---|---|
| `workflow.py` AWAITING_APPROVAL gate | Absorbed as the approval request point; state machine extended per `P32-PROJECT-STATE.md` |
| `finalharness/scripts/harness.py` + `controls.json` | Retained as **cross-cutting governance infrastructure**: control evaluation produces evidence; approval validation moves into Final's governance engine (or the harness engine is invoked by it). No parallel approval authority. |
| `finaldeploy.py` approval revalidation | Retained inside Delivery stage; still refuses stale/missing approvals and still refuses execution |
| Discovery approval-baseline digest (v6.2.1) | Generalized as the subject-digest binding for all approvals |
| Verdict critical-security blocker | Never overridable by approval; A6 can only accept documented limitations, never upgrade a verdict |

## 11. Governance authority boundaries (PROPOSAL)

- Governance can block, never execute.
- Governance cannot modify stage artifacts; it only records decisions about them.
- No stage can grant itself A6 or A7.
- No approval can make a failing verification pass; approval can accept a documented FAIL state (release decision) but the verdict remains FAIL/NOT READY in the record.

## 12. Test requirements for governance (PROPOSAL)

1. Happy path: A1+A2 active → stage approved.
2. Missing A2 → transition refused.
3. Stale subject digest → refused.
4. Self-approval attempt → refused.
5. A6 by the verifying run → refused.
6. Expired/revoked/denied → refused.
7. Cross-project approval replay → refused.
8. Approval tamper (edited JSON/hash) → refused.
9. Invalidation cascade: revise architecture → design/planning approvals invalidated.
10. No stage script can write an approval (static + runtime check).

## 13. Open questions (OPEN)

- O-P32-11: approver identity model in non-interactive/CI contexts: does an owner-signed approval file count, and what minimal authenticity (e.g., a GPG-signed file) is acceptable? Current proposal: manual owner action only; CI can validate, never grant.
- O-P32-12: whether FinalHarness controls become mandatory evidence for A7 or remain optional per project. Proposal: required only when a project declares a control profile.
- O-P32-13: retention of denied/expired approvals: proposed retain indefinitely (audit), owner may archive.
