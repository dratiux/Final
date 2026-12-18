# Final — v6.2.1 Release

**Release:** `Final v6.2.1` (local Git tag `v6.2.1` prepared; GitHub publication pending owner push; supersedes v6.2.0, whose tag remains in local history) · **Previous release:** `v6.2.0` (locally prepared; publication pending owner push) · **Status:** patch release prepared and validated locally (P28 defect E: immutable approved baseline for `final.discovery-spec/1` + baseline drift detection), backward-compatible with no contract or capability version changes. **The only remaining step is the owner pushing the prepared commits and tag to GitHub.** v6.0.0 was the first major release of the unified seven-capability Final ecosystem (baseline FinalCode 5.5.0 commit `787b089…`); v6.0.1 was the security-hardening patch; v6.2.1 adds the discovery approval-baseline enforcement (post-approval edits of existing decisions fail closed; approval record binds a sha256 `baseline`; re-approval re-binds). npm publication and optional plugin publication have **not** been performed and are not part of this release. Migration history: GitHub repository renamed to `dratiux/Final` and local parent folder renamed `FinalCode` → `Final` by owner (repo root `08_Code` unchanged); local `origin` updated by owner to `https://github.com/dratiux/Final.git` (verified in P11.2).

**Post-release patches:** v6.0.1 (security hardening from the P14.1 investigation — U+00AD removal plus a Unicode-hygiene guard, a documented pre-read credential gate and trust boundaries, a FinalSecurity database-URL pattern, and documentation of the intentional `tiny-app` eval fixture) was published as GitHub Release `v6.0.1` on 2026-12-17, with no contract or capability version changes. v6.0.2 (this release) adds the Final branding system (`assets/branding/`: Master Brand, Compact Logo, and six capability identities in Light/Dark) and the README Individual Identity presentation, and includes the identity-terminology correction (Final = parent router/ecosystem entry point; FinalCode = coding and artifact development producing the verdict artifact of record), with no version, contract, or behavior changes. v6.1.0 (this release, locally prepared 2026-12-18) adds the P21–P26 workstreams listed in [Unreleased]-turned-6.1.0 CHANGELOG entries: trusted Security Proof with Linux protected installation, shadow Gate Criteria evaluation, executable tiny-app benchmark pipeline with ADR-004 candidate gate (nine legacy benchmarks quarantined-unverified), Health Score input/category hardening, the OpenCode v2.5.1 registration plugin, and thin multi-host adapters with a journal-based installer. Known retained limitations: plugin factory/config-hook live invocation unverified on v2.5.1 in agent-driven paths (module import + repo-local discovery live-verified; unit-proven semantics); non-OpenCode hosts structural/unit-verified only; 26 profile/Gate applicability combinations explicitly unknown pending owner policy. v6.2.1 (this release) adds the P28 defect-E fix: the `final.discovery-spec/1` contract is enforced fail-closed (post-approval edits of existing decisions are refused; the approval record binds a sha256 `baseline`; drift fails validation; re-approval re-binds a fresh baseline).

## Contents

- Skills: `skills/finalcode/` (coding and artifact development; verdict artifact of record), `skills/final/` (parent router/ecosystem entry point), `skills/finalharness/` (control evaluation and approval gate), `skills/finalverify/` (envelope replay verification), `skills/finalreview/` (deterministic change-set review), `skills/finalsecurity/` (read-only credential-pattern scanning), `skills/finaldeploy/` (release preparation gate; execution refused).
- Contracts: `specs/final/` (registry.json single authority; output-root Rev10, envelope 1.0 + §9 shapes, harness 0.1, verify/review/security/deploy 1.0).
- Plugin scaffold: `plugin/` (inert; repo-local `.opencode/` registration is the verified path).

## Installation (local, verified D8.37)

1. Copy the `skills/` tree into your agent's skills directory (or use this repository in place) — no build step, no dependencies (Python ≥3.9 stdlib; Node ≥18 only for the optional plugin scaffold).
2. Repo-local registration: keep `.opencode/agent/final.md` + `.opencode/commands/final.md` at the project root; `opencode debug agents` in-repo lists `final` (verified).
3. Clean-environment copy test (D8.37): copied skill tree in a fresh workspace discovers `final` and runs the full chain (certify → router → verify) without the original checkout.

## Quick start

- FinalCode standalone: follow `skills/finalcode/SKILL.md` (Inspect/Certify/Repair/Refactor).
- Routed: `python3 skills/final/scripts/final_router.py --target <repo> --mode certify --findings <findings.json> --attestation <attestation.json> [--profile <name>] [--out-dir <dir>]` — preserves verdict bytes and exit code, emits child sidecar + routing envelope + presentation.
- Verify: `python3 skills/finalverify/scripts/final_verify.py --envelope <producer-envelope.json> [--registry specs/final/registry.json]`.

