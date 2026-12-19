# FinalCode — Canonical Artifact Output Policy

## Execution Metadata

| Field | Value |
|---|---|
| Purpose | Single source of truth for where persistent artifacts may be written |
| Execution Stage | INITIALIZATION, EXECUTION, REPORTING |
| Loaded By | SKILL.md, Certification Engine, Report Engine, all operating modes |
| Dependencies | `scripts/artifact_policy.py`, `scripts/report_scaffold.py` |
| Outputs | Resolved output directory, artifact paths, containment decisions, limitation notices |
| Consumers | All modes, configuration loader, report generation |
| Applies To | Every execution that produces a persistent artifact |

This document is authoritative. Any other document that mentions artifact
placement must agree with it or defer to it. The audited repository is
**never** an implicit output location — and neither is any other Git
repository.

## 1. Definitions

| Term | Meaning |
|---|---|
| **Audited repository / target** | Repository root passed to FinalCode as the subject of the audit. |
| **Output root** | Directory where FinalCode writes artifacts. Resolved to an absolute, symlink-aware path. |
| **Artifact** | Any persistent file emitted by FinalCode: certification reports (Markdown/JSON/SARIF), `TREND.md`, `BASELINE.md`, `CONTEXT_MEMORY.md`, `DECISION_TIMELINE.md`, `PULL_REQUEST.md`, and any other generated file. |
| **Repository-contained** | The output root is the audited target or any other Git repository (or a descendant of either) after path resolution. `.git` is detected as a directory or worktree file. |

## 2. Canonical output-root resolution

One mechanism, implemented in `scripts/artifact_policy.py`:

1. Explicit CLI/invocation output path (`--out-dir`).
2. `outputDir` in the active configuration (`finalcode.config.json` or
   `.finalcode/config.json`) — a **configuration value only**; a config file
   inside a repository does not authorize writing into it.
3. Environment variable `FINAL_OUTPUT_DIR` (the legacy `FINALCODE_OUTPUT_DIR` is a one-major read fallback).
4. Platform default: `~/.final/reports` (outside any repository). Legacy `~/.finalcode/reports` artifacts are never auto-migrated.

The resolved path is validated before any directory creation or file write.

## 3. Git-repository boundaries (unambiguous)

| Output location | Inspect / Certify | Repair / Refactor |
|---|---|---|
| Outside every Git repository | Permitted | Permitted (default) |
| Inside the audited target | **Prohibited** | Permitted **only** with `--allow-in-target` |
| Inside a second, unrelated Git repository (including a nested repo) | **Prohibited** | Permitted **only** with `--allow-in-repo` |

Rationale: an artifact placed inside any Git repository may be accidentally
committed; read-only runs therefore reject every repository-contained output
path, and write runs require scoped consent. The flags are **separate, not
aliases**: `--allow-in-target` covers only the declared target repository
(canonical path equality with the containing repository) and never extends
to another repository; `--allow-in-repo` covers only a different Git
repository and never implies target authorization. Neither flag is required
for output outside all repositories, and neither bypasses the read-only
guard. Symlink paths are resolved canonically (`.git` directory or worktree
file) before this decision. When the target is unknown (`target_repo=None`),
a repository-contained path still requires `--allow-in-repo`; an unknown
target is never presumed safe.

## 4. Canonical artifact registry

All paths are relative to the validated output root and are produced by
`artifact_policy.artifact_path()`. There is no silent fallback.

| Artifact | Relative path | Emitted by | Enforcement |
|---|---|---|---|
| Certification report | `{timestamp}-{mode}-certification.md` | `scripts/report_scaffold.py` | **Technically enforced** via `prepare_output_dir()` before `write_text()` |
| Machine-readable report | `{timestamp}-{mode}.json` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; content generation relies on agent compliance |
| Envelope sidecar (B-7) | `{timestamp}-{mode}.envelope.json` | `scripts/envelope_writer.py` | **Technically enforced** via `prepare_output_dir()` before write; additive sidecar — the machine-readable verdict report above remains the verdict of record, byte-unchanged whether or not the sidecar is emitted |
| SARIF report | `{timestamp}-{mode}.sarif` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; content generation relies on agent compliance |
| Trend snapshot | `TREND.md` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; no bundled writer |
| Baseline snapshot | `BASELINE.md` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; no bundled writer |
| Context memory | `CONTEXT_MEMORY.md` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; no bundled writer |
| Decision timeline | `DECISION_TIMELINE.md` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; no bundled writer |
| Pull request body | `PULL_REQUEST.md` | Workflow instruction (agent-generated) | Policy path resolved by `artifact_policy.py`; no bundled writer |

