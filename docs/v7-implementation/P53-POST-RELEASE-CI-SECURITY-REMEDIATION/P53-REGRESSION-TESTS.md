# P53 Regression Tests

| Scenario | Test | Result |
|---|---|---|
| Clean CI runner with no protected root | `security_proof.self_test()` injects a non-existent root; a guard asserts the real host root is never classified | PASS: deterministic Class 0 bundle; integration is not falsely reported as passed |
| Valid isolated fixture | Same self-test: temp protected-root fixture, proof generated and verified | PASS |
| Real protected installation | `engines/integration/security_proof_live.py` on this Class 1 host | PASS: Class 1, scanner from the protected root, caller untrusted, bundle verifies |
| Missing protected root | `classify_installation` cases + injected fixture | PASS: unprotected / fail closed |
| Incorrect permissions | `test_security_proof.py` (injected modes) | PASS: unprotected |
| Missing component | `test_security_proof.py` | PASS: unprotected |
| Component digest mismatch | `test_security_proof.py` | PASS: unprotected |
| Interpreter mismatch | `test_security_proof.py` | PASS: unprotected |
| Missing scanner | `security_proof.self_test()` patched discovery | PASS: `valid: false`, `scanner unavailable`, `trusted: false` |
| Scanner execution failure | fake scanner exit 1 | PASS: `valid: false`, `invocation failed`, `trusted: false` |
| Malformed scanner output | fake scanner non-JSON and `{}` | PASS: `valid: false`, `unparseable` |
| Missing proof metadata | proof with a removed field | PASS: `proof missing field` |
| Stale proof | target modified after scan (T4) | PASS: rejected |
| Modified proof | report digest tampered | PASS: rejected |
| Cleanup failure | `finally` catches `OSError` and reports to stderr | IMPLEMENTED: cannot replace the original test exception |
| CRLF checkout cannot change the published manifest | `build-delivery-manifest.py --self-test` | PASS: canonical blob hash unchanged |
| Dirty shipped tree | same self-test | PASS: build refused |

## Notes

- The "clean CI runner" case is proven by injection plus the guard, not by removing the real installation (which would be destructive and unauthorized).
- The integration case was actually executed here because this machine is qualified. On a hosted runner it reports `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`.
