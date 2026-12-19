# specs/final/ — Final capability specifications (D-α)

Canonical location for **contract-level specifications** that govern the cross-platform behaviors shared by Final capabilities. Established by **D-α (APPROVED, D8.2)**: `specs/final/` is the canonical spec directory; the registry is machine-readable (Option B); capability-local subset specs preserve each capability's specifics; CI drift enforcement keeps the registry and the specs from diverging.

This directory is **normative documentation only**. No capability implements these contracts in this repository as of this writing — D-β's approval record (D8.11) grants **implementation authorization: NONE**.

## Contents

| Path | Contract | Status |
|---|---|---|
| [registry.json](registry.json) | Machine-readable registry of registered contracts, identifiers, and enum sets (drift source). Also carries the canonical eight-stage registry under `"stages"` (read only via `skills/final/scripts/stage_registry.py`) | Final-scoped; extensible |
| [stages/](.) stage contracts | Eight lifecycle stage contracts: [discovery](discovery/1.discovery.md), [requirements](requirements/1.requirements.md), [architecture](architecture/1.architecture.md), [design](design/1.design.md), [planning](planning/1.planning.md), [development](development/1.development.md), [verification](verification/1.verification.md), [delivery](delivery/1.delivery.md) | DESIGNED (P34) |
| [release/1.release.md](release/1.release.md) | Repository-release workflow context: Verification evidence vs approval, decision vocabulary, owner approvals, controls, Delivery checklist | IMPLEMENTED (P44) |
| [output-root/1.output-root.md](output-root/1.output-root.md) | **D-β — Cross-platform output-root contract, Revision 10** (canonical transcription) | **APPROVED** (D8.11) |
| [envelope/1.envelope.md](envelope/1.envelope.md) | **final.envelope/1.0 — Shared capability envelope contract** (B-1/B-2/B-3/B-4/B-5 assembly) | **APPROVED** (D7.4) |
| [capabilities/final.md](capabilities/final.md) | Final capability-local spec: its binding points to the shared D-β boundary | Final-scoped |
| [gate-criteria/1.gate-criteria.md](gate-criteria/1.gate-criteria.md) | **final.gate-criteria/1 — Gate Criteria advisory evaluation contract** (deterministic, non-authoritative; embedded in the verdict, no verdict authority) | **IMPLEMENTED** (P22; wired by P75) |
| [discovery/1.discovery.md](discovery/1.discovery.md) | **final.discovery/1 — Discovery specification contract** (FinalCode first stage → Final orchestration; no verdict authority) | **IMPLEMENTED** (P27) |
| [scripts/](scripts/) | Drift-check tooling (stdlib-only) | P1.5 |

## What a "contract spec" is

A contract spec (e.g. D-β) defines **how final capabilities resolve and write external output roots**: platform default roots, fallback semantics, path-security checks, repository-marker handling, and failure classes. It is capability-agnostic: any future Final capability that writes external outputs binds to it. A **capability-local spec** (e.g. `capabilities/finalcode.md`) records what that one capability adds — its own override argument, its existing root locations, its compatibility guarantees — without restating or modifying the shared contract.

Shared vs. specific boundaries:
- **Shared (in the contract spec):** resolution order, platform roots/fallbacks, Check A/B, C1/C2, failure classes, guarantees/limitations, acceptance tests.
- **Specific (in the capability-local spec):** the capability's override mechanism, its historical root locations, artifact naming, and any capability-scoped compatibility guarantees.

## Decision-state reference (as recorded in the D8 approval chain)

| ID | State |
|---|---|
| D-α | **APPROVED** — `specs/final/` canonical; Option B; registry; CI drift |
| D-β | **APPROVED at Revision 10** (D8.11; implementation authorization: NONE) |
| D-γ | **DEFERRED** — per-run layout baseline; P1 defines no successor/replacement/future-generation semantics |
| H | **DEFERRED** — shared-namespace baseline `finalcode/finaldeploy/`; P1 defines no FinalDeploy semantics and registers no FinalDeploy entries |
| P11 | **APPROVED WITH CONDITIONS** |
| F | **APPROVED** (P11 window only) |
| G | npm channel **APPROVED**; package specifics **PENDING** P8 |

These are non-normative status records carried from the D8 decision register (D8.2…D8.10 matrices).

## Verification

The drift check (`specs/final/scripts/validate-specs.py`, stdlib-only) verifies that this directory's normative content matches the registry's pinned values: contract IDs and versions, platform roots, enum sets, limitation strings, test-index coverage, and the byte-pinned canonical residual-window sentence. Run from the repository root: `python3 specs/final/scripts/validate-specs.py`. It runs as a step in CI (`.github/workflows/ci.yml`) and must pass on a clean tree.
