# P32-N — Final Report: Final v7.0.0 Architecture Audit and Migration Blueprint

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Date:** 2026-12-18 · **Repository:** `/mnt/nubiria/Projects/Final/08_Code`
**Readiness classification:** `READY_WITH_BLOCKERS`

## 1. Executive summary

The repository is a healthy v6.2.1 tree: clean, fully green on its existing suites, and with all seven v6 capabilities working as tested. The P31 plugin fix exists as a verified local commit but is **not integrated**. The v7.0.0 transformation is architecture work, not a repair: the current seven-capability surface must become one product (Final) with eight lifecycle stages, a unified Project State, and a separated governance layer, while preserving the deterministic engines that currently live inside FinalCode and its companions.

This package specifies the target architecture, eight stage contracts, Project State, governance, functional mapping, host integration, public identity reset, a twelve-phase reversible migration plan, release criteria and a test/evidence matrix. It is sufficient to start implementation of phases 2–8 without guessing. Five product-level decisions must be made by the owner before the migration reaches skill retirement, documentation and release (listed in §6).

No implementation file was modified. The only repository writes are the fourteen documents in `docs/p32-v7-architecture-blueprint/`.

## 2. Actual Git baseline (FACT)

- Branch `main`, HEAD `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` (tag `v6.2.1`), synchronized with `origin/main`, clean working tree, 106 commits, 332 tracked files, 17 tags.
- Only other branch: `fix/plugin-setup-registration` at `94bf329…` in worktree `/tmp/opencode/p31-fix`, 1 ahead / 0 behind `main`.
- Remote `origin` = `https://github.com/dratiux/Final.git`; repository public, default branch `main`.
- GitHub release `v6.2.1` is published (`isDraft=false`, `isPrerelease=false`, `2026-12-18T17:04:37Z`) — verified read-only via `gh`; the README still claims v6.0.2 as the last published release (stale documentation).
- Toolchain: Python 3.14.10, Node v26.13.1, OpenCode v2.5.1.

## 3. Is P31 integrated? (FACT)

**No.** `94bf329` is not an ancestor of `main`, is not pushed, is not tagged, and `v6.2.1` still points at `2d234ac`. Its plugin tests pass 13/13 (re-run in this session). Recommended integration is merging it into `main` without a new tag (Option A), then adapting its `setupFinal` structure to the v7 nine-command surface. The owner may instead choose a v6.2.2 patch release or folding it into the v7 branch (O-P32-02).

## 4. Key findings

### Architecture and lifecycle
1. Seven user-facing capability identities exist today; only Final is the product under v7, and the other six must be absorbed, retained as engines/governance, or retired (FACT).
2. The existing `final.discovery` contract plus `discovery.py` is the strongest foundation for stage 1; Verification (verdict stack, Security Proof, replay, review, gate shadow) is the strongest engine; **Design is the weakest** and needs a genuinely new artifact and engine (INFERENCE).
3. There is no unified Project State: `workflow.py` state JSON and `final.discovery-spec/1` are separate (FACT). A digest-chained, single-writer `final.project-state/1` is specified (PROPOSAL).
4. Governance is split between Final's approval gate and FinalHarness; v7 consolidates approval validation into governance while keeping control evaluation as evidence (PROPOSAL).
5. Ten contracts are registered in `specs/final/registry.json`; the registry remains the single authority and gains stage entries (FACT + PROPOSAL).

### Plugin and hosts
6. The P31 root cause is understood and fixed on a branch: OpenCode v2.5.1 invokes `setup(app)`, not the `server` factory; registries are additive `agent.transform`/`command.transform` (FACT from P31 evidence, source reviewed).
7. Only OpenCode has live host evidence. Claude Code, Cursor, Codex and Gemini are structural/unit-only; Gemini CLI carries an upstream lifecycle risk (FACT).

