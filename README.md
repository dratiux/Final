<div align="center">

<a href="https://github.com/dratiux/Final">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/final-logo-dark.png" />
    <img src="assets/final-logo-light.png" alt="Final" width="420" />
  </picture>
</a>

<p>&nbsp;</p>

<p><strong>Evidence-bound eight-stage workflow &amp; deterministic PR code review for AI coding agents.</strong></p>

[![Release](https://img.shields.io/github/v/release/dratiux/Final?style=flat)](https://github.com/dratiux/Final/releases)
[![License](https://img.shields.io/badge/License-MIT-1A2332?style=flat)](https://github.com/dratiux/Final/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/dratiux/Final/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/dratiux/Final/actions/workflows/ci.yml)

[Repository](https://github.com/dratiux/Final) · [Releases](https://github.com/dratiux/Final/releases) · [Documentation](docs/README.md) · [Security](SECURITY.md)

</div>

---

> **Python only:** Final's deterministic code review has rules for Python only — no rules for other languages yet, so nothing is reviewed there (the verdict is `NOT REVIEWED`, never a clean pass).

## 1. What Final is

Final is an evidence-bound AI Skill, optional plugin, and zero-dependency
Python CLI that guides projects through a structured eight-stage lifecycle —
from initial discovery to final delivery — paired with deterministic,
diff-aware pull request code review. It works with any AI coding agent: you
give Final a natural-language request ("build me X", "improve this system",
"investigate this question") and it keeps the work understood, specified,
planned, built, verified, and explained, without auto-advancing past you.

```mermaid
flowchart LR
  D[1. Discovery] --> R[2. Requirements]
  R --> A[3. Architecture]
  A --> Ds[4. Design]
  Ds --> P[5. Planning]
  P --> Dev[6. Development]
  Dev --> V[7. Verification]
  V --> Del[8. Delivery]
  V -. "finding / revisit" .-> R
  V -. "reopen" .-> A
  V -. "rework" .-> Dev
```

Each arrow forward is an **owner stop/gate**: Final reports what was done,
what is recorded, and open items — then waits for your decision. Moving
backwards from Verification is normal whenever evidence exposes a gap.

See worked examples: [tiny 1-file CLI](docs/examples/tiny-project.md) ·
[standard web API feature](docs/examples/standard-project.md).

Final ships as nine Skills that the agent in your current environment
(OpenCode, Codex, Claude Code, Gemini CLI, or any other host) follows
directly, using the tools the environment provides and talking to you in
plain language. The agent is the runtime: it reads each stage's
instructions, uses its own tools, and reports to the owner after every
stage.

The eight stages are fixed. A stage may be run with less depth for a tiny
project, but the stage itself is always named and its output recorded.

## 2. The eight stages

| # | Stage | Command | Question the stage answers |
|---|---|---|---|
| 1 | Discovery | `/final-discovery` | What is the problem, for whom, and under what constraints? |
| 2 | Requirements | `/final-requirements` | What must be true for this to count as done? |
| 3 | Architecture | `/final-architecture` | How is the system shaped? Why these choices? |
| 4 | Design | `/final-design` | What does the user experience, interface, and data look like? |
| 5 | Planning | `/final-planning` | In what order does the work happen, and how is it tested? |
| 6 | Development | `/final-development` | Building and recording exactly what was changed. |
| 7 | Verification | `/final-verification` | What has been checked, what hasn't, and is it ready? |
| 8 | Delivery | `/final-delivery` | What does the finished work contain, and what are its limits? |

Each stage is a focused Skill in its own folder (`skills/final-<stage>/SKILL.md`).
The stage is selected by the project context: for a new project start at
Discovery; for an existing project, start at the earliest stage whose output
does not yet exist and is needed for the work ahead. Using a stage standalone
is always allowed.

## 3. How the workflow runs

1. Find the starting point: inspect the repository and any existing
   documents, then pick the first stage whose output does not yet exist and
   is needed for the work ahead.
2. Run one stage at a time. Work through the stage's process and produce its
   output at whatever depth the project justifies.
3. Report after each stage: what was done, where the output is, open items,
   and the recommended next step. Then stop.
4. The owner decides whether to continue — or, when the original request
   already asked for the full lifecycle, the agent continues on that
   authority, still reporting after each stage.

Moving backwards is normal: a finding in Verification may mean an earlier
stage was wrong, and a decision in Architecture may reopen Design. Go back,
update the earlier output, and note the reason. Iteration within a stage is
equally normal.

## 4. Stage substance is preserved

Every stage keeps its purpose, activities, outputs, and how it relates to
the others. The stage SKILL.md files carry the full process, not a summary:

- [Discovery](skills/final-discovery/SKILL.md) — problem, goals, stakeholders, constraints, success signals, open questions; a confirmed discovery document.
- [Requirements](skills/final-requirements/SKILL.md) — a prioritized, testable, traceable requirements baseline.
- [Architecture](skills/final-architecture/SKILL.md) — components, interfaces, significant technology decisions with reasons, data and integration approach, quality attributes, trust boundaries and risks.
- [Design](skills/final-design/SKILL.md) — user flows, screens and their states, interface/API contracts with real examples, data model, accessibility.
- [Planning](skills/final-planning/SKILL.md) — milestones, dependency-ordered tasks with tests, a test plan, a risk register, an execution order, rollout and rollback.
- [Development](skills/final-development/SKILL.md) — the implemented work, a development record (status, pre-read gate, tests with real results, deviations) and a change manifest with content hashes.
- [Verification](skills/final-verification/SKILL.md) — checks with real results and evidence, an acceptance matrix, findings, a verdict, and limitations.
- [Delivery](skills/final-delivery/SKILL.md) — a delivery manifest: release identity, artifacts with hashes, version sync, rollback, the DL-C1..DL-C6 checklist, and the carried-forward limitations.

Stage outputs are proportional to the project. A one-page portfolio needs a
sentence of "architecture"; a platform-sized system gets the full treatment.
Depth scales with the work; the stage itself is never skipped away.

## 5. Honest reporting

A check that was run gets its real result: pass, fail, or
not-evaluated (with the reason it could not be run). A pass always carries
evidence the owner can look at. A check that was not run is reported as
not-evaluated, never as pass. Missing evidence is reported as missing.

A report never invents a completed test, a passing build, or an owner
approval that never happened. Verification is not a security proof, and a
READY verdict carries its known limits. A critical security blocker found
in Verification forces NOT READY; it is not an owner trade-off.

## 6. The nine skills

| Skill | Path | Role |
|---|---|---|
| `final` | `skills/final/SKILL.md` | Parent: the workflow entry point and the rules for running the stages. |
| `final-discovery` | `skills/final-discovery/SKILL.md` | Stage 1: understand before anything else. |
| `final-requirements` | `skills/final-requirements/SKILL.md` | Stage 2: what must be true for the work to count as done. |
| `final-architecture` | `skills/final-architecture/SKILL.md` | Stage 3: how the system is shaped. |
| `final-design` | `skills/final-design/SKILL.md` | Stage 4: what the user experiences and what the system exposes. |
| `final-planning` | `skills/final-planning/SKILL.md` | Stage 5: in what order, and how each piece is proven to work. |
| `final-development` | `skills/final-development/SKILL.md` | Stage 6: build it, and record exactly what happened. |
| `final-verification` | `skills/final-verification/SKILL.md` | Stage 7: what has been checked, what hasn't, and is it ready. |
| `final-delivery` | `skills/final-delivery/SKILL.md` | Stage 8: what the finished work contains, and how to take it back. |

## 7. Commands

| Command | Scope | Notes |
|---|---|---|
| `/final` | The complete workflow | Establishes intent, selects the entry stage, coordinates stages with the stopping rule, resumes interrupted work. |
| `/final-discovery` | Stage 1 only | No prerequisite stage. |
| `/final-requirements` | Stage 2 only | Prerequisites: Discovery output exists. |
| `/final-architecture` | Stage 3 only | Prerequisites: Requirements output exists. |
| `/final-design` | Stage 4 only | Prerequisites: Architecture output exists. |
| `/final-planning` | Stage 5 only | Prerequisites: Design output exists. |
| `/final-development` | Stage 6 only | Prerequisites: Planning output exists. |
| `/final-verification` | Stage 7 only | Prerequisites: Development record exists. |
| `/final-delivery` | Stage 8 only | Prerequisites: Verification report exists. |

Stage commands run one stage only and never start the next. Command files
exist only on hosts that support them (OpenCode, Gemini CLI). See
[Commands](docs/commands.md).

## 8. Installation

Requirements: Python ≥ 3.9 for the deterministic tooling (standard library
only), and Node ≥ 18 with npm ≥ 9 only if you use the Skills CLI or the
optional OpenCode plugin. Any Skills-compatible host can load the Skills.

```bash
npx skills add dratiux/Final          # project scope (interactive: prompts to pick)
npx skills add dratiux/Final -g       # global
npx skills add dratiux/Final --list   # list without installing
```

The plain form is **interactive** — it prompts you to pick agents/skills and
cancels outright when there is no TTY (every CI job). For scripts and CI use
the non-interactive form, one line:

```bash
npx skills add dratiux/Final -y --agent '*'
```

`-y` accepts the defaults and `--agent '*'` targets every agent. This
installs all nine skills (the parent `final` plus the eight stages) into
`./.agents/skills/<skill-name>/SKILL.md` in the current project, and
symlinks them into each detected host's skills directory (for example
`.claude/skills/` for Claude Code) when that host's project directory exists.

> **Note on Snyk W013:** A low-confidence (`0.10`) heuristic on the
> documented, opt-in `plugin/` and `hosts/` install instructions in
> `skills/final/SKILL.md`. Nothing modifies your environment unless you run
> those steps — see [SECURITY.md](SECURITY.md#note-on-snyk-w013-skillssh).

Manual installation: copy the skill directories (`skills/`) into a Skills
directory your agent scans. Details in [Installation](docs/installation.md).
Or let your AI agent do the install — copy-ready prompt in
[§8.5](#85-install-final-with-your-ai-agent); the authoritative procedure
lives in [docs/installation/AI-INSTALLATION.md](docs/installation/AI-INSTALLATION.md).

## 8.5 Install Final with Your AI Agent

If your AI agent can read and write files and run commands, open a session
inside your project — or any clone of this repository — and paste the prompt
below. The agent follows
[docs/installation/AI-INSTALLATION.md](docs/installation/AI-INSTALLATION.md);
the README deliberately keeps no copy of that logic.

```text
Install the Final AI skills for the owner of this environment.

1. Detect the environment: which AI host this agent is (OpenCode, Claude
   Code, Cursor, Codex CLI, Gemini CLI, or other), whether it runs in a
   Final checkout, the requested scope (project or global), and any
   existing Final artifacts (skills directories,
   .final-host-install.json, managed blocks, .opencode/ plugin files).
2. Read docs/installation/AI-INSTALLATION.md in full and follow it
   exactly. It is the source of truth; do not invent commands, paths, or
   flags it does not contain.
3. Choose the install scope using the detection rules in that document;
   ask the owner at most one question, and only if the scope is still
   genuinely ambiguous.
4. Inspect the existing installation state before writing anything.
5. Install the complete nine-skill unit: final (parent) and
   final-discovery, final-requirements, final-architecture,
   final-design, final-planning, final-development, final-verification,
   final-delivery. Never omit or skip a stage.
6. Install optional integrations (for example the OpenCode plugin) only
   when the detected host supports them and this repository documents the
   method. Never modify or remove unrelated existing plugins.
7. Verify before reporting, exactly as documented:
   python3 scripts/verify-installation.py --skills-dir <dir>
     --version <version> --repo <checkout>
   for the skills tree, and scripts/install-hosts.py --verify for
   adapter-style installs. All nine skills must be present with valid
   metadata, references must resolve, and the version must match.
   Without a passing verification there is no success to report.
8. Report per skill and per integration using exactly these status
   labels: "Installed", "Already installed and verified", "Not
   supported", "Not installed", or "Failed" — each with a one-line
   reason and the commands actually run.

Safety rules: never delete or overwrite user files, configuration, or
plugins; never change a configuration file without explicit approval;
no sudo or privilege escalation; never handle, print, or store
credentials; never claim success without step 7 passing. Before any
overwrite, conflict, removal, or privileged operation, ask the owner
first.
```

Human-only details (authentication, per-host quirks, uninstall) stay in
[Installation](docs/installation.md) and
[docs/installation/AI-INSTALLATION.md](docs/installation/AI-INSTALLATION.md).

## 9. Hosts

| Host | Skills | Commands | Verified limits |
|---|---|---|---|
| OpenCode | Yes | Repo-local command files | Agent discovery verified on OpenCode v2.5.1; command listing structurally verified. |
| Claude Code | Yes | Exposed as `/<skill>` | Structural/unit only; no live session claimed. |
| Cursor | Yes | Pointer rules | Structural/unit only. |
| Codex CLI | Yes | AGENTS.md managed block | Structural/unit only. |
| Gemini CLI | Yes | TOML command files | Structural/unit only; upstream lifecycle risk recorded. |

Host details in [Hosts](docs/hosts.md).

### Authentication and credentials

Stages that touch external services (a git remote, a package registry, a CI
system) reuse the host's existing authentication: an SSH agent or keys, git
credential helpers, a CLI that is already logged in, an OS credential
store, or configured environment variables. Final adds no credential
system of its own. When something is missing, the agent reports which kind
of gap it is (a missing credential, insufficient permission, or a decision
only the owner can make), offers the host's standard one-time setup once
(for GitHub remotes, `gh auth login` + `gh auth setup-git`), and never
re-prompts for the same unchanged credential, writes a secret into a file
or a stage document, or works around branch protection and required
reviews.

## 10. Deterministic tools

The repository ships small, standard-library Python 3 tools. They are
optional cross-checks: they verify structure and hashes, they never
create any workflow state by themselves.

| Tool | Where | What it checks |
|---|---|---|
| `code_review.py` | `skills/final/scripts/engines/` | Diff-aware, bounded Python rule review of an explicit change set; evidence-bound findings; inline suppressions; `validate`, `replay`, `findings`, `impact`. |
| `import_sarif.py` | `skills/final/scripts/engines/` | Optional SARIF 2.1.0 importer grounding external tool findings (Ruff, Bandit, Semgrep, ESLint, etc.) against repo bytes. |
| `workflow_state.py` | `skills/final/scripts/engines/` | Optional `.final/state.json` (`final.state/1`) session-resume helper with hash-drift detection and secret guards. |
| `semantic_map.py` | `skills/final/scripts/engines/` | Repository structure map (Python via `ast`); `build`, `validate`, `summary`, `symbols`, `deps`, `impact`, `callers`. |
| `artifact_identity.py` | `skills/final/scripts/engines/` | Canonical, bounded hashing used for release artifacts and change-manifest verification. |
| `validate_findings.py` | `skills/final/scripts/engines/` | Finding schema, IDs, severities, and optional score/grade agreement. |
| `validate_skill_integrity.py` | `skills/final/scripts/engines/` | Checks every skill's SKILL.md: name/description frontmatter, Version line, and broken/orphaned file references. |
| `verify-installation.py` | `scripts/` | Method-agnostic verifier for an installed nine-skill unit: presence of all nine skills, frontmatter metadata, version coherence, byte drift vs the checkout, reference resolution, hidden Unicode. Exit 0/1/2. |
| `install-hosts.py` | `scripts/` | Multi-host adapter installer (OpenCode, Claude Code, Cursor, Codex CLI, Gemini CLI): dry-run by default, conflict preflight, ownership journal, managed-block preservation, `--verify` and `--uninstall`. |
| `test_install_matrix.py` | `scripts/install-hosts/` | Deterministic install matrix (core install, detection, optional plugin, safety, verification failure modes) in temporary directories. |
| Stage helpers (e.g. `requirements_stage.py`, `verification_stage.py`, `delivery_stage.py`) | `skills/final-*/scripts/` | Structural validation of stage artifacts (baseline, record, report, manifest). |

Each tool has a `--self-test`. Details: [Code review](docs/code-review.md) and [Semantic map](docs/semantic-map.md).

## 10.5 Configuration (`.final.yml`) and CI

Copy this `.final.yml` into your repository root (all keys optional):

```yaml
# Path globs excluded from review. Test directories and fixtures are also
# excluded by built-in default, even without this file.
ignore:
  - "tests/*"
  - "*/tests/*"
  - "fixtures/*"
  - "*/fixtures/*"
  - "test_*.py"
  - "*/test_*.py"
rules:
  WU08-SEC-001: on
# Deliberate default: High — a High eval() finding fails the check.
fail_on_severity: High
max_findings: 50
```

**What fails the build:** the action (and the CLI with this config) exits
non-zero only when a finding is at or above `fail_on_severity`. The default
is **High** (raised from Critical in 0.5.0), so a High `eval()` finding
fails the check; Medium/Low/Informational findings are reported (comment,
annotation, SARIF) but do not fail it. A malformed `.final.yml` warns and
falls back to built-in defaults. In this repository the check runs itself:
see [.github/workflows/final-review.yml](.github/workflows/final-review.yml),
which uses the local action.

In **your** repository, copy this workflow (note the remote `@v1` reference —
a moving major tag that advances with each release; see
[the action page](docs/final-review-action.md)):

```yaml
name: Final Review
on:
  pull_request:
    types: [opened, synchronize, reopened]
permissions:
  contents: read
  pull-requests: write
  security-events: write
jobs:
  final-review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          ref: ${{ github.event.pull_request.head.sha }}
      - uses: actions/setup-python@v5
        with:
          python-version: "3.x"
      - uses: dratiux/Final/action/final-review@v1
        with:
          github_token: ${{ secrets.GITHUB_TOKEN }}
      - if: always()
        uses: github/codeql-action/upload-sarif@v4
        with:
          sarif_file: final.sarif
```

Each finding also appears as an inline `::warning` annotation on the Files
changed tab and in `final.sarif` (SARIF 2.1.0) for the Security tab. A pull
request containing only unsupported source language(s) yields verdict
`NOT REVIEWED` with "No rules for <language> yet; nothing was reviewed"
— never a clean pass. Full details: [Final Review Action](docs/final-review-action.md) and
[Code review](docs/code-review.md).

<details>
<summary>Preview: managed PR comment posted by Final Review Action</summary>

> ## Final Review — COMPLETE
>
> Static-analysis observations from the deterministic Final engine. Findings are `Detected` or `Needs Verification` — pattern- and source-validated, **not confirmed defects**; nothing here was executed.
>
> - Completeness: `complete` | Findings: **1** | Suppressed: **0**
> - Reviewed bytes: 1842 across 2 target file(s) — digest `sha256:9f2c...`
> - Integrity: `pass` (validate: pass, replay: pass)
>
> | Severity | Count |
> |---|---:|
> | High | 1 |
>
> - **[High]** `WU08-SEC-001` — Dynamic code execution (Detected, Security Vulnerability) — `app.py:3`

</details>

## 10.6 A real example, reproducible today

The public repository [dratiux/final-review-scratch](https://github.com/dratiux/final-review-scratch)
(`main` at `d83170e`, branch `demo-finding`) contains one genuine
static-analysis finding (`eval(user_input)` in `app.py:3`) alongside a
docs-only change. Copy-paste (starts from a clean clone of Final):

```bash
WORK="$(mktemp -d)"
git -c core.autocrlf=false clone -q https://github.com/dratiux/Final.git "$WORK/final-run"
cd "$WORK/final-run"
git -c core.autocrlf=false clone -q --branch demo-finding \
  https://github.com/dratiux/final-review-scratch.git "$WORK/final-example"
git -C "$WORK/final-example" checkout -q aa0f6a77178ece510dbab7b90af72a34d50b825f
python3 skills/final/scripts/engines/code_review.py review \
  --root "$WORK/final-example" \
  --base d83170ecdd1ec59c023c54b0907c60e20b1b1824 \
  --target aa0f6a77178ece510dbab7b90af72a34d50b825f \
  --output "$WORK/final-example-review.json"
python3 skills/final/scripts/engines/code_review.py validate \
  --artifact "$WORK/final-example-review.json" --root "$WORK/final-example"
python3 skills/final/scripts/engines/code_review.py replay \
  --artifact "$WORK/final-example-review.json" --root "$WORK/final-example"
python3 skills/final/scripts/engines/code_review.py findings \
  --artifact "$WORK/final-example-review.json"
```

Expected: `review` prints `"completeness": "complete"` with verdict
`COMPLETE`, `findings: 1`, `reviewed_source_files: 1`, `clean: false`, and a
`sha256:` digest — the digest is printed by the tool, and `replay`
reproduces exactly that digest (`"match": true`). It is deliberately not
hardcoded here: the digest binds the Python parser version, so its value
differs across Python versions. `validate` → `{"valid": true, "errors": []}`;
`findings` lists one entry:

```text
[High] WU08-SEC-001 — Dynamic code execution (Detected, Security Vulnerability)
  app.py:3 — "    return eval(user_input)"
  evidence: eval() call | verification: Deterministic AST rule plus source-byte validation
  recommended fix: Replace dynamic execution with an explicit typed dispatch.
```

`Detected` means the deterministic AST rule matched and the finding was
validated against the source bytes; it is not a confirmed exploit. The
docs-only change in the same revision is reviewed as `text` and produces no
spurious finding or incomplete verdict.

## 11. Checks and testing

- Every deterministic script has a `--self-test`; CI runs all of them.
- CI validates the nine skills, the stage helper self-tests, the engine
  self-tests, and the repo hygiene checks (branding, doc links, public
  identity, version sync).
- Run the checks yourself:

```bash
python3 skills/final/scripts/engines/validate_skill_integrity.py
for s in skills/final-*/scripts/*.py skills/final/scripts/engines/*.py skills/final/scripts/engines/tests/*.py; do
  python3 "$s" --self-test
done
python3 scripts/verify-installation.py --self-test
python3 scripts/install-hosts/test_install_matrix.py --self-test
```

## 12. Repository structure

```
skills/            nine skills: parent final + eight stages
hosts/             per-host integration surfaces (opencode, gemini, claude-code, cursor, codex)
.opencode/         repo-local OpenCode agent and command files
plugin/            optional OpenCode plugin (independently versioned)
scripts/           deterministic tooling: installers, generators, validators
docs/              product documentation
assets/            logo variants
```

Architecture details: [Architecture](docs/architecture.md). The full
documentation index: [Documentation index](docs/README.md).

## 13. Contributing, support, security, license

- [Contributing](CONTRIBUTING.md) — how to contribute and the conventions.
- [Support](SUPPORT.md) and [Supported environments](SUPPORTED.md).
- [Security policy](SECURITY.md) — how to report a vulnerability.
- [Code of conduct](CODE_OF_CONDUCT.md).
- [License](LICENSE).
- [Changelog](CHANGELOG.md).
