# P20 — Architecture Assessment

## 1. Baseline (verified 2026-12-17)

Repo `/mnt/nubiria/Projects/Final/08_Code`, branch `main`, HEAD `36fd0f2…`, clean tree,
origin `https://github.com/dratiux/Final.git`. Product release **v6.0.2** (annotated tag
`49da363a…` → `82830ca…`); `main` is 3 commits ahead of the tag (identity/branding/merge).
Capability versions: FinalCode **5.5.0**; FinalHarness/FinalVerify/FinalReview/
FinalSecurity/FinalDeploy scripts `PRODUCT_VERSION 0.1.0`; Final router embeds FinalCode's
version for child references (fallback `5.5.0`, `final_router.py:41`).
Contracts (`specs/final/registry.json`): registry `1.1.0`; `final.output-root`
`revision-10`; `final.envelope` `1.0`; `final.harness` `0.1`; `final.verify`,
`final.review`, `final.security`, `final.deploy` all `1.0`.
CI (`.github/workflows/ci.yml`): skill integrity (incl. Unicode hygiene) → loop over
`skills/*/scripts/*.py --self-test` (19 scripts) → benchmark regression (output to runner
temp) → drift validator. No comparator gate, no pipeline replay.

## 2. Current architecture and execution flows

Seven capabilities under shared contracts (`specs/final/`, `registry.json` single authority).
Capabilities communicate via hash-pinned artifacts (`final.envelope` B-1 shapes, B-6
references, B-3 validation order in `skills/finalverify/scripts/final_verify.py:57-73`
`check_reference`: exists → sha256 match → `produced_by` present).

### 2.1 Security evidence chain (Workstream A trace)

| Step | Component | File / function | Trusted? |
|---|---|---|---|
| Initiate scan | **Agent procedure** (SKILL.md Phase 2 + pre-read gate, P14.2) — no code path forces it | `skills/finalcode/SKILL.md` Pipeline; `references/security-gate.md` § Pre-Read Credential Gate | Procedural |
| Scan | `final_security.py:scan()` (`final_security.py:50`) reads target bytes internally, emits pattern/path/line/line-hash observations only | `skills/finalsecurity/scripts/final_security.py` | Deterministic code |
| Report + envelope | `scan()` writes `{stamp}-security.json` + `{stamp}-security.final-envelope.json` (B-1 envelope, `produced_by{capability,version,run_id}`, `target.root` = resolved path) | `final_security.py:88-128` | Code-generated **if invoked** |
| Router | `route()` runs `verdict.py` + `envelope_writer.py` (fixed argv), captures verdict bytes verbatim, validates child envelope B-3-style, emits routing envelope | `skills/final/scripts/final_router.py:115-190` | Deterministic code |
| Envelope sidecar | `envelope_writer.py` hashes exact verdict bytes; `_git_state()` read-only `git rev-parse/status` (fixed argv `:151-160`) | `skills/finalcode/scripts/envelope_writer.py` | Deterministic code |
| Verdict | `compute_verdict()` (`verdict.py:219`): `_security_attestation()` (`:156-174`) + `_validate_attestation_shape()` (`:176-197`) accept **any caller-written JSON** shaped `{"gates":[{"name":"security","result":"pass"}]}` or `{"gates_executed":["security"]}` | `skills/finalcode/scripts/verdict.py` | **Caller-controlled input** |
| Verify | `final_verify.py:verify()` recomputes hashes, major compatibility, lifecycle, declaration presence. It never reads `report.target`, never cross-checks `produced_by` against envelope capability/run_id, never checks freshness or scan completeness | `skills/finalverify/scripts/final_verify.py:76-225` | Deterministic, integrity-only |

The chain as operated by the router is sound (router invokes trusted scripts with fixed
argv). The chain as exposed by standalone `verdict.py --gate-attestation <file>` trusts the
caller completely for the one READY-blocking question (did security run?).

### 2.2 Gate/verdict flow (Workstream B trace)

13 gates are topic checklists (`references/gates.md:27-160`, bullet lists, no machine
criteria). Per-profile applicability lives in prose tables
(`core/certification-profiles.md`, “Available Profiles”). `verdict.py` does **not**
compute gate outcomes: it classifies *findings* (`classify()`, `:204-218`) — only
**Confirmed + Critical + Security-signal** findings block (`NOT READY`); unconfirmed
candidates and non-security Criticals are reported, not blocking. Absent blockers, the
caller-proposed verdict is honored, else auto READY/WARNINGS by Confirmed-High presence.
Security attestation gates READY at `:280-295` (missing → exit 3; `fail` + READY →
contradiction exit 3; `security_exception` honored only for
`OPTIONAL_SECURITY_PROFILES = {Library, CLI, Open Source, Internal Tool, Experimental}`
`:80`, matching the profiles doc).