## Compatibility matrix

| Surface | Verified | Notes |
|---|---|---|
| Python | ≥3.9 stdlib only (local 3.14) | No third-party deps anywhere |
| OpenCode | v2.4.5 | Repo-local agent/command registration verified; plugin config-hook registration **unverified** (scaffold inert) |
| Node (plugin only) | ≥18 (local 26) | `node --check` + dynamic import pass |
| npm | — | Channel approved (G); **not published**; package `final-opencode-plugin` private 0.1.0 |

## Upgrade / rollback

Upgrade = replace the skills tree (contracts are additive; envelope/registry changes are version-pinned by the drift validator). Rollback = restore previous tree; artifacts already written remain valid hash-pinned records. No migration of existing outputs is performed by any capability.

## Integrity manifest (SHA-256, first 16 shown in reports; full values in git history of this file)

- specs/final/registry.json — e3b53f65…
- specs/final/envelope/1.envelope.md — 9538113b…
- specs/final/output-root/1.output-root.md — d95b48b7…
- skills/finalcode/scripts/verdict.py — 282582cc…
- skills/finalcode/scripts/envelope_writer.py — 3efb20a6…
- skills/final/scripts/final_router.py — bccf1cab…
- skills/finalharness/scripts/harness.py — f53e66ad…
- skills/finalverify/scripts/final_verify.py — 311cb072…
- skills/finalreview/scripts/final_review.py — aa5635d7…
- skills/finalsecurity/scripts/final_security.py — 59f724b2…
- skills/finaldeploy/scripts/final_deploy.py — 6151394a…
- plugin/final.js — 19611abf…

## Test report (D8.37 local mirror — not GitHub CI)

19/19 script self-tests PASS · skill integrity PASS · benchmark regression PASS · drift validator + 25/25 adversarial drill PASS · cross-capability chain PASS (FinalCode→router→verify→review→security→harness→deploy-prepare; execute refused) · real-project security scans: FinalCode repo 272 files / DIAA IC (JS) 29 / Rovarch (Rust) 826 — 0 observations each (heuristic patterns only; false negatives unmeasurable without ground truth) · clean-env copied-tree discovery PASS.

**P11.1 post-migration regression (2026-12-17, fresh runs):** skill integrity PASS (0 errors, 9 historical outdated-version warnings) · 19/19 script self-tests PASS · benchmark regression PASS · drift validator PASS + 25/25 adversarial drill PASS · verdict byte-identity PASS (`verdict.py` byte-identical to HEAD; routed capture byte-identical to the direct verdict in the chain fixture) · cross-capability chain PASS (FinalCode→router→verify→review→security→harness approve→deploy-prepare; harness approval refused without complete evidence, exit 3; FinalVerify stale-hash and incompatible-major probes exit 3; FinalDeploy tampered approval chain refused exit 3 and `--execute` refused exit 3; FinalSecurity redaction probe — secret value absent from all outputs) · FinalSecurity re-scan of this repository at its new path: 274 files, 0 heuristic observations (advisory only; the D8.37 DIAA IC / Rovarch scans were not re-run because those trees were unaffected by this migration, and prior results are not presented as fresh evidence) · repo-local discovery PASS (`opencode debug agents` lists `final` in-repo and in a clean copied tree; OpenCode v2.4.5) · clean-copy installation/discovery PASS. **P8 status: `PARTIALLY CLOSED — repo-local .opencode integration verified; optional plugin registration remains unverified and unpublished.`**

**P11.2 final identity audit (2026-12-17, fresh runs):** `origin` migration completed by owner and verified read-only (fetch/push `https://github.com/dratiux/Final.git`); GitHub repository `dratiux/Final` verified read-only (public, default branch `main`; old slug redirects). skills.sh: the old listing `dratiux/finalcode` exists (1 skill `finalcode`, 8 installs) with its GitHub link on the old slug (redirects); the new listing `dratiux/final` does not yet exist (page 404; badge "resource not found"). Canonical `npx skills add dratiux/Final --list` exits 0 against the public repository and finds 1 skill (`finalcode`) — the other six capabilities exist only in the local working tree until the owner commits/pushes; `npx skills add dratiux/FinalCode --list` also exits 0 and reports "has moved to dratiux/Final". Per skills.sh docs, a listing registers when the repository is installed via the skills CLI with telemetry enabled, so registration under the new slug is an owner action after the push. Regression re-run fresh in P11.2: 19/19 self-tests, skill integrity, drift + 25/25 drill, benchmark, verdict byte-identity, cross-capability chain, and clean-copy discovery all PASS. No real-project re-scan was performed in P11.2 (source trees unaffected); the P11.1 repository scan is P11.1 evidence and is not reused as P11.2 evidence.

