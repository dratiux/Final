# P32-B — Complete Inventory of Existing Identities, Capabilities, Contracts and Surfaces

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Baseline:** `main` @ `2d234ac…` (tag `v6.2.1`), 332 tracked files, clean tree.
**Scope:** Every tracked item that carries product identity, executes behavior, defines a contract, or presents Final publicly. Archived material and benchmarks are summarized rather than itemized line by line.

## 1. User-facing identities (FACT)

| ID | Identity | Primary path | Current role (as documented in the repo) |
|---|---|---|---|
| I-1 | **Final** | `skills/final/` | Parent router / unified entry point; `/final` command; owns orchestration workflow |
| I-2 | **FinalCode** | `skills/finalcode/` | Coding and artifact-development capability; verdict artifact of record; discovery first stage; 13 gates + Security Gate 2.0; v5.5.0 |
| I-3 | **FinalHarness** | `skills/finalharness/` | Control evaluation (`CTRL-*`), approval run records |
| I-4 | **FinalVerify** | `skills/finalverify/` | Envelope replay verification |
| I-5 | **FinalReview** | `skills/finalreview/` | Deterministic change-set review |
| I-6 | **FinalSecurity** | `skills/finalsecurity/` | Read-only credential-pattern scanning |
| I-7 | **FinalDeploy** | `skills/finaldeploy/` | Release preparation; execution always refused |

Seven `SKILL.md` files exist (`ls skills/*/SKILL.md` → 7). `README.md:133` presents them as "The Final Ecosystem (Seven Capabilities)".

## 2. Commands and agent registrations (FACT)

| Surface | Files | Content |
|---|---|---|
| OpenCode repo-local agent | `.opencode/agent/final.md` | Agent `final`, mode `primary`, routing prompt |
| OpenCode repo-local commands | `.opencode/commands/final.md`, `.opencode/commands/finalcode.md` | `/final` primary; `/finalcode` restricted internal entry |
| OpenCode host mirrors | `hosts/opencode/agent/final.md`, `hosts/opencode/commands/final.md`, `hosts/opencode/commands/finalcode.md` | Byte-mirrors of the repo-local files (checked by installer test) |
| Gemini CLI commands | `hosts/gemini/commands/final.toml`, `finalcode.toml` | TOML wrappers: "Route through Final (parent) to FinalCode"; "Run FinalCode … audit" |
| Plugin registrations | `plugin/final.js` | Registers agent `final`, commands `final` + `finalcode` only when missing (config hook); `setup()` empty on `main` |

There is no `/final-<stage>` command today. The only lifecycle-level command is `/final`.

## 3. Skills and their contents (FACT)

| Skill | SKILL.md lines | Scripts (`*.py`) | Other content | Role |
|---|---|---|---|---|
| final | 140 | 2 (`workflow.py` 330, `final_router.py` 309) | — | Orchestration state machine + routed certify path |
| finalcode | 336 | 20 (engine, discovery, validators, 8 test scripts) | `core/` 52 docs, `references/` 27 docs, `rules/` 2 JSON, `plugins/` 3 docs, `evals/` fixtures + runs, `scripts/` | First stage + deterministic engine |
| finalharness | 34 | 1 (`harness.py` 319) | `controls.json` | Governance/approval records |
| finalverify | 23 | 1 (`final_verify.py` 321) | — | Replay verification |
| finalreview | 18 | 1 (`final_review.py` 184) | — | Change-set review |
| finalsecurity | 38 | 1 (`final_security.py` 433) | — | Credential scanning |
| finaldeploy | 20 | 1 (`final_deploy.py` 232) | — | Release preparation |

Total: 7 skills, 27 Python scripts that implement a `--self-test`, plus 9 non-script `test_*.py` files are themselves self-test scripts (counted in the 27).

## 4. Contracts and specifications (FACT)

`specs/final/registry.json` (`registry_version` 1.1.0) is the declared single machine-readable authority. Ten contracts are registered:

| Contract ID | Version | Spec file | Status in registry |
|---|---|---|---|
| `final.output-root` | revision-10 | `output-root/1.output-root.md` | approved |
| `final.envelope` | 1.0 | `envelope/1.envelope.md` | approved |
| `final.harness` | 0.1 | `harness/1.harness.md` | approved |
| `final.verify` | 1.0 | `verify/1.verify.md` | approved |
| `final.review` | 1.0 | `review/1.review.md` | approved |
| `final.security` | 1.0 | `security/1.security.md` | approved |
| `final.security-proof` | 1 | `security-proof/1.security-proof.md` | approved |
| `final.discovery` | 1 | `discovery/1.discovery.md` | implemented |
| `final.gate-criteria` | 1 | `gate-criteria/1.gate-criteria.md` | shadow-implemented |
| `final.deploy` | 1.0 | `deploy/1.deploy.md` | approved |

