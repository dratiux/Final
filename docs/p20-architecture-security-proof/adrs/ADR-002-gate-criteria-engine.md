# ADR-002 — Gate Criteria Engine

**Status: PROPOSED** · Date: 2026-12-17 · Workstream B

## Context
13 gates exist only as topic bullet lists (`references/gates.md:27-160`) plus prose profile
tables (`core/certification-profiles.md`). `verdict.py` consumes findings, never gate
outcomes; PASS/WARN/FAIL per gate is unrecorded agent judgment.

## Problem
No machine-checkable criteria: gate results cannot be recomputed, profile applicability
is prose-only (and internally ambiguous for Open Source, where Accessibility/UI are
neither Mandatory, Optional, nor Ignored), and any future criteria change risks silently
altering verdict behavior.

## Options considered
- Keep prose (status quo): zero risk, zero verifiability. Rejected as the end state.
- Criteria JSON consumed by a new gate-evaluation step whose outputs feed findings/verdict
  construction, with `verdict.py` blocking logic untouched initially. **Recommended.**
- Rewriting `verdict.py` to score gates directly: larger blast radius; deferred until the
  criteria engine proves parity on fixtures.

## Decision (proposed)
Introduce `skills/finalcode/rules/gate-criteria.json` (schema v1) as the single source for
gate definitions, derived mechanically from current `gates.md` + profile tables:

```json
{
  "schema_version": 1,
  "criteria_version": "1.0.0",
  "gates": [{
    "id": "security", "name": "Security", "aliases": ["security gate"],
    "categories": ["Security"],
    "fail_at": "Critical", "warn_at": "High",
    "blocking": {"severities": ["Critical"], "statuses": ["Confirmed"],
                 "security_only": true},
    "profile_applicability": {"API": "optional", "Library": "not_applicable", "...": "..."},
    "required_evidence": ["findings", "security_proof"],
    "checks": [{"type": "judgment", "ref": "references/security-gate.md"}]
  }]
}
```

**Semantics:** `PASS` = evaluated, no finding ≥ warn_at · `WARN` = ≥ warn_at, < fail_at ·
`FAIL` = ≥ fail_at · `NOT_APPLICABLE` = profile applicability excludes the gate (recorded,
never silently skipped) · `MISSING_EVIDENCE` = required evidence absent (never PASS;
maps to exit 3 at verdict time for Security, limitation elsewhere) ·
`INVALID_EVIDENCE` = evidence fails schema/hash validation (fail-closed).
**Blocking (verified against current code):** only Confirmed Critical Security findings
block — this matches `verdict.py:classify()` exactly today, so the criteria file encodes
`security_only: true` for the Security gate and non-blocking defaults elsewhere; a FAIL on
a non-blocking gate surfaces as warnings/limitations, never NOT READY by itself.

**Applicability matrix (justified from current profile tables):** Accessibility +
UI Consistency = `not_applicable` for Library, CLI, Internal Tool, Experimental (already
“Ignored”); `optional` for API (already Optional — an API touching a UI surface must
evaluate them; blanket N/A is rejected); Open Source is **undefined today** (listed in
neither Mandatory/Optional/Ignored) — proposed `optional` pending owner decision, flagged
as an open question rather than silently decided here.

## Rationale
Criteria become diffable, testable, and consumable by validators/verdict without changing
any outcome on day one: parity is proven by golden fixtures (current findings corpora →
identical verdicts before/after), after which prose tables become generated/summarized
views of the JSON (single source, no duplication in `verdict.py`, validators, or docs).

## Consequences
New file + validator rules (schema validation in `validate_skill_integrity` or the drift
validator); `gates.md`/profile docs become views (regenerated or kept in sync by test);
no contract version change required if criteria stay capability-local (B-4 style).

## Alternatives rejected
Embedding criteria in `verdict.py` (duplication, untestable); deriving criteria at
runtime from prose (fragile); blanket N/A for the six proposed profiles (contradicts
API’s Optional status and hides Open Source ambiguity).

## Security implications
Missing/invalid evidence can never pass; Security gate additionally requires ADR-001
proof. Criteria changes become reviewable diffs (tamper-evident via manifest hashes).

## Compatibility implications
Verdict outputs must remain byte-identical on existing corpora (parity gate in P21);
findings schema unchanged; criteria version is independent of contract versions.

## Verification criteria (P21)
Schema self-test (valid/invalid fixtures); parity suite: current eval/benchmark findings
→ identical verdicts/exit codes; MISSING/INVALID evidence never yields PASS; profile
matrix unit tests incl. Open Source decision recorded.
