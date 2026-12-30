# Evidence — eight fixes on `feat/final-review-workflow`

Base: `21d3f5e` (main HEAD / v0.4.0). Each item below records the failing
behaviour before the change, the fix, the new test names, and the captured
output. Working tree / branch commits: `27d1d53`, `52b1e83` (plus final
evidence commit). PR stays unmerged.

## Suite counts (before / after)

- Before (`baseline.txt`, `baseline_triage.txt`): **13 passed, 5 failed**
  (18 self-test scripts). All 5 failures are Windows environment artifacts:
  `core.autocrlf=true` in `test_code_review.py`, non-elevated `symlink()`
  `WinError 1314` in `test_semantic_map.py`, `install_matrix`,
  `artifact_identity` chmod and `validate_skill_integrity` POSIX path
  assertion. Linux CI was green.
- After (`after_suite.txt`): **17 passed, 4 failed** (21 self-test scripts —
  the same 18-script baseline inventory plus 3 new stdlib scripts:
  `final_config.py`, `final_review.py`, `tests/install_smoke.py`). The
  `test_code_review.py` Windows failures were fixed by pinning
  `core.autocrlf=false`/`core.eol=lf` in `_repo()` and guarding symlink
  sub-assertions on a capability check (`_can_symlink`), without loosening
  any assertion. The remaining Windows-only artifacts are documented here;
  Linux CI is the real gate.

## Item 1 — Skill-relative documented command paths

- **Failing before** (`item1_before.txt`): clean `npx skills add dratiux/Final
  --agent claude-code -y` install; from an unrelated CWD,
  `python3 scripts/discovery.py --self-test` →
  `can't open file '.../Temp/scripts/discovery.py': [Errno 2] No such file or directory`.
- **Fix**: all 9 `SKILL.md` and skill-helper docs (`docs/code-review.md`,
  `docs/semantic-map.md`, `docs/verification.md`, `docs/host-examples.md`,
  `docs/installation/AI-INSTALLATION.md`) now use `${CLAUDE_SKILL_DIR}` (plus
  `../final/...` for sibling-skill helpers), never CWD-relative script paths.
  Engine artifacts in `final-verification/SKILL.md` go to `../` outside the
  reviewed repo. `final/SKILL.md` documents the resolution rule.
- **New test**: `tests/install_smoke.py --self-test` (flat-install layout,
  50 documented commands, 0 CWD-relative violations, rejects missing scripts
  and CWD-relative commands).
- **Clean-temp install acceptance** (`item1_install.log`,
  `item1_install_smoke.txt`, `item1_all_skill_commands.txt`):
  `npx skills add https://github.com/dratiux/Final/tree/feat%2Ffinal-review-workflow
  --agent claude-code -y` → 9 skills; `install_smoke.py --skills-dir ... --execute`
  → `50 documented commands, 16 unique scripts, 0 CWD-relative`; all **25**
  documented `SKILL.md` command lines executed verbatim (with only the
  documented `<...>`/`[...]` placeholders substituted) from a CWD outside
  the installed skill directories, all resolving to installed scripts.

## Item 2 — Docs-only change is clean COMPLETE, not PARTIAL

- **Failing before / after** (`item2_docs_only_before_after.txt`): identical
  repro (`app.py` + `README.rst`, docs-only commit on `--target`):
  before → `partial`, `semantic_map.usable=False`, reasons
  `['README.rst: unsupported source language unknown',
    'semantic map: semantic map source hash differs from the target: README.rst']`;
  after → `complete`, `usable=True`, `clean=True`, 0 findings,
  `validate_review==[]`, `replay.match=True`.
- **Fix**: `.rst` added to `TEXT_SUFFIXES` in `semantic_map.py`; map-hash
  compare skips records with `sha256=None`/`unsupported` in `code_review.py`;
  `verdict.clean` no longer requires `analyzed_python > 0`;
  `docs/code-review.md` updated to match.
- **New tests** in `skills/final/scripts/engines/tests/test_code_review.py`:
  `_docs_only_cases` — (1) docs-only clean COMPLETE, usable map, 0 findings,
  validates and replays; (2) real source `eval()` finding is not clean;
  (3) mixed source+docs commit reports only the source finding.

## Item 3 — GitHub Review Action

- **Files**: `action/final-review/action.yml` (composite),
  `action/final-review/final_review.py` (stdlib, `--self-test`),
  `.github/workflows/final-review.yml` (copy-pasteable, `pull_request`
  opened/synchronize/reopened, `fetch-depth: 0`, checkout PR head).
- **Behaviour**: `merge-base(base, head)` via `code_review.py --merge-base`;
  one edited comment with marker `<!-- final-review:managed -->` containing
  verdict, severity counts, changed files, findings with blob `#L` anchors,
  reviewed-bytes digest, `.final.yml` summary and limitations; default
  `${{ github.token }}`; respects `.final.yml`; non-zero exit only when
  findings cross `fail_on_severity`; 403/404 comment access skips comment
  and fails soft.
- **New test**: `final_review.py --self-test` (comment rendering, anchors,
  digest, `.final.yml` threshold override, single-comment edit via PATCH,
  real Git repo run with denied comment → `comment_skipped=true`, exit 0).
