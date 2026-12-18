# P20 — Contract Impact Matrix

No contract or schema is changed by this package. Rows describe the *proposed* P21–P24
changes' impact so owners can approve them knowingly. “Version” = required version action
if implemented as designed.

| Proposed change | Affected contract / schema | Compatibility risk | Versioning requirement | Migration / historical artifacts |
|---|---|---|---|---|
| ADR-001 security proof artifact (`final.security-proof/1`) + registry (P20.1: optional/audit-only; P20.2: + content manifest + trust_class; P20.3: trust_class gates READY — Class 0 never authorizes; P20.4: complete TCB incl. verdict stack + snapshot manifest digests; P20.4.1: `security_exception` semantics unchanged — BYPASSED distinct from PASS, verdict-artifact-local, no envelope/verify contract touch; P20.5: row-6 invalid-proof fail-closed OWNER APPROVED, exception contract itself unchanged; P20.4.2: Branch A PASS / Branch B BYPASSED formally separated — Branch B requires no proof/snapshot; invalid-proof+bypass row OWNER DECISION REQUIRED, no contract text changed) | `final.envelope` (additive proof `outputs` reference; proof `produced_by.version` = implemented `1` per spec §9.9), new `final.security-proof` contract entry in `specs/final/registry.json` incl. manifest digest + scanner implementation digest + trust_class; B-6 guarantee boundary unchanged (integrity, not authenticity, per envelope spec §6) | **Medium** — verdict READY path changes (fail-closed on missing/incomplete proof; trusted-invocation rescan); envelope readers unaffected | New contract entry v1; envelope stays 1.0 (additive outputs); registry minor bump | Legacy attestations rejected with migration message; legacy envelopes remain FinalVerify-verifiable for integrity but cannot authorize READY; historical artifacts unchanged; `same-uid-unprotected` proofs labelled as integrity-evidence-only unless ownerpolicy accepts them for READY |
| ADR-002 gate-criteria.json + gate outcomes | None initially (capability-local rules file, like `rules/rule-registry.json`); later B-4 declaration may adopt | **Medium** if verdict consumption changes outcomes — mitigated by byte-parity gate before any consumption | Criteria `schema_version`/`criteria_version` independent; no contract bump | Historical findings/verdicts unchanged; gate outcomes are new derived artifacts |
| ADR-003 benchmark quarantine + `--pipeline` | None (repo tooling only) | Low (CI output semantics) | Benchmark definition version fields stay; pending/ marked unverified | Historical goldens preserved byte-for-byte under `pending/`; profile-verification claims downgraded |
| ADR-004 comparator `--gate` + candidate marking | None (eval run-record schema is internal; additive optional fields) | Low | None (tool-internal) | Historical runs unchanged, correctly not candidates |
| ADR-005 health-score normalization | `references/health-score.md` weights/grades unchanged; findings input acceptance widens | Low–Medium (scores for previously mis-mapped spellings change: e.g. 97.8→97.0) | None (behavioral correction within existing spec) | Historical scores not restated; future scores canonical |
| ADR-006 plugin registration (transforms/config hook) | None (host integration only) | Low (additive registration; collision-skip) | Plugin package version independent (stays private 0.1.0 until owner publication decision) | Repo-local `.opencode/` path unchanged |
| ADR-007 host adapters + installer | None (new `hosts/` tree; shared engine untouched) | Low (additive files; managed blocks in user files are the risk surface — installer safety model applies) | None | Uninstall restores pre-install bytes outside managed blocks |
| `.opencode/agent/` → `agents/` (ADR-006 §5) | None (host config layout) | Medium if installed 2.4.5 ignores plural — gated on live verification before moving | None | Existing users on legacy layout unaffected until they update the repo checkout |

## Cross-cutting notes

- **B-3/B-6 integrity is never weakened** by any proposal: hash checks, provenance
  (`produced_by`, `run_id`), and fail-closed semantics are prerequisites, not alternatives.
- **Timestamps:** proof freshness uses engine-generated UTC timestamps (existing `_ts()`
  convention); no wall-clock trust beyond same-run/commit binding is claimed.
- **Historical artifacts** (v6.0.0/v6.0.1 releases, eval runs, golden reports) are never
  rewritten; corrections apply prospectively with explicit migration messages.
