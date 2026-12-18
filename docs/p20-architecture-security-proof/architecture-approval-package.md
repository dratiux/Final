# P20.6 — Final Architecture Approval Package

**Status: PROPOSED — READY FOR OWNER APPROVAL** · Baseline `36fd0f2…` · This package
asks for explicit owner approval of the items in §10. Nothing herein is approved by
default, and no implementation is included.

## 1. Purpose and boundaries

Final is a seven-capability ecosystem (Final router; FinalCode coding/artifact
development producing the verdict artifact; FinalHarness control/approval gate;
FinalVerify replay; FinalReview deterministic review; FinalSecurity read-only scanning;
FinalDeploy preparation-only). One shared engine decides; hosts are thin adapters.
This package seeks approval of: the Security proof model (ADR-001), gate criteria,
benchmark/drift governance, health normalization, OpenCode plugin repair, multi-host
adapters, and the protected-installation prerequisite — as one coherent baseline for P21.

## 2. Approved existing facts (no approval needed; verified in source/contracts)

- Hand-written attestation currently yields READY exit 0 (reproduced P20/P20.1/P20.4.2).
- Forged hash-consistent bundles pass FinalVerify integrity checks (reproduced).
- Only Confirmed Critical Security findings block verdicts today (`verdict.py` classify/compute).
- `security_exception` is honored only for Library/CLI/Open Source/Internal Tool/
  Experimental (`certification-profiles.md` Optional Gates ↔ `verdict.py:80,284-287`),
  blockers still win, recorded as `attested: false` + exception + limitation.
- Envelope spec §6 guarantee boundary: hashes = integrity only, `produced_by`
  self-declared, no signing in v1; B-1 fields fixed (no trust/proof field today).
- Current installs (repo-local/global/clean-copy) are same-uid writable (verified).
- Benchmarks have no code under test; comparator always exits 0 (both reproduced).
- `health_score.py` bare-list crash + `security` mis-mapping reproduced.
- Plugin registers nothing; agents dir documented **plural** upstream, legacy singular
  verified working on local 2.4.5.

## 3. Owner-approved decision (exactly one)

**OWNER APPROVED — P20.4.2 ROW 6 — FAIL-CLOSED INVALID PROOF** (P20.5 §2): invalid proof
+ approved bypass ⇒ `INVALID_EVIDENCE`, exit 3, READY denied, no fallback to BYPASSED,
reason recorded. Applies to the future proof-aware implementation only.

## 4. Architecture proposals requiring approval

ADR-001 hybrid proof (trusted invocation via dedicated `security_proof.py` + hash-linked
bundle + snapshot manifest + trust classes, registry audit-only, signing deferred) ·
ADR-002 gate criteria (shadow-first) · ADR-003 benchmark quarantine + tiny-app pipeline ·
ADR-004 candidate drift gate · ADR-005 health normalization · ADR-006 plugin dual-path
registration + gated agents-dir migration · ADR-007 thin multi-host adapters + safe
installer. Full text in `adrs/`; decision classifications in `decision-register.md`.

## 5. Security guarantees and explicit limitations

**Guaranteed (under stated attacker model):** integrity of evidence vs tampering;
trusted-invocation provenance, target binding, completeness, and snapshot consistency
against **A0** and **A1** — *only* in Class 1 (protected TCB + verified identity).
**Explicitly not guaranteed:** authenticity against A2 code-tampering or any A3;
completeness beyond declared scope; freshness of offline bundles; current-state claims
from historical proof without revalidation; READY from any Class 0 evidence. The
T4→T5 residual race is documented, never claimed away.

## 6. Protected TCB definition (Class 1)

`verdict.py` · `security_proof.py` · `final_security.py` (+pattern set) ·
`validate_findings.py` · `profile_resolution.py` · gate-criteria (once consumed) ·
protected launcher · recorded interpreter + loaded stdlib surface · protected install
metadata. All different-owner, agent read+execute only, digests verified by the protected
launcher before execution, admin-only upgrade/uninstall, fail-closed on any mismatch.
Any member left agent-writable demotes the installation to Class 0. Non-TCB: router,
envelope writer, health scorer, artifact policy (callers/evidence producers, not deciders).

## 7. READY authorization branches

