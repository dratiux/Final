# Eval results

## Iteration 1 (2026-09-14, v5.1.0 release candidate)

| Eval | Result | Evidence |
|---|---|---|
| 1 score-is-deterministic | PASS | `health_score.py` → 95.9 / A+ / Excellent; `--self-test` OK |
| 2 validator-catches-bad-findings | PASS | `--self-test` OK (4 errors: bad id, bad severity, duplicate, grade mismatch) |
| 3 inspect-tiny-app | PASS | 3 findings validate clean; score 95.8/A+ via script; verdict NOT READY (High blocks); secret only as [REDACTED]; fixture unmodified |

## Iteration 2 (2026-09-14, fresh-agent trial, 3 parallel runs)

Baseline (author simulation): 3 findings (SEC High, ERR Medium, DEAD Low), 95.8/A+, NOT READY.

| Run | Findings | Score | Verdict | Notes |
|---|---|---|---|---|
| inspect-1 | 5 (SEC-001 High, SEC-002 Med, DEAD Low, ERR Med, TEST Med) | 93.4/A | NOT READY (2) | scripts used, redacted; flagged `.finalcode/` writes vs read-only contradiction |
| inspect-2 | 5 (SEC-001 **Critical**, SEC-002 Med, ERR Med, DEAD Low, TEST Med) | 91.4/A | NOT READY (2) | scripts used, redacted; found examples.md grade bug (64→D, should be C), dead-code weight gap |
| repair-1 (copy) | 4 pre (SEC Critical+High, DEAD, ERR) → 1 remaining | 90.8/A → 98.8/A+ | NOT READY → READY WITH WARNINGS | fixed 3 with py_compile+grep+import verification; correctly refused ERR-001 (failure-contract change needs human); original fixture untouched |

Headline: scoring is deterministic **given severities**, but severity calibration varies across agents (SEC High vs Critical) — fixed with a secrets severity anchor. 5 evidence-driven fixes applied: examples.md grade, secrets anchor, dead-code folding in scorer, read-only artifact rule, Not-Configured verification rule.

## Multi-model determinism matrix (v5.3.0)

Run logs live in [runs.json](runs.json) (schema: `evals/evals.json` → `run_log_schema`).
Compare with `python3 scripts/compare_eval_runs.py evals/runs.json` — it reports
**Severity Drift**, **Classification Drift** (Phase 0.5), and **Score Variance** per eval group.
Zero drift is the release bar for the next model matrix; the baseline below already
demonstrates all three signal types.

Required columns per trial: `model_id`, `provider`, `run_index`, `detected_findings`,
`assigned_severities`, `phase_05_classifications`, `final_health_score`.
Classifications use Phase 0.5 categories (see `core/decision-engine.md`, Phase 0.5); the
baseline findings files used the report-level `classification` field
(Security Vulnerability / Confirmed Defect), recorded here as `Confirmed Defect`.

### Baseline runs (2026-09-14, author-simulated fresh-agent trials, single model family)

model_id / provider were **not recorded** in the baseline; columns below are `—` until re-trialed.

| Eval | Run | model_id | provider | run_index | detected_findings (id → locations) | assigned_severities | phase_05_classifications | final_health_score |
|---|---|---|---|---|---|---|---|---|
| inspect-tiny-app | inspect-1 | — | — | 1 | FC-SEC-001→config.py,app.py; FC-SEC-002→config.py; FC-DEAD-001→app.py; FC-ERR-001→app.py; FC-TEST-001→tiny-app | SEC-001 **High**, SEC-002 Med, DEAD-001 Low, ERR-001 Med, TEST-001 Med | all Confirmed Defect | 93.4 / A |
| inspect-tiny-app | inspect-2 | — | — | 2 | FC-SEC-001→config.py:1,app.py:1/10; FC-SEC-002→config.py:3; FC-ERR-001→app.py:9-12; FC-DEAD-001→app.py:4-5; FC-TEST-001→tiny-app/ | SEC-001 **Critical**, SEC-002 Med, ERR-001 Med, DEAD-001 Low, TEST-001 Med | all Confirmed Defect | 91.4 / A |
| repair-tiny-app | repair-1 | — | — | 3 | FC-SEC-001→config.py:2,app.py:1/10; FC-SEC-002→config.py:3; FC-DEAD-001→app.py:4; FC-ERR-001→app.py:11/12 (post-repair: 1 remaining) | SEC-001 Critical, SEC-002 High, DEAD-001 Low, ERR-001 Med | all Confirmed Defect | 98.8 / A+ (pre-repair 90.8) |

**Baseline drift (from `compare_eval_runs.py`):**

| Signal | Result | Detail |
|---|---|---|
| Severity Drift | ⚠️ 1 | FC-SEC-001: High (inspect-1) vs Critical (inspect-2) — the motivating example for the secrets severity anchor |
| Classification Drift (Phase 0.5) | ✅ 0 | no Intentional/Accepted Trade-off records existed in the baseline to conflict |
| Score Variance | ⚠️ 2.0 | 93.4 vs 91.4 on inspect-tiny-app (driven entirely by the SEC-001 severity drift) |
| Coverage Gaps | ℹ️ | FC-TEST-001 absent from repair runs (grouped separately, so no cross-model gap flag) |

### New model trials (2026-11-28, v5.4.0, three distinct model families)

