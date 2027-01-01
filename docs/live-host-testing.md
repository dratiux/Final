# Live-host verification checklist

Use this repeatable protocol to promote a host (Claude Code, Codex CLI,
Cursor, Gemini CLI, or OpenCode) from **structural/unit only** to **live
verified** in [hosts.md](hosts.md).

Never mark a host live-verified based on file-layout or unit tests alone.
Every claim must cite the exact host version, platform, commands run, and
observed output.

## Pre-flight

1. Use a clean, disposable scratch repository (not a production repo).
2. Capture the exact environment:
   - Host name & version (e.g. `claude --version`, `codex --version`, `gemini --version`, `opencode --version`).
   - OS, Python version (`python3 --version`), Node version (`node --version`).
   - Final commit/tag being tested.

## Checklist (run in order)

| Step | Action | Pass criteria | Record |
|---|---|---|---|
| 1. Install | Run `npx skills add dratiux/Final -y --agent '<host>'` (or `python3 scripts/install-hosts.py --host <host> --apply`). | Exits `0`; all 9 skills installed. | Exact command + stdout snippet |
| 2. Verify | Run `python3 scripts/verify-installation.py --skills-dir <dir> --version <ver> --repo <checkout>`. | Exits `0`, 0 errors. | Command + exit code |
| 3. Discovery | Start a fresh host session in the scratch repo. Check `/final` or skill listing. | `final` and all 8 stage skills are visible/invocable. | Screenshot or exact CLI output |
| 4. Single-stage stop | Run `/final-discovery` on a tiny prompt (e.g. `"add a hello CLI"`). | Produces Discovery output, asks/reports next step, and **stops** without starting Requirements. | Excerpt showing stop |
| 5. Helper script | From the session, ask the agent to run `python3 "<skill-dir>/scripts/engines/code_review.py" --self-test` (or host-neutral `SKILL_DIR`). | Exits `0` with `code_review self-test OK`. | Exact command + output |
| 6. Uninstall | Run `python3 scripts/install-hosts.py --host <host> --uninstall` (or remove installed skills cleanly). | Leaves unrelated host config/files untouched. | Before/after directory listing |

## Evidence template

Copy into a PR description or release notes when updating [hosts.md](hosts.md):

```text
Host: <name> <version>
Platform: <os/arch> | Python <ver> | Node <ver>
Final ref: <tag or commit>
Date (UTC): <YYYY-MM-DD>
1. Install:    PASS / FAIL — <command & summary>
2. Verify:     PASS / FAIL — <exit code>
3. Discovery:  PASS / FAIL — <observed skills/commands>
4. Stop rule:  PASS / FAIL — <did not auto-advance>
5. Helper:     PASS / FAIL — <code_review --self-test output>
6. Uninstall:  PASS / FAIL — <unrelated files preserved>
Limits / not-evaluated: <anything skipped, e.g. Desktop UI, global scope>
```
