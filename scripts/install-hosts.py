#!/usr/bin/env python3
"""Multi-host installer for the Final ecosystem (ADR-007, P26).

Thin-adapter installer: exposes the shared Skills (`skills/<capability>/`)
to host runtimes (OpenCode, Claude Code, Cursor, Codex CLI, Gemini CLI)
without duplicating capability logic or authority. Verdicts and approvals
always come from the shared engine scripts; adapters only link/copy skill
trees and install host-native pointer/command/managed-block files.

Safety model (ADR-007 / Host Compatibility):
  - Dry-run is the DEFAULT: without --apply, the plan is printed and
    nothing is written (including the journal).
  - Preflight collects every conflict before any write; conflicts abort
    with exit 2 and zero mutations. User-owned files are never
    overwritten: existing non-journal-owned differing content conflicts,
    journal-owned but user-modified content conflicts.
  - Managed blocks (`<!-- final:begin -->` ... `<!-- final:end -->`) in
    AGENTS.md/GEMINI.md: content outside the block is preserved
    byte-for-byte; duplicate or malformed markers abort.
  - Ownership journal `<root>/.final-host-install.json` records created
    paths so uninstall removes only Final-owned artifacts and restores
    prior managed-block bytes. Mid-install failure rolls back this run's
    creations and restores modified files before exiting 1.
  - Idempotent: re-running with identical inputs is a no-op.

Usage:
    python3 scripts/install-hosts.py --host codex [--scope project|global]
        [--target DIR] [--apply] [--uninstall] [--verify] [--repo DIR]

Exit codes: 0 ok (installed / plan printed / uninstalled / verified);
1 verification mismatch or apply failure (rolled back); 2 conflict,
validation, or usage error (no writes). Stdlib only.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HOSTS = ("opencode", "claude-code", "cursor", "codex", "gemini")
JOURNAL_NAME = ".final-host-install.json"
BLOCK_BEGIN = "<!-- final:begin -->"
BLOCK_END = "<!-- final:end -->"
SCRIPT_REPO = Path(__file__).resolve().parent.parent


def _command_files(source_dir, suffix):
    """Every command file shipped in a surface directory, sorted.

    Directory-driven on purpose: the canonical command set lives in the
    generated host surfaces (from specs/final/registry.json), not in a
    second hard-coded list inside the installer.
    """
    base = SCRIPT_REPO / source_dir
    return sorted(p.name for p in base.glob(f"*{suffix}") if p.is_file())


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_bytes(path):
    return Path(path).read_bytes()


def capabilities(repo_root):
    """Installed capability ids (dir names with SKILL.md), sorted."""
    skills = Path(repo_root) / "skills"
    if not skills.is_dir():
        return []
    return sorted(p.name for p in skills.iterdir()
                  if p.is_dir() and (p / "SKILL.md").is_file())


def _block_text(host, scope, repo_root):
    if host == "codex":
        return (
            "## Final ecosystem (managed by install-hosts.py)\n\n"
            "Final is the parent product and workflow orchestrator: start every\n"
            "request with /final. The eight stage commands (/final-discovery ...\n"
            "/final-delivery) run one stage each and stop for approval; nothing\n"
            "auto-advances. Deterministic engines under `skills/` produce evidence\n"
            "and the verdict artifact of record at verification time. Preserve\n"
            "verdicts byte-for-byte; never reinterpret a verdict, skip security\n"
            "analysis, or claim approval yourself.\n"
        )
    if host == "cursor":
        return (
            "## Final ecosystem (managed by install-hosts.py)\n\n"
            "Pointer rules live in `.cursor/rules/final-*.mdc` and reference the\n"
            "shared skills under `skills/`. Final is the parent product; the\n"
            "eight stage commands run one stage each and stop for approval.\n"
            "Preserve verdicts unchanged; never claim approval yourself.\n"
        )
    if host == "gemini":
        return (
            "## Final ecosystem (managed by install-hosts.py)\n\n"
            "Use the Final skills under `.gemini/skills/` (linked from the shared\n"
            "`skills/` tree) starting from `/final` (the primary command).\n"
            "The eight stage commands run one stage each and stop for approval.\n"
            "Preserve verdicts unchanged; never skip security analysis or\n"
            "fabricate approvals.\n"
        )
    return ""


def _cursor_rule(cap):
    title = cap.replace("-", " ").title()
    return (
        "---\n"
        f"description: Final {title} capability pointer (managed by install-hosts.py)\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"# Final {title}\n\n"
        f"Installed capability: `skills/{cap}/SKILL.md` in this repository.\n"
        "Follow that skill exactly when Final's workflow routes you here.\n"
        "Final is the single entry point; adapters reference the shared\n"
        "engine and never implement verdict or approval logic.\n"
    )


class Artifact:
    def __init__(self, kind, rel, **kw):
        self.kind = kind            # symlink | copy | generated | managed-block
        self.rel = rel              # path relative to scope root
        self.source = kw.get("source")      # repo-relative source file (copy)
        self.target = kw.get("target")      # symlink target (str)
        self.content = kw.get("content")    # generated text
        self.block = kw.get("block")        # managed-block inner text
        self.heading = kw.get("heading")    # created-file heading

    def dest(self, root):
        return Path(root) / self.rel

    def describe(self):
        return f"{self.kind} {self.rel}"


def build_plan(repo_root, hosts, scope, root=None):
    """Artifact list for the requested hosts/scope. Pure; writes nothing."""
    repo_root = Path(repo_root)
    caps = capabilities(repo_root)
    plan = []
    same_root = root is not None and Path(root).resolve() == repo_root.resolve()

    def skills_links(base_rel):
        for cap in caps:
            if scope == "project" and same_root:
                # The link lives at <root>/<base_rel>/<cap>; its parent is
                # <root>/<base_rel>, so one ".." per base_rel component reaches
                # the repository root (not one more: that escapes the repo).
                # Join each ".." as its own component: ".." * n would build a
                # single literal "...." directory name instead of traversal.
                target = os.path.join(*([".."] * len(Path(base_rel).parts)),
                                      "skills", cap)
            else:
                # Foreign project/global roots: absolute link into this repo.
                target = str((repo_root / "skills" / cap).resolve())
            plan.append(Artifact("symlink", f"{base_rel}/{cap}", target=target))

    for host in hosts:
        if host == "opencode":
            if scope == "project":
                plan.append(Artifact("copy", ".opencode/agent/final.md",
                                     source=".opencode/agent/final.md"))
                for name in _command_files(".opencode/commands", ".md"):
                    plan.append(Artifact("copy", f".opencode/commands/{name}",
                                         source=f".opencode/commands/{name}"))
                skills_links(".opencode/skills")
            else:
                plan.append(Artifact("copy", ".config/opencode/agents/final.md",
                                     source=".opencode/agent/final.md"))
                for name in _command_files(".opencode/commands", ".md"):
                    plan.append(Artifact("copy", f".config/opencode/commands/{name}",
                                         source=f".opencode/commands/{name}"))
                skills_links(".config/opencode/skills")
        elif host == "claude-code":
            skills_links(".claude/skills" if scope == "project" else ".claude/skills")
        elif host == "cursor":
            base = ".cursor/rules" if scope == "project" else ".cursor/rules"
            for cap in caps:
                plan.append(Artifact("generated", f"{base}/final-{cap}.mdc",
                                     content=_cursor_rule(cap)))
            if scope == "project":
                plan.append(Artifact("managed-block", "AGENTS.md",
                                     block=_block_text("cursor", scope, repo_root),
                                     heading="# AGENTS.md\n"))
        elif host == "codex":
            rel = "AGENTS.md" if scope == "project" else ".codex/AGENTS.md"
            plan.append(Artifact("managed-block", rel,
                                 block=_block_text("codex", scope, repo_root),
                                 heading="# AGENTS.md\n"))
        elif host == "gemini":
            if scope == "project":
                plan.append(Artifact("managed-block", "GEMINI.md",
                                     block=_block_text("gemini", scope, repo_root),
                                     heading="# GEMINI.md\n"))
                skills_links(".gemini/skills")
                for name in _command_files("hosts/gemini/commands", ".toml"):
                    plan.append(Artifact("copy", f".gemini/commands/{name}",
                                         source=f"hosts/gemini/commands/{name}"))
            else:
                plan.append(Artifact("managed-block", ".gemini/GEMINI.md",
                                     block=_block_text("gemini", scope, repo_root),
                                     heading="# GEMINI.md\n"))
                skills_links(".gemini/skills")
                for name in _command_files("hosts/gemini/commands", ".toml"):
                    plan.append(Artifact("copy", f".gemini/commands/{name}",
                                         source=f"hosts/gemini/commands/{name}"))
    # Merge duplicate managed-block targets (Cursor + Codex both manage the
    # project-root AGENTS.md): one artifact, blocks concatenated in order.
    merged, order = {}, []
    for art in plan:
        if art.kind == "managed-block":
            if art.rel in merged:
                merged[art.rel].block += art.block
                continue
            merged[art.rel] = art
            order.append(art.rel)
        else:
            order.append(art.rel)
    result = []
    seen_blocks = set()
    for art in plan:
        if art.kind == "managed-block":
            if art.rel in seen_blocks:
                continue
            seen_blocks.add(art.rel)
            result.append(merged[art.rel])
        else:
            result.append(art)
    return result


def load_journal(root):
    path = Path(root) / JOURNAL_NAME
    if not path.is_file():
        return {"version": 1, "artifacts": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"install journal unreadable: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("artifacts"), dict):
        raise ValueError("install journal malformed: expected object with 'artifacts'")
    return data


def _parse_block(text):
    """Return (mode, begin_idx, end_idx_after) or raise ValueError malformed.

    mode: 'absent' (no markers), 'present' (exactly one begin/end pair).
    """
    begins = text.count(BLOCK_BEGIN)
    ends = text.count(BLOCK_END)
    if begins == 0 and ends == 0:
        return "absent", None, None
    if begins != 1 or ends != 1:
        raise ValueError("duplicate or malformed managed-block markers")
    begin = text.index(BLOCK_BEGIN)
    end = text.index(BLOCK_END)
    if end < begin:
        raise ValueError("malformed managed-block markers (end before begin)")
    return "present", begin, end + len(BLOCK_END)


def _render_block(inner):
    return BLOCK_BEGIN + "\n" + inner.rstrip("\n") + "\n" + BLOCK_END


def _plan_artifact(root, repo_root, art, journal):
    dest = art.dest(root)
    owned = journal["artifacts"].get(art.rel)
    entry = {"artifact": art, "dest": dest, "owned": owned}
    if art.kind == "symlink":
        entry["expected_target"] = art.target
        if dest.is_symlink():
            current = os.readlink(dest)
            owned_target = (owned or {}).get("target")
            if current == art.target:
                if dest.exists():
                    entry["action"] = "skip"
                elif owned_target == current:
                    # Journal-owned link whose target disappeared: repair it.
                    entry["action"] = "repair"
                    entry["previous_target"] = current
                    entry["reason"] = "journal-owned symlink is broken"
                else:
                    entry["action"] = "conflict"
                    entry["reason"] = (f"symlink points to {current!r} but its "
                                       "target is missing (broken link, not journal-owned)")
            elif owned_target == current:
                # Journal-owned link from an older (for example buggy) install:
                # upgrade it in place instead of refusing forever.
                entry["action"] = "update"
                entry["previous_target"] = current
                entry["reason"] = f"journal-owned symlink retarget {current!r} -> {art.target!r}"
            else:
                entry["action"] = "conflict"
                entry["reason"] = f"symlink points to {current!r}, expected {art.target!r}"
        elif dest.exists():
            entry["action"] = "conflict"
            entry["reason"] = "path exists and is not our symlink"
        else:
            entry["action"] = "create"
    elif art.kind in ("copy", "generated"):
        content = _read_bytes(Path(repo_root) / art.source) \
            if art.kind == "copy" else art.content.encode("utf-8")
        entry["content"] = content
        entry["sha256"] = _sha256(content)
        if not dest.exists() and not dest.is_symlink():
            entry["action"] = "create"
        elif dest.is_symlink() or not dest.is_file():
            entry["action"] = "conflict"
            entry["reason"] = "path exists and is not a regular file"
        elif _sha256(_read_bytes(dest)) == entry["sha256"]:
            entry["action"] = "skip"
        elif owned and owned.get("sha256") == _sha256(_read_bytes(dest)):
            entry["action"] = "update"
        else:
            entry["action"] = "conflict"
            entry["reason"] = "existing file differs and is not journal-owned"
    elif art.kind == "managed-block":
        block = _render_block(art.block)
        entry["block"] = block
        entry["block_sha256"] = _sha256(block.encode("utf-8"))
        if not dest.exists():
            entry["action"] = "create"
            entry["mode"] = "created"
        elif not dest.is_file() or dest.is_symlink():
            entry["action"] = "conflict"
            entry["reason"] = "path exists and is not a regular file"
        else:
            try:
                text = _read_bytes(dest).decode("utf-8")
                mode, begin, end_after = _parse_block(text)
            except (UnicodeDecodeError, ValueError) as exc:
                entry["action"] = "conflict"
                entry["reason"] = str(exc)
                return entry
            entry["mode"] = mode
            entry["begin"], entry["end_after"] = begin, end_after
            if mode == "present" and text[begin:end_after] == block:
                entry["action"] = "skip"
            elif mode == "present":
                entry["action"] = "update-block"
                entry["previous_block"] = text[begin:end_after]
            else:
                entry["action"] = "append-block"
    return entry


def _preflight(root, repo_root, plan, journal):
    entries = [_plan_artifact(root, repo_root, a, journal) for a in plan]
    conflicts = [e for e in entries if e["action"] == "conflict"]
    return entries, conflicts


def _write_atomic(path, data: bytes):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".final-tmp-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _apply_entries(entries, journal, root):
    """Apply planned entries; roll back this run on any failure."""
    created = []      # paths created this run (files/symlinks)
    backups = {}      # path -> original bytes (modified files)
    replaced_links = {}  # path -> original symlink target (repaired/updated)
    try:
        for e in entries:
            action, dest = e["action"], e["dest"]
            if action == "skip":
                continue
            if action in ("create", "repair", "update") \
                    and e["artifact"].kind == "symlink":
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.is_symlink():
                    replaced_links[dest] = os.readlink(dest)
                    dest.unlink()
                os.symlink(e["expected_target"], dest)
                if action == "create":
                    created.append(dest)
                    e["created"] = True
            elif action == "create" and e["artifact"].kind == "managed-block":
                _write_atomic(dest, (e["artifact"].heading + "\n" + e["block"] + "\n").encode("utf-8"))
                created.append(dest)
                e["created"] = True
            elif action in ("create", "update"):
                if dest.exists():
                    backups[dest] = _read_bytes(dest)
                _write_atomic(dest, e["content"])
                if action == "create":
                    created.append(dest)
                    e["created"] = True
            elif e["artifact"].kind == "managed-block":
                original = _read_bytes(dest)
                backups[dest] = original
                text = original.decode("utf-8")
                if e["mode"] == "present":
                    new = text[:e["begin"]] + e["block"] + text[e["end_after"]:]
                else:
                    sep = ""
                    if text and not text.endswith("\n"):
                        sep += "\n"
                    if text and not text.endswith("\n\n"):
                        sep += "\n"
                    e["appended_sep_len"] = len(sep)
                    new = text + sep + e["block"] + "\n"
                _write_atomic(dest, new.encode("utf-8"))
            else:  # managed-block create handled above; unreachable guard
                raise RuntimeError(f"unhandled action {action} for {dest}")
    except BaseException:
        for dest in reversed(created):
            try:
                if dest.is_symlink() or dest.is_file():
                    dest.unlink()
            except OSError:
                pass
        for dest, data in backups.items():
            try:
                _write_atomic(dest, data)
            except OSError:
                pass
        for dest, target in replaced_links.items():
            try:
                if dest.is_symlink() or dest.exists():
                    dest.unlink()
                os.symlink(target, dest)
            except OSError:
                pass
        for dest in reversed(created):
            _prune_empty_parents(dest, root)
        raise
    return created


def _prune_empty_parents(dest, root):
    parent = Path(dest).parent
    root = Path(root)
    while parent != root and root in parent.parents:
        try:
            parent.rmdir()
        except OSError:
            break
        parent = parent.parent


def _journal_entry(e):
    art = e["artifact"]
    out = {"kind": art.kind, "sha256": None}
    if art.kind == "symlink":
        out["target"] = e["expected_target"]
    elif art.kind in ("copy", "generated"):
        out["sha256"] = e["sha256"]
    elif art.kind == "managed-block":
        out["sha256"] = e["block_sha256"]
        out["mode"] = e["mode"]
        if e["mode"] == "present" and e["action"] == "update-block":
            out["previous_block"] = e.get("previous_block")
        if e["action"] == "append-block":
            out["appended_sep_len"] = e.get("appended_sep_len", 0)
    return out


def install(root, repo_root, hosts, scope, apply=False):
    root = Path(root)
    journal = load_journal(root)
    plan = build_plan(repo_root, hosts, scope, root=root)
    entries, conflicts = _preflight(root, repo_root, plan, journal)
    for e in entries:
        print(f"{e['action']:13} {e['dest']}")
    if conflicts:
        for e in conflicts:
            print(f"CONFLICT {e['dest']}: {e['reason']}", file=sys.stderr)
        print("install aborted: conflicts present, nothing written", file=sys.stderr)
        return 2
    if not apply:
        print("dry-run: no changes written (pass --apply to install)")
        return 0
    try:
        _apply_entries(entries, journal, root)
    except BaseException as exc:
        print(f"install failed and was rolled back: {exc}", file=sys.stderr)
        return 1
    merged = dict(journal["artifacts"])
    for e in entries:
        if e["action"] == "skip" and e["artifact"].rel in journal["artifacts"]:
            merged[e["artifact"].rel] = journal["artifacts"][e["artifact"].rel]
        elif e["action"] in ("create", "update", "repair", "update-block",
                             "append-block", "skip"):
            merged[e["artifact"].rel] = _journal_entry(e)
    new_journal = {"version": 1, "hosts": sorted(set(
        journal.get("hosts", []) + list(hosts))), "scope": scope,
        "artifacts": merged}
    _write_atomic(root / JOURNAL_NAME,
                  (json.dumps(new_journal, indent=2) + "\n").encode("utf-8"))
    print(f"installed {len(hosts)} host(s) ({scope}); journal: {root / JOURNAL_NAME}")
    return 0


def uninstall(root, apply=False):
    root = Path(root)
    try:
        journal = load_journal(root)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if not journal["artifacts"]:
        print("nothing to uninstall: no install journal", file=sys.stderr)
        return 2
    # Preflight ownership before any mutation.
    removals, restores, conflicts = [], [], []
    for rel, rec in sorted(journal["artifacts"].items()):
        dest = root / rel
        kind = rec.get("kind")
        if kind == "symlink":
            if dest.is_symlink() and os.readlink(dest) == rec.get("target"):
                removals.append(dest)
            elif not dest.exists() and not dest.is_symlink():
                removals.append(dest)  # already gone; idempotent
            else:
                conflicts.append(f"{rel}: symlink changed since install")
        elif kind == "managed-block":
            if not dest.is_file():
                if not dest.exists():
                    continue
                conflicts.append(f"{rel}: managed-block file missing/not regular")
                continue
            try:
                text = _read_bytes(dest).decode("utf-8")
                mode, begin, end_after = _parse_block(text)
            except (UnicodeDecodeError, ValueError) as exc:
                conflicts.append(f"{rel}: {exc}")
                continue
            if mode != "present":
                conflicts.append(f"{rel}: managed block missing (user modified?)")
                continue
            current_block = text[begin:end_after]
            if _sha256(current_block.encode("utf-8")) != rec.get("sha256"):
                conflicts.append(f"{rel}: managed block modified since install")
                continue
            if rec.get("mode") == "created":
                removals.append(dest)
            elif rec.get("mode") == "absent":
                sep_len = int(rec.get("appended_sep_len", 0))
                prefix = text[:begin]
                restored = prefix[:len(prefix) - sep_len] if sep_len else prefix
                restores.append((dest, restored))
            else:
                previous = rec.get("previous_block")
                if previous is None:
                    conflicts.append(f"{rel}: journal lacks previous block to restore")
                    continue
                restores.append((dest, text[:begin] + previous + text[end_after:]))
        else:
            if not dest.exists():
                continue
            if dest.is_file() and _sha256(_read_bytes(dest)) == rec.get("sha256"):
                removals.append(dest)
            else:
                conflicts.append(f"{rel}: file modified since install")
    for dest in removals:
        print(f"remove {dest}")
    for dest, _ in restores:
        print(f"restore {dest}")
    if conflicts:
        for c in conflicts:
            print(f"CONFLICT {c}", file=sys.stderr)
        print("uninstall aborted: conflicts present, nothing changed", file=sys.stderr)
        return 2
    if not apply:
        print("dry-run: no changes written (pass --apply to uninstall)")
        return 0
    backups = {d: _read_bytes(d) for d, _ in restores if d.is_file()}
    try:
        for dest, content in restores:
            _write_atomic(dest, content.encode("utf-8"))
        for dest in removals:
            if dest.is_symlink() or dest.is_file():
                dest.unlink()
        for dest in removals:
            _prune_empty_parents(dest, root)
        (root / JOURNAL_NAME).unlink(missing_ok=True)
    except BaseException:
        for dest, data in backups.items():
            try:
                _write_atomic(dest, data)
            except OSError:
                pass
        raise
    print("uninstalled Final host artifacts (user files outside managed blocks preserved)")
    return 0


def verify(root):
    root = Path(root)
    try:
        journal = load_journal(root)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if not journal["artifacts"]:
        print("verify failed: no install journal", file=sys.stderr)
        return 1
    problems = []
    for rel, rec in sorted(journal["artifacts"].items()):
        dest = root / rel
        kind = rec.get("kind")
        if kind == "symlink":
            if not dest.is_symlink() or os.readlink(dest) != rec.get("target"):
                problems.append(f"{rel}: symlink missing or retargeted")
            elif not dest.exists():
                problems.append(f"{rel}: symlink target missing")
        elif kind == "managed-block":
            if not dest.is_file():
                problems.append(f"{rel}: file missing")
                continue
            try:
                text = _read_bytes(dest).decode("utf-8")
                mode, begin, end_after = _parse_block(text)
                if mode != "present" or \
                        _sha256(text[begin:end_after].encode("utf-8")) != rec.get("sha256"):
                    problems.append(f"{rel}: managed block mismatch")
            except (UnicodeDecodeError, ValueError) as exc:
                problems.append(f"{rel}: {exc}")
        elif not dest.is_file() or _sha256(_read_bytes(dest)) != rec.get("sha256"):
            problems.append(f"{rel}: file missing or digest mismatch")
    for p in problems:
        print(f"VERIFY FAIL {p}", file=sys.stderr)
    if problems:
        return 1
    print(f"verify ok: {len(journal['artifacts'])} artifact(s) intact")
    return 0


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", action="append", choices=list(HOSTS),
                        help="host to install (repeatable)")
    parser.add_argument("--scope", choices=["project", "global"], default="project")
    parser.add_argument("--target", default=None,
                        help="project root (default: cwd) or global root (default: $HOME)")
    parser.add_argument("--repo", default=None,
                        help="Final repository root (default: this script's repo)")
    parser.add_argument("--apply", action="store_true",
                        help="write changes (default is dry-run plan only)")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo) if args.repo else SCRIPT_REPO
    if args.scope == "global":
        root = Path(args.target) if args.target else Path.home()
    else:
        root = Path(args.target) if args.target else Path.cwd()
    if args.verify:
        return verify(root)
    if args.uninstall:
        return uninstall(root, apply=args.apply)
    if not args.host:
        parser.error("--host is required unless --uninstall/--verify")
    try:
        return install(root, repo_root, args.host, args.scope, apply=args.apply)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
