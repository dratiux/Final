# Verification

Verification is the stage where claims meet proof. It answers one question
honestly: does the work do what it claimed, and what do we actually know?

Its output is a **verification report** — one file, Markdown by default,
saved where the project lives. The stage does not fix what it finds; that
is Development's job, when routed.

## What is checked

1. **The real tests first.** The project's own test suite, the tests the
   plan named, and the tests the tasks added. The real output of each run
   is captured. A runner that does not exist in this environment is
   recorded as not-evaluated with the reason — the report says
   "no pytest in this environment", not "tests pass".
2. **Deterministic tools where they apply.** This skill ships two
   standard-library Python 3 tools:
   - `semantic_map.py` — repository structure and dependencies
     (Python parsed with the stdlib `ast`).
   - `code_review.py` — a deterministic, diff-aware review of an explicit
     change set against bounded Python rules. It never executes repository
     code; a clean review means the configured rules found nothing in
     their documented coverage.
3. **Engineering review.** Read the changed code the way a cautious
   reviewer would: correctness, error handling, security (input
   validation, authorization enforced where it belongs, secrets not
   committed, known dangerous patterns), resource handling, and
   consistency with the rest of the codebase.
4. **Security basics explicitly.** Even where a full security review is
   out of scope: no credentials in the tree, no unvalidated external
   input crossing a trust boundary without handling, no obviously
   dangerous patterns (for example `eval` of untrusted input). A
   critical security blocker found here forces `NOT READY`; it is not an
   owner trade-off.
5. **The acceptance matrix.** One row per acceptance criterion from the
   requirements, each with pass / fail / not-evaluated and its evidence.
   Criteria the work never addressed are not-evaluated or fail, never
   silently dropped.

## The report

The report contains:

- **Checks** — each with an ID, a kind (test, security, review, replay,
  gate, or regression), the command or method, the result
  (pass / fail / not-evaluated), and evidence for every pass.
- **Findings** — every problem found, each with severity, location, and an
  owner. Failures that need rework are routed back to Development; accepted
  limitations go in the limitations list with the owner's sign-off.
- **The verdict** — one of four, stated plainly:
  - `READY TO SHIP`
  - `READY WITH WARNINGS` (shippable, with named, owner-accepted
    limitations)
  - `NOT READY` (material gaps or open criticals)
  - `NO PROJECT FOUND` (there was nothing to verify)

A `NOT READY` report is a complete, successful verification. The stage
fails only when it refuses to be honest.

## Structural check

If the environment has Python 3, a deterministic helper validates the
report's shape: check IDs and result vocabulary, evidence required for
every pass, verdict and exit-code consistency, a critical security
blocker forcing NOT READY, finding routes pointing at Development, and
acceptance-matrix completeness against the requirements baseline. It
checks the report's structure; it does not produce any of the results in
it.

`${CLAUDE_SKILL_DIR}` is the directory containing the installed
`final-verification` skill's `SKILL.md` (Claude Code sets it automatically;
outside Claude Code, set it to that absolute path). The script path never
depends on the current working directory.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/verification_stage.py" --validate report.json [--requirements baseline.json]
python3 "${CLAUDE_SKILL_DIR}/scripts/verification_stage.py" --self-test
```

Details of the code review and semantic map tools: [code-review.md](code-review.md), [semantic-map.md](semantic-map.md).
