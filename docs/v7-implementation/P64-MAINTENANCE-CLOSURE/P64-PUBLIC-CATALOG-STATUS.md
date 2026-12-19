# P64 Public Catalog Status

**Status: CURRENT ENTRIES COMPLETE; SIX OBSOLETE ENTRIES PENDING EXTERNAL REMOVAL.**

## 1. Live state (observed 2026-12-19)

`https://skills.sh/dratiux/final` → **15 entries, 30 total installs**.

### Nine required current entries (all present)

| # | Entry | Present |
|---|---|---|
| 1 | `final` | YES |
| 2 | `final-discovery` | YES |
| 3 | `final-requirements` | YES |
| 4 | `final-architecture` | YES |
| 5 | `final-design` | YES |
| 6 | `final-planning` | YES |
| 7 | `final-development` | YES |
| 8 | `final-verification` | YES |
| 9 | `final-delivery` | YES |

### Six obsolete entries (all still listed)

| Identifier | URL |
|---|---|
| `finalcode` | https://skills.sh/dratiux/final/finalcode |
| `finaldeploy` | https://skills.sh/dratiux/final/finaldeploy |
| `finalharness` | https://skills.sh/dratiux/final/finalharness |
| `finalreview` | https://skills.sh/dratiux/final/finalreview |
| `finalverify` | https://skills.sh/dratiux/final/finalverify |
| `finalsecurity` | https://skills.sh/dratiux/final/finalsecurity |

## 2. Removal mechanism investigation

- skills.sh documentation (Overview, CLI, FAQ) documents no unpublish, deprecate or delete operation.
- The catalog is generated from GitHub repository content and anonymous install telemetry; entries persist after their source directories are removed (observed since P61).
- No API endpoint or CLI command for removal was found in the documentation.
- No undocumented endpoint was called.

## 3. Exact owner request (prepared, NOT sent)

> To skills.sh / Vercel support or the account owning the `dratiux/final` listing:
> Please remove or deprecate the catalog entries `finalcode`, `finaldeploy`, `finalharness`, `finalreview`, `finalverify` and `finalsecurity` at https://skills.sh/dratiux/final.
> Final (https://github.com/dratiux/Final) is the sole parent product, organized as eight user-facing stages invoked from `/final`: `final-discovery`, `final-requirements`, `final-architecture`, `final-design`, `final-planning`, `final-development`, `final-verification`, `final-delivery`. The six entries above are obsolete standalone identities; their functionality now lives inside Final as internal governance and verification engines, not as separate public products. The expected catalog is `final` plus the eight stage entries.

No authorized communication channel is available in this environment, so the request was not submitted.

## 4. Completion states

| State | Status |
|---|---|
| Nine current entries indexed | **YES** |
| Obsolete entries removed/deprecated | **NO** |
| Removal request submitted | **NO** (no authorized channel) |
| Platform/owner action required | **YES** |

## 5. Why this is not concealed

The catalog is classified as pending, not complete. Only the nine current entries were preserved; nothing was renamed or removed by the agent.
