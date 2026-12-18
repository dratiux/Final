# P20.5 — Consolidated Decision Register & Traceability

**Status: PROPOSED — READY FOR OWNER APPROVAL** (one item below is OWNER APPROVED;
nothing else in this package is approved). Date: 2026-12-17 · Baseline `36fd0f2…`, clean
tracked tree, this package untracked.

Classifications used: `FACT` (verified in source/contracts), `OWNER APPROVED`,
`OWNER DECISION REQUIRED`, `PROPOSAL`, `DEFERRED`, `OUT OF SCOPE`.

**P20.6:** approval package consolidated in
[Architecture Approval Package](architecture-approval-package.md) — one checklist for the
owner (architecture, Linux-first protected install, Class 0 denial, FinalCode-only denial,
bypass semantics, A2/A3 + T4→T5 acknowledgements, Open Source deferral). No status in
this register changes except D-05 (already OWNER APPROVED); all other proposals remain
unapproved until that checklist is signed off.

## Decision register

| ID | Subject | Source-of-authority evidence | Status | Proposed resolution / consequence | Workstreams | Owner approval? | Closes in |
|---|---|---|---|---|---|---|---|
| D-01 | Class 0 never authorizes trusted PASS/READY via Branch A | P20.3 owner-preferred policy; threat model A0–A2 | PROPOSAL | Class 0 → diagnostic-only, READY denied (exit 3) | A, F | Yes — architecture approval | P21 entry |
| D-02 | Protected installation prerequisite for trusted execution | P20.2 experiments (same-uid writable scanner/proof) | PROPOSAL | Class 1 requires different-owner read/execute-only TCB + protected metadata digests | A, F | Yes | P21 |
| D-03 | FinalCode-only installs cannot produce trusted PASS | No sibling scanner in single-skill installs (verified inventory); fail-closed design | FACT (absence) + PROPOSAL (fail-closed) | Missing scanner → exit 3; exception profiles may still BYPASS via Branch B | A, F | Yes (policy consequence) | P21 |
| D-04 | Bypass limited to five existing optional-security profiles | `certification-profiles.md` Optional Gates (Library/CLI/Open Source/Internal Tool/Experimental) + `verdict.py:80,284-287` | FACT | Preserved exactly; no new exemptions | A, B | No (existing contract) | — |
| D-05 | **Invalid proof + approved bypass = INVALID_EVIDENCE, fail closed (exit 3), no fallback to BYPASSED, reason recorded** | Owner decision P20.5 §2 (**OWNER APPROVED — P20.4.2 ROW 6 — FAIL-CLOSED INVALID PROOF**); consistent with existing malformed-shape blocking (reproduced P20.4.2) | **OWNER APPROVED** | Bypass valid only when no invalid proof supplied; applies to future proof-aware implementation only (runtime unchanged in P20.5) | A | **Already approved** | P21 |
| D-06 | BYPASSED ≠ PASS; bypass establishes no trusted execution/provenance/snapshot | Existing verdict semantics (`security_gate_attested: false` + exception + limitation) | FACT | Preserved; Branch B separate from Branch A | A, B | No | — |
| D-07 | T4 snapshot attestation + T4→T5 residual race | ADR-001 P20.4.1 temporal model | PROPOSAL | READY = scanned bytes + matched at T4; residual window documented, no atomic claim | A | Yes (with architecture) | P21 |
| D-08 | Historical evidence requires revalidation for current-state claims | ADR-001 P20.4.2 modes | PROPOSAL | Consumer re-enumerates + recomputes manifest + compares digest; else historical-only | A, G | Yes (with architecture) | P21/P24 |
| D-09 | Registry optional, audit-only, default-off | P20.2 same-uid forgeability analysis | PROPOSAL | Never a READY gate; safe to operate without persistent state | A | Yes (with architecture) | P21 |
| D-10 | Signing deferred | P20.2/P20.3 key-custody analysis | DEFERRED | Reconsider only on multi-machine/hosted/remote-audit trigger | A | Trigger decision later | Post-P21 |
| D-11 | Open Source Accessibility/UI applicability | `certification-profiles.md`: neither Mandatory/Optional/Ignored listed for Open Source | OWNER DECISION REQUIRED | Proposed Optional pending owner choice | B | **Yes** | P21 (gate criteria) |
| D-12 | Cross-platform protected-install validation | Linux design concrete; macOS/Windows design-only, untested | DEFERRED | P21 validates Linux; macOS/Windows validation hosts required before Class 1 claims there | F | Yes (investment) | P21/P24 |
| D-13 | OpenCode 2.4.5 live compatibility / V2 transforms | Current docs (transform API) vs local 2.4.5 (unverified probes, `plugin/README.md:20`) | PROPOSAL (dual-path, feature-detect) | Live scratch-profile verification required; no claim until tested | F, G | Test-evidence gate, not policy | P23 |
| D-14 | Gate Criteria shadow → Verdict consumption | ADR-002; missing-evidence-never-PASS preserved | PROPOSAL | Shadow + byte-parity first; consumption only after parity and proof readiness | B | Yes (with architecture) | P21+ |
| D-15 | Benchmark quarantine, real fixture, golden authority | ADR-003; 9/9 definitions lack code (FACT); node-api 91/A irreproducible (100.0/99.0 measured) | PROPOSAL | Quarantine byte-preserved; tiny-app pipeline; goldens never self-bless | C | Yes (with architecture) | P22 |
| D-16 | Health input normalization + category mapping | Reproduced defects D-E1/D-E2 (P20) | FACT (defects) + PROPOSAL (fix) | Bare/wrapped parity; case-insensitive weights+aliases; weights/grades unchanged | E | Yes (with architecture) | P21 (parallel) |
| D-17 | Multi-host adapters + installer | ADR-007; host docs verified P20 | PROPOSAL | Thin adapters, journal/managed-blocks/rollback; no host claimed live-tested beyond OpenCode repo-local | G | Yes (with architecture) | P24 |
| D-18 | Skills.sh stale listing/cache | Observed (P16/P19): finalcode page stale post-push; PR #3165 CLOSED unmerged by dratiux (FACT) | FACT (status) + DEFERRED (resolution) | No parity claimed; separate owner/maintainer follow-up; never fed by repeated installs | F, G | Owner action outside P21–P25 unless directed | Separate |

