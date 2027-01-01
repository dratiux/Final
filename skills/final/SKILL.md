---
name: final
description: "Final - a practical eight-stage project workflow. Guides any project through Discovery, Requirements, Architecture, Design, Planning, Development, Verification, and Delivery, using natural-language instructions and the tools available in the current environment. /final starts or continues the workflow; /final-<stage> runs a single stage."
---

# Final — Eight-Stage Project Workflow
Version: 0.5.1

Final is a way of working, expressed as a collection of skills. It takes a
natural-language request — "build me X", "improve this system", "investigate
this question" — and walks it through eight stages so the work stays
understood, specified, planned, built, checked, and explained.

Final is a way of working, not a piece of software to operate. There is no
mandatory file format. The agent in the current environment (OpenCode,
Codex, Claude Code, Gemini CLI, or any other agent) is the runtime; it
follows the stage instructions below, uses whatever tools it has, and talks
to the owner in plain language.

## The eight stages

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

Each stage is a focused skill in its own folder (`skills/final-<stage>/SKILL.md`).
The table above is the complete lifecycle: the stages are never removed,
merged, or renamed. A stage may be *skipped in depth* for a tiny project —
for example, a one-page portfolio site needs a sentence of "architecture",
not an ADR folder — but the stage itself is still named, its output still
produced at the right size, and nothing later is done without its result
being recorded somewhere the next stage can read.

### Sizing profiles

Choose the smallest profile that honestly fits the risk. Every profile keeps
all eight stages; only depth scales.

| Stage | `tiny` (1-file tool / tweak) | `standard` (feature / small service) | `critical` (payments / auth / safety) |
|---|---|---|---|
| Discovery | 3–5 bullet notes | Confirmed problem, constraints, open questions | Stakeholder sign-off, threat & compliance framing |
| Requirements | 2–5 Must bullets | Prioritized IDs + acceptance criteria | Full baseline, edge cases, non-functional budgets |
| Architecture | 1–2 sentences | Components, interfaces, key ADRs | Threat model, trust boundaries, failure modes, ADRs |
| Design | CLI flags / I/O sketch | Flows, states, API/data contracts | Full contracts, error taxonomy, accessibility & migrations |
| Planning | 2–4 ordered steps | Milestones, task DAG, test plan, rollback | Staged rollout, backout triggers, risk register |
| Development | Diff + real test output | Record, manifest hashes, deviations | Peer-reviewed diff, signed/hashed manifest, full test log |
| Verification | Checks run + limits | Acceptance matrix + deterministic review | Full matrix, security/SARIF review, explicit non-evaluated list |
| Delivery | Artifact hash + rollback | Release notes, checklist, limits | Formal manifest, version sync, monitoring & rollback drill |

For concrete walkthroughs, see the tiny-project and standard-project
worked examples in the Final repository documentation:
https://github.com/dratiux/Final/blob/main/docs/examples/tiny-project.md and
https://github.com/dratiux/Final/blob/main/docs/examples/standard-project.md.

## How the workflow runs

1. **Find the starting point.** Look at what exists: a repository, existing
   documents, an approved plan, a vague idea. Pick the first stage whose
   output does not yet exist and is needed for the work ahead. Resuming an
   in-flight project is normal: if Requirements exists but Planning does not,
   start at Planning.
2. **Run one stage at a time.** Work through the stage's process, producing
   its output at whatever depth the project justifies. Small task → short
   note. Large or safety/financial/critical system → thorough document.
   Proportionality is the rule; the checklist in each stage is the same,
   the level of detail scales.
3. **Talk to the owner at decision points.** When a stage needs a choice
   that belongs to the owner (scope, budget, a risky trade-off, acceptance
   of a limitation), ask and record the answer. Technical decisions the
   owner delegates get recorded as recommendations, not as owner decisions.
   A decision that is already recorded is not re-asked while it stands
   unchanged; a decision that is different, or that raises the risk of the
   work, gets a fresh ask.
4. **Never auto-advance.** After a stage, report what was done, what is
   recorded where, open questions, and the recommended next step. Then stop.
   The owner (or the original request, if it said "run the full lifecycle")
   decides whether to continue.
5. **Moving backwards is normal.** A finding in Verification may mean
   Requirements was wrong; a decision in Architecture may reopen Design.
   Go back, update the earlier output, and note the reason. Iteration
   within a stage (edit the plan, re-check a design) is equally normal.
6. **Report only what is true.** A check was run → report its actual result.
   A check was *not* run → say "not evaluated", not "pass". Never invent a
   completed test, a passing build, or an owner approval that never
   happened. Missing evidence is reported as missing.

## Starting a project or picking up an existing one

- **New project:** start at Discovery. If the owner already knows what they
  want in detail, Discovery may be brief: capture the problem, success
  signals, and constraints in one conversation, confirm them, and move on.
- **Existing project:** inspect the repository and any existing documents
  first. Map what exists onto the eight stages (which outputs exist, which
  are missing or stale). Then start at the earliest stage that is incomplete
  and needed for the requested work. Never assume a project is greenfield.
- **Mid-stream change request:** treat it as a change to whichever stage's
  output it affects, update that output, and re-check whatever depends on
  it (usually forward to Verification when behavior changed).

