# P55 Regression Results

Environment: local workstation and fresh worktree; Python 3.14.10; Node v26.13.1. Candidate `5f8382d`.

| # | Check | Result |
|---|---|---|
| 1 | Deterministic self-tests | **41/41 PASS** |
| 2 | Security negative tests | PASS (`security_proof` self-test: missing/failed/malformed scanner, missing metadata, T4 stale, tampered proof, forged trust) |
| 3 | Qualified integration | **PASS** on this Class 1 host (scanner from protected root, caller untrusted) |
| 4 | Plugin tests | 14/14 PASS |
| 5 | Stage registry | PASS (8 stages) |
| 6 | Stage contracts | PASS (spec drift) |
| 7 | Project State | PASS |
| 8 | Governance | PASS |
| 9 | Approval engine | PASS (includes binding/adversarial cases) |
| 10 | Host adapter validation | PASS (installer suite) |
| 11 | Public identity scan | PASS (0 hits) |
| 12 | Documentation links | PASS (65) |
| 13 | Version synchronization | PASS (7.0.1) |
| 14 | Benchmark regression | PASS |
| 15 | Tiny-app pipeline | PASS |
| 16 | Specification drift | PASS (+ 25/25 drill) |
| 17 | Release evaluator tests | PASS |
| 18 | Manifest reproducibility | PASS (LF worktree = CRLF clone = repeated runs; 269 artifacts, `9a3bc8df…`) |
| 19 | Historical v7.0.0 reconciliation | PASS (canonical `d06c61d5…` recomputed; tag/release intact) |
| 20 | Git integrity | PASS (`v7.0.0`→`9cfcd81`, `v6.2.1`→`2d234ac`, no tag at HEAD, no rewrite) |
| 21 | GitHub Actions verification | **NOT_RUN** (no push authorization) |
| 22 | Release notes validation | PASS (Final identity, 7.0.1, no fabricated date, no unsupported claim, v7.0.0 notes untouched) |

## Repeated determinism runs

- Release evidence at `5f8382d`: two runs, identical semantic digest `sha256:ec168473…` and identical controls digest.
- Manifest at `5f8382d`: LF worktree, CRLF clone and repeated builds all `sha256:9a3bc8df…`.

No unexplained difference. No failure or skip is omitted: the only unexecuted item is the hosted GitHub Actions run.
