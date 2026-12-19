# Certification Profiles

## Purpose

Introduce certification profiles that define which quality gates, rules, and thresholds apply to each project type. Certification requirements adapt to project context while maintaining identical engineering standards.

## Profile Definitions

Each profile defines the following dimensions:

### Mandatory Gates

Gates that must pass for certification. These gates always run and their results directly affect the certification verdict.

### Optional Gates

Gates that are recommended but do not block certification. Findings from optional gates appear in the report but never cause a NOT READY verdict.

### Ignored Gates

Gates that are not relevant to the project type and are skipped entirely. Every ignored gate must report the reason for skipping.

### Recommended Gates

Gates that are strongly recommended for engineering best practices. These are not required for certification but appear as engineering recommendations when skipped.

### Release Blockers

Specific rule categories within gates that block release. These adapt to project context - for example, authentication security is a release blocker for Enterprise but not for a static Brand Website.

### Minimum Documentation

Required documentation types for the project type (README, API docs, contributing guide, changelog, architecture docs, etc.).

### Minimum Testing

Required testing types for the project type (unit tests, integration tests, E2E tests, etc.).

### Minimum Security

Required security categories from Security Gate 2.0 for the project type.

### Deployment Expectations

Expected deployment configuration, environment variables, CI/CD requirements, and infrastructure checks.

### Certification Thresholds

Minimum health score, minimum grade, and pass/fail criteria specific to this profile.

## Available Profiles

### Default Certification

Preserves the existing FinalCode behavior exactly. All 13 quality gates are mandatory. All previous certification logic applies unchanged.

### Brand Website

| Dimension | Setting |
|---|---|
| Mandatory Gates | Architecture, Code Quality, Dependencies, Documentation |
| Optional Gates | Performance, Accessibility, UI Consistency |
| Ignored Gates | Type Safety (if no TypeScript), Testing |
| Release Blockers | Security vulnerabilities, Broken pages, Missing documentation |
| Minimum Testing | None |
| Minimum Security | HTTPS, CSP headers, Form security |

### Portfolio

| Dimension | Setting |
|---|---|
| Mandatory Gates | Code Quality, Dependencies, Documentation, UI Consistency |
| Optional Gates | Architecture, Performance, Accessibility |
| Ignored Gates | Testing, GitHub Readiness |
| Release Blockers | Broken assets, Security vulnerabilities |
| Minimum Testing | None |
| Minimum Security | HTTPS, Form security |

### SaaS

| Dimension | Setting |
|---|---|
| Mandatory Gates | All 13 quality gates |
| Optional Gates | — |
| Ignored Gates | — |
| Release Blockers | Security, Testing failures, Performance regressions, Documentation gaps |
| Minimum Testing | Unit tests, Integration tests |
| Minimum Security | All 14 categories |

### Enterprise

| Dimension | Setting |
|---|---|
| Mandatory Gates | All 13 quality gates |
| Optional Gates | — |
| Ignored Gates | — |
| Release Blockers | Security, Testing, Documentation, Architecture violations, Type errors |
| Minimum Testing | Unit tests, Integration tests, E2E tests |
| Minimum Security | All 14 categories + compliance requirements |

### API

| Dimension | Setting |
|---|---|
| Mandatory Gates | Architecture, Code Quality, Dependencies, Type Safety, Error Handling, Testing, Performance, Security, Documentation |
| Optional Gates | Accessibility, UI Consistency |
| Ignored Gates | — |
| Release Blockers | Security, Error handling gaps, Performance regressions, Missing API documentation |
| Minimum Testing | Unit tests, Integration tests |
| Minimum Security | Authentication, Authorization, Input validation, Rate limiting |

### Browser Extension

| Dimension | Setting |
|---|---|
| Mandatory Gates | Architecture, Code Quality, Dependencies, Security, Documentation |
| Optional Gates | Performance, UI Consistency, Accessibility |
| Ignored Gates | GitHub Readiness |
| Release Blockers | Security vulnerabilities, Permission violations, CSP violations |
| Minimum Testing | Unit tests |
| Minimum Security | Permissions, CSP, Data handling |

