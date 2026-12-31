# Final Review GitHub Action

`action/final-review` runs Final's deterministic, evidence-bound Python
code review on a pull request and publishes one edited comment with the
verdict, severity counts, findings, and a reviewed-bytes digest. It also
emits an inline workflow annotation (`::warning file=…,line=…,title=…`)
per finding (Files changed tab) and writes a SARIF 2.1.0 file
(`final.sarif`) that the optional upload step puts in the Security tab.

> **Python only:** no rules for other languages yet. A JavaScript-only
> pull request returns verdict `NOT REVIEWED` — never a clean pass — and
> the comment's first line after the marker reads
> "No rules for javascript yet; nothing was reviewed."

## Installing in your repository

Copy the workflow snippet from the README's Configuration section (or from
`.github/workflows/final-review.yml` in the scratch repo
<https://github.com/dratiux/final-review-scratch>). It uses the remote
reference `dratiux/Final/action/final-review@v1`.

Tags: **`v1` is a moving major tag** — it advances to each new release
(`v0.5.0`, `v0.6.0`, …) so copied snippets keep working. **`v0.5.0` stays
fixed** at that release's merge commit; pin it only for reproducibility.
This repository itself uses the local path `./action/final-review`, so its
own workflow always tests the action as committed.

Required permissions: `contents: read`, `pull-requests: write` (the
comment), and `security-events: write` (only for the SARIF upload step).

## Inputs and outputs

| Input | Default | Meaning |
|---|---|---|
| `github_token` | `${{ github.token }}` | Token for the PR comment. |
| `fail_on_severity` | `High` | Exit non-zero when a finding is at/above this severity. A `fail_on_severity` in `.final.yml` overrides it. |
| `sarif_output` | `final.sarif` | SARIF destination (repo-relative); empty disables. |

| Output | Meaning |
|---|---|
| `verdict` | `COMPLETE`, `PARTIAL`, `NOT REVIEWED`, `BLOCKED`, or `INVALID`. |
| `findings_count` | Number of findings. |
| `comment_skipped` | `true` on fork PRs without write access (fails soft). |
| `sarif_path` | Written SARIF path. |

## Configuration (`.final.yml`)

Place `.final.yml` at your repository root; see the README example.
Keys: `ignore` globs, `rules` on/off per rule ID, `fail_on_severity`
(default **High** — deliberate, so a High `eval()` finding fails the
check; lower it only if you accept that), and `max_findings`.
Test directories and fixtures (`tests/`, `test/`, `fixtures/`, `test_*.py`,
`*_test.py`) are excluded by built-in default even without this file, and
`except …: pass` (`WU08-ERR-001`) inside a `tests/` path is capped at
Informational. A malformed file warns and falls back to defaults.

## What fails the build

Only the severity threshold: non-zero exit when a finding meets or exceeds
the effective `fail_on_severity`. Fork PRs whose token cannot comment skip
the comment and still complete the review. Findings are `Detected` or
`Needs Verification` — pattern- and source-validated, never claimed as
confirmed defects, and nothing in the reviewed code is executed.
