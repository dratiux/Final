# Final Review GitHub Action

`action/final-review` runs Final's deterministic, evidence-bound Python
code review on a pull request and publishes one edited comment with the
verdict, severity counts, findings, and a reviewed-bytes digest. It also
emits an inline workflow annotation (`::warning file=…,line=…,title=…`)
per finding (Files changed tab) and writes a SARIF 2.1.0 file
(`final.sarif`) that the optional upload step puts in the Security tab.

> **Python only:** no rules for other languages yet. A pull request
> containing only unsupported source language(s) (such as JavaScript,
> TypeScript, Go, Rust, Java, Ruby, PHP, C/C++, C#, Kotlin, Swift, Shell,
> or SQL) returns verdict `NOT REVIEWED` — never a clean pass — and the
> comment's first line after the marker reads
> "No rules for <language> yet; nothing was reviewed."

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
| `sarif_inputs` | `""` | Optional comma-separated external SARIF 2.1.0 paths (Ruff, Bandit, Semgrep, ESLint, etc.) to ground under the repo root and include in the PR comment. |
| `strict_integrity` | `"true"` | Exit `2` when `code_review.py validate` or `replay` fails. Set to `"false"` to report the failure without failing the check. |

| Output | Meaning |
|---|---|
| `verdict` | `COMPLETE`, `PARTIAL`, `NOT REVIEWED`, `BLOCKED`, or `INVALID`. |
| `findings_count` | Number of findings. |
| `comment_skipped` | `true` on fork PRs without write access (fails soft). |
| `sarif_path` | Written SARIF path. |
| `integrity_ok` | `true` when both `validate` and `replay` succeeded, `false` otherwise. |
| `external_findings_count` | Number of external SARIF 2.1.0 findings imported into the PR comment (`0` when disabled). |

## Combining with external tools (Ruff + Semgrep)

Run your language-specific analyzers before Final Review and pass their SARIF
2.1.0 outputs via `sarif_inputs` to get one unified PR comment with source
hashes, honest `Detected` status, and no duplicated comments:

```yaml
- name: Ruff (SARIF)
  run: ruff check --output-format sarif --output-file ruff.sarif . || true
- name: Semgrep (SARIF)
  run: semgrep scan --config auto --sarif --output semgrep.sarif || true
- uses: dratiux/Final/action/final-review@v1
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    sarif_inputs: ruff.sarif,semgrep.sarif
```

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

The severity threshold (exit `1` when a finding meets or exceeds the
effective `fail_on_severity`), or integrity verification failure (exit `2`
when `validate` or `replay` fails and `strict_integrity` is `"true"`, the
default). Integrity status (`validate_ok`, `replay_ok`, and failure details)
is always recorded in the PR comment, the JSON summary, and the
`integrity_ok` output. Fork PRs whose token cannot comment skip the comment
and still complete the review. Findings are `Detected` or
`Needs Verification` — pattern- and source-validated, never claimed as
confirmed defects, and nothing in the reviewed code is executed.

## Security: use `pull_request`, never `pull_request_target`

Always trigger Final Review with `on: pull_request`, **not**
`pull_request_target` checking out untrusted PR head code.
`pull_request_target` runs in the base repository's privileged context with
write tokens and secrets; checking out a fork's code under it risks
arbitrary code execution in CI. On fork PRs under `pull_request`, GitHub
supplies a read-only token — Final detects the `403`, skips posting the
comment cleanly (recording `comment_skipped=true`), and still finishes the
deterministic review and severity gate without exposing secrets.