**P13 v6.0.0 release execution (2026-12-17, fresh runs on the release tree):** skill integrity PASS (0 errors) · CI self-test loop 19/19 PASS · benchmark regression PASS · drift validator PASS + 25/25 adversarial drill PASS · verdict byte-identity PASS (identical to the 5.5.0 baseline, and routed capture byte-identical to a direct verdict) · cross-capability chain PASS (FinalHarness refusal without complete evidence exit 3; FinalVerify fail-closed cases in self-tests; FinalSecurity redaction probe clean; FinalDeploy prepare PASS, `--execute` refused exit 3) · clean-copy router/discovery PASS · integrity manifest 12/12 PASS · secret/personal-path scan of the proposed public tree: 0 hits.

**P14.2 security-hardening patch candidate (2026-12-17, fresh runs, working tree only — unreleased):** CI self-test loop 19/19 PASS (including the extended Unicode-hygiene, FinalSecurity pre-read, and trust-boundary instruction tests) · skill integrity PASS with Unicode guard scanning all skills (0 prohibited characters) · drift validator PASS + 25/25 drill · benchmark PASS · verdict byte-identity PASS · cross-capability chain PASS (deploy `--execute` still refused) · clean-copy router/discovery PASS (integrity validator in a partial copy reports only pre-existing out-of-copy references, Unicode hits 0) · secret/personal-path scan 0 hits · integrity manifest re-verified after the `final_security.py` hash update. External Socket/Snyk re-evaluation is pending publication of this patch; pre-fix report pages are unchanged.

**P21 Security Proof implementation (2026-12-17, working tree, unreleased):** `security_proof.py` trusted invocation (isolated `-I` subprocess, scrubbed env) + `final.security-proof/1` bundles; FinalSecurity single-read snapshot manifest with reconciliation; verdict PASS/BYPASSED/INVALID_EVIDENCE branches (invalid proof + bypass fails closed per owner-approved rule); Linux protected installer (`scripts/install-trusted.py`, admin-only, digest metadata, rollback) — **privileged live installation NOT executed in this environment** (`sudo -n` unavailable; installer logic unit-tested with injected euid/chown, classification remains Class 0 unprotected here, so trusted READY is denied in this environment by design). Full loop, integrity, drift, benchmark, chain (Class 0 denial semantics), clean-copy discovery, and manifest verification pass; see CHANGELOG `[Unreleased]`.

**P22 Gate Criteria shadow evaluation (2026-12-18, working tree, unreleased):** `rules/gate-criteria.json` (13 Gates, thresholds, complete profile-applicability matrix with 26 explicitly unresolved combinations) + `gate_evaluator.py` deterministic shadow evaluation emitting separate non-authoritative `final.gate-evaluation/1` artifacts. No verdict, router, or protected-TCB code changed (verdict/security_proof digests unchanged; protected installation verified untouched); Confirmed Critical Security blocker and PASS/BYPASSED semantics preserved and regression-tested; envelope 1.0 unchanged. Full loop (23 self-tests), integrity, drift + drill, benchmark, chain, clean-copy, manifest, and secret/path scans pass; see CHANGELOG `[Unreleased]`.

**P23 Executable tiny-app benchmark pipeline + candidate gate (2026-12-18, working tree, unreleased):** `validate-regression.py --pipeline` executes the actual scanner/health/verdict candidate scripts over the new hash-manifested `benchmarks/tiny-app/` fixture (raw evidence retained, repeat determinism, fail-closed drift taxonomy, goldens never auto-refresh); the nine legacy benchmarks remain quarantined-unverified byte-preserved and are reported separately, never counted verified. `compare_eval_runs.py` gains the ADR-004 `--gate`/`--baseline-bar` release-candidate semantics (unknown `--gate` values exit 2; historical store reports NO CANDIDATE TO CHECK, exit 0) and a skill-relative default store path. No verdict/Security Proof/envelope/TCB changes; protected installation verified untouched. Full loop (24 self-tests), integrity, drift + drill, benchmark structural + pipeline, gate, chain, clean-copy, manifest, and secret/path scans pass; see CHANGELOG `[Unreleased]`.

