# Final plugin — design and compatibility (P8)

**Status: design + local scaffold. Not published.** Publishing to npm is an
explicit owner operation (D8.33 §12) and is not performed by the agent.

## Purpose and boundary

The plugin is optional sugar over the standalone Skills: it registers the
`final` agent and the `/final` command. It grants **no verdict authority**:
capabilities compute verdicts exactly as they do without the plugin, and
the plugin must never reinterpret or override them. Plugin absence must
not disable any capability (proven path: P3b router skill + repo-local
`.opencode/commands/final.md` / `.opencode/agent/final.md`).

## Compatibility matrix

| Surface | Verified baseline | Notes |
|---|---|---|
| OpenCode | v2.4.5 (locally installed, D8 blueprint verification) | Plugin export shape `export default { id, server }` confirmed in-environment (existing local plugin) |
| Agent/command registration | **UNVERIFIED (D8.36/D8.37):** repeated isolated probes (temp config dirs via XDG_CONFIG_HOME, OPENCODE_CONFIG_DIR, and HOME overrides) did not redirect plugin discovery on OpenCode v2.4.5 — the CLI continued to read the real global config (pre-existing plugin listed, temp plugin never loaded), so a config-hook registration attempt could not be honestly verified without mutating the user's global configuration. `opencode plugin add` accepts npm/Git specifiers and writes global config (not exercised). Repo-local registration IS verified: `.opencode/agent/final.md` makes `final` discoverable (`opencode debug agents` in-repo: present). Decision (D8.37): repo-local `.opencode/` files are the supported registration path; the plugin remains an inert, load-safe scaffold until registration is verified on a scratch global config approved for the purpose |
| Skills API | Capability discovery remains presence-based (`skills/<name>/SKILL.md`) | No plugin dependency for discovery |
| Node | >= 18 (ESM) | `plugin/package.json` engines field |

## Packaging decisions (delegated D8.33 §5, recorded here)

- Package name: `final-opencode-plugin` (unscoped, private until owner publication decision).
- Versioning: semver, `0.1.0` scaffold; independent of capability/contract versions (D7 §9 independence rule).
- Dependencies: **none** — stdlib/runtime-only, matching the ecosystem's no-mandatory-dependency rule.
- Install behavior (when published): standard npm/on-demand OpenCode plugin load from `plugin/final.js`; upgrade = reinstall same-or-newer semver; plugin absence safe at any time (uninstall never affects Skills).
- Permissions: plugin hooks, when added, must remain observational/routing only; permission hooks if ever used fail closed and never grant execution authority the Skills do not already enforce via `artifact_policy.py`.

## Verification required before enabling registration

1. Confirm agent/command registration API on the target OpenCode version (docs + local probe).
2. `node --check final.js` + load test in OpenCode with plugin present AND absent (plugin-absent regression: `/final` via repo-local command file still works — P3b path).
3. Confirm no verdict bytes/exit codes change with plugin loaded.