Only the Markdown report scaffold and the envelope sidecar have bundled
implementations that enforce the policy at the write call. All other artifacts are **workflow
instructions**: the agent must resolve their path through
`scripts/artifact_policy.py --artifact NAME` (or `artifact_path()`) and must
not invent an in-repository location. No technical enforcement is claimed for
those writers.

## 5. Read-only modes (Inspect, Certify)

- **Inspect and Certify must not create, modify, or delete any file inside any
  Git repository**, including `.finalcode/` beneath the target.
- All artifacts go to the output root, which must resolve outside every Git
  repository. A repository-contained output path is rejected before any write.
- If no usable external output root exists, FinalCode must **report the
  limitation** in the report's Reliability Statement and continue read-only.
  It must **not** silently write inside a repository as a fallback.
- `TREND.md`, `BASELINE.md`, memory files, `PULL_REQUEST.md`, and
  machine-readable reports follow the same rule: written to the output root,
  never into a repository during a read-only run. If an artifact cannot be
  written, the report states that explicitly.
- Compliance is a filesystem property: verification inventories and hashes the
  target before and after execution.

## 6. Write modes (Repair, Refactor)

- Source-file writes require explicit user authorization for the operation
  (see `references/workflows.md` approval gate). Approval for an audit does
  not authorize remediation.
- The canonical default output root remains external; artifact writes there
  need no additional authorization. A repository-contained output root is
  permitted only with the scoped authorization for that repository class:
  `--allow-in-target` for the declared target, `--allow-in-repo` for any
  other Git repository (including nested ones).
- Source-file modifications are limited to the approved scope and change
  budget in `SKILL.md`; they are a separate authorization from artifact
  placement.

## 7. Secret handling

Secret values are never evidence and are never written to artifacts in plain
text. Cite the variable name plus file and line with `[REDACTED]`
(`references/certification-rules.md` § Security Evidence Rules). This rule is
independent of where artifacts are stored.

## 8. Python bytecode / caches

Bundled scripts set `sys.dont_write_bytecode = True` before local imports, and
CI sets `PYTHONDONTWRITEBYTECODE=1`. Imports of bundled modules from outside
those entry points should use the same environment variable; no tool in this
package writes caches into the skill source tree. Caches are not artifacts
and are never written to the output root.

## 9. Benchmark regression writer (separate scope)

`benchmarks/scripts/validate-regression.py` is a CI/development validator,
not a runtime skill artifact writer. It writes
`benchmarks/validation-results.json` by default and never writes into the
audited repository of a FinalCode run. CI overrides the destination to a
controlled runner workspace with `--output "$RUNNER_TEMP/..."`, so the
tracked benchmark result file is not overwritten by CI. Benchmark data and
existing results are not modified by the runtime skill.

## 10. Compatibility

`report_scaffold.py` still accepts `--out-dir`, but its default changed from
the CWD-relative `.finalcode/reports` to the external canonical default.
Callers relying on the old default must pass `--out-dir` explicitly.
Authorization was previously a single Boolean shared by `--allow-in-target`
and `--allow-in-repo`; the flags are now separate and scoped (see §3), and
the library parameters became `authorized_target` / `authorized_repo`.
`artifact_policy.py` is stdlib-only; it adds `--artifact NAME` for resolving
any registered artifact path without writing it.

## 11. Validation

- `python3 scripts/artifact_policy.py --self-test` — canonical paths, repo
  boundaries, containment, authorization, unavailable-output.
- `python3 scripts/test_artifact_policy.py --self-test` — end-to-end
  read-only verification against temporary target repositories, bytecode
  checks, second-repository checks.
- `python3 scripts/report_scaffold.py --self-test` — scaffold behavior and
  repository-contained rejection.
