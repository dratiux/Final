#!/usr/bin/env python3
"""WU-07 Repository Semantic Map adversarial tests.

Real temporary Git repositories, real ast parsing, real CLI entry points.

Usage:
    python3 test_semantic_map.py --self-test
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = HERE.parent
sys.path.insert(0, str(ENGINES))
sys.dont_write_bytecode = True

import semantic_map as sm  # noqa: E402

CLI = ENGINES / "semantic_map.py"


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True,
                   capture_output=True)


def _write(path, text, mode="w"):
    path.parent.mkdir(parents=True, exist_ok=True)
    if mode == "wb":
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")


def _fixture(tmp):
    repo = tmp / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "T")
    _write(repo / ".gitignore", "ignored.py\n")
    _write(repo / "pkg/__init__.py", "from .core import run\n")
    _write(repo / "pkg/core.py",
           "import json\nfrom .util import helper\n\nclass Engine:\n    def run(self):\n"
           "        return helper()\n\ndef run():\n    return Engine().run()\n")
    _write(repo / "pkg/util.py", "def helper():\n    return 1\n")
    _write(repo / "app.py", "from pkg import run\nimport util\n\nrun()\n")
    _write(repo / "cycle_a.py", "import cycle_b\n")
    _write(repo / "cycle_b.py", "import cycle_a\n")
    _write(repo / "other/util.py", "OTHER = 1\n")
    _write(repo / "README.md", "# fixture\n")
    _write(repo / "script.js", "export function x() { return 1; }\n")
    _write(repo / "image.png", b"\x89PNG\r\n\x1a\n", mode="wb")
    _write(repo / "dist/generated.py", "GENERATED = True\n")
    _write(repo / "ignored.py", "IGNORED = True\n")
    _write(repo / "bad.py", "def broken(:\n")
    _write(repo / "deep.py", "x = " + "(" * 4000 + ")" * 4000 + "\n")
    _write(repo / "enc.py", b"x = '" + bytes([0xff]) + b"'\n", mode="wb")
    _write(repo / "big.py", "x = 1\n" + "#" * (2 * 1024 * 1024 + 1))
    sentinel = tmp / "outside-sentinel.txt"
    sentinel.write_text("OUTSIDE-SENTINEL-CONTENT", encoding="utf-8")
    (repo / "link.py").symlink_to(sentinel)
    danger = tmp / "executed-sentinel"
    _write(repo / "danger.py",
           f"open({str(danger)!r}, 'w').write('executed')\n")
    _git(repo, "add", "pkg", "app.py", "README.md", "script.js", "image.png",
         "dist", "bad.py", "deep.py", "enc.py", "big.py", "link.py", "danger.py",
         "cycle_a.py", "cycle_b.py", "other", ".gitignore")
    _git(repo, "commit", "-qm", "base")
    _write(repo / "untracked.py", "UNTRACKED = True\n")
    return repo, sentinel, danger


def _file_hashes(root):
    result = {}
    for path in sorted(Path(root).rglob("*")):
        if path.is_file() and not path.is_symlink() and ".git" not in path.parts:
            result[path.relative_to(root).as_posix()] = sm.hashlib.sha256(
                path.read_bytes()).hexdigest()
    return result



def _submodule_case(tmp):
    """A dirty submodule is ignored, so its Git configuration never runs."""
    parent = tmp / "submodule-parent"
    parent.mkdir()
    _git(parent, "init", "-q")
    _git(parent, "config", "user.email", "t@example.com")
    _git(parent, "config", "user.name", "T")
    (parent / "base.txt").write_text("base\n", encoding="utf-8")
    _git(parent, "add", "base.txt")
    _git(parent, "commit", "-qm", "base")
    child = parent / "child"
    child.mkdir()
    _git(child, "init", "-q")
    _git(child, "config", "user.email", "t@example.com")
    _git(child, "config", "user.name", "T")
    (child / "inner.py").write_text("INNER = 1\n", encoding="utf-8")
    _git(child, "add", "inner.py")
    _git(child, "commit", "-qm", "inner")
    child_sha = subprocess.run(["git", "-C", str(child), "rev-parse", "HEAD"],
                               check=True, capture_output=True,
                               text=True).stdout.strip()
    _git(parent, "update-index", "--add", "--cacheinfo", f"160000,{child_sha},child")
    _git(parent, "commit", "-qm", "add child")
    (child / "inner.py").write_text("INNER = 2\n", encoding="utf-8")
    assert sm.repository_metadata(parent)["dirty"] is False, \
        "a dirty submodule must be ignored by diff-index"
    sentinel = tmp / "submodule-side-effect"
    fsmon = tmp / "submodule-fsmon.sh"
    fsmon.write_text(f"#!/bin/sh\ntouch {sentinel}\n", encoding="utf-8")
    fsmon.chmod(0o755)
    _git(child, "config", "core.fsmonitor", str(fsmon))
    assert sm.repository_metadata(parent)["dirty"] is False
    assert not sentinel.exists(), "submodule Git configuration executed code"
    _git(child, "config", "--unset", "core.fsmonitor")


def _classify_language_cases():
    """Named language labels: source extensions name their language, prose
    stays "text", binaries stay "excluded", the rest stay "unknown"."""
    expected = {
        # (language, support, reason)
        "a.py": ("python", "supported", None),
        "a.mjs": ("javascript", "unsupported", "no bundled javascript parser"),
        "a.jsx": ("javascript", "unsupported", "no bundled javascript parser"),
        "nested/a.tsx": ("typescript", "unsupported", "no bundled typescript parser"),
        "a.go": ("go", "unsupported", "no bundled go parser"),
        "a.rs": ("rust", "unsupported", "no bundled rust parser"),
        "a.java": ("java", "unsupported", "no bundled java parser"),
        "a.rb": ("ruby", "unsupported", "no bundled ruby parser"),
        "a.php": ("php", "unsupported", "no bundled php parser"),
        "a.c": ("c", "unsupported", "no bundled c parser"),
        "a.h": ("c", "unsupported", "no bundled c parser"),
        "a.cpp": ("cpp", "unsupported", "no bundled cpp parser"),
        "a.hpp": ("cpp", "unsupported", "no bundled cpp parser"),
        "a.cs": ("csharp", "unsupported", "no bundled csharp parser"),
        "a.kt": ("kotlin", "unsupported", "no bundled kotlin parser"),
        "a.swift": ("swift", "unsupported", "no bundled swift parser"),
        "a.sh": ("shell", "unsupported", "no bundled shell parser"),
        "a.sql": ("sql", "unsupported", "no bundled sql parser"),
        # Prose / configuration / markup: "text", never a source language.
        "README.md": ("text", "unsupported", "not a source language"),
        "a.rst": ("text", "unsupported", "not a source language"),
        "a.json": ("text", "unsupported", "not a source language"),
        "a.toml": ("text", "unsupported", "not a source language"),
        "a.yml": ("text", "unsupported", "not a source language"),
        "a.yaml": ("text", "unsupported", "not a source language"),
        "a.txt": ("text", "unsupported", "not a source language"),
        "a.css": ("text", "unsupported", "not a source language"),
        "a.html": ("text", "unsupported", "not a source language"),
        "a.xml": ("text", "unsupported", "not a source language"),
        # Case-insensitive suffixes.
        "a.GO": ("go", "unsupported", "no bundled go parser"),
        "a.Py": ("python", "supported", None),
        # Binaries excluded, unknown suffixes stay "unknown".
        "a.pyc": ("binary", "excluded", "binary artifact"),
        "a.wasm": ("binary", "excluded", "binary artifact"),
        "a": ("unknown", "unsupported", "unrecognized extension"),
        "a.xyz": ("unknown", "unsupported", "unrecognized extension"),
    }
    for path, want in expected.items():
        assert sm.classify_language(path) == want, (path, sm.classify_language(path))
    # The public surface the review engine relies on.
    assert sm.SUPPORTED_SOURCE_LANGUAGES == frozenset({"python"})
    assert "javascript" not in sm.SUPPORTED_SOURCE_LANGUAGES
    assert sm.UNSUPPORTED_SOURCE_LANGUAGES == frozenset(sm.SOURCE_SUFFIXES.values())
    assert "python" not in sm.UNSUPPORTED_SOURCE_LANGUAGES
    prose = {".md", ".rst", ".json", ".toml", ".yml"}
    assert prose <= sm.TEXT_SUFFIXES
    assert sm.TEXT_SUFFIXES.isdisjoint(sm.SOURCE_SUFFIXES)
    assert sm.TEXT_SUFFIXES.isdisjoint(sm.BINARY_SUFFIXES)


def self_test():
    _classify_language_cases()
    with tempfile.TemporaryDirectory(prefix="wu07_map_") as tmpdir:
        tmp = Path(tmpdir)
        repo, sentinel, danger = _fixture(tmp)
        before = _file_hashes(repo)
        map_data = sm.analyze(repo)
        assert _file_hashes(repo) == before, "analysis mutated the repository"
        assert not danger.exists(), "repository code was executed"
        text = json.dumps(map_data)
        assert "OUTSIDE-SENTINEL-CONTENT" not in text, "symlink escaped the root"
        assert map_data["digest"] == sm.map_digest(map_data)
        assert map_data["repository"]["dirty"] is True
        # Analyzer identity: named unsupported languages, no "other" bucket.
        assert map_data["analyzer"]["version"] == sm.ANALYZER_VERSION == "2"
        assert map_data["analyzer"]["unsupported_languages"] == \
            sorted(sm.UNSUPPORTED_SOURCE_LANGUAGES)
        assert "other" not in map_data["analyzer"]["unsupported_languages"]
        assert map_data["run"]["id"].startswith("run-")
        forged = copy.deepcopy(map_data)
        forged["symbols"][0]["name"] = "forged"
        assert any("canonical digest" in e for e in sm.validate_map(forged, repo))
        for malformed in ({"artifact": sm.MAP_ARTIFACT},
                          {"artifact": sm.MAP_ARTIFACT, "files": [None],
                           "digest": "sha256:" + "0" * 64}):
            assert sm.validate_map(malformed, repo), malformed

        by_path = {f["path"]: f for f in map_data["files"]}
        assert by_path["script.js"]["language"] == "javascript"
        assert by_path["README.md"]["language"] == "text"
        assert by_path["pkg/core.py"]["status"] == "analyzed"
        assert by_path["untracked.py"]["status"] == "analyzed"
        assert by_path.get("ignored.py") is None or by_path["ignored.py"]["status"] == "excluded"
        assert by_path["image.png"]["status"] == "excluded"
        assert by_path["script.js"]["status"] == "unsupported"
        assert by_path["README.md"]["status"] == "unsupported"
        assert by_path["dist/generated.py"]["status"] == "excluded"
        assert by_path["bad.py"]["status"] == "parse-error"
        assert by_path["enc.py"]["status"] == "malformed-encoding"
        assert by_path["big.py"]["status"] in ("invalid", "limit")
        assert by_path["link.py"]["status"] == "invalid"
        assert by_path["deep.py"]["status"] in ("analyzed", "parse-error")
        assert map_data["completeness"]["complete"] is False
        assert map_data["completeness"]["truncated"] is True

        tracked = sm.analyze(repo, tracked_only=True)
        assert "untracked.py" not in {f["path"] for f in tracked["files"]
                                     if f["status"] == "analyzed"}

        # Symbols and relationships.
        names = {(s["file"], s["name"], s["kind"]) for s in map_data["symbols"]}
        assert ("pkg/core.py", "Engine", "class") in names
        assert ("pkg/core.py", "run", "method") in names
        assert ("pkg/core.py", "run", "function") in names
        assert ("pkg/util.py", "helper", "function") in names
        assert any(d["status"] == "resolved-internal" and d["to"] == "pkg/util.py"
                   for d in map_data["dependencies"])
        assert any(d["status"] == "stdlib" for d in map_data["dependencies"])
        assert any(c["status"] in ("unresolved", "potential", "dynamic")
                   for c in map_data["calls"])
        assert all(c.get("basis") for c in map_data["calls"])
        assert {c["status"] for c in map_data["calls"]} <= {
            "resolved-internal", "ambiguous", "dynamic", "potential", "unresolved"}
        assert map_data["cycles"], "mutual imports must be recorded as a cycle"
        assert any(d["status"] == "ambiguous" for d in map_data["dependencies"]), \
            "two modules with the same basename must be ambiguous"

        # Include/exclude selection applies to supported files too.
        included = sm.analyze(repo, includes=["pkg/*.py"])
        assert "pkg/core.py" in {f["path"] for f in included["files"]
                                 if f["status"] == "analyzed"}
        assert "app.py" not in {f["path"] for f in included["files"]
                               if f["status"] == "analyzed"}
        excluded = sm.analyze(repo, excludes=["pkg/util.py"])
        assert next(f for f in excluded["files"]
                    if f["path"] == "pkg/util.py")["status"] == "excluded"

        # Impact foundation.
        assert sm.direct_dependents(map_data, "pkg/util.py") == ["pkg/core.py"]
        transitive = sm.transitive_dependents(map_data, "pkg/util.py")
        assert "pkg/core.py" in transitive and "app.py" in transitive, transitive
        impact = sm.impact_of_file(map_data, "pkg/util.py")
        assert "pkg/core.py" in impact["affected_files"]
        assert impact["coverage"]["limitations"]
        symbol = next(s for s in map_data["symbols"]
                      if s["file"] == "pkg/core.py" and s["name"] == "run"
                      and s["kind"] == "function")
        assert isinstance(sm.callers_of(map_data, symbol["id"]), list)

        # Determinism and relocation independence.
        again = sm.analyze(repo)
        assert again["digest"] == map_data["digest"]
        relocated = tmp / "relocated"
        import shutil
        shutil.copytree(repo, relocated, symlinks=True)
        relocated_map = sm.analyze(relocated)
        assert relocated_map["digest"] == map_data["digest"], (
            relocated_map["digest"], map_data["digest"])

        # Integrity and stale-map rejection.
        assert sm.validate_map(map_data, repo) == []
        (repo / "pkg" / "util.py").write_text("def helper():\n    return 2\n",
                                             encoding="utf-8")
        assert any("source content changed" in e
                   for e in sm.validate_map(map_data, repo))

        # Parser/analyzer identity changes are detected, not just digest drift.
        parser_changed = copy.deepcopy(map_data)
        parser_changed["analyzer"]["parsers"][0]["version"] = "0.0"
        parser_changed["digest"] = sm.map_digest(parser_changed)
        assert any("parser version mismatch" in e
                   for e in sm.validate_map(parser_changed, repo))
        analyzer_changed = copy.deepcopy(map_data)
        analyzer_changed["analyzer"]["version"] = "999"
        analyzer_changed["digest"] = sm.map_digest(analyzer_changed)
        assert any("analyzer identity mismatch" in e
                   for e in sm.validate_map(analyzer_changed, repo))
        config_changed = copy.deepcopy(map_data)
        config_changed["run"]["config"]["tracked_only"] = True
        config_changed["digest"] = sm.map_digest(config_changed)
        assert any("file set changed" in e
                   for e in sm.validate_map(config_changed, repo))

        # Resource limit path (policy limit changed for the test).
        original = sm.MAX_FILES
        sm.MAX_FILES = 2
        try:
            limited = sm.analyze(repo)
        finally:
            sm.MAX_FILES = original
        assert limited["completeness"]["truncated"] is True
        assert any("limit reached" in w for w in limited["warnings"])

        # Non-Git workspace: bounded walk, explicit limitation, tracked-only refused.
        plain = tmp / "plain"
        plain.mkdir()
        (plain / "solo.py").write_text("VALUE = 1\n", encoding="utf-8")
        plain_map = sm.analyze(plain)
        assert plain_map["repository"]["commit"] is None
        assert any("Git metadata unavailable" in w for w in plain_map["warnings"])
        try:
            sm.analyze(plain, tracked_only=True)
            raise AssertionError("tracked-only without Git must fail closed")
        except sm.MapError:
            pass

        # A failed untracked listing cannot leave a "complete" map.
        original_git = sm._git

        def failing_git(root_arg, *args):
            if "ls-files" in args and "-o" in args:
                return None
            return original_git(root_arg, *args)

        sm._git = failing_git
        try:
            failed_listing = sm.analyze(repo)
        finally:
            sm._git = original_git
        assert failed_listing["completeness"]["complete"] is False
        assert any("untracked" in warning for warning in failed_listing["warnings"])

        # Every cap is recorded instead of silently dropping data.
        original_calls = sm.MAX_CALLS
        sm.MAX_CALLS = 1
        try:
            capped = sm.analyze(repo)
        finally:
            sm.MAX_CALLS = original_calls
        assert capped["completeness"]["truncated"] is True
        assert any("call limit" in w for w in capped["warnings"])

        # CLI: build, validate, summary, symbols, deps, impact.
        output = tmp / "map.json"
        build = subprocess.run([sys.executable, str(CLI), "build", "--root",
                                str(repo), "--output", str(output)],
                               capture_output=True, text=True)
        assert build.returncode == 1, (build.stdout, build.stderr)
        assert output.is_file()
        for command in (["validate", "--map", str(output), "--root", str(repo)],
                        ["summary", "--map", str(output)],
                        ["symbols", "--map", str(output), "--file", "pkg/core.py"],
                        ["deps", "--map", str(output), "--file", "pkg/core.py"],
                        ["impact", "--map", str(output), "--file", "pkg/util.py"]):
            proc = subprocess.run([sys.executable, str(CLI), *command],
                                  capture_output=True, text=True)
            assert proc.returncode in (0, 1), (command, proc.stdout, proc.stderr)
        (repo / "pkg" / "util.py").write_text("def helper():\n    return 3\n",
                                             encoding="utf-8")
        assert subprocess.run([sys.executable, str(CLI), "validate", "--map",
                               str(output), "--root", str(repo)],
                              capture_output=True).returncode == 1
        assert subprocess.run([sys.executable, str(CLI), "build", "--root",
                               str(repo), "--output", str(output)],
                              capture_output=True).returncode == 2
        forced = subprocess.run([sys.executable, str(CLI), "build", "--root",
                                 str(repo), "--output", str(output), "--force"],
                                capture_output=True)
        assert forced.returncode == 1
        symbol_id = json.loads(subprocess.run(
            [sys.executable, str(CLI), "symbols", "--map", str(output),
             "--file", "pkg/core.py"], capture_output=True, text=True).stdout)[0]["id"]
        for extra in (["impact", "--map", str(output), "--file", "pkg/util.py",
                       "--direct"],
                      ["symbols", "--map", str(output), "--query", "run"],
                      ["callers", "--map", str(output), "--symbol", symbol_id]):
            assert subprocess.run([sys.executable, str(CLI), *extra],
                                  capture_output=True).returncode == 0

        # Git-configured hooks/fsmonitor are never executed by analysis.
        git_sentinel = tmp / "git-side-effect"
        fsmon = tmp / "fsmon.sh"
        fsmon.write_text(f"#!/bin/sh\ntouch {git_sentinel}\n", encoding="utf-8")
        fsmon.chmod(0o755)
        _git(repo, "config", "core.fsmonitor", str(fsmon))
        hook = repo / ".git" / "hooks" / "post-index-change"
        hook.write_text(f"#!/bin/sh\ntouch {git_sentinel}\n", encoding="utf-8")
        hook.chmod(0o755)
        sm.analyze(repo)
        assert not git_sentinel.exists(), "repository Git configuration executed code"
        _git(repo, "config", "--unset", "core.fsmonitor")

        # A committed target no longer matches the map's recorded state.
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "later")
        assert any("target commit mismatch" in e
                   for e in sm.validate_map(map_data, repo))
        _submodule_case(tmp)
    print("test_semantic_map self-test OK (Git discovery, untracked/ignored, "
          "binary/unsupported/generated exclusion, symlink escape not read, "
          "parse/encoding/size/limit failures, no code execution, no mutation, "
          "symbols/imports/calls, impact, determinism, relocation, stale and "
          "identity rejection, CLI surfaces)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_semantic_map.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
