# Architecture

This page describes the repository as implemented. Normative contracts live in
`specs/final/`; this is orientation.

## Layers

- **Surface** — `/final` and the eight stage commands, registered as host
  command files (generated from the registry) and as Skills.
- **Lifecycle** — the Final orchestrator (`skills/final/`): stage resolution,
  entry selection, one-stage execution, approvals, resume and reporting.
- **Stages** — eight independent skills (`skills/final-<stage>/`), each with a
  contract, a deterministic helper and a self-test.
- **Engines** — deterministic shared infrastructure under
  `skills/final/scripts/engines/` (verdict, health, security proof, scanner,
  replay, review, gate evaluation, harness, release preparation, rules).
- **Governance** — `skills/final/scripts/governance.py`, separate from stage
  execution: the only writer and validator of approvals.
- **State** — `skills/final/scripts/project_state.py`, the only writer of
  `final.project-state/1`.
- **Contracts** — `specs/final/registry.json` is the single machine-readable
  authority, including the canonical stage registry.

## Repository layout

```
skills/
├── final/                       orchestrator, state, governance, shared engines
├── final-discovery/             stage 1
├── final-requirements/          stage 2
├── final-architecture/          stage 3
├── final-design/                stage 4
├── final-planning/              stage 5
├── final-development/           stage 6
├── final-verification/          stage 7 (+ internal audit references and evals)
└── final-delivery/              stage 8
specs/final/                     contracts and registry
hosts/                           thin host adapters
plugin/                          optional OpenCode registration plugin
scripts/                         installers and host-surface generator
benchmarks/                      benchmark fixtures and regression tooling
archive/                         historical documentation (not part of the product)
docs/                            product documentation
```

## Invariants

1. One registry authority; no parallel stage or contract table.
2. One product identity; stages are not products.
3. Verdict authority never moves: producers own outcomes, consumers verify
   integrity and never upgrade results.
4. Fail closed: missing, stale, malformed or incompatible evidence is a
   limitation or refusal, never a silent pass.
5. Artifact-only communication across stages: no stage imports another stage's
   code; cross-stage data is hash-pinned.
6. Governance is separate from execution and cannot be bypassed.
7. Approval requires evidence binding; no self-approval.
8. Determinism where claimed: engine outputs are reproducible; agent-authored
   content is versioned as artifacts, not claimed deterministic.
9. No unsupported claims of certification, trust or successful execution.

## Runtime namespace

The canonical namespace is `final` (`FINAL_OUTPUT_DIR`, `~/.final`, platform
roots under `final`). The earlier namespace remains only as a documented
read-only compatibility fallback and is never auto-migrated.

## History

`archive/` and `docs/p20-architecture-security-proof/` preserve historical
records. They are intentionally excluded from the current product narrative
and from the public documentation index.

## Release identity

Release artifacts are identified by the SHA-256 of their committed Git blob content, never by checkout bytes, so line-ending settings, operating system and locale cannot change the identity. One authoritative implementation (`skills/final/scripts/engines/artifact_identity.py`) owns the algorithm and every release tool imports it. The release subject binds the release identity, the sorted artifact digests and the version carriers; approvals bind to that subject. The normative specification is `specs/final/release/1.release.md` §13.
