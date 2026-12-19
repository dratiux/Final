# P61 Repository Audit

**Date:** 2026-12-19 · **Branch:** `maintenance/p61-post-release-audit` (from `main` @ `488d7ea`)
**Published release under audit:** `v7.0.1`
**Classification:** `P61_COMPLETE_WITH_NON_BLOCKING_LIMITATIONS`

## 1. Actual repository baseline

| Item | Verified value |
|---|---|
| Repository / origin | `/mnt/nubiria/Projects/Final/08_Code` / `https://github.com/dratiux/Final.git` |
| `main` = `origin/main` | `488d7eaf708e6a75ec0cf6fc1ac500c62fdfffc4` (P59 merge commit) |
| Local audit-branch start | `488d7ea` |
| `v7.0.1` tag | annotated object `373bfc6e84e4ed12720c97e0315b66d24925d916` → `872e39334f3f93a78ed7e028a43bfcbc36f22b7f` (local and remote identical) |
| GitHub Release `v7.0.1` | `Final v7.0.1`, published, not prerelease, **Latest**, body byte-equal to `docs/releases/v7.0.1.md` |
| `v7.0.0` | → `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb` (unchanged) |
| `v6.2.1` | → `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` (unchanged) |
| Working tree at start | clean (owner approval records untracked on the release branch) |

No tag or release was moved, deleted or recreated; no history was rewritten.

## 2. Audit scope

Repository structure, product identity, eight stages, orchestration, skills and commands, documentation, governance, verification infrastructure, security/supply chain, CI/CD, branding, dependencies and compatibility, plus the published release.

## 3. Architecture findings

- **Parent identity:** Final is the sole parent product; nine `SKILL.md` files (`final` + eight stages); no tracked legacy capability skills. README and docs present Final as one product.
- **Eight stages:** IDs, commands, skill directories, registry entries and contracts match the approved table exactly. `/final` is the entry point; stage commands are independent. Maintenance/Evolution is not a stage.
- **Orchestration:** stage dependency DAG is acyclic; `stage_runner` enforces prerequisites, one-stage execution, no auto-transition, justified skips bound to A2 approvals, and resume. No dead ends or circular transitions were found.
- **Project State:** single writer, digest-chained, recoverable, invalidating; independent stage execution updates it only through the engine.

## 4. Documentation findings

- Link validation: 65 relative links resolve.
- Public identity scan: 0 retired identities on public surfaces.
- Commands referenced in docs exist (`/final`, eight stage commands, installer, validators).
- README explains Final as a coherent product.
- **Defect (remediated):** `CHANGELOG.md` still marked `[7.0.1]` and `[7.0.0]` as `Unreleased` after publication; corrected to the recorded publication date `2026-12-18`.
- Installation and upgrade instructions match the `final` namespace and host status.

## 5. Skills and commands findings

- All nine skills have valid metadata, correct stage ownership and existing scripts/contracts (`stage_registry --validate` checks files).
- Generated host surfaces equal the registry (27 files); no retired command is exposed.
- Integrity validator passes across all nine skills (0 broken references, 0 orphans, 0 prohibited Unicode).
- Internal governance is not presented as a user-facing stage.

## 6. Governance findings

- A0–A7 semantics intact; owner-only A1–A5/A7; A6 separation; artifact and five-field context binding; replay resistance (`used_for`); expiry/revocation/denial; fail-closed Delivery.
- The four v7.0.1 approvals are valid for subject `sha256:50fd7973…` at `872e393`; the v7.0.0 approvals are correctly rejected as stale.
- A7 remains a genuine owner boundary: the interactive interface refuses non-TTY execution.
- No bypass path was found through stage commands, plugin, host adapters or direct engine invocation.
- **Gap (open, P2):** publication is a manual owner-run sequence; no automated control prevents tagging/releasing without approvals. Recommendation: a tag/release workflow guarded by a protected GitHub environment keyed to the governance decision.

## 7. Verification findings

- 42/42 deterministic self-tests pass; plugin 14/14; installer suite; benchmarks and tiny-app pipeline; spec drift with 25/25 adversarial drill.
- Tests are isolated (temp dirs, injected euid/roots, no shared mutable state observed); the security unit test is guarded against host-root access.
- **Skipped / not run:** hosted protected integration (`SKIPPED_ENVIRONMENT_NOT_QUALIFIED`), interactive TUI listing, Claude Code/Cursor/Codex/Gemini live sessions. The qualified integration passed on this Class 1 host.
- **Defect (remediated):** the eval fixture had been flattened, so its `import config` no longer resolved; the original `fixtures/tiny-app/` layout was restored.

## 8. Security findings

- Secret scan over shipped artifacts: clean (the documented fake-credential eval fixture is justified).
- No credentials or private keys committed; no secrets in logs.
- Hash verification is integrity, not publisher authenticity (documented).
- No security control was weakened.
- **Defect (remediated):** the CI workflow had no explicit token-permission block; `permissions: contents: read` was added.
- **Info (open):** actions are pinned to major tags, not commit SHAs; tag `v7.0.1` is unsigned (no signing key configured).
- No unsafe shell interpolation of untrusted input was found in the workflow (values flow through `env`, not inline `${{ }}` in scripts).

