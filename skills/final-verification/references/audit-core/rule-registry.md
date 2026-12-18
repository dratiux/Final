# FinalCode Rule Registry

## Execution Metadata

| Field | Value |
|-------|-------|
| Purpose | Centralized source of truth for all engineering rules |
| Execution Stage | INITIALIZATION, ANALYSIS |
| Loaded By | Certification Engine, Decision Engine |
| Dependencies | None (standalone) |
| Outputs | Active rules, rule lookup, rule validation |
| Consumers | Decision Engine, Plugin SDK, Framework Profiles |
| Applies To | All audits |

The Rule Registry is the centralized source of truth for all engineering rules. Every rule must be registered here. No duplicated rule definitions are allowed.

## Rule Schema

Every rule must have:

| Field | Type | Required | Description |
|---|---|---|---|
| `ruleId` | string | Yes | Unique identifier (e.g., `RULE-SEC-001`) |
| `version` | string | Yes | Semantic version (e.g., `1.0.0`) |
| `owner` | string | Yes | Who maintains this rule (`core`, `plugin:<name>`, `community:<name>`) |
| `description` | string | Yes | What this rule checks |
| `gate` | string | Yes | Which Quality Gate this rule belongs to |
| `severity` | string | Yes | Default severity (Critical / High / Medium / Low / Informational) |
| `classification` | string | Yes | Default classification (Confirmed Defect / Security Vulnerability / Engineering Recommendation) |
| `detection` | object | Yes | How this rule is detected (see Detection Method) |
| `frameworks` | array | Yes | Applicable frameworks (empty = all frameworks) |
| `references` | array | Yes | Links to documentation, CVEs, standards |
| `status` | string | Yes | Active / Deprecated / Experimental |
| `introduced` | string | Yes | Version when introduced |
| `modified` | string | No | Version when last modified |
| `deprecated` | string | No | Version when deprecated |
| `replacement` | string | No | Rule ID that replaces this rule when deprecated |

### Extended Metadata (v3.0.0)

| Field | Type | Required | Description |
|---|---|---|---|
| `confidence` | string | Yes | Rule confidence level (High / Medium / Low) |
| `verificationSteps` | array | Yes | Steps to verify this rule independently |
| `falsePositiveChecks` | array | Yes | Known false positive patterns for this rule |
| `knownLimitations` | array | Yes | Limitations of this rule's detection |
| `relationships` | object | No | Rule relationships (dependsOn, conflictsWith, relatedTo) |
| `explanationTemplate` | string | Yes | Template for explaining findings from this rule |
| `contextFactors` | array | No | Context factors that affect this rule's analysis |

## Detection Method

The `detection` object specifies how the rule is checked:

```json
{
  "type": "static-analysis | runtime | manual | hybrid",
  "tool": "eslint | typescript | custom | none",
  "pattern": "regex or AST pattern",
  "filePattern": "glob pattern for files to check",
  "severity": "override severity for this detection"
}
```

## Registered Rules (Canonical)

The complete set of active core rules ships in `rules/rule-registry.json` at the
skill root. It is the single machine-readable source of truth for rule identity,
gate, severity, classification, and lifecycle — every rule FinalCode can raise is
listed there. Load it at Phase 0 (rule applicability) and Phase 3 (severity /
classification defaults). CI enforces 1:1 lockstep with
`benchmarks/rule-stability.json` and `benchmarks/rule-validation-matrix.json`, so
the file that ships in the skill package and the file the benchmark suite tracks
are the same 20 rules. Detection criteria remain in the gate checklists
(`references/gates.md`, `references/security-gate.md`); each rule's
`checklistRef` points at the checklist that defines HOW its gate is audited.

Framework-scoped rules (for example `RULE-REACT-*`) are declared by framework
plugins under `plugins/` and merged on top of the core set when the framework is
detected — they live in the plugin's own `rules.json`, not in the core registry.

## Rule Registry Format

Each entry in `rules/rule-registry.json` follows the schema above. The
machine-readable serialization is also what a plugin declares in its own rules
file (see `plugins/sdk.md`). Example of a core entry:

