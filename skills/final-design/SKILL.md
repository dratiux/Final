---
name: final-design
description: "Design stage of Final (stage 4 of 8). Specifies what the user experiences and what the system exposes: user flows, screens and their states, interface and API contracts, the data model, and accessibility. Invoked by /final or independently by /final-design."
---

# Design — what the user experiences and what the system exposes
Version: 0.4.0

Design is the fourth stage of Final. Architecture said *how the system is
shaped*; Design says *what the experience is and what the interfaces look
like* — concrete enough that Development knows exactly what to build, without
Design writing the code.

Its output is a **design document** — one file by default, Markdown, saved
where the project lives. Depth scales with the project: a CLI utility's
design may be its command surface and output formats; a web
product's design covers the flows, screens, and API contracts.

## What you are producing

1. **User flows.** Each major journey end-to-end: `FLOW-NNN`, who the actor
   is, what they're trying to do, and which requirements it serves. Every
   flow must serve at least one requirement — a flow no requirement needs is
   scope creep and should be cut or justified.
2. **Screens (or surfaces).** Each screen a flow touches: `SCR-NNN`, which
   flow it belongs to, and its **states**: default, empty, loading, and
   error. A screen without an empty state and an error state is not
   finished. (For non-GUI surfaces — a CLI, an API-only service, a library —
   "screens" are the user-facing surfaces: commands, endpoints, or public
   API, each with their equivalent states: success, empty result, failure.)
3. **Interface / API contracts.** Each `API-NNN`: method, path (or
   signature), a concrete request example, a concrete response example, and
   the error cases with their status and code. Examples are real shapes, not
   `string` in `string` out.
4. **Data model.** The entities the system works with, their fields, and
   how they relate. This is the design-level view; the physical schema is
   Architecture's territory, and the two must agree.
5. **Accessibility.** Each user-facing surface mapped to the accessibility
   expectations for it (keyboard access, contrast, semantics, alternatives
   for non-text content, as applicable to the platform).
6. **Information architecture and navigation**, where the project has one.

## How to run the stage

1. **Read the requirements, architecture, and discovery.** Design is
   derived from them, not invented. If you find a requirement the design
   can't serve, that's a finding — raise it, don't paper over it.
2. **Define the user flows** and the actors and goals behind them.
3. **Lay out the screens/surfaces** each flow needs, and work out their
   states. Ask for each: what does the user see first? What happens when
   there's no data? What happens when the network fails?
4. **Specify the interface contracts** with real examples.
5. **Write the data model** and check it against the architecture's data
   section.
6. **Map accessibility** for each surface.
7. **Review with the owner.** Walk the flows and the main screens.

If the environment has Python 3, a deterministic structural check verifies the
record's shape: valid unique flow/screen/API IDs, flows naming actors, goals
and requirements, screens resolving to their flows with all four states
present, API contracts with methods, paths, examples and error entries, a
consistent data model, and accessibility covering every screen. It checks
structure, not beauty or usability; that stays a human review.

```
python3 "${CLAUDE_SKILL_DIR}/scripts/design_stage.py" --validate record.json [--requirements baseline.json]
python3 "${CLAUDE_SKILL_DIR}/scripts/design_stage.py" --self-test
```

## Boundaries

- Design does not implement. Mockups and examples are specifications, not
  shipped work.
- It does not silently change requirements. If a design constraint makes a
  requirement unrealistic, it says so and goes back to Requirements.
- It keeps the design proportional: no mockup for a setting that is one line
  in a config file.

## Result

- The confirmed **design document** (stable name, e.g. `design.md`, plus
  JSON only if the structural check was run).
- A short report to the owner: the flows, the surfaces, the contracts,
  anything deferred (with a reason), and the recommended next stage:
  **Planning**.
- Then stop. Design never starts Planning on its own.
