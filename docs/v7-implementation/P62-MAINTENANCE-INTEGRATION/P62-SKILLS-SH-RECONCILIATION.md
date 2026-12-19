# P62 Skills.sh Catalog Reconciliation

## 1. Completion states (separate on purpose)

| State | Status | Evidence |
|---|---|---|
| Repository corrected | **YES** | Frontmatter fixed in `b2e809a`; local CLI finds 9 skills |
| Changes pushed | **YES** | Branch `maintenance/p62-governance-catalog-integration` pushed; merged to `main` |
| Changes merged | **YES** | PR #3 → merge commit `b11943aee3ed74cb7d7b0e051f348f55a6dc58da` |
| Catalog reindexed | **NO** | Live page unchanged after the merge (observed 2026-12-19) |
| Obsolete entries removed | **NO** | Six obsolete entries still listed |
| External action pending | **YES** | Owner / skills.sh platform |

## 2. Observed catalog state

**Original observation (P61) and current observation (P62), identical:**

`https://skills.sh/dratiux/final` — **12 skills, 24 total installs**:

| Entry | Installs | Classification |
|---|---|---|
| `finalcode` | 12 | OBSOLETE |
| `final` | 2 | Current parent |
| `finaldeploy` | 2 | OBSOLETE |
| `finalharness` | 2 | OBSOLETE |
| `finalreview` | 2 | OBSOLETE |
| `finalverify` | 2 | OBSOLETE |
| `finalsecurity` | 2 | OBSOLETE |
| `final-design` | 0 | Current |
| `final-verification` | 0 | Current |
| `final-requirements` | 0 | Current |
| `final-architecture` | 0 | Current |
| `final-discovery` | 0 | Current |

Missing current stages: `final-planning`, `final-development`, `final-delivery` (previously unparseable YAML; now fixed in the repository).

The old slug `https://skills.sh/dratiux/finalcode` renders the same page.

## 3. Install identifiers

- Catalog install command: `npx skills add dratiux/final`.
- GitHub source: `https://github.com/dratiux/Final`.
- Per-skill install: `npx skills add dratiux/Final --skill <name>` (CLI supports `--skill`).

## 4. Indexing behavior and refresh mechanism

skills.sh documentation (Overview, CLI, FAQ) states that skills are indexed from GitHub repositories and anonymous install telemetry. It documents **no** force-refresh, unpublish, deprecate or delete operation, and no API for it. Observed behavior: entries persist after their source directories are deleted from the repository, and the page did not change after the merge within the observation window.

Therefore the refresh is a platform-side process whose timing is not controllable from the repository. No undocumented endpoint was called.

## 5. Removal request

**Status: NOT SENT.** No authorized communication channel is available in this environment (the site exposes no removal form, and no support/issue channel was documented for catalog changes). The exact request to send:

> To skills.sh / Vercel support or the account owning the `dratiux/final` listing:
> Please remove or deprecate the entries `finalcode`, `finaldeploy`, `finalharness`, `finalreview`, `finalverify` and `finalsecurity` from the `dratiux/final` catalog (https://skills.sh/dratiux/final). The parent product is **Final** (https://github.com/dratiux/Final), organized as eight user-facing stages: `final-discovery`, `final-requirements`, `final-architecture`, `final-design`, `final-planning`, `final-development`, `final-verification`, `final-delivery`, all invoked from the parent `final` workflow. The six entries above are obsolete standalone identities; their former functionality now lives inside Final as internal governance and verification engines, not as separate public products. Also please refresh the index so `final-planning`, `final-development` and `final-delivery` appear (their metadata is now valid on `main`).

## 6. Acceptance criteria

| Criterion | Status |
|---|---|
| No obsolete identity presented as a current product | **NOT YET** in the public catalog (externally blocked); yes in the repository |
| Internal tools remain functional | YES |
| Eight stages discoverable | YES in the repository / local CLI; catalog pending |
| Parent `final` entry positioned | YES |
| Live catalog independently verified | YES (observed twice, unchanged) |

## 7. Exact unresolved actions

1. Owner: request catalog refresh and removal through skills.sh/Vercel support or the owning account.
2. Re-verify the live page after the platform acts.
3. If the platform exposes a self-service mechanism later, use it then.
