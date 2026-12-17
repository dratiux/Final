# Final — Architecture Overview

Final is a multi-capability engineering-audit ecosystem built on single-authority
shared contracts. This document describes the implemented system as of the D8.37
release candidate. Normative contract text lives in `specs/final/`; this page is
orientation only.

## Layers

- **Contracts (`specs/final/`)** — `registry.json` is the single machine-readable
  authority: contract identities/versions, pinned enums and parameters,
  per-capability B-4 declarations, capability tag states. Canonical specs:
  `output-root/` (D-β Rev10), `envelope/` (B-1…B-5 shapes), `harness/`,
  `verify/`, `review/`, `security/`, `deploy/` (designs).
- **Capabilities (`skills/<capability>/`)** — each is a standalone Skill
  (SKILL.md + stdlib-only scripts + `--self-test`). Capabilities communicate
  only through hash-pinned artifacts (B-6 references), never shared code imports
  across skills except the Final router's documented presence-based invocation
  of FinalCode's scripts.
- **Router (`skills/final/`)** — presence-based discovery; routes executions,
  preserves each capability's verdict byte-for-byte, emits a routing envelope,
  and presents results without reinterpretation.

## Capabilities

| Capability | Role | Envelope class |
|---|---|---|
| FinalCode | Coding and artifact development; produces the verdict artifact of record | Certifying (+ B-7 sidecar) |
| Final (router) | Parent router and ecosystem entry point (orchestration + presentation) | Router |
| FinalHarness | Control evaluation + approval records | Governance |
| FinalVerify | Replay verification of producer evidence | Verifying |
| FinalReview | Change-set review dispositions | Assessing |
| FinalSecurity | Redacted credential-pattern evidence | Assessing |
| FinalDeploy | Release preparation gate (execution excluded) | Assessing |

## Invariants

1. One registry authority; no parallel declaration files.
2. Verdict authority never moves: producers own their outcomes; consumers verify
   evidence integrity and may only downgrade confidence, never upgrade results.
3. Fail-closed everywhere: missing/stale/malformed/incompatible evidence is a
   recorded limitation or refusal, never a silent pass.
4. Standalone first: every capability runs with zero siblings; the optional
   OpenCode plugin (scaffold in `plugin/`) is not a dependency.
5. Deferred decisions stay deferred visibly: D-γ (per-run layout), R6 (fixture).

## Running

See `RELEASE.md` for installation paths, quick-start, compatibility, and the
release-candidate integrity manifest.
