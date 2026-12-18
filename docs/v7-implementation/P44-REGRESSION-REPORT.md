# P44 Regression Report

**Candidate commit:** `f61e403` · **Environment:** local workstation, Python 3.14.10, Node v26.13.1, OpenCode v2.5.1.
**Rule:** every result below was executed in this session; no earlier run is reused as current evidence.

## 1. Deterministic suites

| Check | Result |
|---|---|
| Unique self-test scripts (stage skills, Final scripts, engines, engine tests) | **40/40 pass** |
| Plugin suite (`node --test final.test.mjs`) | **14/14 pass** |
| Stage registry (`--validate`, structure + declared files) | pass (8 stages) |
| Spec drift (`validate-specs.py`) | pass (D-β rev-11) |
| Adversarial drift drill (`--fail-drill`) | **25/25 deliberate-drift cases detected** |
| Project State suite | pass (schema, transitions, lock/lease, concurrency, tamper, corruption quarantine + restore, interrupted recovery, invalidation cascade, migration) |
| Governance suite | pass (owner-only, no self-approval, A6 separation, artifact binding, replay, expiry/revocation/project/policy/evidence, invalidation, fail-closed delivery gate, controls) |
| Stage Runner suite | pass (entry selection, prerequisites, begin/finish without approval, skip approval binding, resume, record validation) |
| Release evaluator suite | pass (12 required cases + approved fixture + revoked + external blockers) |
| Installer suite | pass (5 hosts, dry-run, conflicts, managed blocks, rollback, uninstall, engine parity, CLI) |
| Host surface generation `--check` | pass (27 files) |
| Public identity scan | pass (0 retired identities) |
| Documentation links | pass (63 relative links checked) |
| Version synchronization | pass (11/11 carriers) |
| Benchmark structural regression | pass |
| Tiny-app executable pipeline | pass (`READY TO SHIP`, exit 0, security BYPASSED, health 100.0/A+) |
| ADR-004 candidate gate | `NO CANDIDATE TO CHECK` (exit 0) |
| Delivery manifest verification | **266/266 artifacts hash-verified** |
| Secret scan over shipped artifacts | pass (only the documented fake-credential evaluation fixture, justified) |
| Release rollback docs validation | pass (all phases, no history-rewriting instructions) |

## 2. Required adversarial cases

| Case | Exercised by | Result |
|---|---|---|
| Approval replay | `governance.py --self-test` (`used_for` replay), `release_evaluator` delivery replay | refused |
| Approval against a different manifest | `release_evaluator` stale-subject case | invalid, never approved |
| Manifest mutation after approval | same | invalid |
| Missing control evidence | `release_evaluator` case 4 | `BLOCKED` |
| Stale Verification evidence | `release_evaluator` cases 2 and 10 | `BLOCKED` |
| Invalid A1/A2 | `release_evaluator` case 7 | owner-pending, gate refused |
| Missing A7 | `release_evaluator` case 8 | owner-pending, gate refused |
| Self-approval | `governance.py --self-test` | refused |
| A6 separation-of-duties violation | `governance.py --self-test` | refused |
| Bypass through direct command invocation | `delivery_stage.py --execute` (exit 3), `release_evaluator` case 11 | refused |
| Corrupt Project State | `project_state.py --self-test` (quarantine + restore) | recovered as a new revision |
| Interrupted stage execution | `project_state.py --self-test` | marked interrupted, not completed |
| Concurrent state modification | `project_state.py --self-test` (stale revision) | second writer rejected |
| Legacy namespace write attempt | `artifact_policy.py --self-test` (canonical wins; default `~/.final/reports`) | no legacy write |
| Invalid host command registration | `plugin/final.test.mjs` malformed-host cases | no-op, never throws |
| Unauthorized release publication path | Not executed; gate refusal recorded; no tag/push performed | blocked by design |

## 3. Non-results

No failure was suppressed, downgraded or converted to a warning. Items not executed are stated as such in `P44-HOST-VALIDATION.md` and `P44-TCB-VALIDATION.md`.
