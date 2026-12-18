# P32-H — Plugin and Host Integration Assessment

**Type labels:** FACT · APPROVED · PROPOSAL · INFERENCE · OPEN · DEFERRED
**Status:** assessment only; no host or plugin change was made in P32.

## 1. Current plugin implementation (FACT)

`plugin/final.js` (97 lines on `main`) exports `{ id: "final.opencode", server: FinalPlugin, setup() {} }`. `FinalPlugin` returns a `config` hook that adds a missing `final` agent and missing `/final` + `/finalcode` commands. On OpenCode v2.5.1 the host does not instantiate the `server` factory; it invokes `setup(app)` (P31 root cause, proven with instrumented scratch copies).

P31 fix `94bf329` (not integrated into `main`):
- `setupFinal(app)` called from `setup(app)`.
- Agent: `app.agent.transform((agent) => …)`; if `agent.get("final")` exists, skip (existing definition wins); otherwise `agent.update("final", prev => mutate description/mode/prompt)`.
- Commands: `app.command.transform((command) => …)`; guard `command.add`; module-level `registeredCommandRegistry` ensures once-per-registry; adds `final` and `finalcode`.
- Every failure path is a no-op inside `try/catch`.
- Tests: 13/13 pass (re-run in this session in `/tmp/opencode/p31-fix`).

### Supported OpenCode API evidence (as recorded by P31; source-verified in the branch)

| API | Evidence | Status |
|---|---|---|
| `export default { id, server, setup }` accepted | Host imports the module; `setup` invoked | FACT (P31 live TUI/debug probes) |
| `setup(app)` entrypoint | Instrumented copy logged `setup-invoked`; `server` factory never invoked in TUI/debug paths | FACT (P31) |
| `app.agent.transform(cb)`, registry `get`/`update` | Agent discovery after fix (`final` in picker; `debug agents`) | FACT (P31) |
| `app.command.transform(cb)`, registry `add` | `/final` + `/finalcode` appear exactly once in TUI slash filter | FACT (P31) |
| V2 `Plugin.define` / `chat.message` transforms | Absent from the v2.5.1 binary | FACT (P31/P25 probes) |

Live validation boundary: P31 verified TUI discovery on v2.5.1. P32 did not re-run a TUI session. No claim is made for other OpenCode versions or for the npm-installed plugin path (the plugin is unpublished).

## 2. Registration architecture target (PROPOSAL)

| Surface | Registration mechanism | Notes |
|---|---|---|
| `/final` | Host command file (`hosts/<host>/commands/final.md` / `.toml`) and plugin fallback | Primary command |
| 8 stage commands | Same mechanism: `final-discovery` … `final-delivery` | Each template: run one stage, validate prerequisites, stop for approval |
| Agent identity `final` | OpenCode agent file + plugin fallback | Prompt references the orchestrator skill, not old capabilities |
| Stage skill discovery | Presence-based `skills/final-<stage>/SKILL.md` | No plugin involvement; `npx skills add` / installer symlinks |
| Shared Project State | No registration; commands instruct the skill to read/write via `project_state.py` | Plugin holds no state authority |
| Approval boundaries | No registration; templates and skills state that the stage stops and requests approval | Plugin can never grant approval |

### Single source of truth for host surfaces (PROPOSAL)

Command descriptions/templates currently exist in at least four places (repo-local `.opencode/`, host mirrors, Gemini TOMLs, plugin constants). v7 would multiply this by nine commands. Proposal: stage command metadata lives only in `specs/final/registry.json` (`stages` section: id, display name, command, skill path, one-line description); a stdlib-only generator `scripts/generate-host-surfaces.py` emits the host files and the plugin table; CI runs it with `--check` to fail on drift. This preserves the existing "one registry authority" invariant and avoids hand-maintained duplication.

## 3. Duplicate-registration prevention (FACT + PROPOSAL)

- Existing: agent registered only if `get("final")` is falsy; commands only if absent (config hook) or once per registry (P31 transform); collision tests preserve repo-local definitions (P31 `proj-collision`).
- Target: same rules for nine commands; one registry guard per transform; no re-registration on repeated setup; plugin absence never disables skills or repo-local files.
- Required new tests: all nine commands added exactly once; existing `final-discovery` definition preserved; repeated setup idempotent; malformed `app` no-op; plugin cannot create approvals or write state.

