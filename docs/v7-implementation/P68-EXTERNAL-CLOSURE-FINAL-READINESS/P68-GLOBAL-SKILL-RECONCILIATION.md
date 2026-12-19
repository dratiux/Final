# P68 Global Skill Reconciliation

## 1. Final global installation matrix

| # | Skill | Installed | Path | Name matches dir | SKILL.md vs repository |
|---|---|---|---|---|---|
| 1 | `final` | YES | `~/.agents/skills/final` | YES | identical |
| 2 | `final-discovery` | YES | `~/.agents/skills/final-discovery` | YES | identical |
| 3 | `final-requirements` | YES | `~/.agents/skills/final-requirements` | YES | identical |
| 4 | `final-architecture` | YES | `~/.agents/skills/final-architecture` | YES | identical |
| 5 | `final-design` | YES | `~/.agents/skills/final-design` | YES | identical |
| 6 | `final-planning` | **YES (installed P68)** | `~/.agents/skills/final-planning` | YES | identical |
| 7 | `final-development` | **YES (installed P68)** | `~/.agents/skills/final-development` | YES | identical |
| 8 | `final-verification` | YES | `~/.agents/skills/final-verification` | YES | identical |
| 9 | `final-delivery` | **YES (installed P68)** | `~/.agents/skills/final-delivery` | YES | identical |

Registry relationship: the canonical registry declares exactly 8 stages; exactly 8 stage skills are installed, one per stage, with IDs and directories matching.

## 2. Obsolete identities

`finalcode`, `finaldeploy`, `finalharness`, `finalreview`, `finalsecurity`, `finalverify`: **all absent** from `~/.agents/skills`. They were removed by the user's authorized update; they were not reinstalled.

## 3. Duplicates and unrelated skills

- No duplicate Final installation path was found under `~/.agents/skills`.
- 11 unrelated global skills remain untouched (`clean-code-guard`, `docs-guard`, `find-skills`, `frontend-design`, `impeccable`, `material-expressive-skill`, `omarchy*`, `test-guard`).
- Total global skills: 20.

## 4. Source revision

The Skills CLI does not expose a per-skill commit identifier in its listing. Source revision was therefore verified by comparing each installed `SKILL.md` with the repository source: all nine are byte-identical. Supporting files exist under each installed directory.

## 5. Parent skill

`final` remains installed and functional; its packaged registry is identical to the canonical one, the W007 correction is present, and standalone `--plan` succeeds outside the repository.

## 6. Known limitation

Repository-only paths quoted inside installed reference documents do not resolve in a standalone install (non-runtime, previously documented).

## 7. Local vs public

This reconciliation concerns **local installations only**. The public catalog is unchanged (see `P68-PUBLIC-CATALOG-RECHECK.md`).