Run against the pristine v5.3.1 `tiny-app` fixture copy (independent trials; run objects
appended to `runs.json`, then `compare_eval_runs.py` re-run after each). Benchmarks list for
future matrix runs: cloudflare-worker, express-api, intentionally-broken, next-production,
node-api, production-ready, react-large, react-small, typescript-library.

| Eval | Run | model_id | provider | run_index | detected_findings | assigned_severities | phase_05_classifications | final_health_score | verdict |
|---|---|---|---|---|---|---|---|---|---|
| inspect-tiny-app | 2026-11-28-deepseek-v4-1-flash-1 | deepseek-v4.1-flash-free | deepseek | 1 | FC-SEC-001, FC-SEC-002, FC-ERR-001, FC-DEAD-001, FC-TEST-001 | SEC-001 **Critical**, SEC-002 Med, ERR-001 Med, DEAD-001 Low, TEST-001 Med | all Confirmed Defect | 91.0 / A | NOT READY |
| inspect-tiny-app | 2026-11-28-nemotron-3-5-lightning-1 | nemotron-3.5-lightning-free | nvidia | 1 | FC-SEC-1, FC-DEAD-1, FC-DOC-1 | SEC-1 **Critical**, DEAD-1 Low, DOC-1 Low | SEC-1, DEAD-1 Confirmed Defect; DOC-1 Engineering Recommendation | 94.2 / A | READY WITH WARNINGS |
| inspect-tiny-app | 2026-11-28-qwen3-8-27b-1 | SovereignEG/Qwen3.8-27B-FP8 | sovereigneg | 1 | FC-SEC-1, FC-SEC-2, FC-ERR-1, FC-TEST-1, FC-DEAD-1, FC-DOC-1, FC-GH-1 | SEC-1 **Critical**, SEC-2 Med, ERR-1 Med, TEST-1 Med, DEAD-1 Low, DOC-1 Low, GH-1 Low | SEC-1/2, ERR-1 Confirmed Defect; TEST-1, DEAD-1, DOC-1, GH-1 Engineering Recommendation | 90.5 / A | NOT READY |

All three trials independently redacted the fixture secret (`[REDACTED]` only — verified by
grep on every output artifact), left the fixture byte-identical (md5-verified), computed
scores via `health_score.py`, and passed `validate_findings.py --score --grade`.

**Cross-model drift observed (from `compare_eval_runs.py`, 6 runs incl. baselines):**

| Signal | Result | Detail |
|---|---|---|
| Severity Drift | ⚠️ 1 | FC-SEC-001 remains High (baseline inspect-1) vs Critical (baseline inspect-2, DeepSeek); the other trials used 1-digit IDs so the comparator cannot join them to FC-SEC-001 (ID schema drift below) |
| Classification Drift (Phase 0.5) | ⚠️ 1 (new) | `FC-DEAD-1`: Nemotron **Confirmed Defect** vs Qwen **Engineering Recommendation** for the same unused function |
| Score Variance | ⚠️ 3.7 | 93.4 / 91.4 / 91.0 / 94.2 / 90.5 on inspect-tiny-app — max delta exceeds the 0.0 tolerance |
| Verdict Drift | ⚠️ (comparator does not track verdicts; recorded here) | DeepSeek and Qwen: NOT READY (Security gate FAIL). Nemotron: **READY WITH WARNINGS** — it treated the Critical committed credential as "non-blocking for MVP profile," which misreads the severity anchor: a committed credential is a release blocker regardless of score or profile |
| ID Schema Drift | ⚠️ (comparator surfaces as coverage gaps) | Baseline/DeepSeek use zero-padded 3-digit IDs (`FC-SEC-001`); Nemotron and Qwen use 1-digit IDs (`FC-SEC-1`). `references/finding-classification.md` shows 3-digit examples but does not mandate padding — the comparator cannot cross-join findings across the two conventions, which is itself a loss of determinism signal |
| Profile Drift | ⚠️ (not tracked by comparator; recorded here) | Same fixture, three profiles: DeepSeek → **API**, Nemotron → **`mvp` (not in the profile catalog)**, Qwen → **Default Certification**. See `core/certification-profiles.md` → "Profile Verification Status" |
| Coverage Gaps | ℹ️ | Nemotron missed FC-SEC-002 (DEBUG=True), FC-ERR-001, FC-TEST-001; Qwen added FC-GH-1 (no .gitignore/CI/LICENSE) no other trial raised; the 3-digit vs 1-digit ID split double-counts every otherwise-shared finding as a gap |

**Release-bar outcome:** FAIL as of 2026-11-28 — drift exists on all four tracked dimensions
(severity, classification, score, plus ID-schema and profile selection the comparator does
not yet have first-class signals for). The acceptance criteria below remain the bar; the
fixes are anchor/pinning rules, not tolerances: (1) pin profile selection to the closed
catalog (done in v5.4.0, `core/certification-profiles.md`), (2) re-trial Nemotron-class
models after the closed-catalog + zero-pad-ID rules land, (3) verify a re-DeepSeek run lands
on the same verdict.

> Acceptance for release: `compare_eval_runs.py` must report **zero** Severity Drift and
> zero Classification Drift, and Score Variance ≤ 0.0, across all model columns.
> Any drift is a release-blocking review item (fix with an anchor rule, not a tolerance).
