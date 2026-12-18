# P53 Security Test Architecture

## A. Deterministic unit and self-tests

Location: `skills/final/scripts/engines/*.py`, `engines/tests/*.py`, `skills/final-*/scripts/*.py`, `skills/final/scripts/*.py`.

Guarantees: no root, no writes to `/usr/local`, no dependency on the host installation, temp fixtures, reproducible, covers valid and invalid trust states. `security_proof.self_test()` now injects a non-existent protected root and contains a guard that fails if the real host root is ever classified.

## B. Protected installation integration tests

Location: `skills/final/scripts/engines/integration/security_proof_live.py`.

Validates the real protected root: existence, classification, component/interpreter digests, scanner resolution from the protected root, proof generation and verification, caller-trust separation. Statuses: `PASS` (0), `FAIL` (1), `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` (2). A skip is never a pass.

## C. Security negative tests

In `security_proof.self_test()` and `engines/tests/test_security_proof.py`:

| Negative case | Source |
|---|---|
| Protected root missing | classify + injected fixture |
| Incorrect ownership / permissions | `test_security_proof.py` (injected euid/modes) |
| Missing trusted component | `test_security_proof.py` |
| Component digest mismatch | `test_security_proof.py` |
| Interpreter mismatch | `test_security_proof.py` |
| Scanner unavailable | `security_proof.self_test()` (patched discovery) |
| Scanner execution failure | `security_proof.self_test()` (fake scanner exit 1) |
| Malformed scanner output | `security_proof.self_test()` (non-JSON / missing envelope) |
| Missing proof metadata | `security_proof.self_test()` |
| Stale proof (T4) | `security_proof.self_test()` |
| Modified proof / report digest | `security_proof.self_test()` |
| Forged trust escalation | `security_proof.self_test()` |

Every case asserts an explicit untrusted/invalid result, never a trust result.

## D. End-to-end trust verification

The integration test exercises scan → proof → verify on the real installation, and asserts that a repository-resident caller does not inherit Class 1 (`verifier component outside protected root`). Real protected evidence, fixture evidence and mocked dependencies are kept distinct in the reports.

## Exit/status semantics

| Status | Meaning |
|---|---|
| PASS | Executed and succeeded |
| FAIL | Executed and failed |
| SKIPPED_ENVIRONMENT_NOT_QUALIFIED | Environment lacks the prerequisite; never counted as pass |
| NOT_APPLICABLE | Not relevant to this event |
| BLOCKED | Required but unavailable; aggregate fails when required |

## Classification of existing suites

All engine and stage self-tests are category A. `test_security_proof.py` is A (it injects euid and temp installs; it does not read the real protected root). The new `integration/security_proof_live.py` is B/D. No category A test remains dependent on a privileged host.
