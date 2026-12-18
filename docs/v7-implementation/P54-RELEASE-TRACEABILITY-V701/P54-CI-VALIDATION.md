# P54 CI Validation

## 1. Workflow structure

`.github/workflows/ci.yml` parses as valid YAML with three jobs:

| Job | Purpose | Depends |
|---|---|---|
| `deterministic` | All unprivileged validation (16 steps incl. manifest tooling self-test) | — |
| `security-integration` | Qualified protected-installation test; `qualified` output | — |
| `aggregate` | Explicit status summary and failure enforcement | both |

Statuses: `PASS`, `FAIL`, `SKIPPED_ENVIRONMENT_NOT_QUALIFIED`, `NOT_APPLICABLE`, `BLOCKED`. A skipped integration blocks the workflow only when `FINAL_SECURITY_INTEGRATION_REQUIRED=true`.

## 2. Local execution of workflow-equivalent checks

| Workflow step | Local equivalent | Result |
|---|---|---|
| Skill integrity | `validate_skill_integrity.py` | PASS |
| Stage registry | `stage_registry.py --validate` | PASS |
| Self-tests loop | 41 deterministic scripts | PASS |
| Manifest tooling self-test | `build-delivery-manifest.py --self-test` | PASS |
| Host surfaces | `generate-host-surfaces.py --check` | PASS |
| Identity scan | `check-public-identity.py` | PASS |
| Link check | `check-doc-links.py` | PASS (65) |
| Version sync | `validate-version-sync.py` | PASS (7.0.1) |
| Release docs | `validate-release-docs.py` | PASS |
| Plugin tests | `node --test` | 14/14 PASS |
| Benchmark regression | `validate-regression.py` | PASS |
| Tiny-app pipeline | `--pipeline` | PASS |
| Candidate gate | `compare_eval_runs.py --gate candidate` | NO CANDIDATE (exit 0) |
| Spec drift | `validate-specs.py` | PASS |
| Qualified integration | `security_proof_live.py` (this host) | PASS |

## 3. Remote GitHub Actions run

**`NOT_RUN`.**

| Item | Value |
|---|---|
| Branch | `release/v7.0.1` |
| Candidate commit | `4a0890b` (plus evidence-report commits that do not change the subject) |
| Workflow | `.github/workflows/ci.yml` (`push` to `main`, or any `pull_request`) |
| Remaining authorization | Explicit authorization to push this maintenance branch (or to open a PR) so GitHub Actions executes |
| Why not run | No push authorization in this phase; no GitHub runner in this environment |

It is not claimed that GitHub Actions passed. A local equivalent run is not a remote CI result.
