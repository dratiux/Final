# P75 regression proof

Baseline commit: `11088f6bf9dcb1b09dee69e94b695e8cf39f5d33`.
Each test below is run unchanged on the baseline worktree and on the
corrected branch. Full outputs are in `reproductions.json`.

| Test | Baseline exit | After exit | Baseline failure |
|---|---:|---:|---|
| `benchmark_artifacts_honest` | 1 | 0 | AssertionError: ('react-small', {'status': 'unchanged', 'previousVerdict': 'READY TO SHIP', 'currentVerdict': 'READY ... |
| `benchmark_not_bypass` | 1 | 0 | AssertionError: {'scanner': {'files_scanned': 3, 'observations': [], 'pattern_set_digest': '4d4c95e7726854068b98912c4... |
| `gate_evaluator_wired` | 1 | 0 | AssertionError: {'ok': False, 'verdict': None, 'exit_code': 3, 'error': 'INVALID_EVIDENCE: untrusted security proof: ... |
| `honest_scan_path` | 1 | 0 | AssertionError: (3, {'ok': False, 'verdict': None, 'exit_code': 3, 'error': 'INVALID_EVIDENCE: untrusted security pro... |
| `installer_repo_root` | 1 | 0 | AssertionError: (PosixPath('/tmp/p75_d5_impo5447/final repo copy/.opencode/skills/final'), '....../skills/final') |
| `negative_self_declared_protected_proof` | 0 | 0 | test_p75_regressions self-test OK (1 test(s)) |
| `owner_authentication_validated` | 1 | 0 | AssertionError: forged authentication block was accepted |
| `profile_exception_bypass` | 1 | 0 | AssertionError: ('Library', 0, {'verdict': 'READY TO SHIP', 'exit_code': 0, 'profile': 'Library', 'profile_in_catalog... |
| `scanner_observations_reach_verdict` | 1 | 0 | AssertionError: (3, {'ok': False, 'verdict': None, 'exit_code': 3, 'error': 'INVALID_EVIDENCE: untrusted security pro... |
| `secret_key_detection` | 1 | 0 | AssertionError: [] |

## Independent negative test

Attack: edit a genuine proof's `trust_class` to `protected` and present
it as trusted proof. This targets live installation re-classification in
`security_proof.verify_bundle`, not any of the eight direct fixes.

- Baseline exit: 0 (blocked)
- After exit: 0 (blocked)
- Recorded outcome: the forged claim is rejected and no READY verdict is
  produced. This does not prove other bypasses are impossible.
