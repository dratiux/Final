# P44 Report — Release Governance Closure

**Date:** 2026-12-18 · **Repository:** `/mnt/nubiria/Projects/Final/08_Code`
**Entry baseline:** `b4a6a05` (P43)
**Frozen candidate commit:** `f61e403` (P44 implementation; subsequent commits are evidence reports only)
**Published baseline:** tag `v6.2.1` @ `2d234ac…` (unchanged)
**Classification:** `IMPLEMENTATION_COMPLETE_RELEASE_READY_FOR_OWNER_APPROVAL`

## 1. Baseline and final state

| Item | Entry | Now |
|---|---|---|
| HEAD | `b4a6a05` | `f61e403` (candidate) + evidence-report commit |
| `origin/main` | `2d234ac…` | unchanged; local ahead, nothing pushed |
| `v6.2.1` | `2d234ac…` | **unchanged** |
| Working tree | clean | clean after each commit |
| P31 ancestry | integrated (`5b06ec1`) | still integrated |

Discrepancies found in prior reports are listed in `P44-BASELINE.md` §5; none was silently rewritten.

## 2. Commit references

`d918dac` (P32 docs) · `5b06ec1` (P31 merge) · `52242b3` (P34) · `a02171d` (P35) · `896ab69` (P36+P37) · `7fa10bd` (P38) · `b3f87d7` (P39) · `c946752` (P40) · `22a6ab5` (P41) · `eb8b97a` (P42) · `b4a6a05` (P43) · **`f61e403` (P44 implementation)** · the evidence-report commit containing this file.

## 3. Files changed in P44 (`b4a6a05..f61e403`, 16 files, +1514/−12)

Added: `skills/final/scripts/release_evaluator.py`, `scripts/collect-release-evidence.py`, `scripts/validate-release-docs.py`, `specs/final/release/1.release.md`, `skills/final-verification/references/README.md`, and the P44 evidence reports.
Modified: `docs/upgrading.md`, `docs/v7-implementation/release/RELEASE-CANDIDATE.md`, `scripts/build-delivery-manifest.py`, `skills/final-verification/SKILL.md`, `specs/final/README.md`, `specs/final/registry.json`.

## 4. Design decisions

1. **Repository release is a governed workflow context**, not an exemption: project `prj_final_repository_release`, Verification → Delivery, defined in `final.release/1`.
2. **Verification completion is deterministic; approval is owner-governed.** An A1 approval for `final.verification` is required in addition to complete evidence.
3. **Release subject digest** = SHA-256 over release identity + sorted artifact paths/digests + version carriers. It excludes evidence, approvals and checklist, so there is no circular binding. Every approval binds to it.
4. **Four decision states**: `BLOCKED`, `READY_FOR_OWNER_APPROVAL`, `APPROVED`, `REJECTED`.
5. **Controls are evaluated, not omitted**: three active controls pass on real evidence; the retired control is represented through the existing `state: retired` mechanism with a written justification.
6. **Checklist DL-C1…DL-C6 is explicit.** DL-C6 is owner-dependent, so its absence yields `READY_FOR_OWNER_APPROVAL`, never `APPROVED`.
7. **External blockers are reported separately** and never marked passed.
8. **Manifest scope corrected**: `.opencode/` registration files are shipped and are now included; internal/historical documentation, benchmarks and archives stay excluded by explicit rule.
9. **Knowledge preserved with individual decisions**: 9 integrated references, 2 superseded by Project State, 1 retired with rationale.
10. **Rollback policy is phase-aware** (no tag / local tag / pushed tag / published release / state / TCB) and mechanically validated.

## 5. Tests executed and exact results

Full detail: `P44-REGRESSION-REPORT.md`.

- 40/40 unique deterministic self-test scripts pass.
- Plugin 14/14.
- Stage registry pass; spec drift pass; adversarial drill 25/25.
- Benchmarks structural pass; tiny-app pipeline pass; candidate gate `NO CANDIDATE TO CHECK`.
- Installer suite pass; host surfaces 27 files OK.
- Identity scan 0 hits; 63 documentation links resolve; version sync 11/11.
- Secret scan pass (one documented fake-credential evaluation fixture, justified).
- Delivery manifest: **266/266 artifacts hash-verified**.
- Release evidence: **16/16 checks pass**; controls `CTRL-SEC-001` pass, `CTRL-REL-001` pass, `CTRL-ENV-001` pass, `CTRL-LEG-001` retired-justified.

