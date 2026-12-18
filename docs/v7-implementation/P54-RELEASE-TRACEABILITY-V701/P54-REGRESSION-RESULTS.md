# P54 Regression Results

Environment: local workstation, Python 3.14.10, Node v26.13.1. Branch `release/v7.0.1`, candidate `4a0890b`.

| # | Group | Command | Exit | Result |
|---|---|---|---|---|
| 1 | Deterministic self-tests | loop over stage/engine/engine-test scripts | 0 | **41/41 PASS** |
| 2 | Unit tests | included above | 0 | PASS |
| 3 | Security negative tests | `security_proof.py --self-test`, `test_security_proof.py --self-test` | 0 | PASS |
| 4 | Qualified integration | `engines/integration/security_proof_live.py` | 0 | **PASS** (Class 1 host) |
| 5 | Plugin regression | `node --test plugin/final.test.mjs` | 0 | 14/14 PASS |
| 6 | Stage registry | `stage_registry.py --validate` | 0 | 8 stages |
| 7 | Stage contracts | `validate-specs.py` | 0 | PASS (D-β rev-11) |
| 8 | Project State | `project_state.py --self-test` | 0 | PASS |
| 9 | Governance/approval | `governance.py --self-test` | 0 | PASS |
| 10 | Host adapters | `test_install_hosts.py --self-test` | 0 | PASS |
| 11 | Public identity | `check-public-identity.py` | 0 | 0 hits |
| 12 | Documentation links | `check-doc-links.py` | 0 | 65 checked |
| 13 | Version sync | `validate-version-sync.py` | 0 | 7.0.1 (11/11) |
| 14 | Benchmark regression | `validate-regression.py` | 0 | PASS |
| 15 | Tiny-app pipeline | `validate-regression.py --pipeline` | 0 | PASS |
| 16 | Spec drift | `validate-specs.py` and `--fail-drill` | 0 | PASS, 25/25 |
| 17 | Release evaluator | `release_evaluator.py --self-test` + end-to-end | 0 | PASS; `READY_FOR_OWNER_APPROVAL` |
| 18 | Manifest reproducibility | repeated `build-delivery-manifest.py` | 0 | identical 269-artifact set and digest |
| 19 | Historical reconciliation | worktree at `9cfcd81` + byte comparison | 0 | 266 paths, 2 line-ending-only entries, `d06c61d5…` |
| 20 | Git integrity | tag/ancestry checks | 0 | PASS (see below) |

## Repeated-run determinism

Two independent evidence collections at `4a0890b` produced:

```
evidence digests: sha256:5b30ecc8c3327174ba1015ebca8a0ea67b0a0ef6fc8c1c807ce17b087283bb11 (both)
controls digests: sha256:0b160ae6… (both)
checks: 16/16 pass (both)
```

No unexplained difference.

## Git integrity

- `v7.0.0` → `9cfcd81…`; `v6.2.1` → `2d234ac…` (local and remote).
- No tag at HEAD; no history rewrite; branch not pushed.

## Not run

| Item | Reason |
|---|---|
| GitHub Actions on the corrected branch | No push authorization; no runner here (`NOT_RUN`) |
| Protected-installation privileged reinstall | Administrator action, not executed |
| v7.0.1 publication | No owner approval / publication authorization |
