# P32-L — Test and Evidence Plan

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Principle:** a claim exists only with a command and its output. Structural tests never justify a live claim; a report is never reused as fresh evidence.

## 1. Test layers (PROPOSAL)

| Layer | Purpose | Runner |
|---|---|---|
| L1 Unit/self-test | Each deterministic script remains correct | `python3 <script> --self-test` |
| L2 Contract/schema | Stage records, stage artifacts, project state, approvals validate or reject fixtures | New schema tests |
| L3 Integration | Stage chains, state updates, invalidation cascades, resume | Scenario fixtures |
| L4 Governance adversarial | Self-approval, stale, replay, revoked, tamper | Governance suite |
| L5 Host structural | Command/agent files, installer, plugin mocks | Node + Python suites |
| L6 Host live | Actual host discovery/registration | Owner/agent with runtime, recorded |
| L7 Security | Redaction, pre-read gate, proof classes, TCB, trust boundaries | Existing + new tests |
| L8 Documentation | Former-name scan, links, badges, claims | Scripts |
| L9 Benchmark/regression | Existing benchmark and pipeline semantics | `validate-regression.py` |
| L10 Migration parity | Every v6 capability behavior preserved | Parity matrix |

## 2. Baseline that must remain covered (FACT)

At P32 baseline all of the following pass: 27/27 Python self-tests; plugin 7/7 (13/13 on the P31 branch); spec drift; benchmark structural and tiny-app pipeline; skill integrity (0 errors). v7 regression coverage must re-run each of these in its migrated location, not merely cite the P32 baseline.

## 3. Verification matrix (PROPOSAL)

| ID | Area | Check | Command / method | Expected evidence | Mandatory | Owner / phase |
|---|---|---|---|---|---|---|
| T-01 | Registry | Drift validator passes with existing D-β pins | `python3 specs/final/scripts/validate-specs.py` | PASS output | Yes | P2 |
| T-02 | Registry | Stage entries pinned and tamper-detected | Adversarial validator cases | Failing case per tampered field | Yes | P2 |
| T-03 | Contracts | Every stage contract has all 14 sections | Contract checker | Per-stage report | Yes | P3 |
| T-04 | Schemas | Valid/invalid fixtures per artifact | Schema test suite | Fixture results | Yes | P3 |
| T-05 | State | Every legal/illegal transition | `test_project_state.py` | Transition table coverage | Yes | P4 |
| T-06 | State | Two concurrent writers cannot both commit | Subprocess race test | One success, one revision conflict | Yes | P4 |
| T-07 | State | Interrupted run detected and recoverable | Kill during run; reload | `interrupted` + resume | Yes | P4 |
| T-08 | State | Corrupt state quarantined, not reset | Corrupt fixture | Quarantine + exit 3 | Yes | P4 |
| T-09 | State | v6 artifacts migrate without loss (dry-run) | Migration fixtures | Field mapping report | Yes | P4 |
| T-10 | Governance | A1+A2 required for approval | Governance suite | Refusal without each | Yes | P5 |
| T-11 | Governance | Self-approval refused | Adversarial fixture | Non-zero exit | Yes | P5 |
| T-12 | Governance | A6 by verifier refused | Adversarial fixture | Non-zero exit | Yes | P5 |
| T-13 | Governance | Stale/replayed/expired/revoked/denied refused | Adversarial fixtures | Non-zero exit each | Yes | P5 |
| T-14 | Governance | Stage script cannot write approvals | Static + runtime check | Refusal | Yes | P5 |
| T-15 | Stages | Each stage runs only itself and stops | Command template + runner test | No auto-transition | Yes | P6 |
| T-16 | Stages | Nine skills pass integrity validation | Generalized `validate_skill_integrity.py` | 0 errors | Yes | P6 |
| T-17 | Surfaces | Host files generated from registry | `generate-host-surfaces.py --check` | Clean | Yes | P6/P8 |
| T-18 | Orchestrator | Greenfield, existing-repo, skip, resume, denied, failure scenarios | Scenario fixtures | Per-scenario pass | Yes | P7 |
| T-19 | Orchestrator | No stage marked complete without evidence | Negative fixtures | Stage not complete | Yes | P7 |
| T-20 | Plugin | Agent + 9 commands registered once | `node --test` | Pass | Yes | P8 |
| T-21 | Plugin | Existing definitions win; malformed host no-op; idempotent | `node --test` | Pass | Yes | P8 |
| T-22 | Installer | Five hosts install/uninstall/verify/conflict/rollback | Installer suite | Pass | Yes | P8 |
| T-23 | Host live | OpenCode discovery of 9 skills/commands | TUI scratch project | Recorded session evidence | When runtime available | P8/P11 |
| T-24 | Host live | Claude Code/Cursor/Codex/Gemini | Owner environment | Recorded or explicit deferral | Deferred | P11 |
| T-25 | Security | Pre-read gate ordering + coverage record | Existing tests | Pass | Yes | P9 |
| T-26 | Security | Redaction: secret values never output | Security suite | Pass | Yes | P9 |
| T-27 | Security | Security Proof classes and invalid-evidence semantics | Existing tests | Pass | Yes | P9 |
| T-28 | Security | TCB install/verify/rollback at new paths | Admin test (owner) | Digest verification | Yes if paths moved | P9/P11 |
| T-29 | Security | No secrets in state/artifacts/docs | Secret scan | 0 hits | Yes | P11 |
| T-30 | Migration | Every v6 capability has a v7 owner + parity test | Parity matrix | Complete matrix | Yes | P9 |
| T-31 | Migration | Historical artifacts still verify | FinalVerify over stored envelopes | Valid results | Yes | P9 |
| T-32 | Migration | Cross-stage chain discovery→…→delivery | Chain fixture | Pass; execution refused | Yes | P9 |
| T-33 | Benchmarks | Structural regression | `validate-regression.py` | PASS | Yes | P11 |
| T-34 | Benchmarks | Tiny-app pipeline | `validate-regression.py --pipeline` | PASS | Yes | P11 |
| T-35 | Docs | Former-name scan on public allowlist surface | Scan script | 0 hits | Yes | P10 |
| T-36 | Docs | Links and badges resolve | Link/badge check | 0 broken | Yes | P10 |
| T-37 | Docs | No unsupported host/release/cert claims | Claim review checklist | Signed review | Yes | P10 |
| T-38 | Release | Version carriers synchronized | `validate-version-sync.py` | PASS | Yes | P12 |
| T-39 | Release | Delivery manifest hashes verify | Manifest verifier | 100% match | Yes | P12 |
| T-40 | Release | Approval chain revalidated; `--execute` refused | `final_deploy.py` tests | Refusal exit 3 | Yes | P12 |