## 3. Confirmed defects (reproduced this phase)

| ID | Defect | Evidence |
|---|---|---|
| D-A1 | Hand-written attestation → READY (exit 0), zero scan executed | `verdict.py` with `{"gates":[{"name":"security","result":"pass"}]}` and with `{"gates_executed":["security"]}` on `[]` findings → `READY TO SHIP`, `security_gate_attested: true`, exit 0 (both shapes) |
| D-A2 | Forged security envelope+report (self-consistent SHA-256, fabricated `produced_by`) → FinalVerify `overall: verified`, rc 0 | Fabricated bundle run through `final_verify.py --registry specs/final/registry.json` |
| D-A3 | Empty-target scan completes cleanly | `final_security.py` on empty dir → `completed`, `files_scanned: 0`, no completeness floor |
| D-B1 | No machine-readable gate criteria; PASS/WARN/FAIL per gate is agent judgment recorded only as findings | `gates.md` bullet lists; `verdict.py` consumes findings, not gate outcomes |
| D-C1 | 9 benchmarks have **no code under test** (dirs contain only metadata/expected/golden) yet validator passes them | `benchmarks/benchmarks/*/` inventory; `validate-regression.py:47-75` checks only that expected/golden files load |
| D-C2 | Expected scores irreproducible: node-api expected **91/A**; actual pipeline math gives **100.0/A+** as-is (no `status` field → all skipped) or **99.0/A+** if all-Confirmed forced | `health_score.calculate()` on `expected-findings.json` (both variants run) |
| D-D1 | `compare_eval_runs.py --gate` is **ignored** (no such flag; always exit 0 on readable store) | `--gate` run exit 0; historical matrix reports `Deterministic: False`, score delta 3.7 OVER TOLERANCE, exit still 0 |
| D-E1 | `health_score.py` crashes on bare-list input (`AttributeError: 'list' object has no attribute 'get'`, traceback exit 1) while `validate_findings.py` accepts bare lists | Reproduced with `[{"id":"FC-SEC-001",…}]` |
| D-E2 | Category alias bug: `security`/`SECURITY` → Maintainability (score 97.8) vs `Security`/`sec` → Security (97.0) for one Confirmed High | `normalize()` (`health_score.py:40-44`) case-sensitive weights lookup + alias table missing `security`; reproduced for 6 spellings |
| D-F1 | `plugin/final.js` registers nothing (`return {}` hook-free scaffold); `setup` empty | `plugin/final.js` (full read) |
| D-F2 | Repo uses legacy singular `.opencode/agent/`; current official OpenCode docs specify `.opencode/agents/` (commands doc also notes legacy singular `command/` still discovered) | Docs: opencode.ai/docs/agents (accessed 2026-12-17); local v2.4.5 verified singular works (`plugin/README.md:20`) |

## 4. Existing controls that already work

- B-3 hash validation detects post-hoc artifact modification (stale-hash) and major-version incompatibility (FinalVerify self-test + chain, P21 must preserve).
- Router fixed-argv subprocess invocation (no shell), verbatim verdict capture, never-overwrite uniquified outputs.
- Pre-read credential gate (P14.2) is honestly documented as procedural; FinalSecurity output is metadata-only and redaction-verified by self-test.
- Drift validator pins registry↔spec values (25/25 adversarial drill); Unicode hygiene guard in CI integrity step.
- Fail-closed defaults: unknown profile, invalid findings, missing attestation (shape), incomplete harness evidence, deploy `--execute`.

## 5. Trust boundaries (as-is)

- **Trusted code:** bundled scripts (deterministic, stdlib-only, no network imports).
- **Procedural trust:** everything the *agent* does following SKILL.md (reading order, redaction, gate execution) — enforceable only by instruction.
- **Caller-controlled (the gap):** `--gate-attestation` file contents, findings JSON, `--out-dir` targets, and any hand-authored envelope/report files presented to Verify.
- **Untrusted:** audited repository contents/paths (P14.2 trust boundaries in SKILL texts).

## 7. P20.1 addendum — independent-invocation tracing

- `verdict.py` today has **no target argument**: router invokes it with findings +
  attestation + profile only (`final_router.py:119-123`); target identity reaches only
  `envelope_writer.py` (`_git_state(target)`, `envelope_writer.py:148-160`,210-240).
  ADR-001's resolution therefore threads `--target` router→verdict and derives binding
  there — a small, contained wiring change, no decision-logic change.