**P24 Health Score hardening (2026-12-18, working tree, unreleased):** bare/wrapped findings parity with explicit shape validation (malformed input → exit 2, no crashes, no silent empty reinterpretation) and deterministic case-insensitive category normalization with documented aliases only (canonical precedence; explicit Maintainability fallback preserving source values). Scoring weights, deductions, grade thresholds, and verdict/gate semantics unchanged; protected installation verified untouched. Full regression (self-test loop incl. health P20-regression fixtures, integrity, drift + drill, benchmark structural + tiny-app pipeline, candidate gate, gate evaluator, security proof, chain/clean-copy, manifest, secret/path scans) passes; see CHANGELOG `[Unreleased]`.

**P25 OpenCode plugin modernization (2026-12-18, working tree, unreleased):** against the installed OpenCode v2.5.1 (binary-verified: no `Plugin.define`/legacy chat hooks; live server shape `{id, server, setup}`), `plugin/final.js` (0.2.0, still private/unpublished) is now a thin collision-safe registration plugin — single `config` hook adding missing `final` agent + `/final`/`/finalcode` commands only, existing definitions always win, fail-safe on malformed config. Live evidence: scratch standalone server imports the plugin ("loading plugin"); clean-copy standalone `debug agents` discovers `final` from repo-local `.opencode/agent/` (singular convention verified; no migration). Server factory/config-hook invocation could not be live-triggered in this sandbox (free-usage limit blocks session execution; `run`/`serve`/`debug` import but do not instantiate) — semantics unit-tested 7/7 instead and recorded as a limitation. No verdict/Security Proof/TCB changes; full regression passes.

**P27 Unified Final product (2026-12-18, working tree, unreleased as v6.2.0):** Final is now the single user-facing product (`/final` primary; proportionate classification via `workflow.py`, state/approval/evidence gates, resumable artifacts) and FinalCode is rebuilt as its internal discovery/architecture first stage (`discovery.py` adaptive project-aware interview, `final.discovery-spec/1`, completion gate; ADR-008). Plugin/host templates demote `/finalcode` to restricted internal entry. Deterministic engines and protected TCB byte-unchanged; full regression (27 script self-tests incl. discovery/workflow, plugin 7/7, installer suite, integrity, drift+drill, benchmark structural+pipeline, candidate gate, manifest, clean-copy, scans) passes. Live factory invocation on OpenCode v2.5.1 remains not demonstrated in agent-drivable paths (retained limitation, see P25 paragraph/plugin README); non-OpenCode hosts structural/unit-verified only.

**P28 + v6.2.1 (2026-12-18, local release prep):** live end-to-end acceptance of the `/final` product experience in a disposable project (adaptive discovery conversation, `final.discovery-spec/1` artifact, approval + workflow state, e-commerce implementation with project tests 16/16 and clean typecheck/build; real Stripe SDK test-mode payment, no mock) plus the defect-E fix (approval-baseline immutability). Deterministic scenario suite A–F: 20/20 pass. All release re-verification passes (integrity 0 errors, 27 script self-tests, plugin 7/7, benchmark regression, drift validator, specs drift, TCB 5/5 digests + interpreter).

## Known limitations

- Plugin factory/config-hook invocation unverified on OpenCode v2.5.1 in agent-drivable paths (repo-local `.opencode/` registration is the verified path; prepared owner-only test at `/tmp/opencode/p28-owner-test/run.sh`).
- P3a F-3 reservation: standalone writer `valid` claim now schema-gated (hardened D8.35); historical record preserved.
- Accepted validator limitations F-C/F-D (prose drift beyond pins; duplicate majors/extra fields tolerated).
- R6 hash fixture excluded/unverified. D-γ per-run layout DEFERRED (flat placement only).
- Deployment execution absent by design.

## Release acceptance checklist (owner)

- [x] Approve release-candidate contents — owner-authorized Final v6.0.0 release execution (P13)
- [x] Publish Final v6.0.0 GitHub Release (tag `v6.0.0`) — owner-authorized in P13
- [x] Publish v6.0.1 patch release (tag/release) — published 2026-12-17 (P14.4); scanner re-evaluation remains external/pending
- [x] Publish Final v6.0.2 release (branding/identity patch, tag/release) — owner-authorized in P19
- [ ] Approve npm publication (package name/version) — external operation, not performed
- [x] Execute P11 manual rename sequence (below) — GitHub rename and local folder rename owner-confirmed completed 2026-12-17; post-migration verification completed in P11.1 (see Test report)
- [x] Update local `origin` remote URL to `https://github.com/dratiux/Final.git` — completed by owner (owner-confirmed 2026-12-17; verified in P11.2)

## Limitations register (v1.0 candidate)

