# ADR-007 — Multi-host Adapter Architecture

**Status: PROPOSED** · Date: 2026-12-17 · Workstream G

## Context
Today the ecosystem is portable at the Skill layer (seven `skills/*/SKILL.md` trees,
stdlib-only scripts, no host code) plus OpenCode-specific surface (`.opencode/agent|commands`,
inert plugin scaffold). README already documents OpenCode discovery-path compatibility
sources (`~/.agents/skills`, `.claude/skills`, etc.). No Claude/Cursor/Codex/Gemini
integrations exist; `scripts/install-hosts.py` does not exist.

## Problem
Supporting five hosts without forking the engine or creating five verdict authorities.

## Options considered
- Per-host forks of capabilities: rejected (duplication, authority drift).
- One artificial common format forced on all hosts: rejected (contradicts host docs).
- **Thin adapters over the shared skills/scripts (recommended):** hosts only expose
  instructions/commands/links; all decisions stay in shared code.

## Decision (proposed)
1. **Layout** (final names follow each host's documented convention, verified in
   [Host Compatibility](../host-compatibility.md)):
   - `hosts/opencode/agents/`, `hosts/opencode/commands/` — mirrors of the repo-local
     registration files (single source remains `.opencode/` until P23 settles singular/
     plural; hosts/ copies are generated-checked, not hand-diverged).
   - `hosts/claude-code/` — skill-tree links into `.claude/skills/<name>/` (symlink
     supported per official docs) + optional thin command shims.
   - `hosts/cursor/` — `.cursor/rules/final-*.mdc` pointer rules (alwaysApply pointers to
     the shared SKILL files) + root `AGENTS.md` managed block.
   - `hosts/codex/AGENTS.md` — managed-block instructions only.
   - `hosts/gemini/` — `GEMINI.md` managed block + `.gemini/skills` links + optional
     TOML command wrappers under `.gemini/commands/`.
2. **Adapter contract:** adapters MAY expose native instructions/commands, link skills,
   and invoke shared scripts. They MUST NOT implement verdict rules, modify artifacts,
   bypass FinalSecurity, override approvals, or change contracts. Enforcement is by
   construction (adapters contain no decision code) plus P24 isolation tests.
3. **Installer** `scripts/install-hosts.py` per the safety model in Host Compatibility
   (dry-run default listing, managed blocks with duplicate/malformed-marker abort,
   ownership journal, rollback of this-run creations, uninstall only journal-owned
   paths). Managed markers: `<!-- final:begin -->` … `<!-- final:end -->`.
4. **Engine authority:** `skills/*/scripts/*` + `specs/final/` remain the sole engine;
   host adapters are install-time/config-time artifacts, verified by running the shared
   chain through each host's invocation surface in tests.

## Rationale
The skills layer is already host-portable (Agent Skills standard form); the missing piece
is per-host *exposure*, which is exactly what thin adapters provide without touching
semantics.

## Consequences
New `hosts/` tree + installer (stdlib-only Python); per-host docs to maintain;
Gemini lifecycle risk (Antigravity replacement) is recorded, not solved.

## Alternatives rejected
Engine forks; symlink-only distribution with no installer (no conflict/rollback story);
forcing one directory shape on all hosts.

## Security implications
Installer is the new write-capable surface: mitigations are dry-run-by-default listing,
managed-block containment, ownership journal, and abort-on-ambiguity. Adapters cannot
weaken ADR-001 proof requirements because verdict verification lives in shared code.

## Compatibility implications
No contract/schema/Verdict changes; host files are additive; uninstall restores prior
user files byte-for-byte outside managed blocks (acceptance-tested).

## Verification criteria (P24)
Per host: clean-room install (project + global scopes), chain run through host surface
with byte-identical verdicts vs engine-direct, idempotent re-run, conflict fixtures
abort cleanly, uninstall byte-restores fixtures, malformed-marker fixtures abort.