- Security envelope currently records `target.state = {commit: None, dirty: None}`
  (`final_security.py:113-114`) — the scanner captures no git state today; the proof
  design adds commit/dirty (or non-git tree digest) at scan time via the same read-only
  git queries the envelope writer already uses.
- Contract guarantee boundary is already normative: `specs/final/envelope/1.envelope.md`
  §6 — hash references give integrity checking relative to a trustworthy recorded hash;
  they are **not** tamper-proof, **not** authenticated (`produced_by` self-declared, no
  signing in v1). ADR-001's resolution is consistent with that boundary and does not
  upgrade hash claims into authenticity claims.
- Dedicated-component shape (P20.1 follow-up): invocation + bundle verification live in a
  shared `security_proof.py` module consumed by `verdict.py`/router, resolving the scanner
  only from the deterministic sibling path (no env/PATH override; absent sibling → fail
  closed). Registry, if ever enabled, is default-off audit-only.
- P20.1 re-reproduction (fresh, `/tmp/opencode/p20.1/`): hand attestation → READY exit 0;
  forged bundle → Verify `verified` rc 0; empty scan → `completed` with 0 files. All
  three behaviors remain present at baseline `36fd0f2`, traced to
  `verdict.py:_security_attestation`, `final_verify.py:check_reference` (existence +
  hash-if-present + `produced_by`-key-presence only), and `final_security.py:scan`
  (no completeness floor).

## 8. P20.2 addendum — deployment & snapshot facts

- Scanner/proof-component locations in every current context (repo-local `skills/`,
  global `~/.agents/skills/`, clean-copy) are same-uid writable (owner `dratiux`, agent
  uid 1000, verified `stat`/`id`): **no installation context today establishes scanner
  integrity against A1**. `--skill finalcode`-only installs additionally lack the sibling
  scanner (fail-closed per ADR-001). Hosts Claude/Cursor/Codex/Gemini: skill dirs likewise
  user-owned (documented locations in Host Compatibility); no protected-install variant
  exists yet in any host.
- Scanner execution facts: `final_security.py` has no sibling imports (single file);
  `verdict.py` inserts its own dir on `sys.path` (`:73`) for sibling imports — isolated
  `-I` invocation therefore still works for the scanner, and the proof launcher must scrub
  `PYTHONPATH/PYTHONHOME` and use fixed argv + neutral cwd (shadowing experiment, §6-log
  P20.2). Current scanner follows symlinks (escape reproduced), includes nested-repo
  files, skips only `.git` path parts and non-listed extensions, and records **no**
  per-file content hashes except matched-line hashes — the snapshot manifest (ADR-001
  P20.2) is net-new evidence, not a repackaging of existing outputs.
- Target identity today: scanner records resolved absolute root path only
  (`target.root`, git state explicitly `None`); envelope writer separately captures
  commit/dirty for its own target argument. No component binds scan→target→verdict today.

## 9. P20.3 addendum — trust classes & protected installation

- **Trust classes:** 0 Unprotected (diagnostic-only; READY denied — covers *all* current
  installs incl. global `~/.agents/skills`, which is same-uid writable and therefore not
  protected), 1 Protected Local (different-owner read/execute-only TCB: verdict stack +
  proof component + scanner + recorded interpreter, digest-verified by the protected
  launcher against protected install metadata), 2 External Trusted (future).
- **Linux minimum:** root-owned `/usr/local/lib/final-trusted/`, admin-installed, agent
  uid read+execute only, system interpreter `-I -B` scrubbed env — feasible and testable
  in CI (sudo available). **macOS/Windows:** admin-owned locations + ACLs + recorded
  interpreter digests designed in ADR-001; **not tested** (no such hosts in this
  environment) — feasibility is design-level only.
- **Distribution consequence:** `--skill finalcode`-only installs have no sibling scanner
  ⇒ fail-closed; the protected installation (when present) is the scanner locator,
  independent of how skills were installed. Single-skill and clean-copy installs are
  Class 0 by construction. Only the READY TCB needs protection; ordinary skills stay
  same-uid installs.
- **Hosts:** all five hosts launch agents as the user; protected-dir execution is
  host-agnostic once installed (host permission prompts may still gate execution outside
  the workspace — P24 verifies per host; not claimed here).

## 10. P20.4 addendum — TCB trace & snapshot semantics