**Accepted limitations**

| ID | Limitation | Impact / disposition |
|---|---|---|
| P3a-F3 | Standalone `envelope_writer.py` historically classified findings `valid` on container parse only. Hardened in D8.35 (schema gate via `validate_findings.validate()`); historical acceptance record preserved unchanged. | Closed in code; record stands as accepted-with-reservation history |
| F-C | Spec prose drift beyond registry pins is not fully drift-protected (pins are exact for enumerated values). | Accepted; registry-side values are exact |
| F-D | Duplicate `supported` majors, extra contract-level fields, producer/consumer intent not structurally enforced. | Accepted; extensible-schema precedent |
| FSEC-heuristic | Security patterns are heuristic credential shapes; zero observations ≠ proof of security; false-negative rate unmeasured. | Accepted v1 boundary; evidence is advisory |
| P8-registration | Plugin config-hook agent/command registration unverified on OpenCode v2.4.5; repo-local `.opencode/` registration is the verified supported path; plugin scaffold is inert and unpublished. | Supported path documented; enablement deferred pending API verification |

**Deferred decisions (not limitations — undecided by design)**

| Item | State |
|---|---|
| D-γ per-run layout | DEFERRED — flat placement only; no per-run directories anywhere |
| R6 hash-pinned verdict fixture | Excluded/unverified — input/hash never specified; not invented |
| P11 rename | Owner-manual steps 1 (GitHub), 2 (`origin` URL), and 3 (local folder) completed 2026-12-17 (below) |
| npm publication | Owner operation (channel approved; specifics private scaffold until then) |

## P11 migration procedure (owner-executed; agent must not perform)

Precondition: release candidate above accepted. Order matters — rename last.

1. **GitHub rename.** Settings → General → Repository name: `FinalCode` → `Final`. Expected: old URL redirects. Verify: visit new URL; `git fetch` from new remote succeeds. **Status 2026-12-17: completed by owner** (repository is now `dratiux/Final`); redirect behavior was not independently verified by the agent (no network operation performed).
2. **Remote update.** `git remote set-url origin <new>/Final.git` (SSH or HTTPS per your preference). Expected: `git remote -v` shows new URL; `git fetch` clean. Recovery: re-running set-url with the old URL restores (GitHub redirect also covers this). **Status 2026-12-17: completed by owner and verified in P11.2.** Local `origin` fetch/push now `https://github.com/dratiux/Final.git` (verified read-only via `git remote -v`; the agent performed no remote operation).
3. **Local folder rename (optional, your machine only).** Move/rename the local checkout directory. No tracked content changes. **Status 2026-12-17: completed by owner** — the local parent folder was renamed (repository at `08_Code` inside it, unchanged); the old parent path is absent; no tracked file contained the old absolute path.
4. **Identity references (agent follow-up on your confirmation).** Update in-repo references: `AI-CONTEXT.md` (project ID/name), root `README.md` badges/links, distribution references (`npx skills add dratiux/Final` once listed), `specs/final/registry.json` descriptions if they name the repo. ⚠ Do **not** rename runtime identifiers: capability ids (`finalcode`), `$FINALCODE_OUTPUT_DIR`, `~/.finalcode/` paths, and the `finalcode` registry namespace are data-layout names, not repository identity — they stay. **Status 2026-12-17: completed in P11.1.** 20 operational `dratiux/FinalCode` references updated to `dratiux/Final` (`README.md` 17, `SUPPORT.md` 2, `CONTRIBUTING.md` 1); the single historical `CHANGELOG.md` occurrence (v2.8.0 section) preserved verbatim. `AI-CONTEXT.md` was reviewed and preserved unchanged: stable project ID `finalcode`, product name FinalCode, and the `02-Projects/finalcode.md` mapping are frozen identifiers, not the repository slug. `specs/final/registry.json` descriptions name the FinalCode capability, not the repository, and were preserved. The skills.sh catalog listing under the new slug was not independently verified (no network operation performed).
5. **Post-migration verification (agent, on your confirmation):** full regression suite, `opencode debug agents` discovery, router E2E, hash-manifest re-verification, confirmed-memory P11 row proposal. **Status 2026-12-17: completed in P11.1** — see the P11.1 regression paragraph above; all 12 integrity-manifest hashes re-verified against the working-tree files; the `origin` update (step 2) was completed by the owner and verified in P11.2; external listings/publication remain.
6. **Backward compatibility:** old GitHub URL redirects; existing skill installs keep working (skill identity is the directory name `skills/finalcode` etc., unchanged by repo rename); output artifacts/references unaffected.