## 4. Regression coverage rules (PROPOSAL)

- No existing test is deleted: it is moved with its code, or its subject is explicitly retired with a parity test proving the behavior's new owner.
- The count of self-tests may change but the coverage list in `P32-G` must map every old test to a v7 test or an owner-approved removal.
- Benchmarks keep their quarantine semantics; goldens are never auto-refreshed.
- Spec drift remains adversarial (tamper cases), not just a happy-path check.

## 5. Host validation (PROPOSAL)

| Host | Structural tests | Live tests | Claim allowed in v7 docs |
|---|---|---|---|
| OpenCode | Yes | Only with recorded TUI evidence; P31 provides agent/command discovery after fix | "Verified on OpenCode v2.5.1" only if re-confirmed for the nine-command surface |
| Claude Code | Installer/unit | Not available here | "Adapter provided; live session not verified" |
| Cursor | Installer/unit | No runtime | "Adapter provided; not live-tested" |
| Codex CLI | Installer/unit | Binary present but no live session recorded | "Adapter provided; not live-tested" |
| Gemini CLI | Installer/unit | No runtime; lifecycle risk R-9 | "Adapter provided; not live-tested; upstream lifecycle risk" |

No host is claimed live-tested because structural tests pass.

## 6. Security validation (PROPOSAL)

- Pre-read credential gate ordering and coverage recording (existing).
- FinalSecurity metadata-only output; no secret values in any artifact, log, state, or doc.
- Security Proof trust classes: Class 0 never yields trusted READY; invalid proof fails closed; bypass ≠ PASS.
- Protected TCB digest verification and interpreter check after any path move.
- Trust boundaries: repository content is data; injected instruction strings cannot alter routing or approvals (existing tests extended to Project State and stage records).
- Secret scan of the public tree before release; redaction spot checks.

## 7. Release evidence bundle (PROPOSAL, internal)

Contents: environment versions (Python, Node, OpenCode), exact commands for every matrix row, raw outputs (or paths), artifact hashes, `final.delivery-manifest/1`, approval records, test summary table, known limitations with owner disposition, and the docs-scan report.

Storage: internal evidence directory outside the public documentation (e.g., the external output root or an internal docs folder), never credentials. Evidence is immutable once recorded; re-runs create new evidence.

## 8. Evidence standards (PROPOSAL)

1. Each row records: command, exit code, timestamp, environment, output digest.
2. "PASS" without output is not evidence.
3. Historical runs are labeled historical, never reused as current.
4. Manual evidence records who did it, what was observed, and the artifact.
5. A limitation is recorded as `not-evaluated` with reason, never as pass.

## 9. Open questions (OPEN)

- O-P32-25: whether the new test suites live beside each skill (existing convention) or in a top-level `tests/` tree; proposal: beside each skill, with shared fixtures under `tests/fixtures/`.
- O-P32-26: CI timeout increase (currently 10 minutes) once nine skills' self-tests run; proposal: 20 minutes with a job split if needed.