```json
{
  "version": "5.5.0",
  "lastUpdated": "2026-11-28",
  "rules": [
    {
      "ruleId": "RULE-SEC-001",
      "version": "1.0.0",
      "owner": "core",
      "description": "No hardcoded secrets in source code",
      "gate": "Security",
      "severity": "Critical",
      "classification": "Security Vulnerability",
      "detection": {
        "type": "static-analysis",
        "tool": "custom",
        "pattern": "(api[_-]?key|secret|password|token)\\s*=\\s*['\"][^'"]+['\"]",
        "filePattern": "**/*.{ts,tsx,js,jsx}",
        "severity": "Critical"
      },
      "frameworks": [],
      "references": [
        "OWASP-S1",
        "CWE-798"
      ],
      "status": "Active",
      "introduced": "1.0.0"
    }
  ]
}
```

## Rule Lifecycle

### Active Rules

Active rules are checked during every audit. They have `status: "Active"`.

### Deprecated Rules

Deprecated rules are still checked but generate a warning. They have:
- `status: "Deprecated"`
- `deprecated: "2.0.0"`
- `replacement: "RULE-NEW-001"` (optional)

### Experimental Rules

Experimental rules are opt-in. They have `status: "Experimental"` and only run when explicitly enabled in configuration.

## Framework-Specific Rules

Rules can be scoped to specific frameworks:

```json
{
  "ruleId": "RULE-REACT-001",
  "frameworks": ["react", "next.js"],
  "description": "React hooks must follow Rules of Hooks"
}
```

When a framework is detected, its rules are automatically enabled. When a framework is not detected, its rules are skipped.

## Plugin Rules

Plugins can register rules with `owner: "plugin:<name>"`. Plugin rules follow the same schema but are validated against the Plugin SDK constraints:

- Plugin rules cannot override Core rules
- Plugin rules cannot change severity of Core rules
- Plugin rules must have unique `ruleId` values
- Plugin rules must be additive only

## Rule Lookup

When checking a finding against rules:

1. Look up `ruleId` in the Registry
2. Check `status` — skip if Deprecated or Experimental (unless enabled)
3. Check `frameworks` — skip if rule doesn't apply to detected frameworks
4. Apply `detection` method
5. Use `severity` and `classification` as defaults (may be overridden by findings)

## Validation

The Rule Registry must be validated before execution:

1. No duplicate `ruleId` values
2. All `gate` values reference valid Quality Gates
3. All `frameworks` values reference valid framework names
4. All `replacement` values reference existing rules
5. All `deprecated` rules have a `replacement` or explicit justification
6. No circular references

If validation fails, execution must stop with an error message identifying the invalid rule.

## Architecture Explainability

### Responsibilities

- Store all engineering rules
- Provide rule lookup
- Validate rule schemas
- Manage rule lifecycle (Active/Deprecated/Experimental)
- Support framework-specific rules

### Non-Responsibilities

- Classifying findings (Decision Engine)
- Generating the report (Report Engine)
- Determining certification status (Certification Engine)
- Loading policies (Policy Engine)
- Calculating Health Score (Health Score Engine)

### Owned Decisions

- Rule storage
- Rule lookup
- Rule validation
- Rule lifecycle management

### Consumed Decisions

- Framework detection (from Framework Profiles)
- Plugin rules (from Plugin SDK)

### Produced Decisions

- Active rules
- Rule lookup results
- Rule validation results

## Repository Discoverability

### Related Documents

- `core/decision-engine.md` — uses rules for decision making
- `core/certification-engine.md` — loads rules during initialization
- `plugins/sdk.md` — registers plugin rules
- `plugins/profiles.md` — provides framework-specific rules
- `references/gates.md` — defines gate criteria
- `references/security-gate.md` — defines security rules

### Used By

- Decision Engine (for rule matching)
- Certification Engine (for rule loading)
- Plugin SDK (for plugin rule registration)
- Framework Profiles (for framework rules)

### Depends On

- None (standalone)
