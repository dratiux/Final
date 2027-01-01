---
name: final-development
description: "Development stage of Final (stage 6 of 8). Implements the approved plan: reads the codebase before touching it, makes the changes, runs the tests the plan named, records exactly what changed and what was tested (pass or fail), and flags any deviation from the plan. Invoked by /final or independently by /final-development."
---

# Development — build it, and record exactly what happened
Version: 0.7.0

Development is the sixth stage of Final. The plan said *in what order and how
to verify*; Development does the work. Its discipline is that it never just
builds — it **records** what it did, in a way Verification can check: every
change tied to a task, every test named and its actual result recorded
(pass, fail, or not-evaluated — never omitted), and every deviation from the
plan flagged as a scope change.

Its outputs are a **development record** and, when it touches a git
repository, a **change manifest** listing the exact files changed with their
before/after hashes.

## What you are producing

1. **The actual work** — the code, config, content, or artifacts the plan's
   tasks describe.
2. **A development record** containing:
   - the **status**: completed, partial, failed, or blocked — honest about
     where it landed;
   - a **pre-read confirmation** that the codebase was inspected before
     editing (what was read, what was deliberately not touched and why);
   - the **tests** run, each with its actual result — pass, fail, or
     not-evaluated (the reason it wasn't: missing runner, missing tool, etc.).
     Tests are recorded even when they fail; a record that lists only passes
     is a false record;
   - any **deviations** from the plan, each explicitly marked as a scope
     change with a one-line reason;
   - a reference to the **change manifest** with its hash.
3. **A change manifest** (in git repositories): the base commit, and each
   changed file with its kind (added / modified / deleted / renamed), its
   task, and its before and after content hashes. This is a receipt: it lets
   anyone verify later exactly what the work changed.

## How to run the stage

1. **Read before you write.** For each task, inspect the relevant code and
   its surroundings before changing it. Understand what exists and what must
   be preserved. This is the *pre-read gate*: a short note on what you read
   and what you chose not to touch. Never edit a file you didn't look at.
2. **Work the tasks in the plan's order**, respecting dependencies. Small,
   verifiable steps.
   - **Minimal diff / YAGNI:** write the smallest change that satisfies the
     plan. Reuse existing helpers and patterns; do not invent unrequested
     wrappers, abstractions, speculative extension points, or new
     dependencies.
3. **Run the tests the plan named.** Record each real result. If a test
   fails, record the failure and report it — do not silently skip it, do not
   claim a pass you didn't observe. If you genuinely cannot run a test
   (no runner, no environment), record it as `not-evaluated` with the reason.
4. **Keep the change manifest accurate.** Every changed file appears in it
   with the right kind and hashes; no changed file is left unlisted.
5. **Flag deviations.** The moment you change scope relative to the plan —
   adding a helper the plan didn't mention, skipping a task, splitting one —
   record it as a deviation with a reason. Deviation ≠ failure; hiding it
   is.
6. **Report.** What's done, what's partial or blocked, the test results
   (including failures), the changes made, and anything the plan got wrong
   and should be updated.

If the environment has Python 3, deterministic helpers verify the two
artifacts. The manifest is checked against the actual working tree: each
listed file's kind, before/after hashes, and that no changed file is missing
from the manifest. The record is checked for a real pre-read gate, a non-empty
list of tests with valid results, and every deviation marked as a scope
change. They verify structure and the hashes — they do not judge code
quality, and they do not pass a test.

```
python3 "${CLAUDE_SKILL_DIR}/scripts/development_stage.py" --validate-manifest manifest.json --repo . [--changed-paths list.json]
python3 "${CLAUDE_SKILL_DIR}/scripts/development_stage.py" --validate-record record.json
python3 "${CLAUDE_SKILL_DIR}/scripts/development_stage.py" --self-test
```

## Boundaries

- Development works from the plan. A scope change is recorded as a deviation
  and the plan is updated; it is never a silent rewrite of the plan.
- It records truth. A test that was not run is never listed as passed. A
  feature that doesn't work is reported as not-working.
- It does not merge, deploy, or announce completion to the world; those are
  later stages and the owner's decisions.
- When work needs remote access (fetch, push), it uses the host's existing
  authentication and reports what is missing rather than asking the owner
  for a secret; see the parent skill's authentication rules.

## Result

- The implemented work in the repository.
- The **development record** (status, pre-read gate, tests with real
  results, deviations) and the **change manifest**.
- A report to the owner: what's complete, what's not, the actual test
  results, any scope changes, and the recommended next stage:
  **Verification**.
- Then stop. Development never starts Verification on its own.
