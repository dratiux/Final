# FinalCode — Determinism Contract

## Execution Metadata

| Field | Value |
|---|---|
| Purpose | Defines exactly which FinalCode outputs are deterministic and which may vary with AI judgment |
| Execution Stage | VALIDATION, EVALUATION, REPORTING |
| Loaded By | SKILL.md, Certification Engine, evaluation tooling |
| Dependencies | `scripts/validate_findings.py`, `scripts/health_score.py`, `scripts/verdict.py`, `scripts/compare_eval_runs.py` |
| Outputs | Deterministic guarantees, comparison semantics, evidence requirements |
| Consumers | All modes, evaluators, release reviewers |
| Applies To | Every audit and every evaluation comparison |

## 1. Deterministic outputs (same validated inputs ⇒ same outputs)

| Output | Mechanism |
|---|---|
| Finding schema validation | `scripts/validate_findings.py` (required fields, enums, duplicates, canonical `FC-<CATEGORY>-<NNN>` zero-padded 3-digit IDs) |
| Health score and grade | `scripts/health_score.py` — one documented formula, rounded to 1 decimal; pure function of (findings, weights). Only `Confirmed` findings deduct. |
| Final verdict and exit code | `scripts/verdict.py` — pure function of the validated findings set, proposed verdict, profile name, attestation, and override records |
| Security-blocker enforcement | Same validated inputs always yield the same blocker set (Checkpoint B) |
| Sorting/serialization of comparator output | Sorted groups/findings; JSON with fixed key order per record type |
| Report structure | Fixed section order in `references/report-format.md` |

Repeated runs of these scripts on byte-identical input produce byte-identical
output. This is verified by script self-tests and repeated-run hash checks.

## 2. AI-judgment outputs (may legitimately vary)

Which findings are detected at all; severity assignment in ambiguous cases
(subject to the explicit anchors, e.g. committed credential = Critical);
Phase 0.5 classification of debatable observations; profile *detection*
from ambiguous project signals; recommendations and narrative. Different
models, or the same model on independent runs, may differ here. Such
variation is **expected model judgment variation**, not a determinism
failure, and must never be hidden by deleting valid findings or forcing
outputs to match.

## 3. Comparator semantics (`scripts/compare_eval_runs.py`)

The comparator separates two classes and never conflates them:

- **Deterministic defects** (contract failures): ID schema drift (same
  finding under `FC-SEC-1` vs `FC-SEC-001`; IDs are normalized for joining,
  raw forms reported), duplicate IDs within a run, schema-incompatible
  records. `summary.deterministic` is True iff zero defects exist.
- **Judgment variation**: severity drift, classification drift, score
  variance (tolerance exactly 0.0 — any delta is reported), profile drift
  (only assessable when runs record `selected_profile`; historical records
  do not, so they report "cannot be assessed"), coverage gaps.
  `summary.cross_model_identical` additionally requires zero judgment
  variation and zero coverage gaps.

Historical datasets are preserved verbatim and re-compared read-only; new
experiments must be stored separately and labeled as such. A failed
historical release bar remains failed until fresh trials pass it — the bar
is `deterministic: true` **and** `cross_model_identical: true` across the
trial matrix, with severity anchors and canonical IDs enforced.

## 4. Profile selection and reproducibility

Given identical inputs (config, CLI flag, detected signals), profile
resolution must be identical: it is a deterministic function once detection
signals are fixed. Detection itself is AI judgment when signals are
ambiguous, so identical repositories can legitimately receive different
profiles from different models. The effective profile must be recorded in
every run log (`selected_profile`) and in the report; without that record,
profile drift cannot be distinguished from missing evidence. Precedence
among config/CLI/detection/default is canonicalized in Checkpoint D.

## 5. Final disposition (Checkpoint F)

Checkpoint C corrected the identified deterministic tooling defects:
canonical zero-padded finding IDs are enforced (`validate_findings.py`),
and the comparator separates deterministic defects from AI judgment
variation. Historical evaluation data (`evals/runs.json`, `evals/results.md`)
remains unchanged; the preserved six-run dataset still contains the
historical ID-schema defects and judgment variation recorded above, and
the historical release bar therefore remains failed on that data. No new
cross-model trials were run for this disposition, and **cross-model
identity/reliability remains unproven**: no claim of complete determinism
or cross-model equivalence is permitted. Deterministic guarantees cover
the tooling (validation, scoring, verdict, comparison) on identical
validated inputs — not identical AI findings across models.

## 6. Prospective acceptance policy — new versioned baseline (Option B, adopted)

This policy is **prospective only**. It does not reinterpret, rewrite, or
re-score historical results: the pre-fix dataset (`evals/runs.json`,
`evals/results.md`) and its recorded release-bar failure remain historical
evidence, byte-for-byte unchanged, including its five ID-schema defects
and judgment variation.

A **new versioned evaluation baseline** may be established for the
remediated tooling in a separate, clearly named run-log file. Its
acceptance rule is:

- **Zero deterministic tooling defects** on the new baseline (ID-schema
  drift, duplicate IDs, schema-incompatible records all zero).
- Canonical `FC-<CATEGORY>-<NNN>` finding IDs enforced at ingestion.
- Every new run record carries `selected_profile` and `profile_source`;
  legacy-format records are excluded from the new baseline, never
  backfilled.
- Judgment variation and coverage differences are **measured and reported
  separately** (severity/classification drift, score variance, profile
  drift, coverage gaps) — they are published evidence, not hidden and not
  required to be zero.
- `cross_model_identical` remains visible as a separate metric but is
  **not** a release gate under this policy.
- No claim of cross-model reliability or equivalence may be made without
  the independent evidence required by §7; author-simulated or
  single-model trials never constitute such evidence.

Distinction of record types: (i) historical pre-fix evidence (immutable,
bar failed); (ii) prospective evaluation of remediated tooling (new
baseline, judged by the rule above); (iii) cross-model reliability
evidence (only via §7-grade independent trials — none exist yet).

## 7. Evidence required for cross-model reliability claims

No claim of cross-model determinism may be made from author-simulated or
single-model trials. Required: fresh, independently executed trials on
pinned fixtures (hash-recorded), run through the canonical scripts
(validation, scoring, verdict), logged with the full run-log schema
including `selected_profile`, showing zero deterministic defects and zero
judgment drift on the pinned matrix. Until then, the honest claim is:
**deterministic tooling around explicitly judgment-dependent findings.**
