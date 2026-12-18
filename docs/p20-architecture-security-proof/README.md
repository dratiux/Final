# P20 — Architecture & Security Proof Design Package

**Status: PROPOSED — for owner review. No implementation is included in this package.**
Date: 2026-12-17 · Baseline: `main` @ `36fd0f283223040714933ce789bfc8d122a8a9eb` (clean tree;
product release `v6.0.2` = tag `49da363a…` → commit `82830ca…`, plus the P17 branding and
merge commits on `main`).

This package is the design foundation for the next development cycle (P21–P25). It was
produced by direct source inspection and reproduction of the reported defects (commands and
results recorded in [Architecture Assessment](architecture-assessment.md) §6). It changes no
runtime behavior, contracts, or versions.

| Document | Contents |
|---|---|
| [Architecture Assessment](architecture-assessment.md) | Current-state architecture, execution flows, confirmed defects, existing controls, trust boundaries, technical debt |
| [Security Threat Model](threat-model.md) | Attack scenarios for the Security Gate proof chain (Workstream A2), residual risks, recommended controls, verification tests |
| [Host Compatibility](host-compatibility.md) | Official per-host conventions (OpenCode, Claude Code, Cursor, Codex, Gemini CLI), adapter contract, installer safety model, host-isolation tests |
| [Contract Impact Matrix](contract-impact.md) | Per-change contract/schema/compatibility/versioning/migration analysis |
| [Roadmap & Risk Register](roadmap.md) | P21–P25 plan with dependencies, commit boundaries, acceptance criteria; risk register |
| [Decision Register](decision-register.md) | **P20.5 authoritative register** — every open P20 decision classified (FACT / OWNER APPROVED / OWNER DECISION REQUIRED / PROPOSAL / DEFERRED / OUT OF SCOPE) with traceability matrix |
| [Architecture Approval Package](architecture-approval-package.md) | **P20.6 owner decision package** — guarantees/limits, TCB, branches, snapshot semantics, P21 scope, deferred items, and the explicit approval checklist |
| [ADRs](adrs/) | ADR-001 Security Execution Proof · ADR-002 Gate Criteria Engine · ADR-003 Benchmark Verification Model · ADR-004 Release Candidate Drift Enforcement · ADR-005 Health Score Input and Category Normalization · ADR-006 OpenCode Plugin Registration · ADR-007 Multi-host Adapter Architecture |

Reading order for reviewers: this index → Threat Model §3 (recommended proof design) →
ADR-001 → Roadmap. All decisions are marked **PROPOSED**; nothing herein is approved until
the owner accepts the corresponding ADR.

**P20.1 resolution (2026-12-17):** ADR-001 is finalized as **PROPOSED — READY FOR OWNER
APPROVAL**. The P20 registry-as-authenticity-gate element is superseded: the primary
mechanism is independent invocation by the trusted verdict path (Option B) over a
hash-linked proof bundle (Option A) with explicit target/completeness binding; the local
registry is demoted to optional audit-only, and signing (Option D) is deferred with
rationale. See ADR-001 “P20.1 Resolution” and the Threat Model addendum.

**P20.2 resolution (2026-12-17):** ADR-001 status is now **PARTIALLY RESOLVED —
ADDITIONAL TRUST BOUNDARY REQUIRED**. Scanner integrity against A1 cannot be established
in the current same-uid deployment model (repo-local/global/clean-copy installs are all
agent-writable; experiments in the Threat Model addendum); the target-snapshot design is
fully resolved (single-read hash-and-scan manifest). Proofs carry a mandatory
`trust_class`; guaranteed trusted-invocation claims require a protected installation
(different-owner or equivalently immutable), which is an owner decision before P21.

**P20.3 resolution (2026-12-17):** trust policy finalized as PROPOSED — Class 0
Unprotected (diagnostic-only, READY denied), Class 1 Protected Local (eligible after
full verification), Class 2 External Trusted (future); protected-installation
architecture specified per OS (Linux concrete; macOS/Windows design-level, untested);
registry optional audit-only default-off; signing deferred with explicit triggers.
Package status: **PARTIALLY RESOLVED — PROTECTED INSTALLATION DESIGN INCOMPLETE**
(cross-platform verification remains). See ADR-001 “P20.3 Resolution”.

**P20.4.1 resolution (2026-12-17):** exception semantics closed against the existing
contract (five optional-security profiles; BYPASSED ≠ PASS; blockers win; invalid proof
blocks fallback); snapshot claim finalized as a **time-bounded T4 attestation** with
explicit T0–T6 semantics and a revalidation requirement for historical-proof consumption.
See ADR-001 “P20.4.1 Resolution”. Package status unchanged (cross-platform gaps remain).

**P20.4.2 resolution (2026-12-17):** authorization is split into disjoint **Branch A
(trusted PASS)** and **Branch B (approved BYPASS)** — Branch B requires no proof/snapshot
and never implies PASS; the combined-formula reading is superseded. Historical bundle
verification (integrity only) is separated from current-state revalidation (fresh
recompute-and-compare event). One item remains **OWNER DECISION REQUIRED**: invalid proof
presented alongside an approved bypass (fail-closed blocking recommended as PROPOSAL;
existing evidence covers malformed attestation *shape* only). See ADR-001 “P20.4.2
Resolution”.

**P20.4 resolution (2026-12-17):** attacker model A0–A3 corrected with explicit OS
privilege assumptions; the complete Class 1 TCB is inventoried from the actual import
graph (verdict stack + proof + scanner + interpreter + protected metadata — an
unprotected TCB member demotes the install to Class 0); snapshot semantics are finalized
(single-read byte binding + verdict-time reconciliation; READY means scanned **and**
still-matching, residual window documented); `security_exception` is contract-traced to
the five optional-security profiles and preserved as BYPASSED (never PASS); the final
authorization truth table and P21 entry checklist are in ADR-001. Cross-platform
protected-install validation remains outstanding (Linux design concrete; macOS/Windows
design-only), hence PARTIALLY RESOLVED.
