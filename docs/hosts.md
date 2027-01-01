# Host support

Final is distributed as Skills, so any Skills-compatible host can use it. The
adapters in `hosts/` add host-native registration where the host supports it.

| Host | Skills | Commands | Live validation |
|---|---|---|---|
| OpenCode | Yes | Native command files (`/final` + eight stages) | **Agent discovery verified** on OpenCode v2.5.1; command listing structurally verified |
| Claude Code | Yes, exposed as `/<skill>` | No command files | Structural/unit only; no live session claimed |
| Cursor | Pointer rules + managed block | No native commands | Structural/unit only; no Cursor runtime here |
| Codex CLI | `AGENTS.md` managed block | No native commands | Structural/unit only; no live session claimed |
| Gemini CLI | Skills + TOML commands | Native TOML commands | Structural/unit only; upstream lifecycle risk |

## What "structural/unit only" means

The installer files, managed blocks and skill links are tested for correctness,
conflict safety, rollback and byte preservation. It does **not** mean the host
was executed with Final and behaved correctly. No host is claimed live-tested
because its structural tests pass.

## OpenCode specifics

- Repo-local `.opencode/` files are the supported registration path.
- The optional plugin is OpenCode-only, private and unpublished. On v2.5.1 the
  host invokes the plugin's `setup(app)` entrypoint; registration is additive
  and never replaces existing definitions.
- Project convention is `.opencode/agent/` (singular); global config uses
  `~/.config/opencode/agents/`.
- `HOME`/`XDG_*` overrides plus `--standalone` isolate scratch configurations.
- Git and CLI authentication: tool subprocesses spawn from the agent and
  inherit its environment, so host-level setup (for example a gh-based
  git credential helper backed by the OS keyring) is available to stages.
  A session that has no access to the keyring's session bus (for example a
  headless service or an isolated environment) cannot read a keyring-backed
  token; that limit is reported, not worked around with plaintext files.

## Gemini CLI lifecycle risk

Upstream documentation indicates Gemini CLI has been replaced by Antigravity
CLI for some users. The adapter targets documented Gemini CLI conventions;
longevity is a recorded risk, not a current claim.

## Desktop and other environments

OpenCode Desktop uses the same documented discovery mechanism, but
desktop-specific UI behavior has not been independently tested. Other hosts
follow their own Skills conventions; consult their documentation.

## No universal claim

Support is per host, per version and per platform. Only the entries above with
recorded evidence are claimed. To test a host live and record verifiable
evidence, follow the [live-host verification checklist](live-host-testing.md).
