# ADR-008 — Unified Final Product & FinalCode Re-Architecture

**Status: IMPLEMENTED (P27)** · Date: 2026-12-18 · Workstream: Product UX

## Context

After P21–P26 the ecosystem had strong deterministic engines (Security
Proof, shadow Gate Criteria, executable benchmark pipeline, hardened
Health Score, candidate gate) but a fragmented user experience: `/final`
meant “route this repository to FinalCode certify”, `/finalcode` competed
as a second primary entry point, and FinalCode presented as an independent
audit product (Inspect/Repair/Refactor/Certify) whose Phase 0 classified
repositories rather than discovering user intent. There was no adaptive
interview, no structured specification artifact, no discovery completion
gate, and no workflow state/approval/resume model in the Final parent.

## Decision

1. **Final is the single user-facing product; `/final` is the primary
   command.** Final classifies each natural-language request (proportionate
   routes: explanation, lightweight fix, existing-repo inspection, full
   discovery), orchestrates internal capabilities, reports milestone
   progress honestly, and owns the approval gate. Implemented as
   `skills/final/scripts/workflow.py` (deterministic state machine +
   routing plan + evidence-gated completion) used by the Final skill.
2. **FinalCode is rebuilt as Final’s internal first stage**:
   Discovery → Requirements Engineering → Solution Architecture →
   Implementation Planning → Handoff to Execution. Implemented as
   `skills/finalcode/scripts/discovery.py` plus `references/discovery.md`:
   project-type-aware adaptive questioning (small groups, never dozens),
   a structured `final.discovery-spec/1` artifact (20 sections), explicit
   decision statuses (confirmed / recommended_default / pending /
   deferred / not_applicable — assumptions are never silently “confirmed”),
   contradiction detection, and a discovery completion gate that blocks
   approval while material decisions are pending.
3. **Authority reconciliation (no silent transfers):** workflow authority
   (what runs, in what order, what is presented, what needs approval)
   belongs to Final. Deterministic computation authority is unchanged:
   the verdict artifact, Security Proof classes, envelope contracts, and
   TCB bits inside `skills/finalcode/scripts/` and the protected
   installation are byte-untouched by P27. FinalCode-the-capability no
   longer *presents* as an independent product, but its engine scripts
   remain the internal machinery the Final workflow invokes at the
   verification stage. Gate Criteria stays shadow/non-authoritative;
   FinalDeploy still refuses execution; FinalSecurity stays read-only.
4. **Commands:** `/final` is primary everywhere (plugin templates, repo-local
   commands, host adapters). `/finalcode` remains registered only as a
   restricted internal/advanced entry (direct discovery-stage invocation
   and maintenance), explicitly documented as non-primary. Collision-safe
   registration semantics from P25/P26 are preserved.
5. **Continuity:** hosts do not guarantee cross-session memory; the
   approved discovery spec and workflow state JSON are the explicit
   resume artifacts (`final.discovery-spec/1`, workflow `to_dict`).

## Consequences

- New internal artifact contract `final.discovery/1`
  (`specs/final/discovery/1.discovery.md`, registry entry; FinalCode
  produces, Final consumes — no verdict authority attached).
- New deterministic engines + tests (`discovery.py`, `workflow.py`);
  existing engine contracts byte-preserved; protected TCB untouched.
- User-facing docs repositioned (README, both SKILLs, plugin/host
  templates, installer block texts) without renaming capability ids.
- Ecosystem release advances to v6.2.0 locally (v6.1.0 tag retained as
  the prior local preparation point); capability/contract versions
  unchanged (FinalCode skill version remains 5.5.0 — its tooling derives
  declared version from SKILL.md, and its stable internal contracts are
  preserved).

## Alternatives rejected

- Rename-only rebranding of FinalCode (mandate-prohibited; leaves the
  independent workflow intact).
- Moving/duplicating verdict or proof logic into Final (would break the
  protected TCB boundary and ADR-001 semantics).
- A generic questionnaire for every project (violates adaptive discovery;
  project-type packs + applicability rules instead).
- Promoting Gate Criteria or discovery completion into verdict authority
  (deferred policy territory; P27 keeps both non-authoritative).

## Verification criteria (P27.7)

Deterministic suites for classification, adaptive questioning, domain
applicability (ecommerce/SaaS/marketplace/content/portfolio/existing-app/
frontend-only/integrations/permissions), contradiction detection,
completion gate, approval flow, state transitions, resume, evidence-gated
completion, and proportionate routing; full P21–P26 regression green;
protected TCB parity unchanged; live host claims limited to previously
verified surfaces (OpenCode discovery; factory invocation still not
live-demonstrated — retained limitation).
