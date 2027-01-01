---
name: final-verification
description: "Verification stage of Final (stage 7 of 8). Checks the finished work against the requirements: runs the tests and checks that exist, applies engineering and security review, captures what passed, what failed, and what was not evaluated, and states a plain verdict. Invoked by /final or independently by /final-verification."
---

# Verification — what has been checked, what hasn't, and is it ready
Version: 0.6.0

Verification is the seventh stage of Final. It answers one question honestly:
**does the work do what it claimed, and what do we actually know?** Its
discipline is that it *reports* results — it never invents them. A check that
was run gets its real result; a check that was not run is reported as
`not-evaluated`, never as pass. Missing evidence is a finding, not a
rounding error.

Its output is a **verification report** — one file, Markdown by default,
saved where the project lives.

## What you are producing

A verification report containing:

1. **Checks** — each check with:
   - an ID (`VC-001`, …) and a kind: test, security, review, replay
     (re-running to confirm determinism), gate, or regression;
   - the **command or method** that produced the result (a pass without a
     named command is not a pass — it's an opinion);
   - the **result**: pass, fail, or not-evaluated (with the reason);
   - **evidence** for every pass: the actual output, the report file, the
     log — something the owner can look at. "I ran it and it passed" with no
     artifact is not-evaluated.
2. **An acceptance matrix** — one row per acceptance criterion from the
   requirements, each with pass / fail / not-evaluated and its evidence. This
   is the trace from "what was promised" to "what was proven". Criteria the
   work never addressed are `not-evaluated` or `fail`, never silently
   dropped.
3. **Findings** — every problem found, each with severity, location, and an
   owner. Findings that need the work redone are **routed back to
   Development** and named as such; findings that are accepted limitations go
   in the limitations list with the owner's sign-off.
4. **A verdict** — one of four, stated plainly:
   - `READY TO SHIP` — everything material is verified, no open criticals;
   - `READY WITH WARNINGS` — shippable, with named, owner-accepted
     limitations;
   - `NOT READY` — material gaps or open criticals; the report says exactly
     what stands in the way;
   - `NO PROJECT FOUND` — there was nothing to verify.
5. **Limitations** — everything the report honestly cannot cover: tools not
   available, systems not testable here, checks deferred. The owner receives
   the verdict *with* its known limits attached.

## How to run the stage

1. **Read the requirements baseline, the development record, and the change
   manifest.** Verification is *against the requirements* — you cannot verify
   work you did not read the spec for.
2. **Run the real tests first.** The project's own test suite, the plan's
   named tests, the tests the tasks added. Capture the real output of each
   run. A test runner that doesn't exist in this environment is recorded as
   not-evaluated with the reason — the report says "no pytest in this
   environment", not "tests pass".
3. **Run the deterministic engineering tools where they apply.** The sibling
   `final` skill ships two (standard-library Python 3). Commands resolve from
   `${CLAUDE_SKILL_DIR}` (this skill's directory), and artifacts are written
   outside the reviewed repository (`../`):
   - `semantic_map.py` — maps the repository's structure and dependencies
     (Python parsed with the stdlib `ast`; other languages classified and
     reported as unsupported). Useful for impact analysis: what does a change
     touch?
   - `code_review.py` — a deterministic, diff-aware review of an explicit git
     change set against bounded Python rules. It never executes repository
     code; a clean review means the configured rules found nothing in their
     documented coverage — it is evidence, not a seal of quality.

   ```
   python3 "${CLAUDE_SKILL_DIR}/../final/scripts/engines/semantic_map.py" build --root . --output ../map.json
   python3 "${CLAUDE_SKILL_DIR}/../final/scripts/engines/semantic_map.py" impact --map ../map.json --file <changed-file>
   python3 "${CLAUDE_SKILL_DIR}/../final/scripts/engines/code_review.py" review --root . --base <rev> --working-tree --semantic-map ../map.json --output ../review.json
   ```
4. **Apply engineering review.** Read the changed code the way a cautious
   reviewer would: correctness, error handling, security (input validation,
   authorization enforced where it belongs, secrets not committed, known
   vulnerability patterns), resource handling, and consistency with the
   rest of the codebase. This is judgment, and it is allowed to be judgment —
   just record what you looked at and what you found.
5. **Check security basics explicitly.** Even where a full security review
   is out of scope: no credentials in the tree, no unvalidated external
   input crossing a trust boundary without handling, dependencies not
   wildly unpinned on a security-sensitive path, no obviously dangerous
   patterns (eval of untrusted input, path traversal from user input). A
   critical security blocker found here forces `NOT READY`; it is not an
   owner trade-off.
6. **Build the acceptance matrix** from the requirements' acceptance
   criteria, one row each, with evidence.
7. **Route findings.** Failures that need rework go back to Development,
   named and owned. Accepted limitations get the owner's explicit sign-off —
   and only the owner accepts a limitation, never the verifying run.
8. **State the verdict** with the limitations attached.

   A report of "NOT READY" is a complete, successful verification. The stage
   fails only when it refuses to be honest.

If the environment has Python 3, a deterministic helper validates the report's
shape: check IDs and result vocabulary, evidence required for every pass,
verdict/exit-code consistency, a critical security blocker forcing NOT READY,
finding routes pointing at Development, and completeness of the acceptance
matrix against the requirements baseline. It checks the report's structure;
it does not produce any of the results in it.

```
python3 "${CLAUDE_SKILL_DIR}/scripts/verification_stage.py" --validate report.json [--requirements baseline.json]
python3 "${CLAUDE_SKILL_DIR}/scripts/verification_stage.py" --self-test
```

## Boundaries

- Verification does not fix what it finds (that is Development's job, when
  routed), and it never approves its own verdict. The owner accepts
  limitations.
- It never reinterprets results: what a tool or test said is what the report
  says.
- It is explicitly not a security proof. A READY verdict with a limitation
  list is an engineering statement about what was checked, not a guarantee.

## Result

- The **verification report** (checks, acceptance matrix, findings, verdict,
  limitations) with a stable name, e.g. `verification.md`, plus JSON only if
  the structural check was run.
- A report to the owner: what was verified and how, what failed, what was
  not evaluated and why, the verdict, and — if READY — the recommended next
  stage: **Delivery**. If NOT READY, the specific gaps to close, usually by
  returning to Development.
- Then stop. Verification never starts Delivery on its own.