## 4. Host-by-host assessment (FACT where cited; limitations explicit)

| Host | Adapter assets | Command support | Skill support | Live validation status | v7 implication |
|---|---|---|---|---|---|
| **OpenCode** | `.opencode/agent/final.md`, `.opencode/commands/*.md`; `hosts/opencode/**` mirrors | Native command files | Documented skills paths | Agent/command discovery live-verified v2.5.1 (P31); plugin registration verified only with the P31 branch | Primary host. Nine command files + agent; plugin optional. |
| **Claude Code** | `hosts/claude-code/README.md`; installer symlinks skills | No command files installed | `.claude/skills/<cap>/` → `/<cap>` | Structural/unit only; no live session claimed | Stage commands are not available as slash commands; the nine skills are exposed as `/<skill>`. Limitation must be documented, not hidden. |
| **Cursor** | `hosts/cursor/README.md`; `.cursor/rules/final-<cap>.mdc` + `AGENTS.md` block | No native commands | Pointer rules only | Structural/unit only; no Cursor runtime installed | Users get rules context, not stage commands. |
| **Codex CLI** | `hosts/codex/README.md`; `AGENTS.md` managed block | No native commands | Managed-block instructions | Structural/unit only; binary present, no live session | Same limitation. |
| **Gemini CLI** | `hosts/gemini/README.md`, `commands/*.toml`; installer copies TOMLs + skills | TOML commands supported | `.gemini/skills/` symlinks | Structural/unit only; no Gemini runtime; lifecycle risk R-9 (upstream replaced by Antigravity for some users) | Nine TOML commands can be installed; longevity risk recorded. |

No host other than OpenCode has live evidence. v7 documentation must state exactly this.

## 5. P31 integration assessment (INFERENCE + PROPOSAL)

Facts: `94bf329` is 1 commit ahead of `main`, not pushed, not tagged; v6.2.1 release already exists at `2d234ac`; branch tests pass 13/13; the fix concerns the plugin only.

Options:

| Option | Pros | Cons | Assessment |
|---|---|---|---|
| A. Merge P31 into `main` now, no new tag | Small verified fix lands; v7 builds on correct registration; no release churn | `main` moves beyond the v6.2.1 tag without a release | **Recommended**: lowest risk, keeps v7 from inheriting a known defect |
| B. Publish v6.2.2 with the fix | Correct user-facing patch; tag matches code | Another release; plugin is unpublished anyway; delays v7 | Acceptable only if the owner wants a quick patch |
| C. Fold the fix into the v7 branch | One release | v7 is large; defect stays in `main` while v7 is built; harder bisect | Not recommended as the sole path |
| D. Do nothing | No churn | Known registration defect persists; v7 plugin work starts from a broken base | Rejected |

The fix's registered surface (`/final` + `/finalcode`) will be superseded by the v7 surface (`/final` + eight stage commands + no `/finalcode`), so the commit must be **adapted**, not merged unchanged into the final v7 plugin. Merging it first preserves its tests and history; the v7 plugin then extends the tested `setupFinal` structure.

## 6. Host-specific limitations to document in v7

- Slash commands exist only where the host supports command files (OpenCode, Gemini CLI). Claude Code, Cursor and Codex CLI rely on skills/rules/managed blocks.
- The plugin is OpenCode-only and unpublished; skills remain the universal installation path.
- Desktop/UI-specific behavior of OpenCode is untested (existing README limitation).
- No host guarantees cross-session memory; Project State artifacts are the resume mechanism.
- The protected TCB install is Linux-only in practice and requires admin.

## 7. Open questions (OPEN)

- O-P32-16: whether to ship generated host surfaces (`generate-host-surfaces.py`) in v7 or keep hand-maintained files with a consistency test only. Proposal: generate + `--check`.
- O-P32-17: whether `/finalcode` remains as a hidden internal alias for maintainers after v7. Proposal: remove from the user-facing surface; keep the engine directly invocable by scripts if needed.
- O-P32-18: plugin publication (npm) remains owner-deferred; v7 does not require it.
