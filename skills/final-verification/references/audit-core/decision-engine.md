# FinalCode Decision Engine

## Execution Metadata

| Field | Value |
|-------|-------|
| Purpose | Defines how findings are classified, severity-calibrated, and release-impact-assessed |
| Execution Stage | DECISION |
| Loaded By | Certification Engine |
| Dependencies | Rule Registry, Policy Engine |
| Outputs | Classified findings with severity, release impact, and priority |
| Consumers | Report Engine, Health Score Engine, Certification Engine |
| Applies To | All audits |

The Decision Engine is the core reasoning system that transforms raw repository observations into actionable engineering decisions. Every finding passes through a formal pipeline that ensures consistency, traceability, and explainability.

## Decision Pipeline

Every finding must pass through the following pipeline in order:

```
Repository Intelligence (v3.2.0)
       ↓
Repository Profile (v3.2.0)
       ↓
1. Evidence Collection
       ↓
2. Rule Matching
       ↓
3. Context Collection (v3.0.0)
       ↓
4. False Positive Check (v3.0.0)
       ↓
5. Risk Analysis
       ↓
6. Classification
       ↓
7. Severity Calibration
       ↓
8. Finding Correlation (v3.2.0)
       ↓
9. Engineering Trade-off Analysis (v3.2.0)
       ↓
10. Release Impact Assessment
       ↓
11. Confidence Evaluation (v3.2.0)
       ↓
12. Business Impact (v3.2.0)
       ↓
13. Engineering Impact (v3.2.0)
       ↓
14. Certification Decision
       ↓
15. Execution Planning (v3.2.0)
       ↓
16. Report Generation
```

### Pipeline Stages

#### 1. Evidence Collection

Gather objective evidence from the repository:

- File paths and line numbers
- Build output (pass/fail, warnings)
- Type-check results (errors, warnings)
- Lint results (violations, categories)
- Test results (pass/fail, coverage)
- Dependency analysis (versions, vulnerabilities)
- Runtime observations (if available)
- Static analysis output

**Rule:** Never proceed without evidence. If evidence is insufficient, classify as "Needs Verification" and stop.

#### 2. Rule Matching

Match evidence against applicable rules:

- Quality Gate criteria (13 gates)
- Security Gate 2.0 checklist (14 categories)
- Configuration policy (if present)
- Plugin rules (if active)
- Project profile requirements

**Rule:** Each finding must match at least one rule. If no rule matches, the observation is not a finding.

#### 3. Context Collection (v3.0.0)

Collect context for context-aware analysis:

- Load applicable framework knowledge from Knowledge Base
- Identify project type (library, application, monorepo)
- Identify environment (browser, server, edge, hybrid)
- Identify build system and configuration
- Identify testing strategy

**Context Factors:**

| Factor | Impact on Analysis |
|--------|-------------------|
| Framework version | May affect pattern validity |
| Project type | Affects expected patterns |
| Environment | Affects security/performance expectations |
| Build system | Affects configuration expectations |
| Testing strategy | Affects coverage expectations |

**Rule:** Context collection must occur before false positive check. Context informs interpretation of findings.

#### 4. False Positive Check (v3.0.0)

Check findings against known false positive patterns:

- Match against known legitimate patterns from Knowledge Base
- Evaluate evidence quality and completeness
- Check for alternative explanations
- Adjust confidence based on findings

**False Positive Categories:**

| Category | Description | Action |
|----------|-------------|--------|
| Known Legitimate | Recognized legitimate pattern | Filter as false positive |
| Context Dependent | Valid in certain contexts | Flag for manual review |
| Framework Specific | Valid in specific framework | Adjust confidence |
| Evidence Dependent | Requires specific evidence | Evaluate evidence quality |

**Confidence Adjustment Rules:**

| Condition | Adjustment |
|-----------|-----------|
| Known legitimate pattern | -10% to -20% |
| Context-dependent pattern | -5% to -10% |
| Weak evidence | -10% to -15% |
| Single source | -5% to -10% |
| Strong evidence | +0% to +5% |
| Multiple sources | +0% to +5% |

**Rule:** False positive check must occur before risk analysis. Findings with confidence below 30% are filtered as false positives. Findings with confidence between 30% and 50% are flagged for manual review.

#### 5. Risk Analysis

Evaluate the engineering risk:

- **Impact Scope:** How much of the system is affected?
- **Probability:** How likely is this to cause a problem?
- **Reversibility:** Can this be easily fixed later?
- **Dependency Risk:** Does this affect other components?
- **User Impact:** Does this affect end users?

**Risk Level Calculation:**

| Impact | Probability | Risk Level |
|--------|-------------|------------|
| High | High | Critical |
| High | Medium | High |
| High | Low | Medium |
| Medium | High | High |
| Medium | Medium | Medium |
| Medium | Low | Low |
| Low | High | Medium |
| Low | Medium | Low |
| Low | Low | Informational |

#### 6. Classification

Classify the finding into exactly one category:

