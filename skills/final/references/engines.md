# Final deterministic engines — inventory

Internal engine inventory for the Final product. Engines are owned by the
`final` skill (shared infrastructure) and invoked by the stages. They are not
user-facing products and are never presented as separate capabilities.

## Stage-facing

| Script | Purpose |
|---|---|
| `verdict.py` | Canonical verdict runner: validates the findings set, enforces Security Proof, applies the non-overridable Critical-security blocker |
| `health_score.py` | Health score computation with input/category normalization |
| `validate_findings.py` | Findings schema validation |
| `report_scaffold.py` | Timestamped certification report skeleton in the external output root |
| `artifact_policy.py` | Canonical artifact-output policy and output-root validation |
| `profile_resolution.py` | Certification profile catalog, evidence-based repository detection and resolver |
| `approval_auth.py` | Owner-approval evidence validation for `final.approval/1` records; checks shape and claimed OS user only (local TTY gate, not identity proof, not verdict authorization) |
| `envelope_writer.py` | B-7 envelope sidecar writer |
| `gate_evaluator.py` | Advisory (non-authoritative, non-blocking) Gate evaluation (`final.gate-criteria/1`) consumed by the verdict path |
| `security_proof.py` | Trusted Security execution proof invocation and verification |
| `final_security.py` | Read-only credential-pattern scanner with redacted observations |
| `final_verify.py` | Envelope replay verification |
| `final_review.py` | Deterministic change-set review |
| `harness.py` | Control evaluation and approval run records |
| `final_deploy.py` | Release preparation; deployment execution always refused |

## Shared release infrastructure

| Script | Purpose |
|---|---|
| `artifact_identity.py` | Canonical release artifact identity: hashing of committed Git blob content and the release subject digest (single authoritative implementation) |

## Internal validation

| Script | Purpose |
|---|---|
| `compare_eval_runs.py` | Evaluation comparator and ADR-004 candidate gate |
| `validate_skill_integrity.py` | Documentation integrity, reference, orphan and Unicode-hygiene validation |

## Tests

`test_approval_contract.py` · `test_artifact_policy.py` ·
`test_benchmark_pipeline.py` · `test_end_to_end_workflow.py` ·
`test_gate_evaluator.py` · `test_install_hosts.py` ·
`test_p75_regressions.py` · `test_p77_regressions.py` · `test_profile_resolution.py` ·
`test_security_blocker.py` · `test_security_proof.py`

Run every engine and test self-test from the repository root:

```bash
for s in skills/final/scripts/engines/*.py skills/final/scripts/engines/tests/*.py; do
  python3 "$s" --self-test
done
```

## Verification references

The engines resolve these documents relative to `skills/final/`:

- [`references/gates.md`](gates.md) — 13 quality gate checklists (consumed by `gate_evaluator.py`).
- [`references/security-gate.md`](security-gate.md) — Security Gate 2.0 checklist.
- [`references/report-format.md`](report-format.md) — report section registry (consumed by `report_scaffold.py`).