**Branch A (PASS):** eligible trust class ∧ TCB verified ∧ proof valid+bound ∧ snapshot
valid at T4 ∧ completeness ✓ ∧ no Critical blocker ∧ non-Security requirements ✓.
**Branch B (BYPASSED):** five authorized profiles ∧ explicit exception ∧ **no invalid
proof supplied** ∧ no blocker ∧ non-Security requirements ✓ (proof/snapshot not required;
diagnostic scans stay diagnostic). Blockers win in both branches. Compatibility note:
the B-1 envelope has no trust/proof field — P21 preserves the distinction via the verdict
artifact's additive fields + proof artifact reference + limitation entries (no envelope
schema change); envelope-only consumers who never open the proof artifact cannot see
trust_class — recorded as a precise limitation, schema change is a separate future
owner decision, not smuggled into P21.

## 8. Snapshot and historical evidence semantics

T0 enumerate → T1 single-read hash+scan → T2 post-scan reconciliation → T3 proof
verification → T4 final reconciliation → T5 verdict artifact → T6 consumption.
READY claim (exact): *“READY attests that the exact manifest bytes were scanned
successfully and that the target still matched the manifest at T4; it does not assert
the target's state at or after T5/T6.”* Historical bundle verification = integrity of
stored evidence only; current-state claims require consumer-side revalidation
(re-enumerate → recompute manifest → compare digest; reject if inaccessible/incomplete/
mismatched), a new event that never rewrites the historical attestation.

## 9. Threat model and residual risks

Full model in `threat-model.md` (A0–A3, 12 scenarios, P20.2/P20.3/P20.4/P20.4.1/P20.4.2
addenda). Adversarial closure review (this phase): agent-modified scanner/proof/verdict/
patterns/profile/gate-criteria/interpreter-imports/manifest/incomplete-enumeration/
stale-target/invalid-proof-behind-exception/blocker-bypass paths are each either
**prevented** (Class 1 TCB + invocation), **detected** (digest/snapshot/completeness
verification in trusted code), **partially mitigated** (Class 0 degraded labelled mode),
or **out of scope** (A2 code-tampering beyond privilege boundary, A3) — per-path
mitigation + P21 acceptance test mappings are in ADR-001/roadmap. No unresolved path
lacks a named mitigation or explicit out-of-scope classification; hence no approval
blocker beyond the owner decisions in §10.

## 10. P21 bounded implementation scope

Trusted proof runtime + protected TCB installation (Linux reference) + snapshot
manifest/reconciliation + branch authorization enforcement + acceptance suite
(ADR-001 §P21 criteria incl. P20.4.1/P20.4.2 rows); health normalization and gate-criteria
shadow as parallel workstreams (criteria consumption only after parity + proof readiness).
Explicit exclusions: signing, registry-as-gate, macOS/Windows validation, host adapters
beyond OpenCode repair seams, Skills.sh changes, version bumps.

## 11. Deferred decisions

Cross-platform protected-install validation beyond Linux (D-12); signing triggers (D-10);
registry deployment (audit-only, D-09); Open Source applicability (D-11, OWNER DECISION
REQUIRED — does not block P21 proof core if criteria ship with it as Optional-provisional
flagged in-file); Skills.sh stale-listing remediation (D-18, separate owner/maintainer
track); envelope trust-field schema change (future owner decision, not in P21).

## 12. Explicit approval checklist (approve each line independently)

- [ ] **Approve architecture** (ADR-001…007 as the P21 baseline, per Decision Register).
- [ ] **Approve Linux-first protected installation** as the initial Class 1 implementation target.
- [ ] **Approve Class 0 READY denial** (unprotected evidence never authorizes PASS/READY via Branch A).
- [ ] **Approve FinalCode-only trusted-PASS denial** (no sibling/protected scanner ⇒ fail-closed).
- [ ] **Approve documented bypass semantics** (five profiles, BYPASSED≠PASS, blockers win, invalid-proof fail-closed per already-approved D-05).
- [ ] **Acknowledge A2/A3 limitations** (no same-uid tamper protection; privileged compromise out of scope).
- [ ] **Acknowledge T4→T5 residual race** and time-bounded READY claim wording.
- [ ] **Confirm Open Source applicability remains deferred** (or decide it here: Optional recommended).