## 6. Live versus structural validation

| Item | Type | Evidence |
|---|---|---|
| OpenCode agent `final` discovery | **Live** | `opencode --standalone debug agents` in an isolated scratch project |
| Protected TCB classification and digests | **Live, read-only** | `install-trusted.py verify` → Class 1; metadata digests match current sources; interpreter matches |
| TCB privileged reinstall/rollback | **Not executed** | Requires administrator; procedure provided |
| Nine-command TUI listing and invocation | **Structural** | Command files resolve to stages; no interactive TUI available |
| Claude Code / Cursor / Codex / Gemini sessions | **Structural/unit** | Installer suite; no runtimes or sessions |
| Project State, governance, release evaluator | Deterministic tests | Self-tests |

## 7. TCB status

`IMPLEMENTATION_VALIDATED_LIVE_PENDING`. A protected Class 1 installation exists and verifies; all five component digests and the interpreter digest match the migrated sources; root ownership/permissions are correct. A fresh privileged install/upgrade/rollback at the migrated paths remains an administrator action (`P44-TCB-VALIDATION.md`).

## 8. Host status

OpenCode is the only host with live evidence (agent discovery). Nine command files exist and resolve 1:1 to canonical stages; no retired command is exposed; plugin registration is collision-safe and idempotent. TUI command listing and all other hosts are structural only (`P44-HOST-VALIDATION.md`).

## 9. Knowledge traceability

All twelve core documents have individual decisions in `P44-KNOWLEDGE-TRIAGE.md` with original path, purpose, knowledge, dependencies, destination, comparison, gaps/duplicates and decision. No v7 requirement was found missing. The internal ownership index is `skills/final-verification/references/README.md`.

## 10. Manifest and decision

| Field | Value |
|---|---|
| Artifact count | **266** |
| Release subject digest | **`sha256:ef14682ae0c81d8c9f8cbc23e62f6d1c02f75ad4e042c0e0ed617501a5464976`** |
| Version carriers | 11/11 synchronized |
| Decision | **`READY_FOR_OWNER_APPROVAL`** |

Delivery gate output (actual):

```
status: refused
reason: delivery blocked: Verification stage is not approved;
  no active A1 approval for final.delivery subject sha256:5484dd3f…;
  no active A2 approval for final.delivery subject sha256:5484dd3f…;
  no active A7 approval for final.delivery subject sha256:5484dd3f…
```

## 11. Governance status

All non-owner conditions pass. Four owner approvals are missing and are the only reason the gate refuses: A1 `final.verification`, A1/A2/A7 `final.delivery`, all bound to the release subject digest above. None was fabricated. `APPROVED` is reachable only through the owner's explicit decision.

## 12. Remaining owner actions

1. Review this report and `RELEASE-CANDIDATE.md`.
2. Grant the four approvals (A1 verification; A1, A2, A7 delivery) bound to `sha256:ef14682a…` through the governance process.
3. Apply the GitHub description/topics (`§13`).
4. Authorize publication; then run the documented commands.

## 13. GitHub metadata (owner-applied; no settings tool available)

- **Description:** `Final — the parent product and workflow orchestrator for the eight-stage project lifecycle: Discovery, Requirements, Architecture, Design, Planning, Development, Verification, Delivery.`
- **Topics:** keep `agentic-workflows`, `ai-agents`, `ai-development`, `developer-tools`, `software-engineering`; add `project-lifecycle`, `workflow-orchestration`, `skills`.

## 14. Remaining administrator actions

- `sudo python3 scripts/install-trusted.py install --upgrade` then `verify` (and `rollback` only on failure), capturing the evidence template in `P44-TCB-VALIDATION.md`.
- Optional host live sessions on machines where those runtimes exist.

## 15. Classification

### `IMPLEMENTATION_COMPLETE_RELEASE_READY_FOR_OWNER_APPROVAL`

Every non-owner and non-administrative prerequisite has passed. Owner approvals and administrative validations remain explicitly external and are reported, not marked complete.

## 16. No publication performed

No `v7.0.0` tag was created. Nothing was pushed. No GitHub Release was created, edited or published. `v6.2.1` and all published history are unchanged. Deployment execution remains refused by design.
