# P53 Root Cause Analysis

## Root cause 1 — privileged host dependency in a deterministic unit test (CONFIRMED)

`security_proof.self_test()` called `run_scan(repo, out)` without an injected protected root. `resolve_scanner()` therefore classified `/usr/local/lib/final-trusted`. On a developer machine with a Class 1 installation the scan succeeded; on a clean runner it did not, and the assertion failed. A deterministic self-test must not require a privileged installation.

## Root cause 2 — stale sibling-scanner path after the v7 migration (CONFIRMED)

`_sibling_scanner()` returned `Path(__file__).resolve().parents[2] / "finalsecurity" / "scripts" / "final_security.py"`.

In the v7 layout the file is `skills/final/scripts/engines/security_proof.py`, so `parents[2]` is `skills/final`, resolving to the non-existent `skills/final/finalsecurity/scripts/final_security.py`. In the pre-migration layout (`skills/finalcode/scripts/…`) it resolved correctly to `skills/finalsecurity/…`. The P40 migration moved the scanner but not this path. Consequence: in any Class 0 environment the diagnostic scanner was reported unavailable, so a security proof could never be produced without the protected installation.

## Root cause 3 — release manifest hashed checkout bytes, not published bytes (CONFIRMED during P53 release-integrity verification)

`build-delivery-manifest.py` hashed working-tree files. `LICENSE` and `assets/finalcode-logo.svg` exist in this checkout with CRLF while their committed blobs are LF (`.gitattributes: * text=auto`), so the recorded v7.0.0 subject `e69464e7…` is not reproducible from a fresh checkout of `v7.0.0` (canonical value: `d06c61d5…`). The published tag, commit and artifacts are intact; the recorded digest is a traceability defect in the release tooling. Corrected by hashing Git blob content and refusing dirty shipped trees.

## What is NOT a root cause

- The protected-installation classification logic itself: its rules (ownership, permissions, digests, interpreter) behaved correctly.
- The production fail-closed behavior: it correctly refused to claim trust without a scanner.
- The scanner's detection logic: not involved.

## Security impact

No trust bypass was possible: the defect made the Class 0 diagnostic path unavailable and made a test environment-dependent. It never produced a trusted result in an untrusted environment. The correction restores the intended Class 0 diagnostic capability and keeps Class 1 semantics unchanged.

## Why the earlier evidence missed it

Every earlier run happened on this machine, where the protected installation exists. The CI environment difference was the only place the assumption surfaced.