Additional spec files: `specs/final/README.md`, `specs/final/capabilities/finalcode.md`, `specs/final/scripts/validate-specs.py` (drift validator, CI step).

## 5. Deterministic engines and test inventory (FACT)

27 Python self-test entry points, all passing at baseline:

- `skills/finalcode/scripts/`: `artifact_policy.py`, `compare_eval_runs.py`, `discovery.py`, `envelope_writer.py`, `gate_evaluator.py`, `health_score.py`, `profile_resolution.py`, `report_scaffold.py`, `security_proof.py`, `test_approval_contract.py`, `test_artifact_policy.py`, `test_benchmark_pipeline.py`, `test_gate_evaluator.py`, `test_install_hosts.py`, `test_profile_resolution.py`, `test_security_blocker.py`, `test_security_proof.py`, `validate_findings.py`, `validate_skill_integrity.py`, `verdict.py`.
- `skills/final/scripts/`: `final_router.py`, `workflow.py`.
- `skills/finalharness/scripts/harness.py`; `skills/finalverify/scripts/final_verify.py`; `skills/finalreview/scripts/final_review.py`; `skills/finalsecurity/scripts/final_security.py`; `skills/finaldeploy/scripts/final_deploy.py`.

Node tests: `plugin/final.test.mjs` (7/7 on `main`; 13/13 on the P31 branch).

## 6. Plugin, installer and host adapters (FACT)

| Item | Path | Behavior |
|---|---|---|
| OpenCode plugin | `plugin/final.js` (97 lines), `package.json` (`final-opencode-plugin` 0.2.0, private), `README.md`, `final.test.mjs` | Adds missing agent/commands via `config` hook in `server` factory. On OpenCode v2.5.1 the host invokes `setup(app)` instead, so the registrations are not applied (P31 root cause). P31 branch fixes this with additive `agent.transform`/`command.transform` registries. |
| Multi-host installer | `scripts/install-hosts.py` (637 lines) | Dry-run default; journal `.final-host-install.json`; managed blocks; conflict abort; rollback; uninstall/verify. Hosts: opencode, claude-code, cursor, codex, gemini |
| Trusted TCB installer | `scripts/install-trusted.py` (210 lines) | Admin-only protected install of verdict stack; sources hard-coded to `skills/finalcode/scripts/…` and `skills/finalsecurity/scripts/…`; Class 0/1 classification; rollback |
| Host docs | `hosts/README.md`, `hosts/{opencode,claude-code,cursor,codex,gemini}/…` | Per-host exposure; only OpenCode agent discovery is live-verified |

## 7. Documentation and public surfaces (FACT)

| Surface | Path | Size / notes |
|---|---|---|
| README | `README.md` | 481 lines; seven-capability narrative; mixed stale release statements (v6.2.0 at line 31, v6.2.1 at line 267, "last published v6.0.2" contradicted by the live v6.2.1 release) |
| Changelog | `CHANGELOG.md` | 101 KB; begins "All notable changes to FinalCode"; history back to v2.0.0 |
| Release engineering | `RELEASE.md` | 23 KB; v6.2.1 release narrative, integrity manifest, test reports, limitations register |
| Support policy | `SUPPORTED.md`, `SUPPORT.md` | Framework compatibility, version history (6.2.0 listed before 6.2.1) |
| Contribution | `CONTRIBUTING.md` | Titled "Contributing to FinalCode" |
| Security | `SECURITY.md` | Supported versions `6.0.x` / `5.5.x`; scope described as "seven skill definitions" |
| Conduct | `CODE_OF_CONDUCT.md` | Contributor Covenant |
| License | `LICENSE` | MIT, "Copyright (c) 2026 Abdullah K." |
| Architecture docs | `docs/architecture.md` (50 lines), `docs/philosophy.md` | Ecosystem overview; FinalCode-centric philosophy |
| P20 design package | `docs/p20-architecture-security-proof/` (16 files: 8 ADRs + 8 top-level docs) | Historical architecture/security decisions, including ADR-008 unified Final product |
| Branding assets | `assets/branding/` | 4 Final logos + 12 capability logos (PNG); `assets/finalcode-logo.svg` |
| Archive | `archive/core/` (66), `archive/references/` (8) | Legacy component documentation, outside skill packages |

## 8. GitHub metadata, workflows and templates (FACT)