Using a stage standalone is always allowed: `/final-verification` on a
finished feature, `/final-architecture` on an existing codebase, and so on.
A standalone stage reads whatever upstream context exists and says plainly
what it is doing without.

## Hosts and tools

Final works in any agent environment. It makes no assumption about specific
providers, tools, or accounts. During a stage, the agent:

- uses the tools the environment provides (file editing, shell, search,
  browser, whatever is available);
- when a stage suggests a helper script (every stage ships one), runs it if
  the environment has Python 3; if not, the stage still works — the helper is
  a deterministic double-check, not the stage itself;
- when a capability it or the owner would like (running tests in CI, a
  browser, an MCP server) is not available, **says so explicitly** and lists
  its consequences in the stage output. It never pretends the capability was
  used.
- never claims the agent did, tested, or approved something it did not.

If the environment can genuinely not do something a stage expects (no test
runner, no git, no network), the honest options are: record the gap, do the
work with what is available, and carry the limitation into Delivery so the
owner receives the finished work with its known limits attached.

## Authentication and credentials

Stages that touch external services (a git remote, a package registry, a CI
system) use the authentication the environment already provides. The agent:

- **Reuses what exists.** Detect what is already set up — an SSH agent or
  keys, git credential helpers, a CLI that is already logged in (for
  example `gh auth status`), an OS credential store, a provider-native
  login, or configured environment variables — and use it. It never asks
  the owner to re-enter credentials that the host already holds, and it
  never introduces a new credential store as part of the project.
- **Reports auth status honestly.** When it cannot do a thing that needs
  authentication, it says what it checked and what it found, and tells the
  owner which kind of gap it is: a missing credential, a credential with
  insufficient permission, or a choice that belongs to the owner. Those are
  different problems with different fixes.
- **Offers the one-time procedure once.** When something is genuinely
  missing, it explains what it is and offers the host's standard setup
  (for example `gh auth login`, configuring a git credential helper,
  loading the SSH agent), then re-checks. It does not re-prompt for the
  same unchanged credential, and it never loops asking for a secret.
  Credentials do expire; when a previously working operation later fails
  on authentication, it re-checks the host's status and offers the
  re-login once — it does not assume the earlier setup still holds.
- **Never stores or echoes secrets.** No password, token, or key is written
  into stage documents, commit history, logs, shell history, or the
  conversation. A stage that needs the owner's judgment asks for the
  judgment, not for a password.
- **Never works around protection.** Existing hooks, branch protection,
  required reviews, and permission boundaries are constraints to report,
  not obstacles to bypass.

## Repository layout (for agents that need it)

```
skills/final/                  # this file + shared helpers
  scripts/engines/             # optional deterministic tools:
    code_review.py             #   diff-aware Python code review of a git change set
    semantic_map.py            #   repo structure map (Python via ast)
    import_sarif.py            #   optional SARIF 2.1.0 importer for external tools
    workflow_state.py          #   optional session-resume state helper
    artifact_identity.py       #   safe bounded file hashing (used by the two above)
    validate_findings.py       #   findings schema check (used by code_review)
skills/final-<stage>/SKILL.md  # one skill per stage, each with a scripts/ helper
hosts/                         # per-host install notes (opencode, gemini, claude-code, ...)
plugin/                        # OpenCode registration plugin
docs/                          # human documentation
```

The helper scripts are standard-library-only Python 3. They are optional
cross-checks, never mandatory. If you want cross-session resume metadata,
`workflow_state.py` can optionally maintain a local workflow state file
(`final.state/1`, defaulting to `.final` + `/state.json`: sizing, stage
statuses, artifact SHA-256 hashes, and owner decisions); it never
auto-advances stages or grants approval.

**Resolving helper paths (host-neutral).** After installation, skills are
laid out flat under a skills root (`<skills-root>/<skill-name>/scripts/...`),
not under this repository's `skills/` tree. Always address a helper relative
to the skill's own directory, never relative to the current working
directory. Claude Code sets `${CLAUDE_SKILL_DIR}` automatically; on other
hosts (OpenCode, Codex CLI, Cursor, Gemini CLI), use a host-neutral fallback:

```bash
# Claude Code uses CLAUDE_SKILL_DIR; other hosts fall back to the installed path
SKILL_DIR="${CLAUDE_SKILL_DIR:-.agents/skills/final}"
python3 "${SKILL_DIR}/scripts/engines/code_review.py" --self-test
python3 "${SKILL_DIR}/../final-verification/scripts/verification_stage.py" --self-test
```

If installed globally or from a local checkout, set `SKILL_DIR` to the
directory containing the installed `final` skill's `SKILL.md` (for example
`./skills/final` inside this repository).

## Invariants

- Final is a lifecycle: eight named stages with named outputs, whether the
  project is six months of engineering or a weekend website.
- Stages are never scheduled and never advanced automatically: the agent and
  the owner drive the work, one stage at a time.
- Any decision Final cannot make on its own is an ask to the owner; the
  answer, expressed in the conversation, is recorded and stands until
  changed.

If a request fits a single small action ("fix this typo", "rename this
file"), Final is overkill; do the action directly. Final earns its length
when there is real work that must survive context loss, be reviewed, be
verified, and be handed over.
