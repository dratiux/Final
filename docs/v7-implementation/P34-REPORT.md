# P34 Report — Canonical Product Foundation

**Status: VERIFIED**

## 1. Delivered

| Component | Result |
|---|---|
| Product registry | `specs/final/registry.json` extended with a canonical `stages` registry (8 stages) and 7 new stage contracts. Still the single authority; no second registry. |
| Stage contracts | `specs/final/{requirements,architecture,design,planning,development,verification,delivery}/1.<stage>.md` (7 new) + Discovery contract extended additively with stage binding sections 5–14. Every contract carries identity, purpose, inputs, outputs, pre/postconditions, acceptance criteria, evidence, approvals, failure/recovery, state effects, trust boundaries, docs/tests, versioning. |
| Stage registration | `skills/final/scripts/stage_registry.py` resolves IDs, commands, short names and skills from the registry; validates order, uniqueness, contract references and the dependency DAG. No hard-coded duplicate stage table. |
| Runtime namespace | Adopted `final` as the canonical runtime namespace. |

## 2. Namespace migration detail

| Location | Before | After |
|---|---|---|
| `artifact_policy.py` | `FINALCODE_OUTPUT_DIR`, `~/.finalcode/reports` | `FINAL_OUTPUT_DIR` (legacy variable read-only fallback), `~/.final/reports` |
| `report_scaffold.py` | old env/default text | new canonical text |
| `final_deploy.py` | `…/finalcode/finaldeploy` | `…/final/delivery` |
| `final.output-root` contract | Revision 10, literal `finalcode` | **Revision 11**, literal `final`; all rev-10 clauses carried except the namespace |
| `registry.json` | revision-10, `finalcode` roots | revision-11, `final` roots |
| `validate-specs.py` | rev-10 pins | rev-11 pins |
| Capability-local spec, deploy spec, envelope note, artifact-policy and configuration references | legacy namespace text | canonical `final` with the legacy root documented as never auto-migrated |

The legacy `~/.finalcode/**` content is never migrated silently. The in-repository `.finalcode/` runtime root remains during the transition and is retired with the legacy skill identity in P40; `.gitignore` keeps ignoring it so existing local artifacts do not dirty the tree.

## 3. Verification evidence

| Check | Command | Result |
|---|---|---|
| Registry JSON | `python3 -c "json.load(...)"` | OK |
| Stage registry | `stage_registry.py --validate` / `--resolve /final-verification` | `stage registry OK: 8 stages`; resolution returns `final.verification` |
| Stage registry self-test | `stage_registry.py --self-test` | pass (order, uniqueness, contract refs, DAG, tamper matrix, resolution) |
| Contract drift | `validate-specs.py` | `PASS: … (D-β rev-11 pinned; …)` |
| Adversarial drift drill | `validate-specs.py --fail-drill` | **25/25 deliberate-drift cases detected** |
| All Python self-tests | CI loop | **28/28 pass** (was 27; + stage_registry) |
| Plugin regression | `node --test final.test.mjs` | 13/13 pass |

## 4. Known limitations / notes

- Stage skills do not exist yet; the registry resolves them but invocation is implemented in P37. The registry's `skill_path` values are therefore forward declarations validated for uniqueness, not yet existing files.
- Capability identifiers inside envelopes still read `finalcode` until the P40 migration; they are capability identity, not runtime path.
- `docs/p20` historical records were not edited.
- The D-β revision bump is a contract change authorized by the owner's O-P32-01 decision; the historical Rev-10 text was preserved in git and a backup was used only as a scratch reference.