| Classification | Meaning | Affects Certification |
|---|---|---|
| Confirmed Defect | Objective engineering issue supported by evidence | Yes |
| Security Vulnerability | Verified security weakness or insecure implementation | Yes |
| Engineering Recommendation | Improvement that increases maintainability or scalability | No |
| Architectural Suggestion | Alternative architectural approach | No |
| Style Recommendation | Cosmetic or stylistic suggestion | No |

**Rule:** Only Confirmed Defect and Security Vulnerability may fail a mandatory Quality Gate or block certification.

#### 7. Severity Calibration

Assign severity based on actual engineering impact:

| Severity | Meaning |
|---|---|
| Critical | Immediate security risk, data loss, or complete functionality failure |
| High | Significant defect or security weakness requiring prompt attention |
| Medium | Moderate impact on maintainability, correctness, or security |
| Low | Minor issue with limited impact |
| Informational | Noteworthy observation that does not constitute a defect |

**Rule:** Every severity must include justification explaining why that level was chosen based on actual engineering impact.

#### 8. Finding Correlation (v3.2.0)

Correlate findings to identify relationships and root causes:

- Identify root cause chains
- Detect duplicate findings
- Group findings into clusters
- Identify engineering themes
- Consolidate recommendations

**Correlation Output:**
- Root cause chains
- Finding clusters
- Engineering themes
- Consolidated recommendations

**Rule:** Correlation must occur before trade-off analysis to enable consolidated recommendations.

#### 9. Engineering Trade-off Analysis (v3.2.0)

Evaluate trade-offs for each recommendation:

- Engineering cost
- Implementation complexity
- Breaking change risk
- Operational risk
- Maintenance cost
- Expected engineering benefit
- Expected health improvement
- Long-term maintainability
- Engineering ROI

**Trade-off Evaluation:**
- If multiple solutions exist, explain why one is preferred
- Explain why alternatives were rejected
- Document assumptions that influenced the decision
- Avoid absolute recommendations when trade-offs exist

**Rule:** Every recommendation must include trade-off analysis when multiple solutions exist.

#### 10. Release Impact Assessment

Determine release impact using the Release Blocker Engine:

| Classification | Release Impact |
|---|---|
| Release Blocker | Always blocks release |
| Conditional Blocker | Blocks only when specific conditions apply |
| Engineering Recommendation | Never blocks release |
| Informational | Never blocks release |

**Rule:** Never block a release unless the blocking condition is explicitly documented.

#### 11. Confidence Evaluation (v3.2.0)

Evaluate confidence in each finding:

- Evidence quality assessment
- Context adjustment
- False positive adjustment
- Rule confidence level
- Correlation confidence

**Confidence Levels:**
- High (80-100%): Strong evidence, deterministic check
- Medium (50-79%): Moderate evidence, context-dependent
- Low (30-49%): Weak evidence, needs verification
- Very Low (<30%): Insufficient evidence, likely false positive

**Rule:** Confidence must be justified with specific factors.

#### 12. Business Impact (v3.2.0)

Evaluate business impact of each finding:

- Revenue impact
- User impact
- Compliance impact
- Reputation impact
- Cost impact

**Impact Assessment:**
- Direct impact (immediate effects)
- Indirect impact (cascading effects)
- Long-term impact (strategic effects)

**Rule:** Business impact must be justified with specific reasoning.

#### 13. Engineering Impact (v3.2.0)

Evaluate engineering impact of each finding:

- Development velocity impact
- Code quality impact
- Maintainability impact
- Scalability impact
- Security impact

**Impact Assessment:**
- Current impact (immediate effects)
- Future impact (long-term effects)
- Team impact (developer experience)

**Rule:** Engineering impact must be justified with specific reasoning.

#### 14. Certification Decision (v3.2.0)

Make certification decision based on all previous stages:

- Quality Gate results
- Security Gate results
- Release blockers
- Conditional blockers
- Maturity assessment
- Trade-off analysis

**Certification Logic:**
- If any mandatory gate FAIL → NOT READY
- If any release blocker → NOT READY
- If conditional blockers exist → READY WITH WARNINGS
- Otherwise → READY TO SHIP

**Rule:** Certification decision must be traceable to all previous stages.

#### 15. Execution Planning (v3.2.0)

Generate implementation roadmap:

- Phase 1: Release Blockers
- Phase 2: Security
- Phase 3: Architecture
- Phase 4: Maintainability
- Phase 5: Optimization

**Each Phase Includes:**
- Estimated engineering effort
- Dependencies
- Expected risk reduction
- Expected health improvement
- Expected confidence improvement

**Rule:** Execution plan must be prioritized by impact and effort.

#### 16. Report Generation

Generate the finding entry in the report:

- Apply Explainability Engine (see `explainability.md`)
- Apply Finding Format (see `finding-classification.md`)
- Apply Priority Matrix (P0-P3)
- Apply Engineering Cost and Risk if Ignored

## Phase 0.5 — Observation Classification (Engineering Decision Stage)

> Consolidated here from the former Engineering Decision Engine
> (single standalone file, archived at the repository root `archive/core/`, outside the skill package).

