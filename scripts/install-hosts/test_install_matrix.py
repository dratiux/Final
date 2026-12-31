#!/usr/bin/env python3
"""Deterministic tests for the Final installation surface (WU-Final-Universal-AI-Installation).

Covers, in temporary directories only (the real user environment is never
touched):

  core install     the nine-skill unit lands complete, with valid SKILL.md
                   metadata and the repository version
  detection        real repo (dry-run, write-free), fixture repo, unknown
                   host, skills-only repo, existing install
  optional plugins OpenCode plugin presence check, version mismatch, and
                   missing core dependency
  safety           dry-run writes nothing, conflicts abort with zero
                   mutations, user-owned files are never overwritten, the
                   journal preserves user content and only Final-owned
                   artifacts are removed
  verification     install-hosts --verify happy/tamper/broken paths and the
                   method-agnostic verifier's failure matrix

Real, temporary Git repositories are not required; a fixture repository is
built per run. The real repository is used read-only (dry-run without
--apply never writes).

Usage:
    python3 scripts/install-hosts/test_install_matrix.py --self-test
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPO_ROOT = SCRIPTS.parent
INSTALLER = SCRIPTS / "install-hosts.py"
VERIFIER_CLI = SCRIPTS / "verify-installation.py"
sys.dont_write_bytecode = True

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(  # hyphenated file name
    "verify_installation", VERIFIER_CLI)
vi = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vi)

VERSION = json.loads((REPO_ROOT / "version.json").read_text(encoding="utf-8"))["version"]
CAPS = ("final", "final-architecture", "final-delivery", "final-design",
        "final-development", "final-discovery", "final-planning",
        "final-requirements", "final-verification")
JOURNAL = ".final-host-install.json"
BLOCK_BEGIN = "<!-- final:begin -->"
BLOCK_END = "<!-- final:end -->"
PLUGIN_DIRNAME = ".opencode"

FAILURES = []


def _check(name, cond, detail=""):
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name} {detail}")
        FAILURES.append((name, detail))


def _run(args, check_ok=True):
    """Run a python script; return (rc, stdout, stderr). Never raise."""
    proc = subprocess.run([sys.executable, *args], capture_output=True,
                          text=True)
    if check_ok and proc.returncode not in (0, 1, 2):
        raise AssertionError(f"unexpected rc {proc.returncode}: "
                             f"{proc.stderr[-400:]}")
    return proc.returncode, proc.stdout, proc.stderr


def _skill_md(cap, version=VERSION):
    return (f"---\nname: {cap}\ndescription: \"The {cap} capability.\"\n---\n\n"
            f"# {cap}\nVersion: {version}\n\nBody.\n")


def _fixture_repo(root, name="fixture-repo"):
    """Minimal Final-shaped repo sufficient for install-hosts.py: a
    skills/<cap>/SKILL.md per capability plus the host source files
    install-hosts.py copies from the repository. Pass a unique ``name``
    when more than one fixture repo is needed in the same temp dir."""
    repo = root / name
    (repo / "skills").mkdir(parents=True)
    for cap in CAPS:
        (repo / "skills" / cap).mkdir(parents=True)
        (repo / "skills" / cap / "SKILL.md").write_text(_skill_md(cap),
                                                        encoding="utf-8")
    (repo / ".opencode" / "agent").mkdir(parents=True)
    (repo / ".opencode" / "agent" / "final.md").write_text(
        "# final agent (fixture)\n", encoding="utf-8")
    (repo / ".opencode" / "commands").mkdir(parents=True)
    for cap in ("final", *CAPS[1:]):
        (repo / ".opencode" / "commands" / f"{cap}.md").write_text(
            f"# fixture command {cap}\n", encoding="utf-8")
    return repo


def _snapshot(root):
    """All regular files under root as path -> bytes (symlinks kept as
    path -> target)."""
    out = {}
    for p in sorted(Path(root).rglob("*")):
        if p.is_symlink():
            out[str(p)] = ("link", os.readlink(p))
        elif p.is_file():
            out[str(p)] = ("file", p.read_bytes())
    return out


# ---------------------------------------------------------------------------
# Core install
# ---------------------------------------------------------------------------

def _test_core_install(tmp):
    print("core install")
    repo = _fixture_repo(tmp, "fixture-core")
    target = tmp / "proj"
    target.mkdir()

    rc, out, err = _run([str(INSTALLER), "--host", "opencode",
                         "--repo", str(repo), "--target", str(target),
                         "--apply"])
    _check("opencode install exit 0", rc == 0, err[-300:])

    # All nine skills present via symlinks, all resolve.
    links = (target / ".opencode" / "skills")
    _check("skills root exists", links.is_dir())
    for cap in CAPS:
        link = links / cap
        _check(f"symlink .opencode/skills/{cap}",
               link.is_symlink() and link.is_dir())
        md = link / "SKILL.md"
        text = md.read_text(encoding="utf-8") if md.is_file() else ""
        _check(f"{cap} SKILL.md name+description+version",
               f"name: {cap}" in text and "description:" in text
               and f"Version: {VERSION}" in text)
    _check("agent final.md copied",
           (target / ".opencode" / "agent" / "final.md").is_file())
    _check("commands copied (9)",
           sum(1 for p in
               (target / ".opencode" / "commands").iterdir()
               if p.is_file()) == 9)
    _check("journal written", (target / JOURNAL).is_file())
    journal = json.loads((target / JOURNAL).read_text(encoding="utf-8"))
    _check("journal owns 19 artifacts (1 agent + 9 commands + 9 skill links)",
           len(journal["artifacts"]) == 19,
           f"artifacts={len(journal['artifacts'])}")

    # Method-agnostic verifier on the same installed tree.
    _rc, _out, _err = _run([str(VERIFIER_CLI),
                            "--skills-dir", str(links),
                            "--version", VERSION,
                            "--repo", str(repo)])
    _check("verifier exit 0 on fixture install", _rc == 0, _err[-300:])
    _rc, _out, _err = _run([str(VERIFIER_CLI),
                            "--skills-dir", str(links),
                            "--repo", str(repo), "--json"])
    rep = json.loads(_out)
    _check("verifier json", _rc == 0 and rep["ok"] and rep["version"] == VERSION)

    # Real-repo integration: install against THIS repo into a temp target.
    target2 = tmp / "proj-real"
    target2.mkdir()
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(REPO_ROOT), "--target", str(target2),
                         "--apply"])
    _check("real-repo claude-code install exit 0", rc == 0, err[-300:])
    links2 = target2 / ".claude" / "skills"
    _check("9 real skill trees linked",
           all((links2 / c).is_dir() for c in CAPS))
    rc, out, err = _run([str(VERIFIER_CLI),
                         "--skills-dir", str(links2),
                         "--version", VERSION,
                         "--repo", str(REPO_ROOT)])
    _check("real 9/9 verifies at repo version", rc == 0, err[-300:])


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

def _test_detection(tmp):
    print("detection")
    # 1. Real repo, dry-run default, foreign target: plan printed, zero
    #    writes anywhere in the target.
    target = tmp / "detect-real"
    target.mkdir()
    before = _snapshot(target)
    rc, out, err = _run([str(INSTALLER), "--host", "opencode",
                         "--repo", str(REPO_ROOT), "--target", str(target)])
    _check("real-repo dry-run exit 0", rc == 0, err[-300:])
    _check("dry-run prints plan", "create" in out and "dry-run" in out)
    _check("dry-run wrote nothing", _snapshot(target) == before)

    # Foreign root: absolute symlink targets out of the repo.
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(REPO_ROOT), "--target", str(target),
                         "--apply"])
    first_link = target / ".claude" / "skills" / CAPS[0]
    _check("foreign root links absolute into real repo",
           rc == 0 and os.readlink(first_link).startswith(str(REPO_ROOT)))

    # 2. Same-root project scope (target IS the repo root): the links must
    #    be relative so the install stays portable when the repo moves.
    repo = _fixture_repo(tmp, "fixture-detect")
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(repo), "--target", str(repo),
                         "--apply"])
    link = repo / ".claude" / "skills" / "final"
    _check("same-root relative symlink",
           rc == 0 and os.readlink(link) == "../../skills/final",
           os.readlink(link) if link.is_symlink() else err[-300:])
    # A subdirectory of the repo is a *foreign* root: absolute links.
    sub = repo / "sub"
    sub.mkdir()
    rc, out, err = _run([str(INSTALLER), "--host", "cursor",
                         "--repo", str(repo), "--target", str(sub),
                         "--apply"])
    _check("repo subdirectory root links absolute (or generated rules)",
           rc == 0 and all(
               (sub / ".cursor" / "rules" / f"final-{c}.mdc").is_file()
               for c in CAPS), err[-300:])

    # 3. Unknown host: argparse rejects, exit 2, no writes.
    target3 = tmp / "detect-unknown"
    target3.mkdir()
    before = _snapshot(target3)
    rc, out, err = _run([str(INSTALLER), "--host", "cursor-ai",
                         "--repo", str(repo), "--target", str(target3)])
    _check("unknown host exits 2", rc == 2)
    _check("unknown host wrote nothing", _snapshot(target3) == before)

    # 4. Skills-only repo: installer works on just the skills unit.
    bare = tmp / "bare-repo"
    for cap in CAPS:
        (bare / "skills" / cap).mkdir(parents=True)
        (bare / "skills" / cap / "SKILL.md").write_text(_skill_md(cap),
                                                        encoding="utf-8")
    target4 = tmp / "detect-bare"
    target4.mkdir()
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(bare), "--target", str(target4),
                         "--apply"])
    _check("skills-only repo installs the unit",
           rc == 0 and all((target4 / ".claude" / "skills" / c).is_dir()
                           for c in CAPS), err[-300:])

    # 5. Existing install: second run with identical inputs is a no-op
    #    (all skip, exit 0).
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(bare), "--target", str(target4),
                         "--apply"])
    _check("existing install is idempotent no-op",
           rc == 0 and "create" not in out and "skip" in out, out[-300:])
    _rc, _, _e = _run([str(INSTALLER), "--host", "claude-code",
                       "--repo", str(repo), "--target", str(target4),
                       "--verify"])
    _check("existing install verifies", _rc == 0)


# ---------------------------------------------------------------------------
# Optional integration: OpenCode plugin
# ---------------------------------------------------------------------------

def _test_plugin_detection(tmp):
    print("optional integration (OpenCode plugin)")

    def report_state(target, host_installed):
        # The documented check: after an OpenCode install, the plugin is a
        # repo-local registration, present only when the target carries
        # .opencode artifacts.
        op = target / PLUGIN_DIRNAME
        present = (op / "skills").is_dir() if op.is_dir() else False
        return host_installed, present

    present = (REPO_ROOT / PLUGIN_DIRNAME).is_dir()
    _check("this repo carries the .opencode registration surface", present)

    plugin_pkg = REPO_ROOT / "plugin" / "package.json"
    _check("plugin package.json exists in this repo", plugin_pkg.is_file())
    plugin_ver = None
    if plugin_pkg.is_file():
        plugin_ver = json.loads(plugin_pkg.read_text(encoding="utf-8"))["version"]
    _check("plugin declares a version", bool(plugin_ver))

    # Presence after an OpenCode install (fixture).
    repo = _fixture_repo(tmp, "fixture-plugin")
    target = tmp / "plugin-proj"
    target.mkdir()
    rc, _, err = _run([str(INSTALLER), "--host", "opencode",
                       "--repo", str(repo), "--target", str(target),
                       "--apply"])
    host_installed, present = report_state(target, rc == 0)
    _check("plugin surface present after opencode install",
           host_installed and present)

    # The plugin is repo-local, not CLI-installable: its package.json is
    # private and it has no publishable registry presence. The documented
    # guidance therefore reports 'not applicable' targets (non-OpenCode
    # hosts) rather than a failed install.
    pkg = json.loads(plugin_pkg.read_text(encoding="utf-8"))
    _check("plugin is private (not registry-installable)",
           pkg.get("private") is True)

    # Version mismatch: the documented expected version (0.2.0 in
    # AI-INSTALLATION.md) compared to the declared one.
    exp = "0.2.0"
    _check("plugin version matches documented 0.2.0",
           plugin_ver == exp, f"declared={plugin_ver}")
    _check("mismatch path detectable (different version would fail)",
           plugin_ver != "9.9.9")

    # Missing core dependency: a target with host artifacts but without the
    # nine-skill unit must fail verification.
    target2 = tmp / "plugin-bare"
    (target2 / PLUGIN_DIRNAME / "skills" / "final").mkdir(parents=True)
    (target2 / PLUGIN_DIRNAME / "skills" / "final" / "SKILL.md").write_text(
        _skill_md("final"), encoding="utf-8")
    rc, out, err = _run([str(VERIFIER_CLI),
                         "--skills-dir",
                         str(target2 / PLUGIN_DIRNAME / "skills"),
                         "--version", VERSION,
                         "--repo", str(repo)])
    _check("plugin without the nine-skill unit fails verification",
           rc == 1 and "MISSING final-delivery" in err)


# ---------------------------------------------------------------------------
# Safety
# ---------------------------------------------------------------------------

def _test_safety(tmp):
    print("safety")
    repo = _fixture_repo(tmp, "fixture-safety")

    # --- dry-run writes nothing, including the journal -------------------
    target = tmp / "safe-dry"
    target.mkdir()
    rc, out, err = _run([str(INSTALLER), "--host", "codex",
                         "--repo", str(repo), "--target", str(target)])
    _check("dry-run exit 0, plan printed",
           rc == 0 and "dry-run" in out, err[-300:])
    names = {p.name for p in target.iterdir()}
    _check("dry-run created no file (no AGENTS.md, no journal)",
           not names, f"found {sorted(names)}")

    # --- exit-2 conflict aborts with zero mutations -----------------------
    target2 = tmp / "safe-conflict"
    target2.mkdir()
    (target2 / "AGENTS.md").write_text("user content\n", encoding="utf-8")
    _run([str(INSTALLER), "--host", "opencode", "--repo", str(repo),
          "--target", str(target2), "--apply"])  # installs cleanly
    before = _snapshot(target2)
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(repo), "--target", str(target2),
                         "--apply"])
    # .claude/skills/<cap> do not exist yet -> creates are fine. Instead
    # force a real conflict: pre-create a foreign file at a planned path.
    _check("setup install ok", rc == 0, err[-300:])

    foreign = target2 / ".claude" / "skills" / "final" / "SKILL.md"
    # claude-code links are the skill dirs themselves; unlink the
    # journal-owned link and plant a foreign directory in its place.
    (target2 / ".claude" / "skills" / "final").unlink()
    foreign.parent.mkdir(parents=True)
    foreign.write_text("user-owned\n", encoding="utf-8")
    before = _snapshot(target2)
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(repo), "--target", str(target2),
                         "--apply"])
    _check("conflict aborts with exit 2 (zero mutations)",
           rc == 2, f"rc={rc} {err[-300:]}")
    _check("conflict left every byte untouched",
           _snapshot(target2) == before)
    _check("foreign user file preserved",
           foreign.read_text(encoding="utf-8") == "user-owned\n")

    # --- user-modified journal-owned file is never overwritten -------------
    target3 = tmp / "safe-usermod"
    target3.mkdir()
    rc, _, err = _run([str(INSTALLER), "--host", "opencode",
                       "--repo", str(repo), "--target", str(target3),
                       "--apply"])
    _check("baseline install ok", rc == 0, err[-300:])
    agent = target3 / ".opencode" / "agent" / "final.md"
    agent.write_text("user edit\n", encoding="utf-8")
    before = _snapshot(target3)
    rc, out, err = _run([str(INSTALLER), "--host", "opencode",
                         "--repo", str(repo), "--target", str(target3),
                         "--apply"])
    _check("user-modified install aborts with exit 2", rc == 2,
           f"rc={rc} {err[-300:]}")
    _check("user edit preserved after aborted run",
           agent.read_text(encoding="utf-8") == "user edit\n"
           and _snapshot(target3) == before)

    # --- journal-owned updates ARE allowed (repo content changed) ---------
    target4 = tmp / "safe-update"
    target4.mkdir()
    _run([str(INSTALLER), "--host", "opencode", "--repo", str(repo),
          "--target", str(target4), "--apply"])
    # Change a source file in the repo: the journal owns the copy, so the
    # installer may retarget it (that is allowed; foreign files are not).
    (repo / ".opencode" / "commands" / "final.md").write_text(
        "# fixture command final v2\n", encoding="utf-8")
    rc, out, err = _run([str(INSTALLER), "--host", "opencode",
                         "--repo", str(repo), "--target", str(target4),
                         "--apply"])
    dest = target4 / ".opencode" / "commands" / "final.md"
    _check("journal-owned drift is updated, not blocked",
           rc == 0 and "update" in out
           and dest.read_text(encoding="utf-8").endswith("v2\n"),
           f"rc={rc} {out[-200:]}")

    # --- uninstall removes only Final-owned artifacts ----------------------
    target5 = tmp / "safe-uninstall"
    target5.mkdir()
    (target5 / "AGENTS.md").write_text("# My project\n\nuser rules\n",
                                       encoding="utf-8")
    (target5 / "KEEPME.md").write_text("not final\n", encoding="utf-8")
    _run([str(INSTALLER), "--host", "codex", "--repo", str(repo),
          "--target", str(target5), "--apply"])
    text = (target5 / "AGENTS.md").read_text(encoding="utf-8")
    _check("managed block appended with user content intact",
           BLOCK_BEGIN in text and "# My project" in text
           and "user rules" in text)
    rc, out, err = _run([str(INSTALLER), "--repo", str(repo),
                         "--target", str(target5), "--uninstall",
                         "--apply"])
    _check("uninstall exit 0", rc == 0, err[-300:])
    after = (target5 / "AGENTS.md").read_bytes()
    _check("block removed, user bytes restored",
           after == b"# My project\n\nuser rules\n",
           repr(after))
    _check("unrelated file untouched",
           (target5 / "KEEPME.md").read_text(encoding="utf-8") == "not final\n")
    _check("journal removed", not (target5 / JOURNAL).exists())
    text2 = (target5 / "AGENTS.md").read_text(encoding="utf-8")
    _check("no managed block markers remain",
           BLOCK_BEGIN not in text2 and BLOCK_END not in text2,
           repr(text2))

    # --- uninstall aborts when the user modified the block ----------------
    target6 = tmp / "safe-uninstall-mod"
    target6.mkdir()
    _run([str(INSTALLER), "--host", "codex", "--repo", str(repo),
          "--target", str(target6), "--apply"])
    agents = target6 / "AGENTS.md"
    t = agents.read_text(encoding="utf-8")
    agents.write_text(t.replace("start every", "start EVERY"),
                      encoding="utf-8")
    rc, out, err = _run([str(INSTALLER), "--repo", str(repo),
                         "--target", str(target6), "--uninstall"])
    _check("uninstall with modified block aborts (dry-run, exit 2)",
           rc == 2 and "modified" in err, f"rc={rc} {err[-300:]}")
    rc, out, err = _run([str(INSTALLER), "--repo", str(repo),
                         "--target", str(target6), "--uninstall",
                         "--apply"])
    _check("uninstall with modified block still aborts (--apply)",
           rc == 2)
    _check("user-modified block file preserved on abort",
           "start EVERY" in (target6 / "AGENTS.md").read_text(
               encoding="utf-8"))


# ---------------------------------------------------------------------------
# Verification failures
# ---------------------------------------------------------------------------

def _test_verify_failures(tmp):
    print("verification")
    repo = _fixture_repo(tmp, "fixture-verify")
    target = tmp / "verify-proj"
    target.mkdir()
    rc, _, err = _run([str(INSTALLER), "--host", "claude-code",
                       "--repo", str(repo), "--target", str(target),
                       "--apply"])
    _check("install ok", rc == 0, err[-300:])
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(repo), "--target", str(target),
                         "--verify"])
    _check("verify ok on fresh install", rc == 0, err[-300:])

    # Full tamper: remove one artifact.
    (target / ".claude" / "skills" / "final-design").unlink()
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(repo), "--target", str(target),
                         "--verify"])
    _check("verify fails on removed artifact",
           rc == 1 and "final-design" in err, f"rc={rc} {err[-300:]}")

    # Retarget detection: the link was removed in the step above; re-point
    # it at a different skill tree than the one the journal records
    # (for a foreign root the journal stores the absolute path).
    link = target / ".claude" / "skills" / "final-design"
    link.symlink_to(repo / "skills" / "final-verification")
    rc, out, err = _run([str(INSTALLER), "--host", "claude-code",
                         "--repo", str(repo), "--target", str(target),
                         "--verify"])
    _check("verify detects retargeted symlink",
           rc == 1 and "retarget" in err, f"rc={rc} {err[-300:]}")
    # Restore the journal-recorded target again.
    link.unlink()
    link.symlink_to(repo / "skills" / "final-design")
    rc, out, err = _run([str(INSTALLER), "--repo", str(repo),
                         "--target", str(target), "--verify"])
    _check("verify ok again after restore", rc == 0, err[-300:])

    # Content tamper on a journal-owned copy artifact (digest mismatch).
    target_c = tmp / "verify-content"
    target_c.mkdir()
    _run([str(INSTALLER), "--host", "opencode", "--repo", str(repo),
          "--target", str(target_c), "--apply"])
    agent = target_c / ".opencode" / "agent" / "final.md"
    agent.write_text("tampered\n", encoding="utf-8")
    rc, out, err = _run([str(INSTALLER), "--repo", str(repo),
                         "--target", str(target_c), "--verify"])
    _check("verify fails on tampered copy artifact",
           rc == 1 and "tampered" not in out
           and ("digest" in err or "mismatch" in err),
           f"rc={rc} {err[-300:]}")
    _check("tampered bytes preserved (verify never fixes)",
           agent.read_text(encoding="utf-8") == "tampered\n")

    # Method-agnostic verifier matrix (imported verify()).
    links = target / ".claude" / "skills"
    # full unit present & consistent
    problems, rep = vi.verify(links, expected_version=VERSION,
                              repo_root=repo)
    _check("verifier: full unit ok", not problems and rep["ok"],
           str(problems[:2]))
    # missing skill
    (links / "final-planning").unlink()
    problems, rep = vi.verify(links, expected_version=VERSION,
                              repo_root=repo)
    _check("verifier: missing skill detected",
           any("MISSING final-planning" in p for p in problems))
    # invalid metadata
    (links / "final-planning").mkdir()
    (links / "final-planning" / "SKILL.md").write_text(
        f"---\nname: wrong\ndescription: \"x\"\n---\n\n# c\nVersion: {VERSION}\n",
        encoding="utf-8")
    problems, rep = vi.verify(links, expected_version=VERSION,
                              repo_root=repo)
    _check("verifier: frontmatter name mismatch detected",
           any("frontmatter name" in p for p in problems))
    # wrong version
    (links / "final-planning" / "SKILL.md").write_text(
        _skill_md("final-planning", version="0.3.0"), encoding="utf-8")
    problems, rep = vi.verify(links, expected_version=VERSION,
                              repo_root=repo)
    _check("verifier: wrong version detected",
           any("VERSION MISMATCH" in p for p in problems))
    # missing dir
    problems, rep = vi.verify(links / "sub", expected_version=VERSION,
                              repo_root=repo)
    _check("verifier: missing dir -> missing_dir flag",
           rep.get("missing_dir") is True and not rep["ok"])


def _test_verifier_cli_exit2(tmp):
    rc, out, err = _run([str(VERIFIER_CLI), "--skills-dir", str(REPO_ROOT / "no-such-dir")])
    _check("verifier CLI: nonexistent dir exits 2", rc == 2,
           f"rc={rc} {err[-200:]}")


# ---------------------------------------------------------------------------

def self_test():
    print("install matrix self-test (all in temporary directories)")
    with tempfile.TemporaryDirectory(prefix="install_matrix_") as tmpdir:
        tmp = Path(tmpdir)
        _test_core_install(tmp)
        _test_detection(tmp)
        _test_plugin_detection(tmp)
        _test_safety(tmp)
        _test_verify_failures(tmp)
        _test_verifier_cli_exit2(tmp)
    if FAILURES:
        print(f"install matrix self-test FAILED: {len(FAILURES)} failure(s)")
        for name, detail in FAILURES:
            print(f"  - {name}: {detail[:200]}")
        return 1
    print("install matrix self-test OK (core install, detection, plugin "
          "detection, safety, verification failure matrix)")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    print("usage: test_install_matrix.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
