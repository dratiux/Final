# P32-C — Canonical Final v7.0.0 Product Architecture

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Baseline:** `main` @ `2d234ac…` (v6.2.1) · **Target release:** Final v7.0.0

## 1. Product identity (APPROVED)

**Final** is the product, the unified identity, and the workflow orchestrator. It coordinates the complete project lifecycle through eight official stages. No former standalone product or capability identity remains as a parallel user-facing product.

Identity statement for all v7 surfaces:

> Final is the parent product and workflow orchestrator for the full project lifecycle: Discovery, Requirements, Architecture, Design, Planning, Development, Verification and Delivery. `/final` runs the lifecycle; each `/final-<stage>` command runs one stage independently.

Product principles (APPROVED): useful by default; extensible by design; governed by evidence; explicit contracts; persistent project state; risk-proportional approvals; deterministic and verifiable execution; no unsupported claims of certification, trust, or successful execution.

## 2. The eight-stage lifecycle (APPROVED)

| # | Stage | Canonical ID | Command |
|---|---|---|---|
| 1 | Discovery | `final.discovery` | `/final-discovery` |
| 2 | Requirements | `final.requirements` | `/final-requirements` |
| 3 | Architecture | `final.architecture` | `/final-architecture` |
| 4 | Design | `final.design` | `/final-design` |
| 5 | Planning | `final.planning` | `/final-planning` |
| 6 | Development | `final.development` | `/final-development` |
| 7 | Verification | `final.verification` | `/final-verification` |
| 8 | Delivery | `final.delivery` | `/final-delivery` |

Maintenance and Evolution are continuous lifecycle activities, not a ninth stage.

## 3. Architectural layers (PROPOSAL)

```
┌──────────────────────────────────────────────────────────────────────┐
│ SURFACE        /final   /final-discovery … /final-delivery           │
│                (host commands; skills are the universal path)        │
├──────────────────────────────────────────────────────────────────────┤
│ LIFECYCLE      Final orchestrator (skills/final)                      │
│                stage dispatch · project state · resume · reporting    │
├──────────────────────────────────────────────────────────────────────┤
│ STAGES         eight stage skills (skills/final-<stage>)             │
│                one stage contract each, one artifact family each     │
├──────────────────────────────────────────────────────────────────────┤
│ ENGINES        deterministic internal engines owned by a stage:      │
│                discovery engine · verdict stack · security proof/    │
│                scanner · replay verifier · change-set reviewer ·     │
│                gate evaluator · release preparer                     │
├──────────────────────────────────────────────────────────────────────┤
│ GOVERNANCE     approval validation, evidence binding, invalidation   │
│                (owned by Final, separate from stage execution)       │
├──────────────────────────────────────────────────────────────────────┤
│ CONTRACTS      specs/final/registry.json (single authority)          │
│                stage contracts · envelope · output-root · …          │
├──────────────────────────────────────────────────────────────────────┤
│ EVIDENCE       hash-pinned artifacts, run records, approval records   │
└──────────────────────────────────────────────────────────────────────┘
```

Dependency direction is one-way: stages may use Final's shared infrastructure (`skills/final/scripts/`) and their own engines; Final may invoke stage scripts by presence for dispatch; **no stage imports another stage's code**. Cross-stage data moves only through hash-pinned artifacts (existing invariant, `docs/architecture.md:15-22`).

## 4. Authority model (PROPOSAL, preserves existing boundaries)

| Actor | Authority | Never |
|---|---|---|
| Final (orchestrator) | Classify, route, sequence, present, record state, request approvals | Reinterpret or upgrade a stage/engine verdict; approve its own work |
| Stage | Produce its stage artifact and evidence; validate its prerequisites | Approve its own output; transition itself; bypass governance |
| Engine | Compute deterministic results (verdict, scan, replay, review, gate, manifest) | Grant approvals; present itself as a product |
| Governance | Validate and record approvals; invalidate stale approvals | Execute stage work |
| Owner | Grant approvals; authorize transitions, file writes, destructive/security actions, delivery | Delegate final delivery approval implicitly |

## 5. Canonical repository structure (PROPOSAL)

Based on the existing conventions (`skills/<skill-id>/SKILL.md`, `specs/final/<contract>/1.<contract>.md`, `hosts/<host>/`, `plugin/`):

```
skills/
├── final/                          # orchestrator: /final, project state, governance client, shared infra
│   ├── SKILL.md
│   ├── scripts/                    # workflow.py, project_state.py, stage_runner.py, governance.py,
│   │                               # final_router.py, artifact_policy.py (shared)
│   └── references/                 # lifecycle.md, project-state.md, governance.md, orchestration.md
├── final-discovery/SKILL.md        + scripts/ (discovery engine)
├── final-requirements/SKILL.md     + scripts/
├── final-architecture/SKILL.md     + scripts/
├── final-design/SKILL.md           + scripts/
├── final-planning/SKILL.md         + scripts/
├── final-development/SKILL.md      + scripts/
├── final-verification/SKILL.md     + scripts/ (verdict stack, security, replay, review, gate eval)
└── final-delivery/SKILL.md         + scripts/ (release preparation)

specs/final/
├── registry.json                   # single authority; gains a "stages" section
├── stages/                         # one contract per stage (or flat per existing convention, see §6)
│   └── <stage>/1.<stage>.md
├── envelope/1.envelope.md          # retained shared contract
├── output-root/1.output-root.md    # retained shared contract
├── security-proof/, gate-criteria/, harness/ …   # retained internal contracts
└── scripts/validate-specs.py       # drift validator, extended for stage contracts

hosts/<host>/                       # retained thin adapters; command files per stage
plugin/                             # retained optional registration plugin; P31 fix adapted
scripts/install-hosts.py            # retained installer
scripts/install-trusted.py          # retained TCB installer; source paths updated in migration
```

