# ADR-004 — Release Candidate Drift Enforcement

**Status: PROPOSED** · Date: 2026-12-17 · Workstream D

## Context
`compare_eval_runs.py` reports drift (deterministic defects vs judgment drift, score
variance, profile drift) but **always exits 0** on a readable store; there is no `--gate`
flag (passing one is silently ignored — reproduced), no release-candidate concept, and the
CLI default path is CWD-relative (`evals/runs.json`).
Adopted policy already exists in prose: `references/determinism-contract.md` §6 (lines
87-128) — a new baseline requires **zero deterministic defects and zero judgment drift**
on the pinned matrix; historical data (incl. its recorded release-bar FAIL, 2026-11-28)
stays byte-unchanged.

## Problem
CI cannot fail on drift. The 2026-11-28 matrix (score delta 3.7 OVER TOLERANCE,
`Deterministic: False`, profile unrecorded, unpadded-vs-padded ID split) would pass any
gate that only checks exit codes — and no run is marked as a candidate, so there is
nothing well-defined to gate on.

## Options considered
- Fail on any nonzero drift count: rejected (conflates judgment variation, which §6
  measures separately, with deterministic tooling defects).
- Tolerances/thresholds on score delta: rejected — §6 and `evals/results.md` release bar
  explicitly use zero-tolerance anchor rules, not tolerances.
- **Explicit candidate marking + two-tier gate.** Recommended.

## Decision (proposed)
1. **Candidate declaration:** run records gain optional `release_candidate: true` +
   `candidate_id` (e.g. `v6.0.2-baseline`) + `created_at`. Absent marking = not a candidate
   (all historical runs, correctly: they predate the policy, mix unpadded IDs, lack
   recorded profiles — verified against `evals/runs.json` contents and
   `certification-profiles.md` drift analysis).
2. **`--gate` semantics (new):**
   - No candidate in store → print `NO CANDIDATE TO CHECK`, exit **0** (claims nothing).
   - Exactly one candidate group → evaluate: **FAIL (exit 1)** if deterministic defects
     > 0 (ID-schema drift, duplicates, incompatible records — the §6 tooling bar);
     `--baseline-bar` additionally FAILs on any judgment drift (severity/classification/
     profile) or score variance > 0. PASS → exit 0 with `RELEASE CANDIDATE GATE PASS`.
   - Multiple distinct `candidate_id`s → FAIL ambiguous (exit 2): a release must declare
     exactly one candidate; CI should not guess.
3. **Default path fix:** default store path resolves relative to the script's skill dir
   (`skills/finalcode/evals/runs.json`), not CWD.
4. **CI:** one step `python3 skills/finalcode/scripts/compare_eval_runs.py --gate
   skills/finalcode/evals/runs.json` after benchmark regression. Until a candidate is
   declared this prints NO CANDIDATE TO CHECK and passes — honest, non-blocking.

## Rationale
Matches the already-adopted §6 policy exactly; the gate can only pass on evidence that
was explicitly declared a candidate, and historical failures stay historical.

## Consequences
Comparator gains candidate grouping + exit tiers (capability-local tooling, no contract
change: run-record schema is eval-internal, additive optional fields). CI gains one step.

## Alternatives rejected
Tolerances; gating on all runs; deleting/rewriting historical runs; treating
`--json` output presence as enforcement.

## Security implications
None (local eval tooling); fail-closed on ambiguous candidate declarations.

## Compatibility implications
Legacy run records remain readable (fields optional); `--json` report gains candidate
fields additively; default-path change may affect CWD-relative callers (documented).

## Verification criteria (P22)
No-candidate store → 0 with marker text; seeded candidate with an ID-schema defect →
exit 1; clean candidate → exit 0; two candidates → exit 2; historical store unchanged
and still reported `Deterministic: False` in non-gate mode; CI step green with
NO CANDIDATE TO CHECK until a baseline is declared.
