# ADR-006 — OpenCode Plugin Registration

**Status: PROPOSED** · Date: 2026-12-17 · Workstream F

## Context (verified)
- `plugin/final.js` today: legacy-shaped default export `{id:"final.opencode", server,
  setup(){}}` whose factory returns `{}` — registers nothing, no hooks (full read).
  `plugin/package.json`: private, 0.1.0, no `@opencode/plugin` dependency.
- Official current docs (accessed 2026-12-17): plugins are packages with server/TUI/GUI
  parts via `Plugin.define({id, setup(ctx)})` (`@opencode/plugin`); server part registers
  agents via `ctx.agent.transform(editor)` (`editor.update` creates-if-absent,
  `editor.get` reads existing) and commands via `ctx.command.transform(editor)`
  (`editor.add`, `editor.list` first). Loading: `plugins` config array (local dirs must be
  directories; package.json name/exports honored) or auto-discovery under
  `.opencode/plugins/`. URLs: https://opencode.ai/docs/plugins/ · /docs/build/plugins ·
  /docs/build/plugins/server
- `plugin/README.md:20` records that on the locally installed **OpenCode v2.4.5**, repeated
  isolated probes (XDG_CONFIG_HOME / OPENCODE_CONFIG_DIR / HOME overrides) failed to
  redirect plugin discovery, so config-hook registration could not be honestly verified
  without mutating the user's global config. That blocker is about *verification*, not
  about the API shape: the documented V2 transform API above is the current contract;
  whether 2.4.5 exposes `ctx.agent/command` transforms must be probed on a scratch
  profile in P23 (feature-detect, never assume).
- Agent files: current docs specify `.opencode/agents/<name>.md` (plural); the repo uses
  legacy singular `.opencode/agent/final.md`, verified working on 2.4.5
  (`opencode debug agents` lists `final`). Commands doc notes legacy singular `command/`
  is also discovered. URLs: https://opencode.ai/docs/agents/ · /docs/commands/

## Problem
The plugin promises registrations it does not make; repo-local files are the only working
path (P8 PARTIALLY CLOSED). Any fix must be additive (never overwrite user agents/commands)
and verifiable without mutating the developer's real global config.

## Options considered
- Keep scaffold inert forever: leaves P8 permanently partial; rejected as end state.
- V2-only rewrite (`Plugin.define` + transforms): correct for current docs, unverifiable/
  possibly broken on installed 2.4.5. Rejected as sole path.
- **Feature-detecting dual-path server part (recommended):** use transforms when present,
  legacy config-hook merge when transforms are absent; additive-only in both.

## Decision (proposed)
1. Server part: `Plugin.define`-shaped where supported, else legacy factory — selected by
   runtime feature detection (`typeof ctx.agent?.transform === "function"`), never by
   version-string guessing.
2. **Agent registration:** `editor.list()`/`get("final")` first; register via
   `editor.update("final", …)` **only if absent** (docs: update creates with defaults then
   applies callback — but if a user-defined `final` exists, leave it byte-identical and
   surface a limitation). Copy the repo-local agent definition (description, mode
   `primary`, system prompt from `.opencode/agent/final.md` body) — single source stays
   the checked-in agent file; plugin embeds/derives it without drift (test asserts parity).
3. **Command registration:** `editor.list()` first; `editor.add` for `final` and
   `finalcode` **only if absent** (command editor has no update/remove — collision = skip
   + limitation, preserving the user's command). Execute callbacks submit the same prompt
   templates as `.opencode/commands/{final,finalcode}.md` via `ctx.session.prompt`,
   preserving `$ARGUMENTS` semantics.
4. **Legacy path (2.4.5-class runtimes):** returned hooks object implements the V1 `config`
   hook with additive merge only (`cfg.agent ??= {}`, `cfg.command ??= {}`, set keys
   solely when absent), mirroring the same definitions.
5. **Directory migration:** move `.opencode/agent/final.md` → `.opencode/agents/final.md`
   to match current docs, **gated on** `opencode debug agents` still listing `final` on
   the installed 2.4.5 in a clean copy (P23 acceptance); if 2.4.5 misses plural discovery,
   keep singular and document — never sacrifice the verified path for doc cosmetics.
6. Package stays **private/unpublished** in P23; publication remains a separate owner act.

## Rationale
Matches the documented current API without abandoning the verified-installed runtime;
additive-only semantics protect user configuration; parity tests keep plugin definitions
from drifting from the checked-in agent/command files.

## Consequences
`plugin/final.js` grows a real server part (+ `@opencode/plugin` dependency declaration
for typing where the runtime provides it); `plugin/README.md` compatibility matrix is
rewritten from UNVERIFIED to the probed state; repo-local registration remains supported
regardless (plugin-absent operation unchanged).

## Alternatives rejected
V2-only; config-file editing approaches (writing user `opencode.json` from plugin);
registering by overwriting colliding entries.

## Security implications
Registration grants no verdict/approval authority (plugin README boundary preserved);
collision-skip prevents a malicious pre-seeded `final` agent from being silently
replaced or honored without notice (limitation surfaced).

## Compatibility implications
Plugin id `final.opencode` retained; additive registration is inert when user entries
exist; removing the plugin restores prior state (registrations are runtime-only).

## Verification criteria (P23)
`node --test` over mock contexts for both APIs: empty config registers all three;
existing `final` agent preserved; colliding user agent/command preserved + limitation;
repeated setup idempotent; invalid configs fail soft (no partial registration).
Live verification (separate, owner-approved scratch profile): `opencode debug agents`
lists plugin-provided `final` with repo-local files removed; `/final` and `/finalcode`
submit correct prompts. Unit tests alone do **not** establish live behavior.