### Public identity and release
8. The old identity is embedded in README, CHANGELOG, CONTRIBUTING, SECURITY, templates, host command text, skill frontmatter, `AI-CONTEXT.md`, and the verdict report banner (FACT).
9. Two contract-level identity conflicts need owner decisions: the `finalcode` output-root namespace (D-β Rev10) and the `FINALCODE CERTIFICATION REPORT` banner (byte compatibility vs identity) (FACT + OPEN).
10. Version carriers are unsynchronized and partly stale; there is no single version authority (FACT).
11. The protected TCB installer hard-codes `skills/finalcode/scripts/...`, making it the highest migration risk (FACT).
12. Historical material (`archive/`, `docs/p20/`, git history, `LICENSE`) must be preserved and kept out of the new public narrative (APPROVED constraint).

## 5. Deliverable index

| Doc | Path |
|---|---|
| A Baseline | `docs/p32-v7-architecture-blueprint/P32-BASELINE.md` |
| B Inventory | `docs/p32-v7-architecture-blueprint/P32-EXISTING-INVENTORY.md` |
| C Target architecture | `docs/p32-v7-architecture-blueprint/P32-TARGET-ARCHITECTURE.md` |
| D Stage contracts | `docs/p32-v7-architecture-blueprint/P32-STAGE-CONTRACTS.md` |
| E Project State | `docs/p32-v7-architecture-blueprint/P32-PROJECT-STATE.md` |
| F Governance/approvals | `docs/p32-v7-architecture-blueprint/P32-GOVERNANCE-APPROVALS.md` |
| G Functional mapping | `docs/p32-v7-architecture-blueprint/P32-FUNCTIONAL-MAPPING.md` |
| H Plugin/host integration | `docs/p32-v7-architecture-blueprint/P32-PLUGIN-HOST-INTEGRATION.md` |
| I Public identity reset | `docs/p32-v7-architecture-blueprint/P32-PUBLIC-IDENTITY-RESET.md` |
| J Migration plan | `docs/p32-v7-architecture-blueprint/P32-MIGRATION-PLAN.md` |
| K Release criteria | `docs/p32-v7-architecture-blueprint/P32-V7-RELEASE-CRITERIA.md` |
| L Test/evidence plan | `docs/p32-v7-architecture-blueprint/P32-TEST-AND-EVIDENCE-PLAN.md` |
| M Decisions/open issues | `docs/p32-v7-architecture-blueprint/P32-DECISIONS-AND-OPEN-ISSUES.md` |
| N Final report | `docs/p32-v7-architecture-blueprint/P32-FINAL-REPORT.md` |

## 6. Unresolved risks and owner decisions

Owner input required before later phases (details in `P32-DECISIONS-AND-OPEN-ISSUES.md`):

1. **O-P32-01** runtime namespace `finalcode` → `final` (keep D-β Rev10 or change it).
2. **O-P32-02** P31 delivery path (merge now recommended).
3. **O-P32-19** public output identity / verdict banner (change and re-baseline recommended).
4. **O-P32-14** whether organization intelligence is in v7 scope (recommended: no; archive docs).
5. **O-P32-20** disposition of legacy capability logo assets.
6. **O-P32-21** handling of `RELEASE.md` and `docs/p20/…` in the public repo.
7. **O-P32-11 / O-P32-12** approval authenticity policy and whether harness controls are mandatory for delivery approval.

Top migration risks: TCB path breakage (R-P32-01), installed-user/marketplace disruption (R-P32-02), loss of undocumented behavior in 79 FinalCode knowledge docs (R-P32-03), state corruption (R-P32-05), approval bypass (R-P32-06).

## 7. Readiness assessment

### `READY_WITH_BLOCKERS`

Rationale:

- READY: the target architecture, stage contracts, state model, governance model, mapping, host assessment, documentation specification, migration sequence, rollback strategy, release criteria and verification matrix are precise enough to begin implementation phases 2–8 (registry, contracts, state, governance, stage skills, orchestration, hosts) without guessing fundamental engineering decisions.
- BLOCKERS: phases 9–12 (retirement of old identities, public documentation, release) cannot start safely until the owner resolves the identity/namespace/banner and P31 decisions above (O-P32-01, -02, -14, -19, -20, -21), and until the protected TCB reinstall procedure is validated.

No claim is made that v7 is implemented, tested, released, or certified. P32 ends here; P33 and later phases are not started.
