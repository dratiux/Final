# P54 Security Test Validation

## 1. Categories and actual results

| Category | Test | Result |
|---|---|---|
| Deterministic unit/self-test | `security_proof.py --self-test` (injected Class 0 fixture) | PASS: valid diagnostic proof, `trusted: false`, `trust_class: unprotected`, host root never consulted (guard) |
| Deterministic unit/self-test | `engines/tests/test_security_proof.py` (injected euid, temp installs) | PASS |
| Qualified integration | `engines/integration/security_proof_live.py` on this Class 1 host | PASS: `trust_class: protected`, scanner from `/usr/local/lib/final-trusted`, caller untrusted, bundle verifies |
| Security negative | scanner unavailable / exit 1 / malformed / missing envelope / missing proof field / T4 stale / tampered report / forged trust | PASS: every case returns an explicit untrusted or invalid result |
| End-to-end trust | integration scan → proof → verify | PASS |

## 2. No protected root in deterministic tests

The guard in `security_proof.self_test()` asserts the classified root is never `DEFAULT_PROTECTED_ROOT`. Removing the injected root makes the test fail by assertion, not silently pass.

## 3. No modification of real protected directories

The deterministic tests use temp directories only. The integration test is read-only over `/usr/local/lib/final-trusted` (it scans a temp target). No privileged write occurred.

## 4. Fixtures are never live evidence

The integration test is the only source of live protected evidence and reports its own status. Fixture runs are labelled Class 0 diagnostics.

## 5. Status semantics

`PASS` · `FAIL` · `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` · `NOT_APPLICABLE` · `BLOCKED` are implemented in the CI aggregate. A skipped mandatory integration yields `BLOCKED`, never a green workflow.

## 6. Fail-closed preservation

Scanner unavailability still yields `valid: false` with `scanner unavailable: fail closed`; no bypass flag was introduced; Class 0 never produces a trusted result.
