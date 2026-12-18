# P53 Implementation

Commit: `6bc5262` on `fix/p53-ci-security-test-isolation`.

| # | Change | File |
|---|---|---|
| 1 | Sibling scanner resolves to the same engines directory (`Path(__file__).resolve().parent / "final_security.py"`) | `skills/final/scripts/engines/security_proof.py` |
| 2 | Self-test injects a non-existent protected root; asserts deterministic `trust_class == "unprotected"` | same |
| 3 | Guard: the self-test fails if it ever classifies the real host protected root | same |
| 4 | Negative cases: scanner unavailable, execution failure, malformed/missing envelope, missing proof metadata | same |
| 5 | Cleanup failures are reported without masking the original error | same |
| 6 | Qualified integration test with explicit statuses (never a pass on skip) | `skills/final/scripts/engines/integration/security_proof_live.py` |
| 7 | CI split into deterministic / qualified integration / aggregate with explicit status semantics | `.github/workflows/ci.yml` |
| 8 | Contributor test instructions updated (deterministic loop + integration classification) | `CONTRIBUTING.md` |
| 9 | Manifest hashes canonical Git blob bytes; refuses dirty shipped trees | `scripts/build-delivery-manifest.py` |
| 10 | Manifest verification uses canonical bytes | `skills/final/scripts/release_evaluator.py`, `skills/final-delivery/scripts/delivery_stage.py`, `scripts/collect-release-evidence.py` |

## Production semantics

- Class 1 trust rules are unchanged (ownership, permissions, digests, interpreter, caller-inside-root).
- No bypass flag was added. `run_scan()`'s existing `protected_root` parameter is pre-existing and used only by tests/CLI; production callers pass nothing and get the real root.
- Scanner absence still yields `valid: false` with `scanner unavailable: fail closed`.
- The scanner path correction only makes the intended Class 0 diagnostic path work; it grants no trust (`trust_class` stays `unprotected`, `trusted` stays false).

## Verification of the changes

| Check | Result |
|---|---|
| `security_proof.py --self-test` | pass (with host-root guard) |
| `integration/security_proof_live.py` on this qualified host | `PASS`, Class 1, scanner from protected root, caller untrusted |
| `build-delivery-manifest.py --self-test` | pass (checkout-independent hashing; dirty tree refused) |
| `release_evaluator.py --self-test` | pass |
| `delivery_stage.py --self-test` | pass |
| Full deterministic suite | 40/40 pass |
| Release evidence collector | 16/16 checks pass |