- **Real PR acceptance**: public scratch repo
  `dratiux/final-review-scratch` PR #1
  (`https://github.com/dratiux/final-review-scratch/pull/1`):
  - `item3_run1.log`: 1 real finding `WU08-SEC-001` (High, `Detected`),
    `Final review comment created on #1`, `comment_skipped=false`,
    `threshold_failed=false`, `reviewed_bytes=96`, digest
    `c297071e...`; run conclusion `success`.
  - `item3_comment.json`: the exact comment with severity counts, `app.py:3`
    anchor, reviewed-bytes digest, and honest disclaimer.
  - `item3_run2.log`: after a **docs-only commit** (and subsequent pushes),
    `Final review comment updated on #1`, same comment ID `8195357447`
    (still **1** comment), verdict `COMPLETE`, still 1 `app.py` finding,
    reviewed bytes 159, digest `33d2bd1f...`.
  - `item3_fork_sim.log`: workflow with `pull-requests: read` (equivalent to
    a fork PR's read-only token) → `PATCH ... -> HTTP 403` →
    `::warning::Skipping Final review comment (no write access)`,
    `comment_skipped=true`, `threshold_failed=false`, run conclusion
    `success` (fail soft); comment count remains 1.
  - `item3_threshold.log`: adding `.final.yml` with `fail_on_severity: High`
    → single comment updated (same ID `8195357447`), `threshold_failed=true`,
    `Process completed with exit code 1` (non-zero only when findings cross
    the configured threshold).

## Item 4 — `.final.yml` configuration

- **Files**: `skills/final/scripts/engines/final_config.py` (stdlib-only
  parser, `--self-test`), wired into `code_review.py` (`review`,
  `validate_review`, CLI exit threshold) and `action/final-review/final_review.py`.
- **Schema**: `ignore` globs, `rules` `{RULE_ID: on|off}`,
  `fail_on_severity`, `max_findings`. Absent/empty = built-in behaviour;
  malformed = warning in `limitations` + `run.config.final_yml.warnings`
  and fallback. Normalized config is covered by `config_digest`;
  `validate`/`replay` remain consistent.
- **New tests**: `final_config.py --self-test` (each key, absent, 13
  malformed cases incl. bad indent, duplicate key, invalid severity/cap,
  unknown key), `_config_cases` in `tests/test_code_review.py` (5
  real-repo cases: ignore with baseline comparison, rules on/off,
  max_findings cap, fail_on_severity CLI exit 1 vs 0, malformed fallback;
  each run/validate/replay), and `_con_rule_off_case` in
  `tests/test_code_review.py` (the impact rule `WU08-CON-001` is
  suppressed by `rules: WU08-CON-001: off`, recorded in
  `run.config.final_yml.disabled_rules`; local rules are also gated by
  the disabled set).

## Item 5 — Honest finding vocabulary

- **Failing before / after** (`item5_vocabulary_before_after.txt`): HEAD
  rules had `confidence: "Confirmed"`, `status: "Confirmed"` and
  `"Confirmed Defect"` classifications for static AST rules; after →
  `confidence: "High"`, `status: "Detected"`, `"Potential Defect"`, with
  `"Confirmed"` reserved in `validate_findings.STATUSES` for executed proof
  and never emitted by the engine. CON-001 keeps `Needs Verification`.
- **Files**: `code_review.py` (RULES, `unresolved` filter, comments),
  `validate_findings.py` (STATUSES/CLASSIFICATIONS + self-test fixture),
  `docs/code-review.md` (vocabulary section), action comment and
  `final_review.py --self-test` (asserts no confirmation claim).
- **Tests**: `code_review.py --self-test`, `validate_findings.py --self-test`,
  `test_code_review.py --self-test`, `final_review.py --self-test` — no
  assertion loosened.

## Item 6 — CHANGELOG accuracy

- **Failing before / after** (`item6_changelog_before_after.txt`):
  `v0.1.0`, `v0.1.1`, `v0.3.0` release-tag links → HTTP 404; `v0.4.0` → 200.
  0.1.0-0.3.0 detailed claims had no surviving tags/files in this repo.
- **Fix**: 0.4.0 claims annotated with `v0.4.0` (`4f42117`) and concrete
  paths; 0.3.0 claims attributed solely to surviving
  `docs/releases/v0.3.0.md` with explicit no-tag/no-source-tree note;
  0.1.0-0.2.0 condensed honestly; dead links removed.
  `scripts/check-doc-links.py` → 79 relative links OK, 0 dead links.

## Item 7 — Real README example + "Uses Final" badge

- **Public repo**: `https://github.com/dratiux/final-review-scratch`
  (branch `demo-finding`), containing `eval(user_input)` in `app.py:3`
  plus a docs-only change.
- **Reproduced today** (`item7_review_summary.txt`, `item7_findings.json`):
  exact command in `README.md` §10.5 (pinned base `f52c0700` and target
  `e70c9d64`) → `COMPLETE`, 1 finding `WU08-SEC-001` High `Detected`,
  `validate` valid, `replay` match, digest
  `sha256:23ddc4d59e96c7a7d257cbb54c2888e328f5e446bbeb25d552b83d291ef41c96`.
- **Badge**: `[![Uses Final](...)](https://github.com/dratiux/final-review-scratch)`
  next to Release/License/CI badges, with plain disclaimer "Uses Final: ...
  Using Final does not mean Final audited, approved, or certified that
  repository."

## Item 8 — PR evidence

This directory is committed to the branch for the unmerged PR; all
per-item evidence above includes failing-before output, new test names,
real workflow logs/comment, and before/after suite counts.

Leave this PR unmerged.
