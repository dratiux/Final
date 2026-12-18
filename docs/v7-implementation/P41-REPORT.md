# P41 Report — Public Identity and GitHub Documentation Reset

**Status: VERIFIED for the in-repository documentation set. GitHub repository metadata is owner-applied (no repository-settings tool is available in this environment).**

## 1. Delivered

| Surface | Action |
|---|---|
| `README.md` | Fully rewritten from Final outward (product, eight stages, `/final`, stage commands, state, governance, installation, hosts, principles, documentation links). No former identity, no historical release narrative, no capability sections. |
| `CHANGELOG.md` | Replaced with a new file whose first entry is `[7.0.0] - Unreleased`. Earlier history remains in git. No "first release" claim. |
| `CONTRIBUTING.md` | Rewritten for Final: registry authority, stage rules, governance boundaries, style, full check commands. |
| `SECURITY.md` | Rewritten: current supported versions, v7 scope, security model, honest non-claims (no cryptographic non-repudiation). |
| `SUPPORT.md` | Rewritten: Final resources, troubleshooting for install/commands/approvals/state. |
| `SUPPORTED.md` | Rewritten: toolchain, host link, framework-agnostic statement, no framework certification promise. |
| `.github/ISSUE_TEMPLATE/*` | Rewritten (bug, documentation, feature, config with Discussions + private security link). |
| `.github/pull_request_template.md` | Rewritten with evidence and governance checklists. |
| `.github/DISCUSSION_TEMPLATE/general.yml` | Rewritten around Final and the eight stages. |
| `.github/workflows/ci.yml` | Updated for the v7 layout (nine-skill integrity, nested engine tests, stage registry, host surface check, identity scan, benchmark, drift). |
| `docs/` | New public set: index, overview, lifecycle, eight stage pages, commands, project-state, governance, verification, installation, hosts, architecture, upgrading, release notes. |
| `docs/philosophy.md` | Moved to `archive/references/philosophy-v6.md` (historical record, out of the public narrative). |
| `RELEASE.md` | Moved to `docs/internal/RELEASE-ENGINEERING.md` (internal engineering record, excluded from public navigation). |
| Skill frontmatter | Nine Final/stage descriptions; no retired identity. |
| Plugin metadata | Description updated to the nine-command surface. |
| Host command metadata | Generated from the registry (`generate-host-surfaces.py`). |

## 2. Former identity scan gate

`scripts/check-public-identity.py` (stdlib, `--self-test`, `--json`) scans the public surface (README, CHANGELOG, CONTRIBUTING, SECURITY, SUPPORT, SUPPORTED, CODE_OF_CONDUCT, LICENSE, `docs/` minus internal/historical dirs, `.github/`, `hosts/`, `.opencode/`, plugin metadata and every `skills/*/SKILL.md`) for retired identities and the "seven-capability" phrasing. The allowlist is explicit and narrow: `archive/`, `docs/p20-architecture-security-proof/`, `docs/p32-v7-architecture-blueprint/`, `docs/v7-implementation/`, `docs/internal/`, `specs/`, skill `references/`/`scripts/`, git history and published releases.

It is wired into CI. Its first run found three real leaks (a changelog line naming the retired command, a CI temp filename, and one stage description); all three were fixed. Current result: `public identity OK`.

## 3. Legal and historical constraints

- `LICENSE` was not modified (MIT, © 2026 Abdullah K.).
- Git history, tags and the published `v6.2.1` release were not altered.
- `CHANGELOG.md` intentionally starts at 7.0.0; earlier narratives remain in git history.
- `archive/` and `docs/p20-architecture-security-proof/` are preserved and excluded from public navigation.
- No legal conflict was identified; final legal review remains a release checklist item.

## 4. GitHub metadata (owner-applied)

The GitHub API tools available here cannot change repository settings. The owner should apply:

- **Description:** "Final — the parent product and workflow orchestrator for the eight-stage project lifecycle: Discovery, Requirements, Architecture, Design, Planning, Development, Verification, Delivery."
- **Topics (proposed):** keep `ai-agents`, `ai-development`, `developer-tools`, `agentic-workflows`, `software-engineering`; add `project-lifecycle`, `workflow-orchestration`, `skills`.
- Repository homepage remains the repository URL.

## 5. Verification evidence

| Check | Result |
|---|---|
| Public identity scan | pass (0 hits) |
| Skill integrity (all nine skills) | pass |
| Stage registry | 8 stages OK |
| Host surfaces `--check` | 27 files OK |
| Plugin suite | 14/14 |
| All deterministic self-tests | pass (39 scripts) |
| Spec drift + drill | pass, 25/25 |

## 6. Honest limitations

- Branding is text plus the existing approved Final logo assets; no new imagery was fabricated.
- Host claims remain limited to recorded evidence (OpenCode agent discovery).
- GitHub description/topics await the owner (no tool available here).
- The real release date in `CHANGELOG.md` is filled at publication (P43).
- Local ignored files (`AI-CONTEXT.md`, `skills-lock.json`) still carry earlier identity; they are not release artifacts and are left for the owner's local update.
