# Final plugin — design and compatibility

**Status: functional registration plugin, private/unpublished.** Publishing to
npm is an explicit owner operation and is not performed here. The plugin is
optional sugar: capabilities remain fully usable as standalone Skills and via
repo-local `.opencode/` registration without it. Repo-local registration remains
the primary supported path.

## Purpose and boundary

The plugin registers missing pieces of the Final surface only:

- agent `final` (parent product and workflow orchestrator) — only if absent;
- commands `/final` and the eight stage commands `/final-discovery` …
  `/final-delivery` — only if absent.

Existing user-defined and repo-local definitions always win; repeated
initialization is idempotent. The plugin contains no capability logic, no
tool/chat/permission hooks, and grants **no verdict, approval, or certification
authority**. Approval authority belongs to the governance engine in
`skills/final/scripts/governance.py`; the plugin cannot create, validate or
consume an approval. Registration is never a Security Proof.

## Compatibility (evidence-based, OpenCode v2.5.1)

| Surface | Evidence | Notes |
|---|---|---|
| Entrypoint | P31: instrumented scratch copies logged `setup-invoked` while the `server` factory stayed uncalled in TUI/debug paths | Registration lives in `setup(app)` |
| Agent registry | `agent.transform(cb)` with `get`/`update` | Existing `final` agent is never replaced |
| Command registry | `command.transform(cb)` with `add` | Additions occur once per registry |
| V2 `Plugin.define` / `chat.message` | Absent from the installed binary (P25/P31 probes) | Not used |
| Agent discovery | Live: `opencode --standalone debug agents` in an isolated scratch project lists `final` (P39, v2.5.1) | Repo-local `.opencode/agent/final.md` |
| Command discovery | Structural: command files, generator `--check`, installer suite, and plugin unit tests | The TUI slash filter was verified in P31 for the earlier two-command surface; the nine-command listing was not re-verified live in P39 |
| Node | >= 18 (ESM); verified on Node 26 | `node --check` + `node --test` (14/14) |

Isolation note: on v2.5.1, `HOME`/`XDG_*` overrides plus `--standalone` isolate
scratch configs. Non-standalone commands read the real global config.

## Packaging decisions

- Package name: `final-opencode-plugin` (unscoped, private until owner
  publication decision). Version `0.2.0` (independent of product/contract
  versions). Dependencies: none.
- Install behavior (when published): standard OpenCode plugin load from
  `plugin/final.js`; plugin absence is safe at any time.
- Permissions: the only hooks are registration; they fail safe (no-op on
  malformed host APIs) and can never grant execution authority.

## Verification performed

1. `node --check plugin/final.js` — pass.
2. `node --test plugin/final.test.mjs` — **14/14 pass** (registration of all
   nine commands, collision preservation, idempotence, malformed-host no-op,
   registry consistency against `specs/final/registry.json`, no authority
   surface).
3. Live agent discovery in an isolated OpenCode v2.5.1 scratch project (P39).
4. Installer suite installs the nine command files across hosts structurally.

## Known limitations

- Command discovery for the nine-command surface is not live-verified in an
  interactive TUI session in P39; only the agent listing was run headlessly.
- Verified only on OpenCode v2.5.1 / Linux / Node 26 locally. No universal
  compatibility is claimed for other versions or platforms.
- npm publication remains an owner operation; `opencode plugin add` accepts
  only npm/Git specifiers (local-path installs are not supported by that CLI).
