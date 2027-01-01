---
name: final-architecture
description: "Architecture stage of Final (stage 3 of 8). Defines how the system is shaped: components and their responsibilities, the interfaces between them, the significant technology decisions and their trade-offs, the data and integration approach, and trust boundaries. Invoked by /final or independently by /final-architecture."
---

# Architecture — why the system is shaped this way
Version: 0.7.0

Architecture is the third stage of Final. Requirements said *what must be
true*; Architecture says *how the system will be shaped* to make it true, and
— importantly — *why each significant choice was made*. A reader looking at
the document later should be able to understand not just the structure but
the reasoning, and spot where a constraint or a requirement is not being met.

Its output is an **architecture document** — one file by default, Markdown,
saved where the project lives. For a big system it may be a short folder of
documents; keep it proportional.

## What you are producing

1. **Components.** Each piece of the system with a single-sentence
   responsibility. Derive them from cohesive responsibilities, not from an
   org chart or a template. Every active requirement maps to at least one
   component — or is explicitly deferred (and said so).
2. **Interfaces.** How components talk to each other (API, event, shared
   library, artifact exchange). For each: who produces, who consumes, and the
   shape of the contract. An interface with no named producer or consumer is
   a gap.
3. **Technology decisions.** Every significant choice recorded with:
   context (why a decision was needed), decision, alternatives considered,
   and consequences. This is the ADR habit; write one entry per decision,
   inline, not in a separate ceremonial process. Skip it for trivial choices
   (the name of a color is not a decision worth an entry).
4. **Data architecture.** What data exists, where it lives, how it moves,
   what must be persisted, what must not be.
5. **Integration design.** External systems touched, and for each: what it is
   for, what the failure mode is, and how credentials are handled.
6. **Quality attributes.** Which requirements around performance, security,
   availability, and scalability the architecture is built to meet, and how.
7. **Trust boundaries and risks.** Where untrusted input crosses into the
   system, what the main threats are, and what controls address them. This
   section names the boundaries; it does **not** claim security proof — that
   is Verification's job, later.

For an existing system, inspect the actual structure and dependencies before
writing anything. You are documenting (and where needed, changing) the
system as it is, not as a template says it should be.

## How to run the stage

1. **Read the requirements baseline and the discovery document.** Then, for
   an existing system, read the codebase: its actual modules, dependencies,
   data model, and tests.
2. **Derive components from responsibilities.** Not from a layer diagram
   you had in mind before reading the requirements.
3. **Map requirements to components** (or record an explicit deferral with a
   reason).
4. **Define the interfaces** between them.
5. **Record the technology decisions** with context, alternatives, and
   consequences. Prefer the language's standard library, built-in framework
   features, and existing repository patterns before introducing a new
   dependency or abstraction layer; any new dependency or wrapper must
   justify why existing primitives are insufficient.
6. **Model the data and integrations.**
7. **Name the trust boundaries and risks.**
8. **Review with the owner.** Walk the significant decisions and the
   requirement-to-component mapping. The owner can redirect, accept, or ask
   for alternatives on any decision.

If the environment has Python 3, a deterministic structural check verifies the
record's shape: unique IDs, interfaces pointing at real components, the
component dependency graph having no cycles, ADR completeness on the
significant decisions, presence of quality attributes, and — when you pass the
requirements baseline — that every active requirement is covered or deferred.
It checks structure; it does not judge whether the architecture is good. That
judgment stays with the agent's analysis and the owner's review.

```
python3 "${CLAUDE_SKILL_DIR}/scripts/architecture_stage.py" --validate record.json [--requirements baseline.json]
python3 "${CLAUDE_SKILL_DIR}/scripts/architecture_stage.py" --self-test
```

## Boundaries

- Architecture does not implement, and does not claim security proof.
- It does not pick a technology for the sake of novelty; every non-trivial
  choice carries its reasoning.
- It is honest about what it did not verify. If a claim depends on an
  untested assumption, the document says so.

## Result

- The confirmed **architecture document** (one file or short folder, stable
  name, e.g. `architecture.md`, plus JSON only if the structural check was
  run).
- A short report to the owner: what the shape is, the significant decisions
  and why, where requirements are deferred, the trust boundaries, and the
  recommended next stage: **Design**.
- Then stop. Architecture never starts Design on its own.
