# ADR-005 — Health Score Input and Category Normalization

**Status: PROPOSED** · Date: 2026-12-17 · Workstream E

## Context (both defects reproduced)
1. `health_score.py` crashes on the bare-list shape (`AttributeError`, exit 1 traceback):
   `main()` calls `data.get("findings", [])` unconditionally (`health_score.py:130`),
   while `validate_findings.py` explicitly accepts `{"findings":[...]}` **or** bare `[...]`
   (its docstring/main unwrap) and `verdict.py` iterates the list its caller unwrapped.
2. Alias bug: `normalize()` (`health_score.py:40-44`) checks exact-case membership in
   `DEFAULT_WEIGHTS` first, then lowercases into `ALIASES`. `Security` hits weights;
   `sec` hits alias; but `security`/`SECURITY` miss both (weights keys are capitalized,
   alias table has only `sec`) → silently counted under Maintainability with a warning.
   One Confirmed High: Security 97.0 vs security 97.8 — a real score discrepancy.

## Problem
Three FinalCode scripts, three input tolerances and two category-matching regimes for the
same findings contract; scores depend on the caller's capitalization.

## Options considered
- Document “wrapped-only, exact-case” and reject others: breaks validator-accepted inputs
  and existing callers (router/envelope flows pass lists internally).
- **Normalize once, consistently (recommended):** shared input unwrapping + case-insensitive
  category resolution in `health_score.py`, mirroring validator acceptance.

## Decision (proposed)
1. **Input contract (canonical):** `health_score.py` accepts bare list OR
   `{"findings": [...], "policy_target": ...}` — identical acceptance to
   `validate_findings.py`. `calculate(findings_list)` API unchanged. Invalid shapes
   (non-list/non-dict, non-list `findings`) → clean exit 2 usage error, never traceback.
2. **Category normalization:** strip → case-insensitive match against weight keys
   (canonical spelling wins) → case-insensitive alias map (existing aliases plus
   `security`→Security for clarity) → unknown folds to Maintainability **with warning**
   (existing documented behavior, preserved). The duplicated warning-guard condition is
   rewritten to use the same resolved mapping (single source).
3. **Alias audit:** all current aliases re-checked under the new resolver (code quality,
   error handling, dependencies/deps, typesafety/type-safety, github*, a11y, docs, tests,
   perf, arch, sec, deadcode/dead code) — each must resolve identically regardless of
   case; `Dead Code` dual-counting into Maintainability (documented footnote) unchanged.
4. **No weight/grade changes** (weights and GRADES in `references/health-score.md` are the
   specification; this ADR fixes resolution only).

## Rationale
One normalization contract across validator/scorer/verdict removes a class of
caller-dependent scores while preserving every documented deduction rule.

## Consequences
Scores for previously mis-mapped inputs change (security-cased findings now deduct under
Security) — a correctness fix; any historical scores computed from lowercase-`security`
inputs were understated deductions and are not retroactively restated (historical
artifacts unchanged). Self-test expectation 95.9/A+ (already canonical-case) must not move.

## Alternatives rejected
Exact-case-only contract (breaks validator parity); fuzzy matching (unbounded surprise);
changing weights to mask the bug.

## Security implications
None directly; consistent categorization prevents Critical-security-adjacent findings
from being silently under-weighted via spelling.

## Compatibility implications
CLI input acceptance widens only (previously-crashing input now works); output schema
unchanged; `warnings` may appear for formerly-silent mis-mappings (additive detail).

## Verification criteria (P21)
Bare list and wrapped object produce identical scores; six spelling variants
(`Security/security/SECURITY/sec/Sec/SEC`) resolve identically; unknown category still
warns + folds; existing self-test 95.9/A+ and Dead-Code 94.7 cases unchanged; invalid
shapes exit 2 without traceback.
