# P32-I — Public Identity and GitHub Documentation Reset

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Status:** specification only. No public document was written or modified in P32.

## 1. Policy (APPROVED constraints, PROPOSAL execution)

1. The public documentation set is **rewritten as a new coherent set**, authored from Final outward. It is not a search-and-replace of the current documents.
2. The public narrative starts with **Final** and its **eight official stages**. It does not mention former standalone identities, former product names, or historical release versions.
3. Internal migration history stays in internal records (`docs/p20/…` remains internal history; new internal notes may live under `docs/p32-v7-architecture-blueprint/` and its successors). It is not copied into the public README, docs index, or release narrative.
4. Git history, tags and old releases are preserved; nothing is rewritten. v7.0.0 is never described as the first release or first commit.
5. `CHANGELOG.md` may intentionally begin at v7.0.0 and omit older release narratives; the old file remains in git history.
6. Legal notices are preserved: `LICENSE` (MIT, © 2026 Abdullah K.) is not edited. Copyright/attribution/third-party notices are never removed merely because they contain a historical name.
7. Any legal or licensing conflict is reported for review, not silently rewritten.
8. No unsupported claims: no certification, trust, live-host or marketplace claims without evidence.

## 2. Public surface inventory (FACT) and disposition

| Surface | Current state | Disposition |
|---|---|---|
| `README.md` (481 lines) | Seven-capability ecosystem narrative, FinalCode hero, mixed stale release statements | **Rewrite completely** |
| `CHANGELOG.md` (101 KB) | Begins "All notable changes to FinalCode"; history to v2.0.0 | **Replace with new file starting at 7.0.0** (history preserved in git) |
| `CONTRIBUTING.md` | Titled "Contributing to FinalCode" | **Rewrite** |
| `SECURITY.md` | "seven skill definitions"; supported 6.0.x/5.5.x | **Rewrite** (keep disclosure channel) |
| `CODE_OF_CONDUCT.md` | Contributor Covenant | **Review and retain**; update only identity/contact fields if any |
| `LICENSE` | MIT, © 2026 Abdullah K. | **Retain unchanged** |
| `.github/ISSUE_TEMPLATE/{bug_report,documentation,feature_request}.md`, `config.yml` | FinalCode wording | **Rewrite** |
| `.github/pull_request_template.md` | Generic | **Review/update** for stage contracts |
| `.github/DISCUSSION_TEMPLATE/general.yml` | "seven-capability ecosystem for OpenCode" | **Rewrite** |
| `.github/workflows/ci.yml` | FinalCode-era steps | **Update** (public file; keep benchmark/spec drift jobs) |
| GitHub description | "A modular, evidence-governed AI development ecosystem…" | **Reset** (owner applies via GitHub settings) |
| GitHub topics | agentic-workflows, ai-agents, ai-development, developer-tools, software-engineering | **Review**: keep generic ones; add lifecycle/orchestration topics; remove none without owner confirmation |
| GitHub release v6.2.1 (published) | Historical release | **Never alter**; v7.0.0 is a new release |
| Badges | skills.sh, release, license, CI | **Re-evaluate**: drop any badge that cannot be verified for v7 (e.g., skills.sh listing) |
| Branding images | Master/compact Final logos + six capability logos | **Use Final master/compact only**; capability logos leave the public presentation (file disposition OPEN O-P32-20) |
| `docs/architecture.md`, `docs/philosophy.md` | Ecosystem/FinalCode framing | **Rewrite** |
| `SUPPORTED.md`, `SUPPORT.md` | Framework matrix, FinalCode troubleshooting | **Rewrite** as Final support docs |
| `RELEASE.md` | Internal release engineering narrative with migration history | **Demote to internal**; not part of public docs. Public release documentation is a new `docs/releases/` page |
| Skill frontmatter descriptions (7) | Capability product descriptions | **Replace with 9 stage/product descriptions** (§5) |
| `plugin/README.md`, `plugin/package.json` description | Final plugin, capability boundaries | **Update** for nine-command surface |
| `hosts/gemini/commands/*.toml` descriptions | "Route through Final (parent) to FinalCode" | **Regenerate** from stage registry |
| `.opencode/commands/finalcode.md` | Restricted internal entry | **Remove at release** (after migration) |
| `AI-CONTEXT.md` (local, ignored) | "Name: FinalCode", project ID `finalcode` | **Update locally** to Final (not a release artifact) |
| `skills-lock.json` (local, ignored) | `finalcode` @ commit | **Regenerate** after migration |
| Repository source comments/banners | "FINALCODE CERTIFICATION REPORT" banner and `finalcode` capability ids | **Decide** (§6): public output identity must not present a competing product |

