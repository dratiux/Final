# P32-A — Verified Repository and Git Baseline

**Phase:** P32 (audit and design only; no implementation)
**Date:** 2026-12-18
**Repository:** `/mnt/nubiria/Projects/Final/08_Code`
**Remote:** `origin` = `https://github.com/dratiux/Final.git` (dratiux/Final)

Type labels used in this package: **FACT** (directly verified), **APPROVED** (explicitly authorized product decision), **PROPOSAL** (recommended target design), **INFERENCE** (conclusion derived from evidence), **OPEN** (unresolved), **DEFERRED** (intentionally postponed).

## 1. Method

All baseline facts below were collected read-only in this session with `git`, `gh` (read-only API queries), and local test runners. No repository file was modified. Temporary outputs were written to `/tmp/opencode/`. No `fetch`, `pull`, `push`, `merge`, `rebase`, `cherry-pick`, `reset`, tag operation, or release operation was performed.

## 2. Git baseline (FACT)

| Item | Verified value | Command / evidence |
|---|---|---|
| Current branch | `main` | `git status -b` → `## main...origin/main` |
| HEAD commit | `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` | `git rev-parse HEAD` |
| HEAD subject | `docs(release): prepare Final v6.2.1 release metadata (P28 defect E)` | `git log -5 --oneline` |
| HEAD tag | `v6.2.1` (annotated tag object; peels to `2d234ac…`) | `git cat-file -t v6.2.1` → `tag`; `git rev-parse v6.2.1^{}` → `2d234ac…` |
| Upstream state | `origin/main` = `2d234ac…`; ahead 0 / behind 0 | `git branch -a -vv`; status line |
| Working tree | Clean (no tracked or untracked changes) | `git status --porcelain=v1` → empty |
| Local branches | `main`, `fix/plugin-setup-registration` | `git branch -a -vv` |
| Remote-tracking branches | `origin/main`, `origin/HEAD → origin/main` only | `git branch -a -vv` |
| Remotes | `origin` only (fetch/push URL `https://github.com/dratiux/Final.git`) | `git remote -v` |
| Tags (17) | `v3.2.0`, `v4.0.0`, `v4.4.0`, `v5.0.0`, `v5.1.0`, `v5.1.1`, `v5.2.0`, `v5.3.0`, `v5.3.1`, `v5.4.0`, `v5.5.0`, `v6.0.0`, `v6.0.1`, `v6.0.2`, `v6.1.0`, `v6.2.0`, `v6.2.1` | `git tag --list` |
| Commit count on HEAD | 106 | `git rev-list --count HEAD` |
| Tracked files | 332 | `git ls-files \| wc -l` |
| Worktrees | `/mnt/nubiria/Projects/Final/08_Code` (main, `2d234ac`); `/tmp/opencode/p31-fix` (`fix/plugin-setup-registration`, `94bf329`) | `git worktree list` |

## 3. P31 fix state (FACT)

| Item | Verified value |
|---|---|
| Branch | `fix/plugin-setup-registration` |
| Commit | `94bf3296c56abc49339d3e8f3c53bf0025cd7c05` — `fix(plugin): register Final surface through setup(app) entrypoint` |
| Parent | `2d234ac…` (= current `main`) |
| Divergence | 1 ahead / 0 behind relative to `main` (`git rev-list --left-right --count main...fix/...` → `0  1`) |
| Integrated into `main`? | **No.** `git merge-base --is-ancestor 94bf329 main` fails; the commit is not an ancestor of `main`. |
| Pushed to `origin`? | No evidence of a remote branch; `git branch -r` lists only `origin/main`. The branch exists locally and in the P31 worktree only. |
| Tagged? | No. `v6.2.1` still points at `2d234ac…`, not at the fix. |
| Worktree | `/tmp/opencode/p31-fix`, clean (`git status` empty) |
| Branch test run (this session) | `node --test plugin/final.test.mjs` in the worktree → **13/13 pass** |
| P31 report | `/tmp/opencode/P31-report.md` exists (6,339 bytes); it states the fix is committed but not pushed and recommends a follow-up patch release. |

The diff of `94bf329` touches four files: `CHANGELOG.md` (+4), `plugin/README.md` (43 changed), `plugin/final.js` (69 changed), `plugin/final.test.mjs` (+103) — `git show --stat 94bf329`.

## 4. GitHub remote state (FACT, read-only `gh` queries)

| Item | Verified value |
|---|---|
| Repository | `dratiux/Final`, **PUBLIC**, default branch `main` |
| Description | "Final — A modular, evidence-governed AI development ecosystem for coding, verification, code review, security analysis, control evaluation, and release preparation." |
| Topics | `agentic-workflows`, `ai-agents`, `ai-development`, `developer-tools`, `software-engineering` |
| Release `v6.2.1` | Exists; `isDraft=false`, `isPrerelease=false`, published `2026-12-18T17:04:37Z`, tag `v6.2.1` |