### Library

| Dimension | Setting |
|---|---|
| Mandatory Gates | Code Quality, Dependencies, Type Safety, Testing, Documentation |
| Optional Gates | Architecture, Performance, Security |
| Ignored Gates | Accessibility, UI Consistency, GitHub Readiness |
| Release Blockers | Type errors, Missing documentation, Security vulnerabilities in dependencies |
| Minimum Testing | Unit tests |
| Minimum Security | Dependency vulnerability scanning |

### CLI

| Dimension | Setting |
|---|---|
| Mandatory Gates | Code Quality, Dependencies, Type Safety, Error Handling, Testing, Documentation |
| Optional Gates | Architecture, Performance, Security |
| Ignored Gates | Accessibility, UI Consistency |
| Release Blockers | Error handling, Missing documentation, Security vulnerabilities |
| Minimum Testing | Unit tests |
| Minimum Security | Input validation, Dependency scanning |

### Open Source

| Dimension | Setting |
|---|---|
| Mandatory Gates | Code Quality, Dependencies, Type Safety, Testing, Documentation, GitHub Readiness |
| Optional Gates | Architecture, Performance, Security, Error Handling |
| Ignored Gates | — |
| Release Blockers | Security vulnerabilities, Missing documentation, CI failures |
| Minimum Testing | Unit tests |
| Minimum Security | Dependency scanning |

### Internal Tool

| Dimension | Setting |
|---|---|
| Mandatory Gates | Code Quality, Dependencies, Error Handling, Documentation |
| Optional Gates | Architecture, Type Safety, Testing, Performance, Security |
| Ignored Gates | Accessibility, UI Consistency, GitHub Readiness |
| Release Blockers | Data loss risks, Security vulnerabilities |
| Minimum Testing | None |
| Minimum Security | Authentication, Access control |

### Experimental

| Dimension | Setting |
|---|---|
| Mandatory Gates | Code Quality, Dependencies |
| Optional Gates | Architecture, Documentation, Security |
| Ignored Gates | Testing, Accessibility, UI Consistency, GitHub Readiness, Performance |
| Release Blockers | Security vulnerabilities, Malicious code |
| Minimum Testing | None |
| Minimum Security | Dependency scanning |

## Profile Verification Status

Each profile is only as good as the audits that have actually exercised it. Status is derived from the benchmark suite (`benchmarks/benchmarks/`), the multi-model determinism store (`evals/runs.json`), and recorded eval runs — verified against this repository's own evidence, not asserted.

**P23 quarantine correction (ADR-003):** the nine legacy benchmark definitions under `benchmarks/benchmarks/` contain no executable code and their golden claims are irreproducible (e.g. node-api 91/A vs actual 100.0/99.0). They are quarantined-unverified and confer no verification. The only pipeline-verified fixture is `benchmarks/tiny-app/` (deterministic script-layer execution: scanner → derived findings → health → verdict; see `benchmarks/tiny-app/README.md`). Rows below that cited only the quarantined suites are downgraded accordingly; the API row retains its independent tiny-app trial evidence as Partial.

