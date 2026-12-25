# OpenCode adapter

OpenCode is the only host with a live-verified Final surface. The adapter has
three parts, all thin:

- Repo-local registration: `.opencode/agent/final.md` and
  `.opencode/commands/final*.md`, mirrored byte-for-byte under
  `hosts/opencode/`.
- Installation: `scripts/install-hosts.py --host opencode` links the shared
  capability trees and installs the same command/agent files (dry-run by
  default; journal-owned writes only).
- Optional plugin: `plugin/` at the repository root registers the same agent and nine commands when
  they are absent. It contains no capability logic and is unpublished.

Verified evidence: agent discovery in OpenCode v2.5.1 (P39); plugin
`setup(app)` entrypoint (P31); command listing structurally verified by the
generator check, installer tests and plugin unit tests. A full interactive
lifecycle session is **not** deterministically exercised; it is reported as
not-evaluated.

No adapter grants a verdict or lifecycle transition. All decisions remain
in the skill instructions under `skills/`.
