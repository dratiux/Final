# P53 Validation Results

Environment: local workstation, Python 3.14.10, Node v26.13.1. Branch `fix/p53-ci-security-test-isolation` at `6bc5262`.

| # | Check | Exact command | Result |
|---|---|---|---|
| 1 | Deterministic self-tests | `for s in skills/final-*/scripts/*.py skills/final/scripts/*.py skills/final/scripts/engines/*.py skills/final/scripts/engines/tests/*.py; do python3 "$s" --self-test; done` | **40/40 PASS** |
| 2 | Unit tests | included above | PASS |
| 3 | Security negative tests | `security_proof.py --self-test`, `test_security_proof.py --self-test` | PASS |
| 4 | Protected integration | `python3 skills/final/scripts/engines/integration/security_proof_live.py` | **PASS** (qualified host, Class 1) |
| 5 | Plugin regression | `(cd plugin && node --test final.test.mjs)` | 14/14 PASS |
| 6 | Stage registry | `stage_registry.py --validate` | PASS (8 stages) |
| 7 | Stage contracts | `validate-specs.py` | PASS (D-β rev-11) |
| 8 | Project State | `project_state.py --self-test` | PASS |
| 9 | Governance/approval | `governance.py --self-test` | PASS |
| 10 | Host adapters | `test_install_hosts.py --self-test` | PASS |
| 11 | Public identity | `check-public-identity.py` | PASS (0 hits) |
| 12 | Documentation links | `check-doc-links.py` | PASS (63) |
| 13 | Version sync | `validate-version-sync.py` | PASS (7.0.0) |
| 14 | Benchmark regression | `validate-regression.py` | PASS |
| 15 | Tiny-app pipeline | `validate-regression.py --pipeline` | PASS |
| 16 | Spec drift | `validate-specs.py` (+ `--fail-drill`) | PASS, 25/25 |
| 17 | Release evaluator | `release_evaluator.py --self-test` and end-to-end | PASS; decision `READY_FOR_OWNER_APPROVAL` |
| 18 | Git integrity | tag/ancestry checks | PASS (see below) |
| 19 | Release evidence collector at `6bc5262` | `collect-release-evidence.py` | `status: complete`, **16/16 checks pass** |

## Git integrity

- `v7.0.0` still peels to `9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`.
- `v6.2.1` still peels to `2d234ac…`.
- No tag was created, moved or deleted; no history rewritten; branch is local only.

## Published release integrity (independent re-verification)

- GitHub Release `v7.0.0` exists, published, not prerelease, `Latest`, body unchanged.
- Manifest rebuilt from a clean worktree at the release commit: **266 artifacts**.
- **Recorded subject `sha256:e69464e7…` does NOT reproduce**; the canonical value is `sha256:d06c61d5…` because the recorded one was computed from a CRLF working tree. The published tag/artifacts are intact; this is a recorded-digest traceability defect, corrected in the tooling. It cannot be corrected in the immutable release.

## Not run

| Item | Reason |
|---|---|
| GitHub Actions workflow on the corrected branch | No push authorization in P53; no GitHub runner in this environment. `WORKFLOW: NOT RUN` |
| Corrective patch release | Requires new owner approvals and publication authorization |
