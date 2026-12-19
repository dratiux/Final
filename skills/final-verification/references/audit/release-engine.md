# FinalCode Release Engine

## Execution Metadata

| Field | Value |
|-------|-------|
| Purpose | Defines release blocking logic and deployment context evaluation |
| Execution Stage | DECISION, CERTIFICATION |
| Loaded By | Decision Engine, Certification Engine |
| Dependencies | Finding Classification |
| Outputs | Release impact classification (Release Blocker / Conditional Blocker / Engineering Recommendation / Informational) |
| Consumers | Decision Engine, Report Engine, Certification Engine |
| Applies To | All audits |

## Reference Contract

### Inputs

| Input | Type | Required | Source |
|-------|------|----------|--------|
| findings | array | Yes | Decision Engine |
| deploymentContext | object | No | User configuration |
| policy | object | Yes | Policy Engine |

### Outputs

| Output | Type | Description |
|--------|------|-------------|
| releaseClassification | string | Release Blocker / Conditional Blocker / Engineering Recommendation / Informational |
| blockingCondition | string | Condition under which finding blocks release |
| releaseDecision | string | READY TO SHIP / READY WITH WARNINGS / NOT READY |
| exitCode | number | 0 / 1 / 2 / 3 |

### Preconditions

- Findings must be classified and severity-calibrated
- Policy must be loaded
- Deployment context may be provided (optional)

### Postconditions

- Every finding has exactly one release classification
- Blocking conditions are explicitly documented
- Release decision is justified

### Required Evidence

| Evidence | Purpose |
|----------|---------|
| Finding severity | Determine if finding can block |
| Finding classification | Determine release impact |
| Policy blocking rules | Determine blocking behavior |
| Deployment context | Evaluate conditional blockers |

### Generated Decisions

| Decision | Rule |
|----------|------|
| Release classification | Severity + classification + policy |
| Blocking condition | Conditional blocker rules |
| Release decision | Aggregated blocking status |
| Exit code | Release decision mapping |

### Possible Outcomes

| Outcome | Condition |
|---------|-----------|
| READY TO SHIP | No blocking findings, all gates pass |
| READY WITH WARNINGS | No critical blockers, some warnings |
| NOT READY | Critical findings blocking certification |
| NO PROJECT FOUND | No valid project detected |

The Release Engine determines whether a repository is ready for production deployment. It classifies findings by release impact, evaluates deployment context, and produces a justified release decision.

## Release Blocker Engine

The Release Blocker Engine replaces static blocking behavior with rule-based classification.

### Finding Classification

Every finding is classified into exactly one of four release-impact categories:

| Classification | Meaning | Blocks Release? |
|---|---|---|
| Release Blocker | Issue that must be resolved before any production deployment | Always |
| Conditional Blocker | Issue that blocks release only under specific deployment conditions | Only when the blocking condition applies |
| Engineering Recommendation | Improvement that increases quality but must never block release | Never |
| Informational | Observation that does not constitute a defect or improvement | Never |

### Classification Rules

A finding may only become a Release Blocker when **explicit blocking rules are satisfied**:

1. **Finding severity** — Critical severity is a prerequisite for Release Blocker; High severity may become Conditional Blocker
2. **Deployment context** — the current deployment target determines whether a Conditional Blocker actually blocks
3. **Blocking condition documentation** — the report must state the exact condition under which a Conditional Blocker becomes a Release Blocker

### Deployment Context Evaluation

The Release Blocker Engine evaluates deployment context:

| Deployment Target | Typical Impact |
|---|---|
| Single instance | Low — most issues are non-blocking |
| Development | Low — issues are expected |
| Preview | Low — issues are expected |
| Small production | Medium — Critical issues block |
| Multi-instance | High — scaling issues become blockers |
| Horizontal scaling | High — concurrency issues become blockers |
| Distributed Workers | High — consistency issues become blockers |
| Public API under heavy load | High — performance issues become blockers |

### Example — Distributed Rate Limiter

| Deployment Target | Classification |
|---|---|
| Single instance, development, preview, small production | Engineering Recommendation |
| Multi-instance, horizontal scaling, distributed Cloudflare Workers, public API under heavy load | Conditional Blocker |

### Blocking Condition Documentation

When a Conditional Blocker is identified, the report must state:

```
Blocking Conditions:
  FC-PERF-001 — blocks when: multi-instance deployment, horizontal scaling,
                distributed Cloudflare Workers, or public API under heavy load
```

**Rule:** Never block a release unless the blocking condition is explicitly documented in the report.

## Release Decision

### Decision Logic

The Release Decision is derived from:

1. **Quality Gate Status** — all mandatory gates must pass for READY TO SHIP
2. **Release Blockers** — any Release Blocker forces NOT READY
3. **Conditional Blockers** — evaluate against current deployment target
4. **Engineering Recommendations** — never block, but noted in report

### Decision Matrix

| Gates Pass | Release Blockers | Conditional Blockers (applicable) | Decision |
|------------|------------------|-----------------------------------|----------|
| All 13 | 0 | 0 | READY TO SHIP |
| All 13 | 0 | 1+ (not applicable) | READY TO SHIP |
| All 13 | 0 | 1+ (applicable) | READY WITH WARNINGS |
| All 13 | 1+ | any | NOT READY |
| Any fail | any | any | NOT READY |

