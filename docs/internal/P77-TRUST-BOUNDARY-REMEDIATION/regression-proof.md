# P77 regression proof

Identical test file executed on the pre-remediation PR #17 head (`64885ed6bf907d0bc1f8f12ba5aa9787795be966`) and on the remediation branch.

| Test | Baseline exit | After exit | Baseline failure |
|---|---:|---:|---|
| `file_proof_never_trusted` | 1 | 0 | AssertionError: compute_verdict does not implement proof-origin authentication |
| `inconclusive_optional_profile_refused` | 1 | 0 | AssertionError: Optional-Security profile 'CLI' accepted without evidence |
| `malformed_findings_fail_closed` | 1 | 0 | AssertionError: ('[1]', 1, '', 'Traceback (most recent call last):\n  File "/tmp/opencode/p77-baseline/skills/final/scripts/engines/verdi... |
| `negative_attestation_without_proof` | 0 | 0 | test_p77_regressions self-test OK (1 test(s)) |
| `owner_authorization_unsupported` | 1 | 0 | AssertionError: ('--security-exception-approval', {'ok': False, 'verdict': None, 'exit_code': 3, 'error': 'approval has no security_excep... |
| `owner_policy_env_not_trusted` | 1 | 0 | AssertionError: [] |
| `proof_requires_target` | 1 | 0 | AssertionError: (2, '{\n  "verdict": "NOT READY",\n  "exit_code": 2,\n  "profile": "API",\n  "profile_in_catalog": true,\n  "profile_dete... |
| `relative_and_space_out_dirs` | 1 | 0 | AssertionError: ('relative-out', {'ok': False, 'verdict': None, 'exit_code': 3, 'error': "INVALID_EVIDENCE: scanner output unparseable: [... |

The final row is the independent negative test: it is blocked on both trees.
