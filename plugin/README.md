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
| Server plugin shape | Live: installed global `herdr.opencode` uses `export default { id, server, setup }`; scratch-config logs show `loading plugin … entrypoint=file://…` for project `.opencode/plugins/final.js` | This plugin uses exactly that shape with a single `config` hook |
| Factory/config-hook invocation | **Not live-triggerable in the P25 sandbox**: `run` dies on the free-usage limit before session execution; `serve`/`debug` import the module but do not instantiate the factory; `mini` under a pseudo-TTY also did not invoke it. Semantics are unit-tested (`node --test final.test.mjs`, 7/7) | Treat live factory invocation in interactive TUI sessions as unverified on 2.5.1 until re-probed there |
| Agent discovery | **Live-verified**: `final` listed by `opencode debug agents` in-repo (background service) and in a clean-copy standalone scratch project. Project convention is `.opencode/agent/` (singular) on 2.5.1; no migration to `.opencode/agents/` is warranted (global config separately uses `~/.config/opencode/agents/`) | Agent content/identity preserved; plugin adds the agent only when missing |
| Commands | Repo-local `.opencode/commands/final.md` + `finalcode.md` are the verified path. Plugin registers `/final` + `/finalcode` through the config hook only when absent (unit-tested) | No duplicate registration when repo-local files exist |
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
- Permissions: the only hook is `config` registration; it fails safe (no-op
  on malformed config) and can never grant execution authority.

## Verification performed (P25)

1. `node --check plugin/final.js` — pass.
2. `node --test plugin/final.test.mjs` — 7/7 pass (mock configs: registration,
   collision preservation, idempotence, malformed-config no-op, thin surface).
3. Live import: scratch standalone `run` logs `loading plugin` for
   `.opencode/plugins/final.js` on v2.5.1.
4. Live discovery: clean-copy standalone `debug agents` lists `final` from
   `.opencode/agent/final.md`; in-repo `debug agents` lists `final`.
5. Plugin-absent path unchanged: repo-local agent/commands and all Skills
   work without the plugin (full regression green with plugin uninstalled
   globally — it was never installed).

## Known limitations

- Server factory / config-hook invocation not live-verified on v2.5.1 in
  this environment (see table); re-probe in an interactive TUI session with
  an available model/provider before claiming live registration.
- Verified only on OpenCode v2.5.1 / Linux / Node 26 locally. No universal
  compatibility is claimed for other versions or platforms.
- npm publication remains an owner operation; `opencode plugin add` accepts
  only npm/Git specifiers (local-path installs are not supported by that CLI).
