# P63 Skills.sh Catalog Closure

## 1. Live state (observed 2026-12-19)

`https://skills.sh/dratiux/final` → **15 skills, 30 total installs**:

| Expected current entry | Present |
|---|---|
| `final` | YES |
| `final-discovery` | YES |
| `final-requirements` | YES |
| `final-architecture` | YES |
| `final-design` | YES |
| `final-planning` | **YES (newly indexed)** |
| `final-development` | **YES (newly indexed)** |
| `final-verification` | YES |
| `final-delivery` | **YES (newly indexed)** |

Obsolete entries still listed: `finalcode` (12 installs), `finaldeploy`, `finalharness`, `finalreview`, `finalverify`, `finalsecurity` (2 each).

## 2. Progress since P62

- P62: 12 entries (6 current, 3 missing, 6 obsolete).
- P63: **15 entries (9 current, 0 missing, 6 obsolete)**.

The three stages became visible after an isolated install of those skills (`npx skills add dratiux/Final --skill final-planning --skill final-development --skill final-delivery`) into a scratch HOME, which exercises the documented telemetry-driven indexing. Causation is inferred from the documented mechanism and the observed change; the platform's exact indexing trigger is not publicly specified.

## 3. Installation identifiers

- Catalog: `npx skills add dratiux/final`.
- Per skill: `npx skills add dratiux/Final --skill <name>`.
- Verified locally: `npx skills add . --list` → Found 9 skills.

## 4. Repository association

`https://github.com/dratiux/Final` (the catalog page links `github.com/dratiux/final`).

## 5. Removal request status

**PREPARED, NOT SENT.** No authorized communication channel is available in this environment. Exact request (also in P62-SKILLS-SH-RECONCILIATION.md):

> To skills.sh / Vercel support or the account owning the `dratiux/final` listing: please remove or deprecate `finalcode`, `finaldeploy`, `finalharness`, `finalreview`, `finalverify` and `finalsecurity`. Final is the sole parent product (https://github.com/dratiux/Final) with eight user-facing stages invoked from `/final`; these six are obsolete standalone identities whose functionality now lives inside Final as internal governance/verification engines. Catalog: https://skills.sh/dratiux/final. Expected entries: `final`, `final-discovery`, `final-requirements`, `final-architecture`, `final-design`, `final-planning`, `final-development`, `final-verification`, `final-delivery`.

## 6. External ownership requirements

- The platform (`skills.sh`, operated by Vercel) or the account owning the listing must remove the obsolete entries; no self-service mechanism is documented.
- The owner must send the request through an available support channel.

## 7. Separate completion states

| State | Status |
|---|---|
| Repository corrected | YES |
| Changes pushed | YES |
| Changes merged | YES |
| Catalog reindexed (current stages) | **YES** (all nine present) |
| Obsolete entries removed | **NO** |
| External action pending | **YES** |
