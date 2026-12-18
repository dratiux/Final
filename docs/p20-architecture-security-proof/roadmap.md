# P20 — Implementation Roadmap (P21–P25) & Risk Register

## Dependency graph

```
ADR-002 gate criteria ──► ADR-001 security proof ──► P21 Core Verdict Integrity
        │                        ▲                            │
        └──────────────┬─────────┘                            ▼
ADR-005 health normalization                    P22 Benchmark & Release Governance
        │                                        (ADR-003, ADR-004)
        └────────────────────────────────────────────►│
ADR-006 plugin registration ──► P23 OpenCode Integration Repair
ADR-007 multi-host adapters ──► P24 Multi-host Architecture (needs P23 layout decision)
                            P25 Full Integration & PR (all)
```

Rationale for the order: the proof design (ADR-001) depends only on existing envelope/
scanner code, so P21 lands first and smallest; gate-criteria parity (ADR-002) needs no
proof dependency but its verdict consumption must wait until proof gates READY, hence
P21 contains both with criteria in *shadow mode* first (computed, not consumed — parity
assertions, then consumption in the same phase only if parity is exact). Benchmark/drift
(P22) is independent of runtime code but its pipeline fixture should use the proof-aware
verdict once P21 lands. Plugin repair (P23) is independent of P21/P22; multi-host (P24)
depends on P23's agent-directory decision. P25 integrates and re-verifies everything.

## Phases

### P21 — Core Verdict Integrity (ADR-001 as resolved by P20.1–P20.4; ADR-002 shadow and ADR-005 are parallel workstreams — health normalization has **no** dependency on proof/TCB and may land first or in parallel; gate-criteria shadow computation is likewise independent, only its *consumption* depends on proof readiness)
- **Objective:** READY requires verified security execution; scores normalize consistently.
- **Scope:** trusted-invocation proof via a dedicated `security_proof.py` component (verdict/router invoke the scanner over their own bound target through it, isolated `-I` invocation with scrubbed environment, deterministic protected/sibling resolution; caller attestations rejected); `final_security.py` single-read snapshot scan emitting the content manifest (per-file digest+disposition, completeness counts, tree digest, implementation+pattern digests, `trust_class`); **protected-installation mechanism** (admin-installed different-owner TCB + protected launcher digest verification; Linux reference implementation, macOS/Windows per ADR-001 designs); registry **default-off, optional audit-only**, never a READY gate; `verdict.py` proof consumption + trust-class policy (Class 0 → READY denied exit 3; legacy attestation → exit 3; decision logic otherwise unchanged); `health_score.py` input unwrap + case-insensitive normalization; gate-criteria.json shadow computation + parity tests. Router threads `--target` into verdict. **Owner gate (P21 entry):** trust policy §11 decisions recorded (unprotected READY denial, protected prerequisite, registry/signing deferrals) — implementation records trust_class either way, READY consumption follows the approved policy only. **P20.5 update:** row-6 invalid-proof+bypass is **OWNER APPROVED fail-closed** (no longer an entry blocker); remaining P21-entry owner decisions are the Decision Register D-01/D-02/D-11/D-12/D-13/D-18 approvals and cross-platform validation investment.
- **Files likely:** `skills/finalsecurity/scripts/final_security.py`, `skills/finalcode/scripts/verdict.py`, `health_score.py`, `rules/gate-criteria.json`, `specs/final/registry.json` + security/envelope spec notes, self-tests, `RELEASE.md` manifest hashes.
- **Dependencies:** ADR-001/002/005 accepted.
- **Commit boundaries:** (1) health normalization + tests; (2) security proof emission + registry; (3) verdict proof consumption + router wiring; (4) gate criteria shadow + parity fixtures.
- **Tests:** hand-written attestation / forged envelope / forged report / wrong-target / empty-incomplete / stale proof → READY impossible (exit 3); valid trusted execution → READY when other gates pass, proof evidence recorded in verdict output; alias matrix; bare/wrapped parity; 19/19 + chain + drift. (Acceptance list: ADR-001 P20.1) **P20.4.1 additions:** exception truth-table rows 1–8 (incl. invalid-proof-blocks-fallback, Class0+exception = BYPASSED not PASS, blocker-wins-over-exception); T4-reconciliation mismatch (target changed between T2 and T4) → exit 3; historical proof at T6 without revalidation never presented as current-state evidence. **P20.4.2 corrections:** Branch A/B implemented as disjoint paths (Branch B requires no proof/snapshot; diagnostic scans never become PASS); row 6 (invalid proof + bypass) test expectation stays **blocked on owner decision** — do not encode either alternative until decided; current-state revalidation tested as a separate consumer event (digest recompute + compare), never by mutating historical attestations.
- **Acceptance:** no READY path exists without proof; verdict bytes unchanged for proof-valid runs; historical envelopes still verify for integrity.
- **Failure conditions:** any parity break in verdict outputs on existing corpora → stop consumption, keep shadow.
- **Rollback:** revert consumption commit only (proof emission additive; legacy attestation can be re-enabled by revert).