This corrects a stale in-repository claim: `README.md:31` still says the last published release is v6.0.2 and that v6.2.0 is the current prepared release, while `README.md:267` says v6.2.1 is push-pending. The GitHub release v6.2.1 is in fact published (verified above). Remote tags were not fetched; the remote release tag target is taken from the P31 report (`v6.2.1^{}` = `2d234ac…`) and was not re-verified in this session beyond the release API metadata.

## 5. Toolchain (FACT, this machine)

| Tool | Version | Notes |
|---|---|---|
| Python | 3.14.10 | All bundled scripts are stdlib-only, declared minimum 3.9 |
| Node.js | v26.13.1 | Plugin requires Node ≥ 18 (ESM) |
| OpenCode | v2.5.1 | `opencode --version` |
| gh CLI | used for read-only release/repo queries | Authenticated; no token printed |

## 6. Baseline verification runs (FACT, this session)

| Check | Command | Result |
|---|---|---|
| Skill integrity | `python3 skills/finalcode/scripts/validate_skill_integrity.py` | exit 0; `ok: true`; 0 errors; 9 pre-existing outdated-version warnings; Unicode hygiene 0 prohibited characters across 132 files |
| All skill self-tests | `for script in skills/*/scripts/*.py; do python3 "$script" --self-test; done` | **27/27 exit 0** (20 FinalCode, 2 Final, 1 each Harness/Verify/Review/Security/Deploy) |
| Plugin tests (main) | `node --check plugin/final.js`; `node --test plugin/final.test.mjs` | pass; **7/7** |
| Plugin tests (P31 branch) | `node --test plugin/final.test.mjs` in `/tmp/opencode/p31-fix` | **13/13** |
| Spec registry drift | `python3 specs/final/scripts/validate-specs.py` | `PASS` exit 0 |
| Benchmark regression | `python3 benchmarks/scripts/validate-regression.py --output /tmp/opencode/p32-bench-results.json` | `PASS` exit 0; 9 legacy benchmarks quarantined-unverified, 9 valid, coverage 62%, 20 rules |
| Executable tiny-app pipeline | `python3 benchmarks/scripts/validate-regression.py --pipeline --output /tmp/opencode/p32-pipeline.json` | `PASS` exit 0; verdict `READY TO SHIP`, exit 0, `security_state: BYPASSED`, health 100.0/A+ |
| Tree cleanliness after runs | `git status --porcelain=v1` | empty |

## 7. Local (ignored) material present in the working directory (FACT)

`git status --ignored` reports: `.agents/`, `.finalcode/`, `AGENTS.md`, `AI-CONTEXT.md`, `skills-lock.json`, `skills/final/scripts/__pycache__/`, `skills/finalcode/scripts/__pycache__/`, `skills/finalverify/scripts/__pycache__/`, `skills/finalcode/evals/iteration-2/`.

These are not part of the tracked repository or the release. Two of them carry the old product identity and matter for local agent behavior: `AI-CONTEXT.md` declares "Name: FinalCode" and project ID `finalcode`; `skills-lock.json` pins `skills/finalcode` at commit `787b089…`.

## 8. What this baseline does NOT establish

- No GitHub Actions CI run was inspected or claimed; all results above are local runs.
- No remote tag object was re-fetched or verified (no fetch was performed).
- No live host session was run in this phase beyond the OpenCode version query; host claims remain those evidenced in P31 (OpenCode TUI discovery after the fix) and `hosts/README.md` (others structural/unit only).
- No Class 1 protected TCB installation was exercised (requires admin; absent here).
- No npm/skills.sh marketplace state was re-queried.

## 9. Reproduction

```bash
cd /mnt/nubiria/Projects/Final/08_Code
git status --porcelain=v1 -b
git rev-parse HEAD v6.2.1^{}
git branch -a -vv; git remote -v; git tag --list; git worktree list
git merge-base --is-ancestor 94bf329 main; echo $?   # 1 => not integrated
git rev-list --left-right --count main...fix/plugin-setup-registration
python3 skills/finalcode/scripts/validate_skill_integrity.py
for s in skills/*/scripts/*.py; do python3 "$s" --self-test; done
(cd plugin && node --test final.test.mjs)
python3 specs/final/scripts/validate-specs.py
python3 benchmarks/scripts/validate-regression.py --output /tmp/opencode/p32-bench-results.json
python3 benchmarks/scripts/validate-regression.py --pipeline --output /tmp/opencode/p32-pipeline.json
gh release view v6.2.1 --repo dratiux/Final --json tagName,isDraft,isPrerelease,publishedAt
```
