# Final — capability-local spec (D-α)

**Capability:** `final` (the `skills/final/` Skill and its eight stage skills).
**Governing shared contract:** `specs/final/output-root/1.output-root.md` — **D-β Revision 11 (APPROVED)**. Registry entry: `specs/final/registry.json` → `contracts["final.output-root"]`.

## 1. What this file records

Only what is Final-specific: Final's binding points to the shared D-β output-root boundary, its override argument, its root locations and compatibility guarantees. It does not restate or modify the shared contract.

| Concern | Where specified |
|---|---|
| Resolution order 1–4, platform roots, sole-fallback rule, Class I/II/III | Shared contract, §1.1–§1.4 |
| Two-tier path security, Check A, Check B | Shared contract, §1.5–§1.10 |
| C1 revalidation, T1–T9, C2, four failure classes, residual window | Shared contract, §1.11–§1.15 |
| Guarantees/limitations, acceptance tests | Shared contract, §1.16, §3 |
| Final's override argument and root locations | **This file, §2** |
| Final's compatibility guarantees | **This file, §3** |

## 2. Final binding points (specific)

- **Operator override:** the environment variable **`$FINAL_OUTPUT_DIR`** (canonical). The legacy `$FINALCODE_OUTPUT_DIR` is honored only as a one-major read fallback when the canonical variable is unset.
- **Default root:** **`~/.final/reports`** for the artifact-policy default; the shared platform roots (`$XDG_DATA_HOME/final`, `$HOME/.local/share/final`, `$HOME/Library/Application Support/final`, `%LOCALAPPDATA%\final`, `%USERPROFILE%\AppData\Local\final`) apply to capability outputs per D-β Rev 11.
- **Legacy in-repo runtime root:** the **`.finalcode/`** directory inside a repository remains recognized as a legacy runtime root during the v7 transition and is never auto-migrated. New work uses the external `final` roots.
- **Consent model:** in-repository output requires explicit, per-repository, per-mode scoped authorization (`--allow-in-target` for the declared target only; `--allow-in-repo` for a different repository only); neither implies the other; an unknown target is never presumed safe.
- **Canonicalization:** containment decisions use resolved paths (`Path.expanduser().resolve()`, `.relative_to`).

## 3. Final compatibility guarantees (specific)

- `$FINAL_OUTPUT_DIR` override; the legacy `$FINALCODE_OUTPUT_DIR` remains a read-only one-major fallback.
- `~/.final/reports` default; the legacy `~/.finalcode/reports` root is never auto-migrated.
- `.finalcode/` legacy runtime-root mechanism recognized during the transition; `.final/` is the canonical namespace.
- Existing artifact naming and verdict-of-record behavior preserved (B-7).
- **No silent migration:** no tool, script, or contract step reads, moves, copies, or re-keys existing `~/.finalcode/**` content into the `final` roots.

## 4. Deferred-decision markers (non-normative)

- **D-γ (DEFERRED):** the per-run directory naming in resolution step 4 and its layout. Current flat naming is unchanged and is not a D-γ instance.
- **H (DEFERRED):** FinalDeploy shared-namespace semantics. In v7 the Delivery stage owns release preparation; deployment execution remains unimplemented and always refused.

## 5. Provenance

- Shared-contract clauses: `specs/final/output-root/1.output-root.md` (Revision 11, carried from the D8.2→D8.10 approved chain plus the v7 namespace update).
- Anchors: `skills/final/scripts/engines/artifact_policy.py`.
- Decision states: `specs/final/README.md`.
