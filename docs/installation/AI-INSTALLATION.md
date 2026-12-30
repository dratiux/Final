# AI agent installation guide

This document is the authoritative, step-by-step installation procedure for
an AI agent (OpenCode, Codex CLI, Claude Code, Gemini CLI, Cursor, or any
other agent with shell and file access) to install Final for the owner.
The short copy-ready prompt in the README points here. Humans follow
[installation.md](../installation.md).

**Scope of this document.** It covers installation, verification, and
removal of the core nine Final skills, plus one optional integration
(the OpenCode plugin). It does not cover authentication setup — see
[installation.md](../installation.md) — and it never invents commands:
every command in this document exists in this repository and is listed in
the evidence tables below.

## 1. What Final is

Final is a practical AI Skill workflow: nine skills (the parent `final`
plus one skill per stage of an eight-stage lifecycle: Discovery,
Requirements, Architecture, Design, Planning, Development, Verification,
Delivery) plus small deterministic helper scripts they use. An agent that
has the skills installed runs the workflow by following the skills; no
other Final component is required for that.

## 2. Supported targets — with evidence

| Target | How it works | Evidence / verified limit |
|---|---|---|
| Any Skills-compatible host | The Skills CLI installs the skill set into `.agents/skills/` (project) or `~/.agents/skills/` (global) and exposes it to the agents it detects in place. | **Live-verified** against the public registry: `npx skills add dratiux/Final` installed all nine skills with correct versions and a `skills-lock.json` (checked 2026-12-25). |
| From the repository checkout (any host) | `scripts/install-hosts.py` links or copies the `skills/` tree into the host's surface. | Installer unit-tested for **OpenCode** (agent discovery live-verified on v2.5.1), **Claude Code**, **Cursor**, **Codex CLI**, **Gemini CLI** (structural/unit only — no live session claimed for the last four; Gemini upstream lifecycle risk R-9 is recorded in [hosts.md](../hosts.md)). |
| Without CLI or installer | Manual copy of `skills/<id>/` into the agent's skills directory. | No tooling to verify a manual layout; the verifier in §9 detects what it can. |
| OpenCode plugin (`plugin/`) | Optional registration sugar on top of OpenCode: registers the `final` agent and the `/final` + eight stage commands **if they are not already present**. | **Not installable via any CLI today.** It is unpublished and `private: true`; `opencode plugin add` accepts npm or Git specifiers, not local paths. The repo-local registration (`.opencode/agent/final.md`, `.opencode/commands/*.md`) is the supported OpenCode path, and it ships with every install method that includes the `opencode` host. Installing the plugin is an owner decision and is documented honestly as unavailable in this guide. |

**Honesty rule.** Never claim a host is *live-tested* unless the table says
so. "Structurally validated" and "unit-tested" are distinct statuses and
must be reported as such.

## 3. Environment detection

Run these checks from the working directory, in order. All are read-only.

1. **Is this a Final repository checkout?** `ls skills/final/SKILL.md
   version.json scripts/install-hosts.py` succeeds and `git -C . rev-parse
   --is-inside-work-tree` is `true`.
2. **Which toolchains are present?**
   - `python3 --version` → needed only for the multi-host installer and the
     verifier (standard library only, Python ≥ 3.9).
   - `node --version` / `npx --version` → needed only for the Skills CLI
     (Node ≥ 18, npm ≥ 9) and the OpenCode plugin.
   - `git --version` → needed only for clone-from-repository flows.
3. **Which host is the acting agent?** Detect from the environment
   variables the agent process exports (its own runtime). Typical signals:
   `OPENCODE_*` variables and a `.opencode/` directory → OpenCode;
   `CURSOR_*` or `.cursor/` → Cursor; `CLAUDE_CODE*` or `CLAUDE_*` →
   Claude Code; `GEMINI_*` or `.gemini/` → Gemini CLI; `CODEX*` or
   `.codex/` → Codex CLI. When the acting agent *is* the host, project
   scope installs the host surface into the current directory.
4. **Which Skills directories exist?** (project and global, whichever is
   in scope)
   - `.agents/skills/` (or `~/.agents/skills/`) — the Skills CLI location.
   - `<host>/skills/<capability>` — the multi-host installer locations
     (for example `.opencode/skills/`, `.claude/skills/`, `.gemini/skills/`).
   - Existing `final`, `final-discovery`, …, `final-delivery` entries in any
     of these are **existing installations** — inspect before touching
     (§5, step 2).
