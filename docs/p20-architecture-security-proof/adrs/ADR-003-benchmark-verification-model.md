# ADR-003 — Benchmark Verification Model

**Status: PROPOSED** · Date: 2026-12-17 · Workstream C

## Context
Nine benchmark definitions (`benchmarks/benchmarks/*/`) contain only `metadata.json`
(claiming source files like `src/index.ts` exist), `expected-findings.json`, and
`golden-report.md` — **no code under test exists**. `validate-regression.py:47-75` only
checks those JSON/markdown files load; it never replays a pipeline.
Reproduction: node-api expected health **91/A** is irreproducible — actual scorer gives
**100.0/A+** on the expected-findings as-is (entries lack `status`, all skipped) and
**99.0/A+** if forced Confirmed. Profile-verification claims in
`certification-profiles.md` (“Verified By: 9 benchmark suites”) therefore rest on
unverifiable fixtures.

## Problem
Historical claims are presented as verification. CI “benchmark regression PASS” proves
file presence and rule-registry sync only.

## Options considered
- Delete the nine definitions: rejected (destroys provenance/history).
- Invent nine codebases to match goldens: rejected (fabrication; goldens themselves are
  irreproducible, e.g. 91/A).
- **Quarantine + one real pipeline fixture.** Recommended.

## Decision (proposed)
1. Move the nine definitions to `benchmarks/pending/` preserving every file byte-for-byte
   (git mv; provenance header added per-file or in `pending/README.md` stating
   unverified/no-code status and original paths). Validator treats `pending/` as
   **UNVERIFIED** — reported, never counted as pass; CI output distinguishes verified vs
   pending counts.
2. Create one real fixture `benchmarks/tiny-app/` (source derived from the existing
   eval fixture `skills/finalcode/evals/fixtures/tiny-app/`, whose fake credential and
   intended findings are already documented) with a recorded manifest:
   fixture file SHA-256s, deterministic expected pipeline outputs at the *script* layer
   (FinalSecurity observations; health score from the resulting confirmed findings set;
   verdict given attestation/proof per ADR-001 once landed).
3. `validate-regression.py --pipeline`: (a) verify fixture hashes (missing/modified →
   fail); (b) run the deterministic scripts (security scan, health scorer on the
   scanner-derived findings, verdict) — never LLM judgment; (c) compare scores/verdict/
   observation sets exactly; (d) mismatch taxonomy: `FIXTURE_DRIFT`, `STALE_EXPECTED`,
   `SCORE_MISMATCH`, `VERDICT_MISMATCH`, each exit ≠ 0. Default CI mode keeps today's
   structural checks for `pending/` (loadable, clearly labelled UNVERIFIED).
4. `certification-profiles.md` verification table is corrected to reference only
   pipeline-verified evidence (tiny-app + evals), downgrading benchmark-cited rows to
   Unverified/Partial with the quarantine noted.

## Rationale
Honesty over coverage theater: one reproducible fixture proves the pipeline; nine
goldens without code prove nothing and must not lend authority to profile claims.

## Consequences
CI benchmark step gains a `--pipeline` run on tiny-app only (fast, stdlib); historical
goldens remain readable under `pending/`; no contract impact (benchmarks are
repo tooling, not capability contracts).

## Alternatives rejected
Fabricating fixtures to fit goldens; deleting history; leaving validator as-is.

## Security implications
Fixture keeps the documented fake credential (never a real secret); pipeline runs
read-only scripts over a toy tree; no network.

## Compatibility implications
`validate-regression` output shape gains verified/pending counts (additive fields;
consumers: CI logs only). Golden contents unchanged.

## Verification criteria (P22)
`--pipeline` green on pristine fixture; tampering any fixture byte → FIXTURE_DRIFT fail;
stale expected score → SCORE_MISMATCH fail; pending benchmarks reported UNVERIFIED and
excluded from pass counts; profile-verification table matches evidence only.