| Profile | Verified By | Evidence | Status |
|---|---|---|---|
| Default | 9 benchmark suites (all TypeScript) — **quarantined P23, no code under test** | `express-api`, `node-api`, `next-production`, `production-ready`, `react-large`, `react-small`, `typescript-library`, `cloudflare-worker`, `intentionally-broken` | Unverified (benchmark evidence quarantined per ADR-003; golden claims irreproducible) |
| API | `node-api`, `express-api` benchmarks (quarantined P23); one 2026-11-28 cross-model trial (DeepSeek) on the `tiny-app` fixture | Baseline runs `iter2-inspect-1/2` (NOT READY); DeepSeek trial 91.0, NOT READY | Partial (tiny-app trial evidence stands; benchmark-cited verification withdrawn) |
| Library | `typescript-library` benchmark — **quarantined P23, no code under test** | READY TO SHIP, 93 (golden claim only) | Unverified (benchmark evidence quarantined per ADR-003) |
| SaaS | `production-ready`, `next-production` benchmarks — **quarantined P23, no code under test** | READY TO SHIP, 90–94 (golden claims only) | Unverified (benchmark evidence quarantined per ADR-003) |
| Enterprise | — | No dedicated fixture; inherits Default gate behavior (all 13 gates) + compliance security dimension, which is unexercised | Partial (inheritance verified, compliance dimension unverified) |
| Brand Website | — | No dedicated fixture | Unverified (design only) |
| Portfolio | — | No dedicated fixture | Unverified (design only) |
| Browser Extension | — | No dedicated fixture | Unverified (design only) |
| CLI | — | No dedicated fixture | Unverified (design only) |
| Open Source | — | No dedicated fixture | Unverified (design only) |
| Internal Tool | — | No dedicated fixture | Unverified (design only) |
| Experimental | — | No dedicated fixture | Unverified (design only) |

### Observed profile-selection drift (2026-11-28 cross-model trials)

On the identical `tiny-app` fixture (a Python API-shaped module), three 2026-11-28 cross-model trials selected **three different profiles**: DeepSeek → **API**, Qwen → **Default Certification**, Nemotron → **`mvp` — a profile that does not exist in this catalog**. The `mvp` trial relaxed the Testing gate to "acceptable waivers on all mandatory gates" and produced READY WITH WARNINGS; the other two both produced NOT READY on a mandatory Security gate FAIL. Profile selection is therefore a live cross-model drift vector: identical inputs selected different profiles from different models, and one model invented a profile that changes gate strictness. The closed-set enforcement in Profile Selection (below) is the corrective: from v5.4.0 onward, a detection result matching no catalog profile falls back to Default Certification with the reason recorded, and profiles marked Verified are "verified under the profile that was actually selected," not "verified for any model's selection."

## Profile Selection

This section is the **single authority** for profile precedence; other documents reference it and must not restate a conflicting order. Canonical precedence (implemented by `scripts/profile_resolution.py`):

1. **Explicit configuration**: `profile: "enterprise"` in finalcode.config.json
2. **Command-line flag**: `--profile saas` (explicit per-invocation intent; never overridden by detection)
3. **Automatic detection**: Project Classification Engine selects the best matching profile
4. **Default**: Default Certification (preserves v4.3.0 behavior)

Rules: the selected profile must be one of the profiles defined in this catalog (closed set). An unknown profile name in configuration **or** the CLI flag is an error at Phase 0, never a silent fallback. A detection result that is unknown, missing, or ambiguous (multiple distinct candidates) falls back to Default Certification with the reason recorded in the report. The resolver returns the profile **and its source** (`config` / `cli` / `detected` / `default`); the effective profile and source must be visible in the final report and recorded as `selected_profile` / `profile_source` in new evaluation run records (legacy records without these fields remain explicitly unassessable — never guess a profile for them).

Repository evidence binding: when a target repository is available, detection is deterministic from observable repository characteristics (manifests, dependency names, entry points, file layout) and records the evidence, the detected type, the selected profile and any mismatch. A model-supplied label is never detection evidence. An explicit profile that differs from the detected one requires a recorded justification; a mismatch that marks Security optional while the detected type requires it is refused rather than justified away. When detection is inconclusive or ambiguous, an Optional-Security profile is refused (no verified authorization exists to accept it); a Mandatory-Security profile remains selectable with the reason recorded. Every one of the twelve profiles has an explicit Security policy (`mandatory` or `optional`); an unresolved applicability is never treated as optional.

## Profile Overrides

Individual gates can be overridden within any profile:

```json
{
  "profile": "saas",
  "overrides": {
    "testing": "optional"
  }
}
```

## Backward Compatibility

Default Certification profile behaves exactly like previous FinalCode releases. All existing certification logic, gate definitions, thresholds, and verdicts remain unchanged when using Default profile.