5. **Is an OpenCode plugin present?** Project: `opencode.json` with a
   `plugin` array entry for `final` (or an `openCode.plugin` object).
   Global: `~/.config/opencode/opencode.json`. If a `final` plugin entry
   exists, treat it as an existing installation.
6. **Any Final repository clone already present?** If the working
   directory is not a clone but a `final` repository checkout is expected
   (owner keeps one), ask; do not clone silently into an arbitrary path.

**Scope rule (one question if ambiguous).** Project and global are the two
scopes. If the owner's instruction names one, use it. If ambiguous, ask
exactly one question: "Project scope (this folder only) or global scope
(every project, `~` install)?" If the owner declines to choose, use project
scope and say so in the report.

**Unknown environment.** If the acting agent matches none of the known
hosts and no Skills directory is discoverable, still install the nine
skills through whichever mechanism is available (Skills CLI first;
otherwise manual/clone), verify with §9, and report the host as
**Not supported (host detection: none matched)** — never claim adapter
support that does not exist in §2.

## 4. The core install (always this unit)

**The nine skills install as one coherent unit, never a subset:**

| # | Skill id | Role |
|---|---|---|
| 0 | `final` | Parent orchestrator; routes to the stages; the only required entry point. |
| 1 | `final-discovery` | Stage 1 — Discovery |
| 2 | `final-requirements` | Stage 2 — Requirements |
| 3 | `final-architecture` | Stage 3 — Architecture |
| 4 | `final-design` | Stage 4 — Design |
| 5 | `final-planning` | Stage 5 — Planning |
| 6 | `final-development` | Stage 6 — Development |
| 7 | `final-verification` | Stage 7 — Verification |
| 8 | `final-delivery` | Stage 8 — Delivery |

If an inspection step finds that only a subset is present, install the
**missing** skills (the unit is what is missing), and record the pre-existing
partial state in the report. Do not delete or re-version files the owner
already has; conflicts are reported, never silently overwritten.

### 4.1 Method A — Skills CLI (preferred when Node ≥ 18 + npm ≥ 9)

```bash
npx skills add dratiux/Final -y          # project scope → .agents/skills/
npx skills add dratiux/Final -g -y       # global scope → ~/.agents/skills/
npx skills add dratiux/Final --list      # list, install nothing
```

- `-y` skips the CLI's own confirmations; it does not bypass the conflict
  behavior of the other methods below.
- The lock file `skills-lock.json` is written next to the install; it
  records per-skill source commit and content hash. Keep it: updates use it.
- The CLI writes into `.agents/skills/` regardless of host; the host
  discovers the skills itself (the CLI reports which installed agents it
  found). A host with no Skills discovery is not auto-supported by this
  method — fall back to method B using the repository (clone it first if
  needed) or method C into the host's own skills directory.

### 4.2 Method B — Multi-host installer from the repository

Requires: a Final checkout (this checkout, or a fresh clone of
`https://github.com/dratiux/Final`) and Python ≥ 3.9 (standard library only).

```bash
# 1) DRY RUN — always this first; the CLI default is dry-run (no writes).
python3 scripts/install-hosts.py --host <host> \
    [--scope project|global] [--target DIR] [--repo REPO_DIR]

# 2) Apply (identical arguments).
python3 scripts/install-hosts.py --host <host> ... --apply
```

| `<host>` | What it installs |
|---|---|
| `opencode` | Repo-local/OpenCode registration: `agent/final.md`, the nine command files, and a `skills/` symlink per capability (project: `.opencode/*`; global: `~/.config/opencode/*`). |
| `claude-code` | `<root>/.claude/skills/<cap>` symlink per capability (global: `~/.claude/skills/<cap>`). |
| `cursor` | `.cursor/rules/final-<cap>.mdc` pointer rules + a managed block in `AGENTS.md` (global: `~/.cursor/rules/`). |
| `codex` | Managed block in `AGENTS.md` (global: `~/.codex/AGENTS.md`). |
| `gemini` | Managed block in `GEMINI.md`, `.gemini/skills/<cap>` symlinks, `.gemini/commands/*.toml`. |

Multiple `--host` flags install several hosts in one run. `--target DIR`
sets the project root (default: current directory) or the global root
(default: `$HOME`). `--repo DIR` points at a different Final checkout.

**Safety guarantees (baked into the installer — rely on them):**

- **Dry-run is the default**; without `--apply`, nothing is written, not
  even the install journal.