Introduce a dedicated reasoning stage before finding classification. Every observation must be evaluated to determine whether it is an engineering defect, an intentional decision, a contextual trade-off, or an acceptable architectural compromise before it is reported. This is Phase 0.5 of the SKILL.md pipeline — it runs after Adaptive Rule Evaluation and before Finding Classification.

### Observation Classification

Every observation must be classified into one of the following categories:

#### Confirmed Defect

An unambiguous error that violates engineering principles, security best practices, or correctness requirements. These findings always require action.

Examples:
- Hardcoded secrets
- SQL injection vulnerability
- Broken authentication logic
- Data loss risk

#### Engineering Recommendation

An improvement that would enhance quality, maintainability, or performance but is not a defect. The current implementation works correctly.

Examples:
- Extract duplicated logic into a shared utility
- Add input validation
- Improve error messages

#### Architecture Decision

A deliberate structural choice made to satisfy specific requirements. These should be recognized, not reported as defects.

Examples:
- Monolithic architecture for a small team
- Serverless for variable workloads
- Single database for simplicity

#### Accepted Trade-off

A conscious compromise where the team chose a suboptimal approach in one dimension to gain in another. These should be documented, not flagged.

Examples:
- No automated tests to accelerate initial launch
- Reduced observability due to team size constraints
- Using a monolithic frontend for consistency

#### Contextual Constraint

A limitation imposed by the project environment that is outside the team's control. These should be acknowledged, not penalized.

Examples:
- No backend (static site constraint)
- Limited by client infrastructure requirements
- Regulatory constraints on technology choices

#### Intentional Simplification

A deliberate reduction in complexity to achieve faster delivery, lower maintenance, or improved developer experience. These should be recognized.

Examples:
- Using mailto for contact forms instead of a backend service
- Skipping state management for a small app
- Using a single-page approach instead of routing

#### Unknown Decision

An observation where the reasoning cannot be determined from available evidence. These require human verification.

#### Unsupported Pattern

A pattern that is valid in other contexts but not supported by the current project type or certification profile.

### Decision Pipeline (Phase 0.5)

```
Observation
    |
    v
Evidence Collection
    |
    v
Pattern Matching
    |
    v
Context Evaluation
    |
    v
Intent Analysis
    |
    v
Classification
    |
    v
Confidence Assessment
    |
    v
Finding Generation or Recognition
```

### Phase 0.5 Rules

- Every observation must be classified before it becomes a finding.
- Classification requires evidence. Never classify without supporting evidence.
- When evidence is insufficient, classify as Unknown Decision and request human verification.
- When multiple classifications are possible, select the best-supported one and document alternatives.

## Decision Rules (Single Source)

All decision rules must exist in one place. The following systems consume the same decision model:

- Report generation
- Health Score calculation
- Grade assignment
- Certification decision
- Priority Matrix generation
- Release Blocker assessment

**Rule:** No duplicated evaluation logic. When a rule changes, it changes in one place only.

## Traceability

Every decision must be traceable back to:

1. The evidence that triggered it
2. The rule that matched
3. The risk analysis that determined severity
4. The classification that categorized it
5. the release impact assessment that determined blocking

**Example Traceability:**

```
Finding: FC-SEC-001
Evidence: Hardcoded API key in src/config.ts:42
Rule: Security Gate 2.0 — Secrets Management
Risk Analysis: High impact (security exposure), High probability (exploitable)
Classification: Security Vulnerability
Severity: Critical (immediate security risk)
Release Impact: Release Blocker (always blocks)
Priority: P0
```

## Consistency Validation

Before emitting any finding, validate:

1. Severity matches risk analysis
2. Classification matches rule matching
3. Release impact matches classification and severity
4. Priority matches severity and engineering cost
5. No contradictory statements

If validation fails, correct the inconsistency or flag it explicitly.

## Architecture Explainability

### Responsibilities

- Transform raw observations into actionable findings
- Classify findings into categories
- Calibrate severity based on engineering impact
- Determine release impact
- Ensure decision traceability

### Non-Responsibilities

- Generating the report (Report Engine)
- Determining certification status (Certification Engine)
- Loading policies (Policy Engine)
- Storing rules (Rule Registry)
- Calculating Health Score (Health Score Engine)

### Owned Decisions

- Finding classification
- Severity calibration
- Release impact assessment
- Priority assignment

### Consumed Decisions

- Rule matching (from Rule Registry)
- Policy blocking rules (from Policy Engine)

### Produced Decisions

- Classified findings with severity and release impact

## Repository Discoverability

### Related Documents

- `core/certification-engine.md` — orchestrates the Decision Engine
- `core/rule-registry.md` — provides rules for decision making
- `core/policy-engine.md` — provides blocking rules
- `core/report-engine.md` — consumes decision outputs
- `references/finding-classification.md` — defines finding format
- `references/explainability.md` — defines explainability requirements
- `references/release-engine.md` — defines release blocking logic

### Used By

- Certification Engine (for finding classification)
- Report Engine (for report generation)
- Health Score Engine (for score calculation)

### Depends On

- Rule Registry (for rules)
- Policy Engine (for blocking rules)
- Finding Classification (for format)
- Explainability Engine (for explanation requirements)