## 3. Target public documentation structure (PROPOSAL)

```
README.md                         # front door: what Final is, eight stages, quick start, links
CHANGELOG.md                      # begins at 7.0.0
CONTRIBUTING.md
SECURITY.md
CODE_OF_CONDUCT.md
SUPPORT.md
LICENSE
docs/
├── README.md                     # documentation index and navigation
├── overview.md                   # product overview and principles
├── lifecycle.md                  # the eight-stage lifecycle and how stages relate
├── stages/
│   ├── discovery.md  requirements.md  architecture.md  design.md
│   └── planning.md   development.md   verification.md  delivery.md
├── commands.md                   # /final and /final-<stage> reference
├── project-state.md              # persistent project state explained for users
├── governance.md                 # approvals and risk-proportional gates
├── verification.md               # evidence, verdicts, security proof, replay
├── installation.md               # hosts, skills, plugin, requirements
├── hosts.md                      # supported hosts and actual verification status
├── architecture.md               # system architecture (internal engines, contracts)
├── upgrading.md                  # generic "from an earlier release" note (no old names/versions)
└── releases/
    └── v7.0.0.md                 # release notes source
```

Ownership: each file has one owner (product docs: maintainer; stage docs: stage owner; release notes: release owner). Stage docs must derive from the stage contracts; they must not duplicate normative schemas.

## 4. README content specification (PROPOSAL)

1. Hero: Final master logo (light/dark), name **Final**, one-line tagline.
2. Badges: only verifiable ones (release, license, CI).
3. One-paragraph product statement: Final is the parent product and workflow orchestrator for the eight-stage lifecycle.
4. "The eight stages" table (order, stage, command, one sentence, link).
5. "Quick start": install via `npx skills add dratiux/Final` and run `/final`; host note.
6. "Commands": `/final` + eight stage commands, one line each, explicit "stages stop for approval; nothing auto-advances".
7. "Project state": one paragraph (persistent, resumable, external by default) + link.
8. "Governance": one paragraph (risk-proportional approvals, no self-approval) + link.
9. "Verification and evidence": one paragraph (deterministic engines, verdict preserved, no unsupported claims) + link.
10. "Supported hosts": table with verified vs structural-only status, stated honestly.
11. "Documentation": index link.
12. "Contributing / Security / License": short pointers; footer © 2026 Abdullah K., MIT.
No capability sections, no capability logos, no historical release narrative, no internal migration notes.

## 5. Target skill descriptions (PROPOSAL; frontmatter `description`)

| Skill | Target description (concise) |
|---|---|
| `final` | Final — the parent product and workflow orchestrator. Runs the eight-stage project lifecycle from a natural-language request, keeps persistent project state, and gates consequential work on evidence-bound approvals. `/final` is the main entry point. |
| `final-discovery` | Discovery stage of Final: frames the problem, stakeholders, constraints, success signals and unknowns, and produces the approved discovery baseline. |
| `final-requirements` | Requirements stage of Final: turns the discovery baseline into prioritized, testable, traceable requirements. |
| `final-architecture` | Architecture stage of Final: defines components, interfaces, technology decisions (ADRs) and quality attributes. |
| `final-design` | Design stage of Final: specifies UX/UI flows and detailed technical design (data model, API contracts, states, accessibility). |
| `final-planning` | Planning stage of Final: produces the executable milestone/task plan with dependencies, acceptance links and test mapping. |
| `final-development` | Development stage of Final: implements the approved plan with a pre-read credential gate and a hash-pinned change manifest. |
| `final-verification` | Verification stage of Final: runs deterministic verification engines (tests, audit gates, security proof, replay, review) and produces the verdict artifact and acceptance matrix. |
| `final-delivery` | Delivery stage of Final: prepares the release manifest, rollback plan, release notes and final delivery approval. Deployment execution is not implemented and is always refused. |

## 6. Public output identity (OPEN, release-blocking)

The verdict engine's canonical report banner is currently `FINALCODE CERTIFICATION REPORT` (`skills/finalcode/SKILL.md`), and envelope `capability` values include `finalcode`. These are user-visible output, not internal paths. A true public reset implies changing the banner to a Final identity; that **changes verdict output bytes** and therefore breaks the "verdict byte-identical" preservation claim (a deliberate major-version break).

Options:
- **I-1 (PROPOSAL):** v7 changes the banner to `FINAL CERTIFICATION REPORT` and defines a new byte baseline; existing historical artifacts remain valid under their recorded versions. Requires owner approval and a re-baselined byte-identity test.
- **I-2:** Keep engine bytes unchanged in v7.0.0 and change identity only in v7.1/8.0; public docs then must not quote the old banner. Weaker compliance with "no former identity in user-facing surface".
- **I-3:** Keep the banner as an internal engine string but never present it as a product name in docs. Weakest option; leaks the old identity in outputs.

