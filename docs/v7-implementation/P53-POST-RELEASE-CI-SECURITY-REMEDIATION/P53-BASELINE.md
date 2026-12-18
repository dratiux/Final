# P53 Baseline

**Entry state (verified, not assumed):**

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `dc0abab` (publication report, local only) |
| `origin/main` | `0d54bbaafb92b3b656c386545ef2f0e0fef4fb85` |
| Working tree | clean |
| Published tag `v7.0.0` | annotated `13e9c28…` → **`9cfcd8143585d8c0c8e4e7ff40c7138f399b59cb`** |
| Published tag `v6.2.1` | `4f44d86…` → `2d234acbc83d4a6a7df2f608105b23c6f66e2bb2` |
| GitHub Release `v7.0.0` | published, `Latest`, `Final v7.0.0`, `2026-12-18T21:11:39Z` |
| GitHub Release `v6.2.1` | unchanged, `2026-12-18T17:04:37Z` |
| Recorded release subject | `sha256:e69464e750737ad575c657e52a3dcf40c7296aa3a8e6372f468f227d80688df1` |
| Toolchain | Python 3.14.10, Node v26.13.1, OpenCode v2.5.1 |

The published release is immutable and was not modified.

## Maintenance branch

`fix/p53-ci-security-test-isolation`, created from `main` at `dc0abab`. Implementation commit: `6bc5262`.

## Confirmed pre-existing facts

- A protected Class 1 installation exists at `/usr/local/lib/final-trusted` on this machine, which is why the defective unit test passed locally.
- The GitHub Actions failure occurred on a hosted runner without that installation.
