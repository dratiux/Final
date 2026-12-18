# P51 Report — Complete Regression and Release Candidate Validation

**Status: PASS.**

## 1. Summary

- The complete evidence suite was executed twice: at the release commit `9cfcd81` and at current HEAD `452c461`. Both produced `status: complete`, 16/16 checks pass, identical controls and the same semantic evidence digest (`sha256:915e3dff…`).
- 40 deterministic self-test scripts pass, plugin 14/14, installer suite pass, drift drill 25/25, benchmarks and tiny-app pipeline pass, manifest 266/266 verified.
- No regression exists between the release commit and HEAD.

## 2. Not run

- Interactive OpenCode TUI session; Claude Code/Cursor/Codex/Gemini live sessions.
- Privileged TCB install/rollback.
These are recorded as NOT RUN, never as PASS.

## 3. Outputs

- `P51-FULL-REGRESSION-REPORT.md`
- `P51-RELEASE-MANIFEST-REPORT.md`
- this report