### Non-Overridable Final-Layer Rule (Critical Security)

After the matrix above, the canonical finalization path runs — it is the only authorized source of the final verdict and exit code, and the Release Decision Summary must cite its output (blocker IDs included):

1. **Validate** the complete findings set (`scripts/validate_findings.py` schema, enforced inside `verdict.py`): missing/empty/malformed records, unknown severity/status/classification, duplicate IDs, wrong types, or malformed override data fail closed with exit 3 — never READY.
2. **Classification integrity:** security signals are the `FC-SEC-` ID prefix, `Security Vulnerability` classification, and Security category/gate. A Critical finding whose signals contradict each other (e.g. `FC-SEC-` ID with Performance category) or which lacks usable security metadata is an integrity failure (exit 3), never silently passed as non-security and never silently relabeled. Consistent non-security Critical findings follow the matrix above.
3. **Security Gate attestation:** a READY verdict requires evidence the Security Gate executed — `{"gates": [{"name": "security", "result": "pass"|"fail", "evidence": "…"}]}` or `{"gates_executed": ["security", …]}`. Missing, skipped, malformed, or contradictory attestation (e.g. `result: "fail"` with a READY proposal) fails closed. Profiles marking Security optional (Library, CLI, Open Source, Internal Tool, Experimental) additionally require an explicit `security_exception` string in the attestation, which is recorded as a limitation in the verdict output; it is never honored for mandatory-Security profiles. **Trust boundary:** attestation proves execution was declared; it does not prove findings were complete — completeness still depends on the audit actually running the gate.
4. **Non-overridable blocker:** any **Confirmed + Critical + Security** finding (metadata-consistent) forces **NOT READY (exit 2)**, named in the Release Decision Summary, regardless of profile, overrides, OVERRIDES.md, or policy settings. Override attempts are recorded as ignored.
5. **Override integrity:** findings must preserve pre-override values as `original_severity` / `original_classification` when an upstream override was applied; the final layer enforces blockers against those preserved originals and records detected downgrades. **Trust boundary:** if originals were discarded before assembly and no override record is supplied, the final layer cannot detect the downgrade — preserve originals, do not discard them. The only legitimate removal of a candidate is evidence-based reclassification before finalization (e.g. credential proven fake/revoked/unreachable), recorded in the finding.
6. Unconfirmed Critical candidates (Needs Verification / Not Verified) never block and are never silently confirmed.

**Shadow Gate evaluation (non-authoritative):** `scripts/gate_evaluator.py` may additionally evaluate the same findings against `rules/gate-criteria.json`, embedding a `final.gate-evaluation/1` advisory artifact in the verdict output. It is descriptive only: it must never be cited as the verdict, never changes READY/NOT READY, exit codes, or Security PASS/UNTRUSTED_EVIDENCE semantics, and its FAIL/WARN outcomes do not block. The Confirmed Critical Security rule above remains the only blocking Gate rule unless the owner separately approves a policy change (contract `specs/final/gate-criteria/1.gate-criteria.md`).

**Invocation limitation (precise):** the Skill's prose pipeline cannot technically force an agent to invoke `scripts/verdict.py`; enforcement exists only when the canonical runner is executed on the assembled findings. SKILL.md Phase 5 makes that invocation mandatory and its JSON the verdict of record, but a harness that skips Phase 5 receives no machine-generated verdict at all — there is no alternate sanctioned path.

### Release Decision Summary Format

```
RELEASE DECISION SUMMARY
-------------------------------------------------
Release Decision:  READY TO SHIP | READY WITH WARNINGS | NOT READY

Why:
  <exact reason — which gates pass/fail, which blockers exist, which conditions apply>

What Remains:
  <FC-ID>  <one-line description> (<classification> — <blocking status>)
  ...

Estimated Work Remaining:
  To reach READY TO SHIP (unconditional):  <time estimate>
    - <FC-ID>: <effort> (<what needs to be done>)
    ...
  Current deployment target: <whether READY TO SHIP is achievable without resolving Conditional Blockers>
```

## Release Traceability

Every release decision must be traceable:

```
READY WITH WARNINGS

Generated from:
  13/13 Gates Passed
  0 Release Blockers
  2 Conditional Blockers
  9 Engineering Recommendations
  31 Informational Findings
```

The user should always understand exactly why the certification was produced.

## Exit Code Convention

| Exit Code | Meaning |
|---|---|
| 0 | READY TO SHIP — all mandatory gates PASS |
| 1 | READY WITH WARNINGS — no Critical/High blockers, but Medium/Low or Needs Verification findings remain |
| 2 | NOT READY — one or more mandatory gates FAIL, or unresolved Critical/High findings |
| 3 | NO PROJECT FOUND — Phase 0 could not locate a repository |

**Rule:** Never certify READY TO SHIP unless every mandatory Quality Gate has passed.

## Integration with Other Engines

The Release Engine consumes:

- **Decision Engine** (see `decision-engine.md`) — for finding classification and severity
- **Health Score** (see `health-score.md`) — for policy target comparison
- **Confidence Model** (see `confidence-model.md`) — for Overall Reliability

The Release Engine produces:

- Release Blocker Summary (report section)
- Release Decision Summary (report section)
- Certification status and exit code
- Priority Matrix priorities (P0 for Release Blockers)