Retirement rule: `skills/finalcode/`, `skills/finalharness/`, `skills/finalverify/`, `skills/finalreview/`, `skills/finalsecurity/`, `skills/finaldeploy/` do not survive v7.0.0 as user-facing skills. Their content is absorbed into stages/engines/governance per `P32-FUNCTIONAL-MAPPING.md`; removal happens only after parity is verified. The end state has exactly **9 SKILL.md files** (Final + 8 stages).

## 6. Contract placement decision (PROPOSAL)

Existing convention is one directory per contract directly under `specs/final/` (`discovery/`, `review/`, `security/`, `verify/`, `deploy/`, `harness/`, `gate-criteria/`, `envelope/`, `output-root/`, `security-proof/`). To avoid a second convention, stage contracts use the same flat pattern: `specs/final/requirements/1.requirements.md`, `architecture/`, `design/`, `planning/`, `development/`, `verification/`, `delivery/`, with `discovery/` staying at its existing path. The registry is the only index; no stage registry file is added (`registry.json` gains `stages` and `stage_contracts` keys).

## 7. Command surface (PROPOSAL)

| Command | Behavior | End state |
|---|---|---|
| `/final` | Comprehensive entry: establish user intent/context, choose starting stage, orchestrate with approvals, resume, report | Primary command |
| `/final-discovery` … `/final-delivery` | Execute exactly one stage; validate prerequisites; produce outputs; update state when permitted; stop and recommend next | Eight official commands |
| `/finalcode` | Restricted internal entry today | **Retired at v7.0.0**; migration keeps it only until parity is proven |

Host reality (FACT): OpenCode supports command files; Gemini CLI supports TOML commands; Claude Code exposes skills as `/<skill>`; Cursor uses rules; Codex uses AGENTS.md. Stage commands are therefore registered natively where the host supports commands, and stage **skills** remain the universal path. No host is claimed live-tested beyond recorded evidence.

## 8. `/final` orchestration behavior (PROPOSAL, per mission §4)

1. **Load context** — validate Project State (`final.project-state/1`), or create it; inspect repository context (existing code, docs, prior stage artifacts).
2. **Establish intent** — decide whether the user (a) knows what to build with sufficient requirements, or (b) needs guided Discovery. Never re-ask information already available in state or repository.
3. **Select starting stage** — first stage whose prerequisites are not demonstrably satisfied. Skips are permitted only with recorded justification (satisfied or explicitly not applicable).
4. **Plan** — show the stage plan (run / skip / reopen) with reasons; request approval for consequential work.
5. **Dispatch one stage at a time** — each stage validates its own prerequisites, produces artifacts, updates state, returns a result. `/final` never marks a stage complete without its evidence.
6. **Approval boundary** — after each stage: present outputs, evidence, limitations, next recommendation; await explicit approval. No automatic transition.
7. **Report** — milestone-level progress, decisions, blockers, next actions.
8. **Resume** — from Project State and artifacts, never from conversation memory; interrupted stages are detectable (`in_progress` + lease) and recoverable.

## 9. Independent stage command behavior (PROPOSAL, per mission §4)

Every `/final-<stage>` invocation:

- executes only its requested stage (no chaining);
- reads shared Project State and validates prerequisites;
- produces the stage's defined outputs inside its scope;
- updates the shared state only through the state engine, and only when permitted;
- reports completion, incomplete work, blockers, and evidence;
- identifies the recommended next stage;
- never transitions automatically; the next stage starts only after explicit user approval;
- never approves its own output or bypasses governance.

## 10. Execution model (PROPOSAL)

- One stage per run; stage runs are recorded with `run_id`, inputs by hash, outputs by hash, evidence by hash, limitations, and status (`completed`, `partial`, `failed`, `blocked`).
- Deterministic engines produce their artifacts unchanged; stage text (agent reasoning) is not evidence by itself.
- Every consequential claim in a stage report is either backed by a referenced artifact or labeled as a limitation.
- Verdict authority never moves: Verification's engines produce the verdict artifact; Final presents it byte-for-byte; Delivery consumes it; no stage upgrades it.

## 11. What is explicitly out of scope for v7.0.0 (DEFERRED)

- Deployment execution (remains refused by design).
- A production hosted service, marketplace publication, or npm publication.
- Per-run output layout (D-γ remains DEFERRED; flat placement).
- macOS/Windows protected TCB installation (design-only).
- Live validation on hosts without runtimes in this environment.
- Renaming the runtime output-root namespace `finalcode` (owner decision, see `P32-DECISIONS-AND-OPEN-ISSUES.md` O-P32-01).

## 12. Consequences of this architecture (INFERENCE)

- The number of discoverable skills rises from 7 to 9; the number of user-facing identities drops from 7 to 1 product + 8 stages of one product.
- Every stage needs a contract, a skill, a command, tests and docs: the repository grows in structure but each unit is smaller than the current FinalCode monolith.
- The single most dangerous coupling is the protected TCB installer's hard-coded source paths (`scripts/install-trusted.py` lines 40-46); file moves break Class 1 installations until reinstalled. This is a release blocker to sequence carefully.
- Public documentation must be authored from scratch; the existing README/CHANGELOG identity cannot be patched by renaming.
