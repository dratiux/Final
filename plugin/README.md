# Final plugin — design and compatibility (P25)

**Status: functional registration plugin, private/unpublished.** Publishing to
npm is an explicit owner operation and is not performed here. The plugin is
optional sugar: capabilities remain fully usable as standalone Skills and via
repo-local `.opencode/` registration without it (plugin-absent operation,
P3b-proven). Repo-local registration remains the primary supported path.

## Purpose and boundary

The plugin registers missing pieces of the Final surface only:

- agent `final` (parent router) — only if no `final` agent already exists;
- commands `/final` and `/finalcode` — only if absent.

Existing user-defined and repo-local definitions always win; repeated
initialization is idempotent. The plugin contains no capability logic, no
tool/chat/permission hooks, and grants **no verdict, approval, or
certification authority**. Capability boundaries are unchanged: Final routes,
FinalCode produces the verdict artifact of record (including its pre-read
credential gate and Security Proof semantics), FinalHarness evaluates
controls/approvals, FinalVerify replays envelopes, FinalReview reviews change
sets, FinalSecurity scans read-only, FinalDeploy prepares releases and always
refuses execution. Registration is never a Security Proof and Class 0
evidence is never elevated by this plugin.

## Compatibility (evidence-based, OpenCode v2.5.1)

| Surface | Evidence on installed v2.5.1 (2026-12-18) | Notes |
|---|---|---|
| Binary | `opencode v2.5.1` at `/usr/bin/opencode` → `/usr/lib/opencode/opencode` | Older notes cited v2.4.5; that version is superseded locally |
| V2 `Plugin.define` / transforms | **Absent**: zero `Plugin.define` and zero `chat.message` occurrences in the installed binary | Not used. Older-runtime claims must not be assumed |
| Plugin entrypoint | **Live-verified (P31)**: the v2.5.1 TUI imports the module (`loading plugin … entrypoint=file://…`) and invokes `setup(app)`. The `server` factory is **not** invoked in TUI or `debug` paths. `setup(app)` exposes `agent.transform` (registry with `get`/`update`) and `command.transform` (registry with `add`) | `server` remains exported for hosts that instantiate it and for unit tests |
| Agent registration | **Live-verified (P31)**: with no repo-local `final` definition, the plugin registers `final` through `agent.update`; it appears in the TUI agent picker as `Final`. An existing `final` agent is never replaced (repo-local definition wins in the collision project) | Additive only; prompt/description/mode come from the plugin definition when missing |
| Command registration | **Live-verified (P31)**: `/final` and `/finalcode` appear exactly once in the TUI slash filter when repo-local command files are absent. With repo-local files present, their definitions remain effective (collision project) | `/finalcode` keeps its internal-stage description; user/repo-local definitions take precedence |
| Server `config` hook | Not invoked by the v2.5.1 TUI (the factory never runs). Semantics remain unit-tested with mock configs (`node --test final.test.mjs`) | Retained for hosts that do instantiate the server factory |
| Agent discovery | **Live-verified**: `final` listed by `opencode debug agents` in-repo and in scratch projects. Project convention is `.opencode/agent/` (singular) on 2.5.1; no migration to `.opencode/agents/` is warranted (global config separately uses `~/.config/opencode/agents/`) | Agent content/identity preserved |
| Skills API | Presence-based discovery (`skills/<name>/SKILL.md`), unchanged | No plugin dependency |
| Node | >= 18 (ESM); verified on Node v26.13.1 | `node --check` + `node --test` pass |

Isolation note: on v2.5.1, `HOME`/`XDG_CONFIG_HOME`/`XDG_DATA_HOME` overrides
plus `--standalone` do isolate scratch configs (unlike the v2.4.5 probes in
P20, which could not redirect discovery). Non-standalone commands talk to the
background service and read the real global config — use `--standalone` for
scratch validation.

## Packaging decisions

- Package name: `final-opencode-plugin` (unscoped, private until owner
  publication decision). Version `0.2.0` (P25 functional registration;
  independent of capability/contract versions). Dependencies: **none**.
- Install behavior (when published): standard OpenCode plugin load from
  `plugin/final.js`; upgrade = reinstall same-or-newer semver; plugin absence
  is safe at any time (uninstall never affects Skills or repo-local
  registration).
- Permissions: registration only (setup transforms on v2.5.1; `config` hook
  on hosts that instantiate the server factory); it fails safe (no-op on a
  malformed or foreign host API) and can never grant execution authority.

## Verification performed (P25, P31)

1. `node --check plugin/final.js` — pass.
2. `node --test plugin/final.test.mjs` — pass (mock configs and mock host
   registries: registration, collision preservation, idempotence,
   malformed-config/host no-op, thin surface).
3. Live import: scratch standalone TUI logs `loading plugin` for
   `.opencode/plugins/final.js` on v2.5.1.
4. Live setup invocation (P31): the TUI calls `setup(app)`; a scratch copy
   recorded the call while the `server` factory stayed uncalled.
5. Live registration (P31): in an isolated scratch project with no repo-local
   Final files, `/final` and `/finalcode` appear exactly once in the TUI slash
   filter and `Final` appears in the agent picker.
6. Live collision (P31): in a scratch project with repo-local Final files,
   their agent prompt and command descriptions remain effective.
7. Live discovery: clean-copy standalone `debug agents` lists `final` from
   `.opencode/agent/final.md`; in-repo `debug agents` lists `final`.
8. Plugin-absent path unchanged: repo-local agent/commands and all Skills
   work without the plugin (full regression green with plugin uninstalled
   globally — it was never installed).

## Known limitations

- The v2.5.1 host never invokes the `server` factory, so that path cannot be
  live-verified here; `setup(app)` is the verified entrypoint. The `config`
  hook remains covered by unit tests only.
- A completed model turn could not be exercised in the isolated scratch
  environment (free-usage limit); registration evidence comes from TUI
  boot/render hooks, not from a model response.
- Verified only on OpenCode v2.5.1 / Linux / Node 26 locally. No universal
  compatibility is claimed for other versions or platforms.
- npm publication remains an owner operation; `opencode plugin add` accepts
  only npm/Git specifiers (local-path installs are not supported by that CLI).
