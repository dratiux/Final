"""P26 tests: multi-host installer safety (ADR-007) on disposable fixtures.

Covers dry-run writes nothing, per-host project install, idempotency,
conflict aborts without mutation, malformed managed-block aborts,
byte-preserving managed blocks, journal-owned uninstall/restore,
user-modified uninstall refusal, mid-install rollback, verify, host
mirror parity, and engine parity through installed skill links.
No real user configuration is touched (temp roots only).

Usage:
    python3 test_install_hosts.py --self-test
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
sys.dont_write_bytecode = True

spec = importlib.util.spec_from_file_location(
    "install_hosts", str(REPO / "scripts" / "install-hosts.py"))
ih = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ih)


def tree_snapshot(root):
    snap = {}
    for p in sorted(Path(root).rglob("*")):
        rel = str(p.relative_to(root))
        if p.is_symlink():
            snap[rel] = ("link", os.readlink(p))
        elif p.is_dir():
            snap[rel] = ("dir",)
        elif p.is_file():
            snap[rel] = ("file", hashlib.sha256(p.read_bytes()).hexdigest())
    return snap


def self_test():
    # v7 migration: the eight stage skills coexist with the legacy capability
    # skills until the retirement package removes the legacy identities. The
    # final v7 surface is exactly ["final"] + the eight "final-<stage>" skills.
    caps = ih.capabilities(REPO)
    assert caps == sorted(caps), caps
    for required in ("final", "final-discovery", "final-requirements", "final-architecture",
                     "final-design", "final-planning", "final-development",
                     "final-verification", "final-delivery"):
        assert required in caps, (required, caps)
    assert all((REPO / "skills" / cap / "SKILL.md").is_file() for cap in caps), caps

    # Host mirror parity: hosts/opencode files byte-equal repo-local sources.
    for rel in ("agent/final.md", "commands/final.md", "commands/final-discovery.md"):
        assert (REPO / "hosts/opencode" / rel).read_bytes() == \
            (REPO / ".opencode" / rel).read_bytes(), rel

    with tempfile.TemporaryDirectory(prefix="install_hosts_") as td:
        root = Path(td) / "proj"
        root.mkdir()

        # Dry-run (default): plan only, tree unchanged, no journal.
        before = tree_snapshot(root)
        assert ih.install(root, REPO, ["codex"], "project", apply=False) == 0
        assert tree_snapshot(root) == before and not (root / ih.JOURNAL_NAME).exists()

        # Codex managed block on a pre-existing user file.
        agents = root / "AGENTS.md"
        agents.write_text("# My instructions\n\nUser content.\n", encoding="utf-8")
        user_bytes = agents.read_bytes()
        assert ih.install(root, REPO, ["codex"], "project", apply=True) == 0
        after = agents.read_text(encoding="utf-8")
        assert after.startswith("# My instructions\n\nUser content.\n"), after
        assert ih.BLOCK_BEGIN in after and ih.BLOCK_END in after
        assert ih.verify(root) == 0

        # Idempotent re-run: identical tree (journal included).
        snap1 = tree_snapshot(root)
        assert ih.install(root, REPO, ["codex"], "project", apply=True) == 0
        assert tree_snapshot(root) == snap1

        # Uninstall restores the exact pre-install bytes.
        assert ih.uninstall(root, apply=True) == 0
        assert agents.read_bytes() == user_bytes
        assert not (root / ih.JOURNAL_NAME).exists()

        # Malformed markers abort with no mutation.
        agents.write_text("# x\n<!-- final:begin -->\nno end\n", encoding="utf-8")
        snap = tree_snapshot(root)
        assert ih.install(root, REPO, ["codex"], "project", apply=True) == 2
        assert tree_snapshot(root) == snap
        assert ih.install(root, REPO, ["codex"], "project", apply=False) == 2
        (root / "AGENTS.md").unlink()

        # Duplicate markers also abort.
        agents.write_text("<!-- final:begin -->\na\n<!-- final:end -->\n"
                          "<!-- final:begin -->\nb\n<!-- final:end -->\n",
                          encoding="utf-8")
        assert ih.install(root, REPO, ["codex"], "project", apply=True) == 2
        (root / "AGENTS.md").unlink()

        # All-host project install: artifacts exist, links resolve to engine.
        all_hosts = ["opencode", "claude-code", "cursor", "codex", "gemini"]
        assert ih.install(root, REPO, all_hosts, "project", apply=True) == 0
        assert ih.verify(root) == 0
        linked_verdict = root / ".opencode/skills/final/scripts/engines/verdict.py"
        assert linked_verdict.is_file()
        assert hashlib.sha256(linked_verdict.read_bytes()).hexdigest() == \
            hashlib.sha256((REPO / "skills/final/scripts/engines/verdict.py").read_bytes()).hexdigest()
        assert (root / ".opencode/commands/final.md").is_file()
        assert (root / ".cursor/rules/final-final.mdc").is_file()
        assert (root / ".cursor/rules/final-final-discovery.mdc").is_file()
        assert (root / "GEMINI.md").is_file()
        assert (root / ".gemini/commands/final.toml").is_file()
        assert (root / ".claude/skills/final-discovery/SKILL.md").is_file()

        # Engine parity through the installed link: verdict CLI identical bytes.
        findings = [{"id": "FC-SEC-001", "severity": "Critical", "status": "Confirmed",
                     "category": "Security", "classification": "Security Vulnerability",
                     "evidence": "e", "affected_files": ["a"], "impact": "i",
                     "root_cause": "r", "preventive_recommendation": "p",
                     "recommended_fix": "x", "verification_method": "v",
                     "confidence": "High"}]
        fpath = Path(td) / "findings.json"
        fpath.write_text(json.dumps({"findings": findings}))
        direct = subprocess.run(
            [sys.executable, str(REPO / "skills/final/scripts/engines/verdict.py"),
             str(fpath), "--proposed", "READY TO SHIP", "--profile", "API"],
            capture_output=True, text=True, env=ENV)
        linked = subprocess.run(
            [sys.executable, str(linked_verdict), str(fpath),
             "--proposed", "READY TO SHIP", "--profile", "API"],
            capture_output=True, text=True, env=ENV)
        assert direct.returncode == linked.returncode == 2
        assert direct.stdout == linked.stdout

        # Repository-root invocation (README command run from inside Final).
        # The link lives at <root>/<base>/<cap>, so it needs exactly one ".."
        # per <base> component. A repo copy preserves the same_root condition
        # that the temporary-root tests above do not exercise, and the space
        # in the directory name covers path handling.
        repo_copy = Path(td) / "final repo copy"
        for name in ("skills", "hosts", ".opencode", "scripts"):
            shutil.copytree(REPO / name, repo_copy / name)
        (repo_copy / "AGENTS.md").write_text("# test instructions\n", encoding="utf-8")
        hosts3 = ["opencode", "claude-code", "gemini"]
        assert ih.install(repo_copy, repo_copy, hosts3, "project", apply=True) == 0
        assert ih.verify(repo_copy) == 0
        for base in (".opencode/skills", ".claude/skills", ".gemini/skills"):
            link = repo_copy / base / "final"
            assert link.is_symlink(), link
            assert os.readlink(link) == "../../skills/final", (link, os.readlink(link))
            assert link.is_dir() and (link / "SKILL.md").is_file(), link
        # Idempotent from the repository root.
        snap_root = tree_snapshot(repo_copy)
        assert ih.install(repo_copy, repo_copy, hosts3, "project", apply=True) == 0
        assert tree_snapshot(repo_copy) == snap_root
        # Broken links are reported precisely by --verify.
        moved = repo_copy / "skills" / "final"
        hidden = repo_copy / "skills" / "final.hidden"
        moved.rename(hidden)
        try:
            assert ih.verify(repo_copy) == 1
        finally:
            hidden.rename(moved)
        # A journal-owned link written by the buggy depth calculation is
        # upgraded in place on the next install.
        link = repo_copy / ".opencode/skills/final"
        link.unlink()
        os.symlink("../../../skills/final", link)
        journal_path = repo_copy / ih.JOURNAL_NAME
        journal = json.loads(journal_path.read_text(encoding="utf-8"))
        journal["artifacts"][".opencode/skills/final"]["target"] = "../../../skills/final"
        journal_path.write_text(json.dumps(journal), encoding="utf-8")
        assert ih.install(repo_copy, repo_copy, hosts3, "project", apply=True) == 0
        assert os.readlink(link) == "../../skills/final" and link.is_dir()
        assert ih.verify(repo_copy) == 0

        # Conflict: user-owned differing command file aborts ALL hosts, no writes
        # beyond pre-existing state.
        root2 = Path(td) / "conflict"
        (root2 / ".opencode/commands").mkdir(parents=True)
        (root2 / ".opencode/commands/final.md").write_text("USER OWNED\n")
        snap = tree_snapshot(root2)
        assert ih.install(root2, REPO, ["opencode"], "project", apply=True) == 2
        assert tree_snapshot(root2) == snap
        assert not (root2 / ih.JOURNAL_NAME).exists()

        # Global scope into a fake home: no real config touched.
        fake_home = Path(td) / "home"
        fake_home.mkdir()
        assert ih.install(fake_home, REPO, ["codex", "claude-code"], "global",
                          apply=True) == 0
        assert (fake_home / ".codex/AGENTS.md").is_file()
        assert (fake_home / ".claude/skills/final-delivery/SKILL.md").is_file()
        assert ih.verify(fake_home) == 0
        assert ih.uninstall(fake_home, apply=True) == 0
        assert not (fake_home / ".codex/AGENTS.md").exists()
        assert not (fake_home / ih.JOURNAL_NAME).exists()

        # Uninstall refuses when a journal-owned file was user-modified,
        # and leaves everything intact.
        root3 = Path(td) / "modified"
        root3.mkdir()
        assert ih.install(root3, REPO, ["opencode"], "project", apply=True) == 0
        victim = root3 / ".opencode/commands/final.md"
        victim.write_text("USER EDITED AFTER INSTALL\n")
        snap = tree_snapshot(root3)
        assert ih.uninstall(root3, apply=True) == 2
        assert tree_snapshot(root3) == snap

        # Rollback: a failure mid-apply removes this run's creations.
        root4 = Path(td) / "rollback"
        root4.mkdir()
        # Pre-create a read-only parent for a later artifact so writes fail
        # part-way through an opencode+gemini install.
        (root4 / ".gemini").mkdir()
        (root4 / ".gemini/commands").mkdir()
        os.chmod(root4 / ".gemini/commands", 0o500)
        try:
            rc = ih.install(root4, REPO, ["opencode", "gemini"], "project", apply=True)
        finally:
            os.chmod(root4 / ".gemini/commands", 0o700)
        assert rc == 1, rc
        assert not (root4 / ".opencode").exists(), "rollback must remove creations"
        assert not (root4 / ih.JOURNAL_NAME).exists()

        # Interrupted/partial state resume: re-running install after a
        # rolled-back attempt succeeds cleanly.
        assert ih.install(root4, REPO, ["opencode", "gemini"], "project", apply=True) == 0
        assert ih.verify(root4) == 0

        # CLI smoke: defaults are dry-run; bad host rejected by argparse.
        proc = subprocess.run(
            [sys.executable, str(REPO / "scripts/install-hosts.py"),
             "--host", "codex", "--target", str(root4)],
            capture_output=True, text=True, env=ENV)
        assert proc.returncode == 0 and "dry-run" in proc.stdout, proc.stdout
        proc = subprocess.run(
            [sys.executable, str(REPO / "scripts/install-hosts.py"),
             "--host", "nope", "--target", str(root4)],
            capture_output=True, text=True, env=ENV)
        assert proc.returncode == 2, proc.returncode

    # Cleanup guard: real repo tree untouched by tests above.
    assert not (REPO / ih.JOURNAL_NAME).exists()
    assert (REPO / ".opencode/agent/final.md").is_file()
    print("test_install_hosts self-test OK (dry-run, conflicts, managed blocks, "
          "rollback, uninstall restore, engine parity, CLI)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_install_hosts.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