### P22 — Benchmark & Release Governance (ADR-003, ADR-004)
- **Objective:** benchmarks mean what CI claims; drift gate can fail a release.
- **Scope:** quarantine 9 definitions to `benchmarks/pending/` (git mv, contents preserved); `benchmarks/tiny-app` fixture + manifest; `validate-regression.py --pipeline`; comparator `--gate`/`--baseline-bar` + candidate marking + default-path fix; CI step; profile-verification table correction.
- **Files likely:** `benchmarks/**`, `benchmarks/scripts/validate-regression.py`, `skills/finalcode/scripts/compare_eval_runs.py`, `skills/finalcode/core/certification-profiles.md`, `.github/workflows/ci.yml`, eval self-tests.
- **Dependencies:** P21 (pipeline verdict uses proof-aware verdict).
- **Commit boundaries:** (1) quarantine + validator unverified reporting; (2) tiny-app pipeline; (3) comparator gate + CI.
- **Tests:** fixture tamper → FIXTURE_DRIFT; stale expected → SCORE_MISMATCH; no-candidate → marker+0; defect candidate → exit 1; ambiguous → exit 2.
- **Acceptance:** CI benchmark step reports verified vs unverified counts honestly; gate demonstrably fails on a seeded bad candidate and passes on a clean one.
- **Failure conditions:** pipeline fixture cannot be made deterministic → stop, keep quarantine only.
- **Rollback:** revert validator/CI commits; pending/ move is a pure rename (reversible).

### P23 — OpenCode Integration Repair (ADR-006)
- **Objective:** plugin actually registers Final agent + `/final` + `/finalcode`, additively.
- **Scope:** dual-path server part (transforms when available, legacy config hook otherwise), collision-skip semantics, `.opencode/agent/` → `agents/` migration gated on live 2.4.5 verification, `node --test` mock-context suite, plugin README rewrite.
- **Files likely:** `plugin/final.js`, `plugin/package.json`, `plugin/README.md`, `.opencode/agents/final.md` (move), tests under `plugin/test/`.
- **Dependencies:** none on P21/P22 (parallelizable); scratch-profile live verification needs owner-approved isolated global config (previous blocker — do not touch real global config).
- **Commit boundaries:** (1) registration implementation + unit tests; (2) agent-dir migration + docs.
- **Tests:** empty/existing/colliding/repeated/invalid config cases (mocks); live debug-agents + command submission on scratch profile.
- **Acceptance:** user entries never overwritten; repo-local path still works with plugin absent; live verification recorded or explicitly deferred with reason.
- **Failure conditions:** target runtime lacks both APIs → keep scaffold inert, document, stop (P8 stays partially closed).