Recommendation: I-1, with a versioned verdict output contract and preserved historical verification. Owner decision required (O-P32-19).

## 7. Legal and historical constraints (APPROVED constraints)

- Preserve `LICENSE` exactly; do not remove the copyright holder.
- Never rewrite history, tags, or published releases. v6.2.1 release stays as published.
- `CHANGELOG.md` starting at 7.0.0 is allowed; git history holds the rest.
- Do not claim v7.0.0 is the first commit/release.
- Old names may remain in historical files (`archive/`, `docs/p20/…`, old release notes, git history); that is legal/historical record, not current product identity. They must not be linked from the new public navigation.
- If any third-party notice references an old name, keep it and flag it rather than rewriting.
- No legal conflict was identified in P32; a final license/attribution review is an acceptance step before publication.

## 8. File-by-file rewrite plan (PROPOSAL)

| # | File | Action | Source of truth | Acceptance check |
|---|---|---|---|---|
| 1 | `README.md` | Full rewrite per §4 | Stage registry + product overview | No former names; all links resolve; badges verified |
| 2 | `CHANGELOG.md` | New file starting `## [7.0.0]` | v7 release notes | No pre-7.0.0 sections |
| 3 | `CONTRIBUTING.md` | Full rewrite | Architecture + test commands | No former names; commands runnable |
| 4 | `SECURITY.md` | Full rewrite, keep disclosure channel | Hosts/scope facts | Supported versions match v7 reality |
| 5 | `CODE_OF_CONDUCT.md` | Review; minimal edit | Contributor Covenant | No product identity conflict |
| 6 | `LICENSE` | No change | — | Byte-identical |
| 7 | Issue templates (3 + config) | Rewrite | Final terminology | No former names |
| 8 | PR template | Update | Stage contract checklist | Checklist matches governance |
| 9 | Discussion template | Rewrite | Product overview | No "seven-capability/OpenCode-only" text |
| 10 | CI workflow | Update steps/names | New test layout | Green; no former names in job names |
| 11 | GitHub description/topics | Owner applies | §2 | Description starts with Final |
| 12 | Release notes v7.0.0 | Author new | Release criteria | No historical narrative; accurate scope |
| 13 | Badges | Curate | Verifiable only | No dead/unverifiable badge |
| 14 | `docs/**` | New structure per §3 | Stage contracts | Index complete; no broken links |
| 15 | `SUPPORTED.md`/`SUPPORT.md` | Rewrite/merge | Host status facts | No unverified host claims |
| 16 | `RELEASE.md` | Demote internal or rewrite | Release process | Not linked from public docs |
| 17 | Skill frontmatter (9) | Update descriptions | §5 | Descriptions match files |
| 18 | Plugin metadata/README | Update | Plugin architecture | Nine-command surface documented |
| 19 | Host command metadata | Regenerate | Stage registry | `--check` passes |
| 20 | Local ignored files (`AI-CONTEXT.md`, `skills-lock.json`) | Update locally | New identity | Not in release |

## 9. Verification of the reset (PROPOSAL)

- A repository text scan for former names over the **public surface allowlist** (README, CHANGELOG, CONTRIBUTING, SECURITY, docs/, .github/, skill frontmatter, plugin/host metadata) must return zero hits, with an explicit allowlist for legal/historical files (`LICENSE`, `archive/`, `docs/p20/`, old release artifacts, git history).
- Link checker over README and docs index.
- Badge check: every badge resolves or is removed.
- Version-claim check: no release claim contradicted by `git tag` / GitHub releases.
- Host-claim check against `P32-PLUGIN-HOST-INTEGRATION.md` evidence table.
- Human review of tone: no marketing superlatives, no unsupported certification claims (existing writing conventions in `CONTRIBUTING.md`).

## 10. Open questions (OPEN)

- O-P32-19: public output identity (§6) and verdict banner change.
- O-P32-20: disposition of legacy capability logo assets (archive, delete with owner approval, or keep unreferenced).
- O-P32-21: whether `RELEASE.md` is removed from the public repository or rewritten as a short internal process note; and whether `docs/p20/…` stays in the public repo (it is internal history). Proposal: keep p20 in-repo as internal history but unlinked from public navigation; RELEASE.md rewritten short.
- The runtime-namespace question (output root, env var) is tracked as O-P32-01 in `P32-DECISIONS-AND-OPEN-ISSUES.md` and is not duplicated here.
