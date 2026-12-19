# P75 regression remediation evidence

This directory records the actual execution evidence for the P75 security
gate integrity work. It is not a security certification and it does not claim
that other bypasses are impossible.

## Baseline

- Repository: `https://github.com/dratiux/Final`
- Baseline commit: `11088f6bf9dcb1b09dee69e94b695e8cf39f5d33` (`main`,
  `v0.1.0`)
- Working tree before changes: clean
- Environment: Linux, Python 3.14.10, Node 26.13.1, no interactive terminal

## Contents

| File | What it is |
|---|---|
| `repro.sh` | The reproduction harness. Runs the eight original procedures against a checkout. |
| `reproductions.json` | Captured command, stdout, stderr and exit code for every reproduction, before and after the corrections, plus the per-test regression results. |
| `regression-proof.md` | Per-test baseline/after exit codes for `skills/final/scripts/engines/tests/test_p75_regressions.py`. |

The regression tests themselves are committed at
`skills/final/scripts/engines/tests/test_p75_regressions.py` and run in CI.

To reproduce the before/after split:

```bash
git worktree add --detach /tmp/p75-baseline 11088f6bf9dcb1b09dee69e94b695e8cf39f5d33
cp skills/final/scripts/engines/tests/test_p75_regressions.py \
   /tmp/p75-baseline/skills/final/scripts/engines/tests/
cd /tmp/p75-baseline
python3 skills/final/scripts/engines/tests/test_p75_regressions.py \
   --self-test profile_exception_bypass
```

Every one of the nine defect tests fails on the baseline and passes on the
corrected branch. The tenth test is the independent negative test and is
blocked on both trees.

## Original reproductions (before -> after)

| # | Defect | Baseline observation | After the corrections |
|---|---|---|---|
| 1 | Profile and exception bypass | `CLI` + free text: `READY TO SHIP`, exit 0, `security_state: BYPASSED`. 5 of 12 profiles bypassed. | All 12 profiles exit 3. Free text is refused; an owner-authenticated A5 approval is required. `BYPASSED` can only yield `READY WITH WARNINGS`, exit 1. |
| 2 | Scanner observations not in the verdict | Credential in the tree + empty findings + exception: `READY TO SHIP`, exit 0. | The scan always runs; observations are merged as blockers. The empty-findings case exits 2 (blocker) or 3 without a valid scan. |
| 3 | Honest scan path blocked | Real scan produced a valid proof, but the verdict exited 3 with `INVALID_EVIDENCE`, while the free-text exception exited 0 as READY. | A valid untrusted proof now produces a `NOT READY` verdict (exit 2, `UNTRUSTED_EVIDENCE`) with the protected-installation remediation; the exception no longer bypasses it. |
| 4 | Gate evaluator disconnected | `verdict.py` did not reference `gate_evaluator.py`; criteria were `shadow_only: true`, `authority: none_shadow_only`. | The verdict includes `gate_evaluation`; Testing and Documentation warnings are recorded on an empty repository; authority is `advisory_non_blocking`; Security remains the only blocking gate. |
| 5 | Installer symlink corruption | From the repository root, links were a literal `....../skills/final` and did not resolve; `--verify` exited 1. | Links are `../../skills/final` and resolve; `--verify` exits 0. Idempotent, spaces in the root path covered. |
| 6 | `SECRET_KEY` not detected | `SECRET_KEY = "..."` produced zero observations; the tiny-app golden claimed zero observations for a committed credential. | `secret-key-assignment` is observed (redacted); environment lookups and unrelated constants are not matched; the tiny-app golden reflects one observation. |
| 7 | Benchmark encodes a bypass | Pipeline PASS with `security_state: BYPASSED`, `READY TO SHIP`, exit 0, score 100/A+. | Pipeline PASS with `security_state: FAIL`, `NOT READY`, exit 2, blocker `FC-SEC-001`, score 95/A+. No exception is passed. |
| 8 | Stale artifacts and unvalidated authentication | 9 benchmarks without code reported verdicts/health; a forged authentication block was accepted by `validate_approval`. | Dashboard entries are `quarantined-unverified` with null results, historical values are separated, and forged/incomplete authentication is rejected. |

## Limitations

- A root-owned protected installation exists at `/usr/local/lib/final-trusted`
  on the reproduction machine, but it predates the P75 trusted-computing-base
  additions. Until an administrator runs
  `sudo python3 scripts/install-trusted.py install --upgrade`, the installed
  copy classifies as unprotected. Privileged installation was not available in
  this session, so the trusted-PASS branch is covered by unit tests with
  injected ownership and by the qualified-environment CI job, not by a live
  trusted run here.
- No live owner approval was created: the session is non-interactive. The
  interactive approval contract is self-tested with injected terminal status
  and confirmation input. Genuine owner approval still requires a terminal.
- Owner authentication is a local interactive TTY gate, not a cryptographic
  identity proof. A process running as the same OS user could satisfy it.
- The nine legacy benchmarks contain no executable code and remain
  quarantined-unverified.
- Scanner detection is heuristic: zero observations is not proof of
  security.
