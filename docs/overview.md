# Product overview

## What Final is

Final is a Skill for working on projects. It takes a natural-language
request — "build me X", "improve this system", "investigate this question" —
and walks the work through eight stages so that it stays understood,
specified, planned, built, checked, and explained.

Final is **not** an application, and it is **not** a governance framework.
There is no Final desktop application, web product, or runtime. There are no
approval classes, authority hierarchies, evidence registries, or compliance
ceremonies. The agent in the current
environment (OpenCode, Codex, Claude Code, Gemini CLI, or any other agent)
is the runtime: it follows the stage instructions, uses the tools the
environment provides, and talks to the owner in plain language. When a
capability the stage would like (a test runner, a browser, a CI service) is
not available, Final says so explicitly and records the limitation.

## Who it is for

- Individuals and teams who use AI coding agents for substantial work and
  want the work to stay inspectable and resumable.
- Projects that range from a new product to an existing application that
  needs structured improvement.
- Anyone who wants a plain-language definition of an eight-stage lifecycle:
  Discovery, Requirements, Architecture, Design, Planning, Development,
  Verification, Delivery.

## What makes it different

- **A lifecycle, not a toolbox.** Every capability has a stage owner; the
  eight stages are never removed, merged, or renamed.
- **Plain language.** Stage instructions are natural-language instructions,
  not machine contracts.
- **Proportionality.** Outputs scale with the project; a one-page project
  does not pay for a platform-sized ceremony.
- **Honest reporting.** A check that was run gets its real result; a check
  that was not run is reported as not-evaluated with the reason.
- **No invented results.** A report never claims a test passed, a build
  succeeded, or an approval that never happened.
- **Host credentials as-is.** Stages that touch external services reuse the
  host's existing authentication (SSH agent/keys, git credential helpers,
  logged-in CLIs, OS stores, configured environment variables). Final adds no
  credential system, never stores or echoes secrets, reports auth gaps
  honestly, and never re-prompts for an unchanged credential or works around
  branch protection and required reviews.

Details: [lifecycle.md](lifecycle.md), [commands.md](commands.md).