- **Conflicts abort with exit 2 and zero mutations**: differing user-owned
  files, retargeted symlinks, user-modified journal-owned files, duplicate
  or malformed managed-block markers.
- **Managed blocks** (`<!-- final:begin -->` … `<!-- final:end -->` in
  `AGENTS.md` / `GEMINI.md`) preserve all content outside the block
  byte-for-byte; the journal restores prior blocks on uninstall.
- **Journal** `<target>/.final-host-install.json` records every owned
  artifact; a mid-install failure rolls back this run's work before
  returning 1.
- **Idempotent**: re-running with identical inputs is a no-op.
- Exit codes: 0 ok · 1 verification mismatch / rolled-back apply failure ·
  2 conflict or usage error (no writes).

### 4.3 Method C — Manual copy (fallback)

Copy the directory for **each** of the nine skills from the checkout:

```
skills/<skill-id>/   →   <skills directory>/<skill-id>/
```

preserving the `<skill-id>/SKILL.md` layout (and any files a skill ships
with: `scripts/` for most stages, `references/` for `final-discovery`,
`scripts/engines/` for `final`). The `<skills directory>` is wherever the
host scans: method A's `.agents/skills/`, method B's host surface, or any
other location documented as skills-scanned by the host.

If the host scans no known location, ask the owner for its skills
directory instead of guessing.

**All three methods install the same unit.** A later verification is
identical regardless of method (§9); that is what proves the install
happened, not the method's own success output.

## 5. Existing installations and conflicts

Before any write:

1. List every existing Final artifact (§3, step 4–5): each skill
   directory, each host-surface entry, each plugin entry.
2. **Compare versions**: each `skills/<id>/SKILL.md` carries a `Version:`
   line. Existing version ≠ target version → present as a *conflict or
   upgrade candidate*. Upgrading means owner approval first; then the
   Skills CLI path is `npx skills update dratiux/Final -y` (uses
   `skills-lock.json`); the installer path is a re-run of method B with
   `--apply` (journal-owned files may be updated, user-modified ones
   conflict); the manual path is a documented replacement of the skill
   directory.
3. **Inspect conflicts before deciding** — never overwrite an existing
   skill directory, file, plugin entry, or config without owner approval.
   Report each conflict with its exact path and why.
4. **Never remove** an existing plugin, skill, or config entry outside
   this document's own §8 removal procedure, and never as an "upgrade
   step."
5. If the target location already contains an intact, version-matching
   Final install, report **Already installed and verified** and run §9
   anyway — verification is mandatory either way.

## 6. Optional integration: the OpenCode plugin

Layered on the core, installed **only when all of** these hold:

1. The acting host is OpenCode (project has `.opencode/` or the global
   root does; or OpenCode environment variables are present).
