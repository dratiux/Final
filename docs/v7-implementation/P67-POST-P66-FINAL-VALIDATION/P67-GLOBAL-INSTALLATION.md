# P67 Global Installation

## 1. Installed skill

| Check | Result |
|---|---|
| Path | `/home/dratiux/.agents/skills/final` |
| Exists | YES |
| Source | Installed from `dratiux/final` by the Skills CLI (P66) |
| Contents | `SKILL.md`, `references/` (6), `scripts/` (Final tools) and `scripts/engines/` (full engine set, tests, rules, integration) |
| `references/stage-registry.json` | Present; **byte-identical** to `specs/final/registry.json` |
| W007 correction | Present in the installed `security-gate.md` |
| Repository dependency | None: `resolve_registry()` returns the packaged copy from an arbitrary directory |

## 2. References

All required **runtime** files exist and resolve. Documentation cross-references that name repository-only paths (e.g. `specs/final/registry.json`, `skills/final-verification/references/...`, `docs/p32-...`) do not resolve inside a standalone install. This is a **non-runtime documentation limitation**, not a runtime defect; the runtime tools do not read those paths. Recommended future fix: rewrite repository-only references as links to the Final repository.

## 3. Other skills

26 skills are installed globally (including `final`). Only `final` was removed and reinstalled in P66; the other 25 were untouched. No unrelated skill was modified in P67.

## 4. Reinstallation in P67

**Not performed** - the installed copy is current (contains the P66 corrections and the packaged registry). No stale or corrupt copy was found.

## 5. Host registration

The installed skill is discoverable by OpenCode v2.5.1 as a skill. The `final` *agent* is a repository-local registration and is discovered in repository context (verified). No `--agent '*'` expansion was used.

## 6. Cleanup

`__pycache__` generated inside the installed skill by validation runs was removed; no source file was changed.