## Final authorization model (summary — normative text in ADR-001 P20.4.2 + P20.5)

**Branch A (PASS):** mandatory-or-not-bypassed ∧ Class 1/2 ∧ TCB verified ∧ proof valid ∧
snapshot T4-valid ∧ completeness ✓ ∧ no blocker ∧ non-Security requirements → `PASS`.
**Branch B (BYPASSED):** five-profile ∧ explicit exception ∧ **no invalid proof supplied** ∧
no blocker ∧ non-Security requirements → `BYPASSED` (proof/snapshot not required;
diagnostic scans remain diagnostic). Invalid proof (any branch context where presented)
→ `INVALID_EVIDENCE` exit 3 (**OWNER APPROVED**). Critical blocker → `NOT READY` (2) in
both branches. Expanded rows: optional+bypass+valid Class 1 proof → Branch A PASS
(exception not invoked); optional+bypass+malformed shape → INVALID_EVIDENCE exit 3
(existing shape precedent + D-05); optional+no-bypass+valid trusted proof → PASS.

## Traceability matrix (claim → evidence → ADR → phase → acceptance test)

| Claim | Source evidence | ADR | Phase | Acceptance test |
|---|---|---|---|---|
| Hand attestation ≠ execution | `verdict.py:156-197`; repro READY exit 0 | ADR-001 | P21 | Hand-written attestation → exit 3 |
| Forged bundle passes integrity-only verify | `final_verify.py:57-73`; repro `verified` | ADR-001 | P21 | Forged proof → exit 3 at verdict |
| Scanner replaceable in current installs | owner/uid perms + tamper experiment (P20.2) | ADR-001 | P21 | Modified scanner digest → fail closed (Class 1 fixture) |
| Snapshot binds exact bytes | `final_security.py:50-110` (no manifest today) | ADR-001 | P21 | Mid-scan mutation → mismatch exit 3 |
| Only Security Critical blocks | `verdict.py` classify/compute (P20 audit) | ADR-002 | P21 | Parity corpus byte-identical |
| Missing evidence ≠ PASS | ADR-002 semantics; verdict exit-3 precedents | ADR-002 | P21 | MISSING_EVIDENCE fixtures never PASS |
| Benchmarks unverified | dirs contain no code; validator load-only | ADR-003 | P22 | `--pipeline` tamper/stale detection |
| Drift gate must be able to fail | comparator always exit 0 (reproduced) | ADR-004 | P22 | Seeded defect candidate → exit 1 |
| Health alias/input defects | reproduced crash + 97.8/97.0 split | ADR-005 | P21 | Bare/wrapped + 6-spelling parity |
| Plugin registers nothing | `plugin/final.js` full read | ADR-006 | P23 | Mock-transform + live scratch-profile tests |
| Hosts need thin adapters only | official host docs (Host Compatibility) | ADR-007 | P24 | Per-host chain byte-parity + uninstall restore |

Every implementation requirement above traces to source evidence or is marked PROPOSAL in
its ADR; no requirement lacks a source.