2. The owner wants the integration (or explicitly approved "install
   supported integrations if applicable").
3. The plugin artifacts exist in a Final checkout (`plugin/final.js`,
   `plugin/package.json`, `plugin/README.md`).
4. No conflicting `final` plugin entry exists in scope (inspect per §5).

**Current state, stated honestly: the plugin is not installable via any
CLI today.** It is `private: true`, unpublished, and `opencode plugin add`
accepts only npm/Git specifiers, not local paths. The two supported forms
of the OpenCode integration are:

- **Repo-local registration (default, recommended).** The `opencode` host
  surface of method B: `.opencode/agent/final.md` + `.opencode/commands/*.md`
  (+ `skills/` symlink per capability). In a repository checkout, these
  files are already the working registration; installing the host surface
  into a *different* OpenCode project links them there.
- **Plugin (unavailable to agents, for the record).** Registers the
  `final` agent and the nine commands *if absent* — it is thin
  registration sugar and adds no capability the skills do not carry; it
  never works without the skills. Because it is unpublished, an
  agent must report integration status as **Not installable (plugin
  unpublished)** and must not fabricate an install command, a package
  name, or a success.

**If the owner still asks for the plugin**: report the limitation from
`plugin/README.md` (npm publication is an owner operation), and do not
work around it (no copying into the plugin directory, no npm publish, no
invented flags).

### 6.1 The four plugin decision cases the verifier distinguishes

| Case | Detection | Report status |
|---|---|---|
| Not detected as OpenCode host | §3 host check: OpenCode not among signals | `plugin: not-applicable (host)` |
| OpenCode host, core skills missing | `final` skill absent in scope | `plugin: blocked (core skills absent — install core first)` |
| OpenCode host, no plugin entry | No `final` in `opencode.json` / global `opencode.json` `plugin` array | `plugin: not-installed (registration surface present if opencode host installed)` |
| OpenCode host, plugin entry present | Entry found; read `plugin/package.json` `version` if locatable | `plugin: present (vX)` or `plugin: version mismatch (expected 0.2.0, found X)` — the entry's version is compared to the checkout's `plugin/package.json` when both are available |
| Entry present but core skills missing | As above, plus `final` absent | `plugin: present but non-functional (core skills absent)` |

## 7. Safety rules (binding during this install)

- **No destructive operations.** Never `rm` / delete outside the
  installer's own journal-rollback and §8 removal (owner-approved). Never
  format, truncate, or empty a file that is not one this install created
  this run.
- **No silent overwrite.** Every existing file is inspected first;
  differing existing content is a conflict that is reported, and applied
  only with explicit owner approval.
- **No config file overwrites.** `opencode.json`, `package.json`,
  `settings.json`, shell rc files, git config: the installer's managed
  blocks are the *only* approved mutation mechanism into `AGENTS.md` /
  `GEMINI.md`, and anything else requires explicit approval, a prior
  backup, and an entry in the report.
- **No deleting existing plugins or skills** of the owner, and no
  modifying files outside the scope root that was chosen.
- **No credentials.** Final never reads, prints, copies, stores, or asks
  for secrets, tokens, or passwords. A missing-credential condition is a
  *report*, never a workaround; setup is the host's own one-time flow
  (see [installation.md](../installation.md)).
- **No privilege escalation.** No `sudo`, no root writes, no system-wide
  paths outside the user's home when global scope was chosen.
- **No false claims.** "Success" is only reported after §9 passes. Every
  step's result reflects its *observed* result; dry-run is reported as
  dry-run; conflicts as conflicts; "Not supported" is a valid, honest
  outcome, not a failure.
- **Out-of-scope changes require approval.** Anything not described in
  this document (new dependencies, extra tools, repo config, CI,
  releases) is a stop-and-ask.
- **Scope root discipline.** Method A writes under the scope root
  (`.agents/`); method B's artifacts are listed by the dry-run before any
  write; method C only `mkdir`/copies skill directories into the
  confirmed skills directory.

## 8. Failure handling

| Symptom | Handling |
|---|---|
| Skills CLI not found / Node < 18 | Method B (need a checkout + Python) or method C (need a checkout). Report the missing toolchain; never install Node. |
| `npx skills add` fails (network/auth) | Report the exact CLI error. Offer: retry; `npx skills add dratiux/Final --list`; clone + method B. Do not bypass the CLI's security audit. |
| Installer exits 2 (conflict) | Nothing was written. List each `CONFLICT` line's path and reason. For each: owner chooses keep-existing / approve-replace / abort. Abort leaves the system untouched. |
| Installer exits 1 after `--apply` | The installer already rolled back this run. Verify with `python3 scripts/install-hosts.py --verify --target DIR`; report the failure and the rollback evidence. |
| Partial manual copy (missing skills) | Re-run §4 for the missing ids only; then §9. |
| Verification fails after any method | Do not claim success. Report each §9 problem with its path. Do not "fix" by weakening a check. |
| Host not detected at all | Core skills can still be installed (method A/B/C) and verified; report the host as Not supported. |
| Any command that requires privilege | Stop. Report. Do not escalate. |

## 9. Verification (mandatory, all methods)

Run the verifier from the Final checkout:

```bash
# Against the install location (project or global), in a known version:
python3 scripts/verify-installation.py --skills-dir <dir> \
    [--version 0.4.0] [--json] [--json-output FILE]

# Without the expected version (checks presence + coherence only):
python3 scripts/verify-installation.py --skills-dir <dir>
```

`<dir>` is the directory that *contains* the skill directories
(`.agents/skills`, `.claude/skills`, `.opencode/skills`, `~/.claude/skills`,
…), not one of the skill directories itself.

**What it checks (all read-only, standard library only):**

1. Exactly the nine expected skill directories are present (missing or
   unexpected → problem), each containing a `SKILL.md`.
2. Each `SKILL.md`'s frontmatter `name:` matches the directory name, and a
   non-empty `description:` is present.
3. The `Version:` line is present in every skill.
4. Version coherence: all nine versions agree; if `--version` is given,
   all nine equal it.
5. **No unintended overwrites / drift**: for skills whose source tree is
   known in the checkout, every file in the checkout must match the
   installed copy byte-for-byte — a mismatch is *drift* (report both:
   user-modified or partially installed; neither is a silent success).
6. **References resolve**: backticked two-or-more-component relative paths
   and markdown link targets inside each `SKILL.md` (excluding `http(s):`,
   `mailto:`, `#anchors`, and `<placeholder>` forms) resolve to a file
   within the installed skill directory or its parent skills directory.
   (Same rule the repository's own integrity engine uses for the source
   trees.)
7. Hidden Unicode (trojan-source class: soft hyphen, zero-width
   space/joiner outside legitimate Arabic/Indic/emoji contexts, BOM,
   embedding/override/isolate controls) in `SKILL.md` → problem.

**Exit codes:** 0 verified · 1 one or more problems (listed, including
unreadable skill files) · 2 input error (bad `--skills-dir` argument,
missing directory). With `--json`, stdout is a machine-readable report
`{ok, version, version_expected, dir, problems[], skills{}}`;
`--json-output FILE` writes it to disk. The same tooling also ships a
self-test: `python3 scripts/verify-installation.py --self-test`.

**The status categories an install must report with** (one per target
component — core skills per method, host, optional integration):

- **Installed** — installed and §9 passed for the components this run
  touched (or the whole set, as applicable).
- **Already installed and verified** — pre-existing install, §9 passed
  against it.
- **Not supported** — the environment has no mechanism for this
  component (host not detectable; plugin CLI unavailable; skills
  directory not discoverable).
- **Not installed** — the mechanism exists and the owner has not chosen
  it (or it was intentionally skipped, e.g. "integrations off").
- **Failed** — attempted and did not pass verification; includes the
  exact error and what remains on disk.

## 10. Uninstall / rollback

- **Method B installs** (the only ones with a journal):
  ```bash
  python3 scripts/install-hosts.py --uninstall --target DIR        # dry-run
  python3 scripts/install-hosts.py --uninstall --target DIR --apply
  ```
  Removes only journal-owned artifacts and restores pre-install managed
  block bytes; user content outside managed blocks is preserved
  byte-for-byte. If a journal-owned file was modified by someone, the
  uninstall conflicts (exit 2) and changes nothing.
- **Method A installs**: `npx skills remove final final-discovery final-requirements \
  final-architecture final-design final-planning final-development \
  final-verification final-delivery -y` (per-skill: `npx skills remove
  <id> -y`). Removes the skill directories from the Skills location.
- **Method C installs**: remove exactly the nine skill directories this
  install created (owner confirms each path first).
- **No destructive "cleanup."** There is no command that deletes
  everything named `final`; removal is always per-artifact,
  owner-approved, and bounded by the journal or the confirmed list.

## 11. Command reference (all commands that exist)

| Command | Role |
|---|---|
| `npx skills add dratiux/Final [-g] [-y] [--list]` | Method A install |
| `npx skills list` | List what the CLI sees in scope |
| `npx skills update dratiux/Final -y` | Method A update via `skills-lock.json` |
| `npx skills remove <id...> -y` | Method A removal (per-skill; never `--all`) |
| `python3 scripts/install-hosts.py --host <host>... [--scope s] [--target D] [--repo R]` | Method B dry-run |
| `... --apply` | Method B apply |
| `... --uninstall [--target D] [--apply]` | Method B removal |
| `... --verify [--target D]` | Method B journal verification (complement to §9) |
| `python3 scripts/validate-version-sync.py` | Repo-side: version carriers agree (`version.json`, nine `SKILL.md`, `plugin/package.json`, release docs) |
| `python3 "${CLAUDE_SKILL_DIR}/scripts/engines/validate_skill_integrity.py"` | Skill-relative: metadata, references, orphans, hidden Unicode across the source skills |
| `python3 scripts/verify-installation.py --skills-dir D [--version V] [--json]` | Post-install verification (all methods) |

Commands that do **not** exist (do not invent, do not substitute):
`opencode plugin add <local path>`, a `skills remove --all` as a default
for this install, any `final` binary, any environment variable this repo
reads, any flag on the above commands not listed here.

## 12. Manual path for humans

[installation.md](../installation.md) is the human-facing counterpart of
this document: Skills CLI, manual copy, multi-host installer, git
authentication notes. The components, safety properties, and verification
are equivalent — the human path performs the same §9 verification manually
(list the nine directories and read their `Version:` lines; or run the
verifier). Nothing in this guide changes what a human may do.