Import/execution trace (FACT): `verdict.py` imports stdlib (`json`, `sys`, `pathlib`) plus
siblings `validate_findings.validate` (invoked in `validate_inputs`, :117) and
`profile_resolution` (`PROFILES`, `canonical_profile`, :74-75) via a `sys.path.insert` of
its own directory (:73) — the stdlib-shadowing surface the protected launcher's isolated
invocation must neutralize for the *scanner* path; the verdict stack itself is protected
by installation, not by invocation hygiene. `final_security.py` imports stdlib only, no
siblings. `health_score.py` is **not** imported by verdict (scores never gate READY in
code). `security_exception` traces to `verdict.py:80` mirroring
`core/certification-profiles.md` Optional-Gates listings (5 profiles); absent from
`specs/final/**` and FinalVerify (grep = 0) — represented only in verdict output (:310).
Snapshot semantics finalized in ADR-001 P20.4 (single-read binding + verdict-time
reconciliation; READY = scanned-bytes **and** still-matching at acceptance, residual
post-reconcile window documented).

## 11. P20.4.1 addendum — exception authority trace

- Profiles: Security is Optional (not Ignored) for Library/CLI/Open Source/Internal
  Tool/Experimental (`certification-profiles.md:128,139,150,161,172`); Mandatory for
  Default/SaaS/Enterprise/API per same tables.
- Code: `verdict.py:80` OPTIONAL_SECURITY_PROFILES cites that catalog; `:261-263` records
  the limitation; `:284-287` rejects exceptions elsewhere; blockers (`:269-275`) take
  precedence over the READY branch entirely; self-tests cover honored (Library) and
  rejected (API) exceptions plus fail/skip contradictions (`verdict.py:405-418`).
- Contracts: `security_exception` appears in **no** spec/envelope/verify text (grep = 0
  across `specs/final/**` and FinalVerify) — it is verdict-artifact-local, so ADR-001
  preserves it without contract change. Temporal semantics T0–T6 and the exact READY
  claim wording are defined in ADR-001 P20.4.1.

## 12. P20.4.2 addendum — branch & revalidation trace

- Existing reduce: malformed attestation shape (`gates` non-list; non-string
  `security_exception`) raises `VerdictInputError` in `validate_inputs` **before**
  exception handling — reproduced exit 3 on Library even with a valid exception string
  present; valid bypass control → READY, `security_gate_attested: false`. No proof
  artifact exists in current code, so invalid-proof+bypass (truth-table row 6) is
  genuinely unspecified ⇒ OWNER DECISION REQUIRED (ADR-001 alternatives (i) fail-closed
  PROPOSAL / (ii) bypass-independent).
- Authorization is now Branch A (PASS: trust+proof+snapshot+completeness, no blocker) /
  Branch B (BYPASSED: authorized profile + exception + no blocker; proof/snapshot not
  required; diagnostic scans stay diagnostic). P20.4.1's single combined formula is
  superseded wherever it reads as requiring proof for bypass or treating bypass as proof.
- Revalidation is a separate consumer-side event (re-enumerate → recompute manifest →
  compare digest); historical bundle verification remains integrity-only.

## 13. P20.5 addendum — consistency audit outcome

Cross-checked all P20-series documents for contradictions: the only material conflicts
found were (1) P20.4.1's combined READY formula vs Branch B proof-freedom — superseded by
P20.4.2 branch separation; (2) P20.4.1 row-6 PROPOSAL vs existing malformed-shape
precedent — now OWNER APPROVED fail-closed (Decision Register D-05); (3) P20's
registry-required element vs P20.1 demotion — superseded, registry audit-only. No
remaining contradictions: PASS/BYPASSED, trust classes, T4 claim, TCB scope, and version
boundaries agree across ADR-001, threat model, this assessment, contract impact, and
roadmap. Skills.sh stale-listing status (D-18) and cross-platform validation (D-12)
remain open external/deferred items, explicitly not resolved by this package.

## 6. Reproduction log

All reproductions ran with `PYTHONDONTWRITEBYTECODE=1`, outputs under `/tmp/opencode/p20/`;
no repository file was modified. Commands: `verdict.py … --gate-attestation <handwritten>`
(exit 0 both shapes); forged-bundle `final_verify.py` (rc 0, `verified`); empty-target
`final_security.py` (`completed`, 0 files); `health_score.py` bare list (traceback rc 1) and
wrapped (rc 0); alias matrix via `calculate()` (6 spellings); `compare_eval_runs.py
runs.json [--gate]` (exit 0, `Deterministic: False`); benchmark expected-score recomputation
(100.0 / 99.0 vs expected 91/A).
