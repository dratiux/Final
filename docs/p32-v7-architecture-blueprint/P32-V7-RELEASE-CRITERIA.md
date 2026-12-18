# P32-K — v7.0.0 Release Scope, Version Synchronization and Acceptance Criteria

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Target release:** Final v7.0.0 (explicitly approved major release).

## 1. Current version carriers (FACT, v6.2.1 baseline)

| Carrier | Current value | Kind |
|---|---|---|
| Git tag / GitHub release | `v6.2.1` (published 2026-12-18T17:04:37Z) | Product release |
| `CHANGELOG.md` latest section | `[6.2.1] - 2026-12-18` | Product |
| `README.md` | v6.2.0 (line 31), v6.2.1 (line 267), "last published v6.0.2" | Product (stale, inconsistent) |
| `RELEASE.md` title | "Final — v6.2.1 Release" | Product |
| `SUPPORTED.md` version history | 6.2.0, 6.2.1, 6.1.0, … (order inconsistent) | Product |
| `SECURITY.md` supported versions | 6.0.x, 5.5.x | Product (stale) |
| `skills/finalcode/SKILL.md` | "Version: 5.5.0" | Capability (independent) |
| `plugin/package.json` | 0.2.0 | Plugin (independent) |
| `specs/final/registry.json` | `registry_version` 1.1.0 | Contract registry (independent) |
| `skills-lock.json` (ignored local) | finalcode @ 787b089… | Local install lock |

There is no single machine-readable product-version source (FACT).

## 2. Version synchronization design (PROPOSAL)

- Add `version.json` at the repository root: `{"product": "Final", "version": "7.0.0", "schema_version": 1}` as the single product-version authority.
- Add `scripts/validate-version-sync.py` (stdlib-only, `--self-test`) that checks: CHANGELOG's newest heading, README release references, RELEASE/internal release note, SUPPORTED/SUPPORT docs, SECURITY supported-versions table, docs index/release page, delivery manifest, and the git tag (when run in a tagged checkout). It fails on mismatch and on any stale legacy version string.
- CI runs the validator on `main` and on release branches.
- Independent versions stay independent and are explicitly excluded: stage contract versions, `registry_version`, plugin package version, `final.envelope` 1.0, `final.output-root` Rev10, schema versions.

## 3. Release scope (PROPOSAL)

Required product changes:

1. Eight official stage identities, skills and commands, with contracts (`P32-D`).
2. `/final` orchestrator over the eight stages (`P32-C` §8).
3. Canonical Project State (`P32-E`).
4. Governance and approval model (`P32-F`).
5. Functional migration and retirement of the seven-capability surface (`P32-G`, `P32-J` phase 9).
6. Plugin and host registration for the v7 surface, incorporating the P31 fix (`P32-H`).
7. Public identity reset (`P32-I`).
8. Version synchronization, release notes, delivery manifest and rollback plan.
9. Tests and evidence for all of the above (`P32-L`).

Explicitly out of scope: deployment execution (still refused), hosted service, npm/plugin publication, per-run layout (D-γ), macOS/Windows protected install, marketplace registration claims.

## 4. Compatibility decisions (INFERENCE + OPEN)

| Surface | v7 decision (PROPOSAL) | Status |
|---|---|---|
| `final.envelope` 1.0 artifacts | Remain readable and valid; appended stage records reference them | Compatible |
| `final.output-root` Rev10 | Unchanged in v7.0.0 unless O-P32-01 is approved | OPEN |
| `final.discovery-spec/1` approved baselines | Remain valid inputs; v7 migrates them by hash into Project State | Compatible |
| Verdict artifact bytes | Preserved unless O-P32-19 (banner identity) is approved as a break | OPEN, release-blocking |
| Skill identities `finalcode`, `finalharness`, … | Removed at v7.0.0 (major break) | Breaking, documented |
| `/finalcode` command | Removed at v7.0.0 | Breaking, documented |
| Project State schema | New; one-way migration from v6 workflow/discovery artifacts | Breaking for tooling, compatible for users |
| v6 installed skills | Not auto-upgraded; users install v7 fresh (`npx skills add`) | Documented |
| Historical outputs | Remain valid hash-pinned records; no capability migrates them | Compatible |
| Plugin | Optional; unpublished; OpenCode-only | Unchanged policy |

No compatibility promise is made for internal skill directory names or for tools that imported FinalCode scripts directly.

## 5. Release-blocking conditions (PROPOSAL)

A v7.0.0 release cannot be approved while any of these is unresolved:

1. O-P32-01 output-root namespace decision (keep `finalcode` or change D-β).
2. O-P32-19 public output identity / verdict banner decision.
3. O-P32-20 legacy branding asset disposition.
4. O-P32-02 P31 integration choice.
5. Any parity gap in `P32-J` phase 9 (a v6 behavior without a v7 owner and passing test).
6. Protected TCB install/verify/rollback not validated at the new paths (admin test) if paths moved.
7. Version-sync validator failing.
8. Public-surface former-name scan failing (allowlist excepted).
9. Any mandatory row of `P32-L` failing without an owner-approved limitation.
10. Delivery manifest hash verification failing or approval chain stale/missing.
11. Unsupported claim present in public docs or release notes.
12. A7 delivery approval not recorded.

## 6. Release artifacts (PROPOSAL)

- Git tag `v7.0.0` (annotated) and GitHub release with notes derived from `docs/releases/v7.0.0.md`.
- `final.delivery-manifest/1` JSON with SHA-256 for every shipped artifact.
- Rollback plan referencing the v6.2.1 manifest.
- Release evidence bundle (internal): command log, environment versions, test outputs, hashes, approvals.
- No npm package, no plugin publication, no marketplace entry claimed.

## 7. Rollback and recovery (PROPOSAL)

| Point | Action |
|---|---|
| Before tagging | Revert the release-prepared commits; `main` returns to the last green phase. |
| After tagging, before publishing | Delete the local tag only (never a remote tag); fix and re-tag. |
| After publishing | **Never move or delete the published tag.** Publish a corrective patch release; document the defect. |
| Project State corruption | Restore the last valid revision from history/backup; quarantine the corrupt head (`P32-E` §6-7). |
| TCB misinstall | Use the installer's recorded rollback metadata; re-verify digests. |
| Host registration regression | Remove plugin/host files; skills remain usable. |

## 8. Acceptance criteria for v7.0.0 (PROPOSAL)

1. Exactly nine SKILL.md files: `final` + eight stage skills.
2. `/final` and eight stage commands registered where the host supports commands; limitations documented.
3. Each stage contract has all required sections and schema fixtures.
4. Project State, governance and invalidation implemented with their test suites.
5. Full regression and new suites green; plugin suite green; installer suite green; spec drift green; benchmark structural and pipeline green.
6. Public docs pass the former-name scan, link check and claim review.
7. Version carriers synchronized at 7.0.0.
8. Delivery manifest and rollback plan verified; `final_deploy.py --execute` still refused.
9. A7 delivery approval recorded; publication performed by the owner.

## 9. Release notes specification (PROPOSAL)

`docs/releases/v7.0.0.md`: a short statement of what Final is, the eight stages, what ships, installation, compatibility (breaking changes stated plainly without old product names), known limitations, and a link to the full documentation. No migration history, no former names, no claim of being the first release.

## 10. Open questions (OPEN)

- O-P32-23: whether `version.json` should also carry a release channel (`stable`/`preview`) and a release date field, or stay minimal.
- O-P32-24: whether the plugin version becomes 0.3.0 with the v7 surface or stays independent at 0.2.0 until a publication decision.