| Item | Path | Content |
|---|---|---|
| CI | `.github/workflows/ci.yml` | 5 steps: skill integrity, all `skills/*/scripts/*.py --self-test`, benchmark structural, tiny-app pipeline, ADR-004 candidate gate, specs drift. 10-minute timeout, `ubuntu-latest`, Python 3.x |
| Issue templates | `.github/ISSUE_TEMPLATE/{bug_report.md,documentation.md,feature_request.md,config.yml}` | Text references "FinalCode" |
| PR template | `.github/pull_request_template.md` | Generic |
| Discussion template | `.github/DISCUSSION_TEMPLATE/general.yml` | Describes Final as a "seven-capability ecosystem for OpenCode" (OpenCode-only framing is inaccurate: Skills are host-neutral) |
| Funding | `.github/FUNDING.yml` | github/ko_fi/custom |
| Repo description/topics | GitHub API | See P32-BASELINE §4 (verified) |

## 9. Release, packaging and version strings (FACT)

| Version carrier | Value | Independent? |
|---|---|---|
| Git tag / GitHub release (product) | `v6.2.1` | Product release |
| CHANGELOG latest section | `[6.2.1] - 2026-12-18` | Must follow product |
| README | v6.2.0 (line 31), v6.2.1 (line 267), "last published v6.0.2" | Stale mix |
| RELEASE.md title | "Final — v6.2.1 Release" | Product |
| SUPPORTED.md version history | 6.2.0, 6.2.1, 6.1.0, 6.0.2 … | Product |
| SECURITY.md supported versions | 6.0.x, 5.5.x | Stale |
| FinalCode capability version | 5.5.0 (`skills/finalcode/SKILL.md`) | Independent capability version |
| Plugin version | 0.2.0 (`plugin/package.json`) | Independent |
| Spec registry version | 1.1.0 (`specs/final/registry.json`) | Independent contract registry |
| `skills-lock.json` (ignored, local) | `finalcode` @ `787b089…` | Local install lock |

No single machine-readable product-version file exists.

## 10. Identity text requiring reset (FACT; locations verified by grep/read)

Public-facing (must be rewritten for v7): `README.md` (seven-capability narrative, FinalCode hero section), `CHANGELOG.md:3` ("All notable changes to FinalCode"), `CONTRIBUTING.md:1` ("Contributing to FinalCode"), `SECURITY.md` (scope + stale versions), `SUPPORTED.md`, `SUPPORT.md`, `docs/philosophy.md` ("Why FinalCode Exists"), `docs/architecture.md`, `.github/ISSUE_TEMPLATE/*`, `.github/DISCUSSION_TEMPLATE/general.yml`, `hosts/gemini/commands/*.toml` descriptions, `.opencode/commands/finalcode.md`, `plugin/README.md`, `plugin/package.json` description, `skills/*/SKILL.md` frontmatter descriptions, `specs/final/registry.json` description ("FinalCode-scoped"), GitHub repo description/topics.

Internal/historical (keep, do not rewrite): `archive/**`, `docs/p20-architecture-security-proof/**` (historical decisions; ADR-008 is a record), git history/tags, `RELEASE.md` (internal release engineering; may retain history but must not be presented publicly), `skills/finalcode/evals/**` historical runs.

Local-only (ignored; update for local accuracy but not part of the release): `AI-CONTEXT.md` ("Name: FinalCode", project ID `finalcode`), `skills-lock.json`, `.agents/skills/finalcode/`.

## 11. Capabilities with no current owner or questionable status

| Capability | Evidence | Status |
|---|---|---|
| FinalCode's discovery/requirements/architecture/planning sub-flow | `skills/finalcode/SKILL.md`; `scripts/discovery.py` | Owned by FinalCode today; must be absorbed by stages 1–5 |
| Verdict/QA/security/replay/review | `verdict.py`, `final_security.py`, `final_verify.py`, `final_review.py`, `gate_evaluator.py`, `security_proof.py` | Owned by FinalCode/FinalSecurity/FinalVerify/FinalReview today; must be owned by the Verification stage or shared engines |
| Governance/approval | `harness.py`, `controls.json`, workflow approval gates | Split between FinalHarness and Final workflow; must be consolidated as cross-cutting governance |
| Delivery/release prep | `final_deploy.py`; RELEASE.md process | Split between FinalDeploy and manual owner process; must be owned by the Delivery stage |
| Project state | `workflow.py` state JSON; `final.discovery-spec/1`; no unified model | No single canonical Project State exists today |
| UX/UI design | Only `finalcode/references/frontend-design`-style knowledge and gate checklists | No dedicated stage artifact exists |