## 9. CI/CD findings

- Triggers: `push` to `main`, `pull_request`. No tag/release workflow (see §6 gap).
- Three-job design with explicit status semantics; a skipped mandatory integration yields `BLOCKED`.
- Jobs run unprivileged; deterministic job requires no protected TCB.
- Failure propagation verified; aggregate cannot be green on a failed deterministic job.
- Release lifecycle is documented as distinct phases (prepare → verify → approve → merge → tag → publish → post-verify).

## 10. Branding findings

- `assets/final-logo-dark.png` is the sole asset: valid 735×76 RGBA PNG, SHA-256 `c2f9be564483d3d90df87a620820ce5394af0c3e467f93ddd2fbaac5b15d9c5d`.
- `branding/` is absent; no stage-specific logos; README references the canonical relative path.
- No obsolete branding is displayed as current identity.

## 11. Compatibility findings

- Python ≥ 3.9, standard library only (one non-stdlib import belongs to a non-executed eval fixture, now coherent again).
- Node ≥ 18 for the plugin; no npm dependencies.
- No lockfiles or pinning required for runtime.
- **Defect (remediated):** the owner policy was hard-coded to one local user with no external override; resolution now supports `--policy` > `$FINAL_OWNER_POLICY` > `~/.config/final/owner-policy.json` > shipped default.

## 12. Remediations

| ID | Severity | Finding | Status |
|---|---|---|---|
| F-01 | P3 | Eval fixture `import config` broken by flattened layout | REMEDIATED (`9e5d717`) |
| F-02 | P3 | CI workflow without least-privilege permissions | REMEDIATED (`9e5d717`) |
| F-03 | P2 | CHANGELOG marked released versions Unreleased | REMEDIATED (`9e5d717`) |
| F-04 | P2 | Owner policy not externally overridable | REMEDIATED (`9e5d717`) |
| F-05 | P2 | No automated release gate on tag/release publication | OPEN (recommendation recorded) |
| F-06 | P3 | Actions pinned to major tags, not SHAs | OPEN (recommendation recorded) |
| F-07 | INFO | Node 20 deprecation annotations | OPEN (upstream) |
| F-08 | INFO | `v7.0.1` tag unsigned | DOCUMENTED LIMITATION |
| F-09 | INFO | Hosted protected integration skipped | DOCUMENTED LIMITATION |
| F-10 | INFO | TUI/non-OpenCode host sessions not run | DOCUMENTED LIMITATION |
| F-11 | INFO | Internal rule-registry version `5.5.0` | NOT A PRODUCT IDENTITY |
| F-12 | INFO | Local ignored files carry earlier identity | OWNER-LOCAL CLEANUP |
| F-13 | INFO | Historical/internal docs retain old identities | INTENTIONAL |

Details: `P61-REMEDIATION-REPORT.md`.

## 13. Remaining limitations

- No automated enforcement of governance before release publication (F-05).
- Action pinning and unsigned tag (F-06, F-08).
- Hosted integration and interactive/host sessions unavailable here (F-09, F-10).
- Privileged TCB reinstall remains an administrator action; the live installation is verified Class 1 against current sources.
- Project State/approvals are integrity-bound, not cryptographically authenticated.

No P0 or P1 finding remains. All remediations were verified by the full suite (42/42 self-tests, plugin 14/14, benchmarks, drift, identity, branding, links, version sync).

Maintenance-branch release subject (informational, not a release candidate): `sha256:4f8db8a41168b787efb1cc1b76b48eb6f1a4ad1d7a4d50fd2d8458bf2e1ac2bf`.

## 14. P61 addendum — skills.sh catalog and late findings

After the first audit pass, the live `skills.sh` catalog was inspected (required check) and revealed two additional findings:

| ID | Severity | Finding | Status |
|---|---|---|---|
| F-14 | **P1** | Three of the eight stage skills (`final-planning`, `final-development`, `final-delivery`) were uninstallable: unquoted `": "` in their SKILL.md YAML descriptions made the skills CLI skip them. | **REMEDIATED** (`b2e809a`): descriptions quoted; all nine parse; `npx skills add . --list` now reports **Found 9 skills**; integrity validator extended with a frontmatter check. |
| F-15 | P3 | The integrity validator's Unicode self-test scanned unrelated sibling trees under `/tmp`, making it environment-dependent. | **REMEDIATED** (`b2e809a`): ecosystem detection scoped to a directory named `skills`. |
| F-16 | P2 | The public catalog lists six obsolete standalone identities and misses three current stages until the fix is pushed and reindexed. Removal has no documented self-service mechanism. | **EXTERNAL ACTION REQUIRED** — see `P61-SKILLS-SH-CATALOG.md`. |

Machine-readable results: `P61-AUDIT-RESULTS.json` (30 checks: 24 PASS, 2 FAIL, 1 SKIPPED, 3 NOT RUN; 16 findings: 0 P0, 1 P1, 4 P2, 4 P3, 7 INFO). Both FAIL checks are documented external/process items (F-05, F-16), not repository defects left unaddressed.