### P24 — Multi-host Architecture & Implementation (ADR-007)
- **Objective:** thin adapters + safe installer for Claude Code, Cursor, Codex, Gemini on the shared engine.
- **Scope:** `hosts/` tree per Host Compatibility matrix; `scripts/install-hosts.py` (dry-run, journal, managed blocks, rollback); per-host fixtures + isolation tests.
- **Files likely:** `hosts/**`, `scripts/install-hosts.py`, tests, README installation section additions.
- **Dependencies:** P23 layout decision; P21 (adapters must not bypass proof).
- **Commit boundaries:** (1) installer core + journal/managed-block engine; (2) OpenCode host; (3) Claude Code; (4) Cursor/Codex/Gemini (separate commits, each independently revertible).
- **Tests:** per-host clean-room install → chain byte-parity; idempotency; conflict/ambiguity aborts without mutation; uninstall byte-restores.
- **Acceptance:** no host alters verdict/security/approval outcomes (isolation suite); dry-run writes nothing.
- **Failure conditions:** a host's documented convention cannot be honored safely → that host is dropped with documented reason, others proceed.

### P25 — Full Integration & Pull Request
- **Objective:** whole-system verification + docs/release preparation.
- **Scope:** full regression (19/19 + new suites), chain through every host surface, RELEASE/CHANGELOG entries, version decisions per contract-impact matrix, PR description.
- **Dependencies:** P21–P24.
- **Acceptance:** all gates green; no contract version changed without its ADR; historical artifacts untouched.

## Shared-file conflict map

| File | Workstreams touching it | Mitigation |
|---|---|---|
| `skills/finalcode/scripts/verdict.py` | A (proof), B (criteria consumption later) | P21 single-owner; criteria shadow-first |
| `skills/finalcode/scripts/health_score.py` | E only | isolated commit first in P21 |
| `specs/final/registry.json` + security/envelope specs | A (proof contract), F (none) | registry change only in P21 proof commit |
| `.github/workflows/ci.yml` | C/D (steps), A2 guard already present | append-only steps, separate commits P22 |
| `plugin/final.js`, `.opencode/` | F | P23 only |
| `benchmarks/**`, `compare_eval_runs.py` | C/D | P22 only |

## Risk register

| ID | Risk | Class | Mitigation in design |
|---|---|---|---|
| R-1 | Proof fabrication by determined local caller (integrity ≠ authenticity) | **High** (accepted residual) | Router-generated proof path; documented residual; signing deferred with rationale (ADR-001) |
| R-2 | Verdict behavior change breaks downstream consumers (exit codes/messages) | **High** | Fail-closed exit 3 preserved; parity fixtures; legacy-shape migration message |
| R-3 | Gate-criteria consumption silently alters verdicts | **High** | Shadow mode + byte-parity acceptance before consumption (ADR-002) |
| R-4 | Benchmark quarantine perceived as deleting coverage | Medium | Byte-preserved move + provenance README; verified fixture replaces claims |
| R-5 | Comparator gate blocks releases on judgment drift users expect tolerated | Medium | Two tiers (`--gate` deterministic bar; `--baseline-bar` strict) matching adopted §6 policy |
| R-6 | Score changes for lowercase-`security` inputs surprise consumers | Medium | Correction documented; canonical-case scores unchanged |
| R-7 | Plugin registration overwrites user agent/command | **High** | Additive-only + collision-skip + mock/live tests (ADR-006) |
| R-8 | Installed OpenCode 2.4.5 lacks V2 transforms; live verification blocked by global-config mutation ban | Medium | Feature-detect dual path; scratch-profile verification gate in P23 |
| R-9 | Gemini CLI replaced by Antigravity (docs banner, 2026-06-18) — host lifecycle | Medium | Adapter isolated; drop host without engine impact |
| R-10 | Installer managed-block bugs corrupt user AGENTS.md/GEMINI.md | **High** | Byte-preservation tests, malformed-marker abort, journal rollback (ADR-007) |
| R-11 | Multi-host scope sprawl delays core fixes | Medium | P24 last among implementations; per-host commits independently revertible |
| R-12 | Historical artifacts (goldens, eval runs) mistaken for current evidence | Medium | Quarantine + candidate marking; dated historical paragraphs preserved as-is |
