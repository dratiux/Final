# FinalCode — capability-local spec (D-α)

**Capability:** `finalcode` (the `skills/finalcode/` Skill; repository identity remains **FinalCode**).
**Governing shared contract:** `specs/final/output-root/1.output-root.md` — **D-β Revision 11 (APPROVED)**. Registry entry: `specs/final/registry.json` → `contracts["final.output-root"]`.

## 1. What this file records

Only what is **FinalCode-specific**: FinalCode's binding points to the shared D-β output-root boundary — its override argument, its existing root locations, its compatibility guarantees — plus a minimal set of non-normative deferred-decision markers. It does **not** restate, modify, or extend the shared contract, and it adds **no new normative decisions**. Where behavior below is identical to the shared contract, this file references the shared spec rather than restating it.

Shared vs. specific (per D-α boundary):

| Concern | Where specified |
|---|---|
| Resolution order 1–4, platform roots, sole-fallback rule, Class I/II/III | Shared contract, §1.1–§1.4 |
| Two-tier path security, Check A, Check B | Shared contract, §1.5–§1.10 |
| C1 revalidation, T1–T9, C2, four failure classes, residual window | Shared contract, §1.11–§1.15 |
| Guarantees/limitations, acceptance tests | Shared contract, §1.16, §3 |
| FinalCode's override argument and existing root locations | **This file, §2** (specific) |
| FinalCode's compatibility guarantees | **This file, §3** (specific; mirrors shared-contract §1.19, which is what D-β §1.19 anchors) |

## 2. FinalCode binding points (specific)

- **Operator override (shared-contract resolution step 1):** FinalCode's existing explicit output argument is the environment variable **`$FINAL_OUTPUT_DIR`** (the legacy `$FINALCODE_OUTPUT_DIR` is a one-major fallback only) [FACT `skills/finalcode/scripts/artifact_policy.py:40`]. Relationship to D-β (clarified D8.16.2, F-13): (a) *existing implementation behavior today* — `default_output_dir()` uses the env value when set, else `~/.final/reports`, and `resolve_output_dir()` raises on rejection with no fallback location [FACT `artifact_policy.py:63-68,99-161`]; (b) *shared contract* — D-β resolution step 1 defines an explicit operator override as sole candidate with fail-closed semantics (§1.3); (c) *future adoption* — **P1 does not change FinalCode runtime behavior and does not adopt D-β for FinalCode's existing tool** (contract §1.19 governs only new capabilities). Whether a future FinalCode binding adopts D-β override semantics unchanged, or keeps the existing behavior above under the scoped-consent exceptions, is not decided by P1 and is not claimed here.
- **Existing default root:** **`~/.final/reports`** (i.e. `Path.home() / ".final" / "reports"`) [FACT `artifact_policy.py:64-68`]. The pre-v7 default `~/.finalcode/reports` is legacy and never auto-migrated.
- **In-repo runtime root:** the **`.finalcode/`** directory inside a repository (incl. the target-repo alias behavior) [FACT `artifact_policy.py:225-301` self-test surfaces; alias construction at `:225`, target-repo `.finalcode` resolution at `:267-268`, cleanup asserts at `:301`].
- **Consent model:** in-repository output requires explicit, per-repository, per-mode scoped authorization — `--allow-in-target` (declared target only) and `--allow-in-repo` (a different repository only); neither implies the other; an unknown target is never presumed safe [FACT `artifact_policy.py:9-19` docstring contract]. This is FinalCode's concrete realization of the shared "scoped consent" clause.
- **Canonicalization pattern:** containment decisions use resolved paths via `Path.expanduser().resolve()` and `.relative_to` [FACT `artifact_policy.py:71-86` (`is_within`, `containing_repo`)], the stdlib pattern the shared contract's Tier 2 names.

## 3. FinalCode compatibility guarantees (specific; unchanged, byte-identical behavior)

Mirrors shared-contract §1.19 (the [FACT]-anchored list), restated here because the guarantee is FinalCode's own commitment:

- `$FINAL_OUTPUT_DIR` override; `$FINALCODE_OUTPUT_DIR` remains a read-only one-major fallback [FACT `artifact_policy.py:40`].
- `~/.final/reports` default; the legacy `~/.finalcode/reports` root is never auto-migrated [FACT `artifact_policy.py:64-68`].
- `.finalcode/` runtime-root mechanism (incl. target-repo alias behavior) unchanged [FACT `artifact_policy.py:225-301`].
- Artifact naming and verdict-of-record behavior unchanged (B-7 [APPROVED]).
- **No silent migration:** no tool, script, or contract step reads, moves, copies, or re-keys existing `~/.finalcode/**` content into the `final` roots. The D-β shared contract governs **only new capabilities**; FinalCode's own existing write paths are untouched by D-β.

## 4. Deferred-decision markers (non-normative; P1 does not resolve them)

- **D-γ (DEFERRED):** the per-run directory naming used by any future FinalCode binding to D-β resolution step 4 (`<YYYYMMDD-HHMMSS>-<run_id>`) and its per-run layout. Current FinalCode naming (`{timestamp}-{mode}-certification.md` etc., `ARTIFACTS` at [FACT `artifact_policy.py:44-53`]) is **unchanged** and is not a D-γ instance. P1 defines **no** successor, replacement, or future contract-generation semantics for D-γ.
- **H (DEFERRED):** the shared-namespace baseline `finalcode/finaldeploy/`. P1 defines **no** FinalDeploy namespace semantics and records **no** FinalDeploy entries in `registry.json`.

These markers are non-normative status records. They do not modify any clause of the shared contract or this file.

## 5. Provenance

- Shared-contract clauses: transcription `specs/final/output-root/1.output-root.md` (P1.4), verbatim from the D8.2→D8.10 approved chain, Revision 10.
- [FACT] anchors: `skills/finalcode/scripts/artifact_policy.py` at HEAD `787b08959fdecaa98b918c4268b8d2ef5deccc56` (line references verified 2026-12-17).
- Decision states: D8.2 decision register as carried through D8.10–D8.11 (see `specs/final/README.md`).
