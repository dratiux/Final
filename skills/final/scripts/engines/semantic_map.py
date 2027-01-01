#!/usr/bin/env python3
"""Repository Semantic Map engine (stdlib only).

Builds a deterministic, machine-readable map of a repository's source
structure. Python is parsed with the standard-library ``ast`` parser; other
languages are classified and recorded as unsupported (no parser is bundled and
nothing is installed or downloaded). Analysis never executes repository code.

The map separates observed facts (parsed definitions/imports) from inferred
relationships (name-based internal resolution) and reports every limitation.
It is an analysis artifact: it creates no approval and writes no workflow state.

Usage:
    python3 semantic_map.py build --root REPO --output MAP.json [--force]
        [--tracked-only] [--include GLOB ...] [--exclude GLOB ...]
    python3 semantic_map.py validate --map MAP.json --root REPO
    python3 semantic_map.py summary --map MAP.json
    python3 semantic_map.py symbols --map MAP.json [--file PATH] [--query TEXT]
    python3 semantic_map.py deps --map MAP.json --file PATH
    python3 semantic_map.py impact --map MAP.json --file PATH [--direct]
    python3 semantic_map.py --self-test
Exit codes: 0 ok - 1 map incomplete/invalid - 2 invalid input.
"""
import argparse
import ast
import copy
import fnmatch
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import artifact_identity  # noqa: E402

MAP_ARTIFACT = "final.semantic-map/1"
SCHEMA_VERSION = 1
ANALYZER_NAME = "final-semantic-map"
# Bumped to 2: the file language classifier now returns named source
# languages (javascript, typescript, go, rust, java, ruby, php, c, cpp,
# csharp, kotlin, swift, shell, sql) instead of lumping them as
# "javascript"/"unknown". The identity digest and every run id change.
ANALYZER_VERSION = "2"
PYTHON_PARSER_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"

MAX_FILES = 20000
MAX_SOURCE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_SYMBOLS_PER_FILE = 5000
MAX_RELATIONSHIPS = 200000
MAX_CALLS = 200000
MAX_CYCLES = 500
MAX_INVENTORY = 50000
GIT_TIMEOUT_SECONDS = 60
GIT_OUTPUT_LIMIT = 64 * 1024 * 1024
MAX_MAP_BYTES = 256 * 1024 * 1024

# Python 3.9 has no sys.stdlib_module_names. This documented fallback covers
# the standard-library top-level names used for import classification; on
# 3.10+ the interpreter's authoritative set is used.
_STDLIB_FALLBACK = frozenset(sys.builtin_module_names) | frozenset({
    "abc", "argparse", "ast", "asyncio", "base64", "binascii", "bisect",
    "calendar", "cmath", "codecs", "collections", "concurrent", "configparser",
    "contextlib", "contextvars", "copy", "csv", "ctypes", "dataclasses",
    "datetime", "decimal", "difflib", "dis", "email", "enum", "errno",
    "faulthandler", "fnmatch", "fractions", "ftplib", "functools", "gc",
    "getpass", "gettext", "glob", "gzip", "hashlib", "heapq", "hmac", "html",
    "http", "imaplib", "importlib", "inspect", "io", "ipaddress", "itertools",
    "json", "logging", "lzma", "math", "mimetypes", "multiprocessing",
    "operator", "os", "pathlib", "pickle", "pkgutil", "platform", "plistlib",
    "pprint", "profile", "pydoc", "queue", "random", "re", "readline",
    "secrets", "select", "selectors", "shlex", "shutil", "signal", "smtplib",
    "socket", "sqlite3", "ssl", "stat", "statistics", "string", "struct",
    "subprocess", "sys", "sysconfig", "tarfile", "tempfile", "textwrap",
    "threading", "time", "timeit", "token", "tokenize", "traceback", "types",
    "typing", "unicodedata", "unittest", "urllib", "uuid", "venv", "warnings",
    "weakref", "xml", "zipfile", "zlib", "zoneinfo",
})
STDLIB_MODULES = getattr(sys, "stdlib_module_names", _STDLIB_FALLBACK)
EMPTY_GIT_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

EXCLUDED_DIRS = frozenset({
    ".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build",
    ".next", "coverage", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
    ".idea", ".vscode",
})
BINARY_SUFFIXES = frozenset({
    ".pyc", ".pyo", ".so", ".dylib", ".dll", ".exe", ".o", ".a", ".class",
    ".jar", ".zip", ".tar", ".gz", ".tgz", ".whl", ".png", ".jpg", ".jpeg",
    ".gif", ".webp", ".ico", ".pdf", ".mp4", ".mov", ".mp3", ".wav", ".woff",
    ".woff2", ".ttf", ".otf", ".wasm", ".parquet", ".arrow", ".pickle", ".pkl",
    ".npy", ".npz", ".model", ".onnx", ".pt", ".pth", ".h5", ".hdf5",
    ".safetensors",
})
# Source-language suffixes → language name.  Every language here is
# classified by name but has no bundled parser (Python is the exception).
SOURCE_SUFFIXES = {
    ".js": "javascript", ".mjs": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".rb": "ruby",
    ".php": "php",
    ".c": "c", ".h": "c",
    ".cc": "cpp", ".cpp": "cpp", ".hpp": "cpp",
    ".cs": "csharp",
    ".kt": "kotlin",
    ".swift": "swift",
    ".sh": "shell",
    ".sql": "sql",
}
# Prose / configuration / markup extensions — not source languages.
TEXT_SUFFIXES = frozenset({
    ".md", ".rst", ".json", ".toml", ".yml", ".yaml", ".txt",
    ".css", ".html", ".xml",
})
# Source languages recognised by the classifier.
SUPPORTED_SOURCE_LANGUAGES = frozenset({"python"})
UNSUPPORTED_SOURCE_LANGUAGES = frozenset(SOURCE_SUFFIXES.values())
DYNAMIC_CALLS = frozenset({"getattr", "setattr", "eval", "exec", "__import__",
                          "globals", "locals", "import_module"})


class MapError(Exception):
    """Invalid or unsafe semantic-map input."""


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(obj):
    return "sha256:" + artifact_identity.sha256_text(_canonical(obj))


def _git_env():
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_ATTR_NOSYSTEM": "1",
        # Read attributes from an empty tree, not repository-controlled files.
        "GIT_ATTR_SOURCE": EMPTY_GIT_TREE,
    })
    return env


def _git_hardened(args):
    return ["-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}",
            "-c", f"core.attributesFile={os.devnull}",
            "--no-optional-locks", *args]


def _git_capture(root, args, limit=GIT_OUTPUT_LIMIT):
    """Run hardened Git with output capped before it reaches memory.

    Output goes to a temporary file; only ``limit + 1`` bytes are read back
    into memory, so the reader's memory is capped (the child may still write
    to that file until it exits or times out). The process group is killed on
    timeout and stdin is closed. Returns (returncode, stdout) or None.
    """
    with tempfile.TemporaryFile() as out:
        try:
            proc = subprocess.Popen(["git", "-C", str(root), *_git_hardened(args)],
                                    stdin=subprocess.DEVNULL, stdout=out,
                                    stderr=subprocess.DEVNULL, env=_git_env(),
                                    start_new_session=True)
        except (OSError, ValueError):
            return None
        try:
            returncode = proc.wait(timeout=GIT_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            try:
                if hasattr(os, "killpg"):
                    os.killpg(os.getpgid(proc.pid), 9)
                else:  # pragma: no cover - non-POSIX fallback
                    proc.kill()
            except OSError:
                proc.kill()
            proc.wait()
            return None
        out.seek(0)
        data = out.read(limit + 1)
    if len(data) > limit:
        return None
    return returncode, data


def _git(root, *args):
    """Bounded, hardened Git. Returns stdout or None, never runs repo hooks."""
    result = _git_capture(root, args)
    if result is None or result[0] != 0:
        return None
    return result[1]


def _git_returncode(root, *args):
    result = _git_capture(root, args)
    return None if result is None else result[0]


def git_read(root, *args):
    """Public bounded, hardened read-only Git helper for sibling engines."""
    return _git(root, *args)


def _parse_debug(data):
    """(path, stat lines) pairs from ``ls-files --debug -z`` output.

    NUL delimits each path; its stat block follows as newline-terminated
    lines indented by two spaces. A path may contain spaces or newlines.
    """
    if not data:
        return []
    chunks = data.split(b"\0")
    entries = []
    path = chunks[0]
    for chunk in chunks[1:]:
        lines = chunk.split(b"\n")
        index = 0
        while index < len(lines) and lines[index].startswith(b"  "):
            index += 1
        entries.append((path, lines[:index]))
        path = b"\n".join(lines[index:])
    return entries


def _gitlink_paths(root):
    """Paths tracked as gitlinks (submodules), or None when unavailable."""
    out = _git(root, "ls-files", "-s", "-z")
    if out is None:
        return None
    links = set()
    for record in out.split(b"\0"):
        if not record:
            continue
        meta, _, path = record.partition(b"\t")
        if not path:
            return None
        if meta.split(b" ", 1)[0] == b"160000":
            links.add(os.fsdecode(path))
    return links


def worktree_changes(root):
    """Tracked paths whose worktree stat differs from the index.

    Reads only the index (``ls-files --debug -z``) and ``lstat``: worktree
    content is never converted, so repository attributes cannot run clean
    filters. Compares mtime/ctime seconds and size; a content change that
    preserves all three is not detected here (engines that need content
    assurance hash sources). Returns a sorted list of ``{"status", "paths"}``
    rows (``D`` for deleted), or None when unavailable. Submodule gitlinks are
    ignored; entries marked skip-worktree are ignored and never stat'ed.
    """
    out = _git(root, "ls-files", "--debug", "-z")
    if out is None:
        return None
    root = Path(root)
    gitlinks = _gitlink_paths(root)
    skipped = _skip_worktree_paths(root)
    if gitlinks is None or skipped is None:
        return None
    rows = []
    for raw_path, block in _parse_debug(out):
        path = os.fsdecode(raw_path)
        if path in gitlinks or path in skipped:
            continue  # submodule gitlink / skip-worktree: not this worktree
        try:
            info = os.lstat(root / path)
        except FileNotFoundError:
            rows.append({"status": "D", "paths": [path]})
            continue
        except OSError:
            return None
        changed = False
        for line in block:
            field, _, value = line.strip().partition(b":")
            try:
                if field == b"mtime" and int(info.st_mtime) != int(value.split(b":")[0]):
                    changed = True
                elif field == b"ctime" and int(info.st_ctime) != int(value.split(b":")[0]):
                    changed = True
                elif field == b"size" and info.st_size != int(value.split(b"\t")[0]):
                    changed = True
            except (ValueError, IndexError):
                return None
        if changed:
            rows.append({"status": "M", "paths": [path]})
    return rows


def _skip_worktree_paths(root):
    out = _git(root, "ls-files", "-t", "-z")
    if out is None:
        return None
    return {os.fsdecode(record[2:]) for record in out.split(b"\0")
            if record[:1] == b"S"}


def _worktree_dirty(root):
    """Worktree dirtiness from recorded index stat data, never content."""
    rows = worktree_changes(root)
    return None if rows is None else bool(rows)


def repository_metadata(root):
    """Commit plus index, untracked and stat-detected worktree dirtiness.

    No worktree content is ever converted: ``diff-index --cached`` compares
    HEAD with the index, and worktree changes come from recorded stat data.
    This deliberately avoids `git status` and worktree diffs, which can run
    clean filters selected by repository attributes.
    """
    commit = _git(root, "rev-parse", "HEAD")
    index_rc = _git_returncode(root, "diff-index", "--quiet", "--cached", "HEAD",
                               "--ignore-submodules=all", "--")
    untracked = _git(root, "ls-files", "-o", "--exclude-standard", "-z")
    worktree = _worktree_dirty(root)
    if index_rc not in (0, None) or worktree is True or (untracked is not None and bool(untracked)):
        dirty = True
    elif index_rc is None or untracked is None or worktree is None:
        dirty = None
    else:
        dirty = False
    return {"commit": commit.decode("utf-8", "replace").strip() if commit else None,
            "dirty": dirty}


def classify_language(rel):
    """Public language/support classification for sibling engines."""
    return _language(rel)


def _language(rel):
    suffix = Path(rel).suffix.lower()
    if suffix == ".py":
        return "python", "supported", None
    if suffix in SOURCE_SUFFIXES:
        language = SOURCE_SUFFIXES[suffix]
        return language, "unsupported", f"no bundled {language} parser"
    if suffix in BINARY_SUFFIXES:
        return "binary", "excluded", "binary artifact"
    if suffix in TEXT_SUFFIXES:
        return "text", "unsupported", "not a source language"
    return "unknown", "unsupported", "unrecognized extension"


def _policy_excluded(rel):
    parts = Path(rel).parts
    for part in parts[:-1]:
        if part in EXCLUDED_DIRS:
            return f"excluded directory {part}"
    return None


def discover(root, *, tracked_only=False, includes=(), excludes=()):
    """Deterministic file inventory with explicit dispositions."""
    root = Path(root).resolve()
    tracked = _git(root, "ls-files", "-z")
    limitations = []
    incomplete = False
    if tracked is None:
        if tracked_only:
            raise MapError("--tracked-only requires Git metadata")
        limitations.append("Git metadata unavailable; filesystem walk used")
        paths = []
        limited = False
        directories = 0
        depth_pruned = False
        for current, dirs, names in os.walk(root, followlinks=False):
            directories += 1
            if directories > 200000:
                limited = True
                break
            depth = len(Path(current).relative_to(root).parts)
            if depth > 64:
                dirs[:] = []
                depth_pruned = True
                continue
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS
                             and not (Path(current) / d).is_symlink())
            for name in sorted(names):
                path = Path(current) / name
                if path.is_symlink() or not path.is_file():
                    continue
                if len(paths) >= MAX_INVENTORY:
                    limited = True
                    break
                paths.append(path.relative_to(root).as_posix())
            if limited:
                break
        if depth_pruned:
            limitations.append("directory depth limit reached (64)")
            incomplete = True
        if limited:
            limitations.append("filesystem walk limit reached")
            incomplete = True
        tracked_set = None
    else:
        paths = [os.fsdecode(item) for item in tracked.split(b"\0") if item]
        tracked_set = set(paths)
        if not tracked_only:
            untracked = _git(root, "ls-files", "-o", "--exclude-standard", "-z")
            if untracked is None:
                limitations.append("untracked-file listing unavailable; "
                                   "untracked files may be omitted")
                incomplete = True
            else:
                paths.extend(os.fsdecode(item) for item in untracked.split(b"\0") if item)
    entries, seen = [], set()
    paths = sorted(set(paths))
    if len(paths) > MAX_INVENTORY:
        limitations.append("inventory limit reached; paths omitted")
        paths = paths[:MAX_INVENTORY]
        incomplete = True
    for rel in paths:
        if rel in seen:
            continue
        seen.add(rel)
        if "\\" in rel or rel.startswith("/") or ".." in Path(rel).parts or "\x00" in rel:
            entries.append({"path": rel, "status": "invalid",
                            "reason": "unsafe path from repository listing"})
            continue
        policy = _policy_excluded(rel)
        if policy:
            entries.append({"path": rel, "status": "excluded", "reason": policy})
            continue
        if any(fnmatch.fnmatch(rel, pattern) for pattern in excludes):
            entries.append({"path": rel, "status": "excluded",
                            "reason": "excluded by --exclude"})
            continue
        language, support, reason = _language(rel)
        if includes and not any(fnmatch.fnmatch(rel, pattern) for pattern in includes):
            entries.append({"path": rel, "language": language,
                            "status": "excluded",
                            "reason": "not selected by --include"})
            continue
        if language == "binary":
            entries.append({"path": rel, "language": language, "status": "excluded",
                            "reason": reason})
        elif support == "supported":
            entries.append({"path": rel, "language": language, "status": "candidate",
                            "tracked": (None if tracked_set is None else rel in tracked_set)})
        else:
            entries.append({"path": rel, "language": language, "status": "unsupported",
                            "reason": reason})
    return entries, limitations, incomplete


def _location(node):
    return {"start_line": getattr(node, "lineno", None),
            "start_col": getattr(node, "col_offset", None),
            "end_line": getattr(node, "end_lineno", None),
            "end_col": getattr(node, "end_col_offset", None)}


def _symbol_id(rel, kind, qualname, ordinal):
    seed = f"python\0{rel}\0{kind}\0{qualname}\0{ordinal}"
    return "sym_" + artifact_identity.sha256_text(seed)[:24]


def _module_name(rel):
    parts = list(Path(rel).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts) if parts else Path(rel).stem


def _exports(tree):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, SyntaxError, RecursionError):
                return None
            if isinstance(value, (list, tuple)) and all(isinstance(v, str) for v in value):
                return set(value)
    return None


class _SymbolVisitor(ast.NodeVisitor):
    def __init__(self, rel):
        self.rel = rel
        self.symbols = []
        self.stack = []
        self.ordinals = {}
        self.exports = None
        self.truncated = False

    def _add(self, node, kind, name):
        if len(self.symbols) >= MAX_SYMBOLS_PER_FILE:
            self.truncated = True
            return None
        parent = self.stack[-1] if self.stack else None
        qual = ".".join([item["name"] for item in self.stack] + [name])
        key = (kind, qual)
        ordinal = self.ordinals.get(key, 0) + 1
        self.ordinals[key] = ordinal
        exported = (self.exports is not None and name in self.exports) or (
            self.exports is None and not name.startswith("_"))
        symbol = {"id": _symbol_id(self.rel, kind, qual, ordinal),
                  "kind": kind, "name": name, "qualified_name": qual,
                  "file": self.rel, "parent_id": parent["id"] if parent else None,
                  "location": _location(node), "language": "python",
                  "parser": f"ast:{PYTHON_PARSER_VERSION}",
                  "visibility": "public" if exported else "private",
                  "extraction_status": "parsed"}
        self.symbols.append(symbol)
        return symbol

    def visit_ClassDef(self, node):
        symbol = self._add(node, "class", node.name)
        if symbol:
            self.stack.append(symbol)
        self.generic_visit(node)
        if symbol:
            self.stack.pop()

    def _function(self, node, kind):
        symbol = self._add(node, kind, node.name)
        if symbol:
            self.stack.append(symbol)
        self.generic_visit(node)
        if symbol:
            self.stack.pop()

    def visit_FunctionDef(self, node):
        kind = "method" if any(s["kind"] == "class" for s in self.stack) else "function"
        self._function(node, kind)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Assign(self, node):
        if not any(s["kind"] in ("function", "method") for s in self.stack):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    kind = ("constant" if isinstance(node.value, ast.Constant)
                            and target.id.isupper() else "variable")
                    self._add(node, kind, target.id)
        self.generic_visit(node)


def _imports(tree, rel, module_index, by_basename):
    records, external = [], []
    aliases = {}

    def resolve(module_name, level, importer_rel, name=None, allow_package=False):
        if level:
            base = list(Path(importer_rel).parent.parts)
            drop = max(0, level - 1)
            if drop:
                base = base[:-drop] if drop <= len(base) else []
            target = ".".join(base + ([module_name] if module_name else [])
                              + ([name] if name else []))
        else:
            target = ".".join(part for part in (module_name, name) if part)
        if not target:
            return {"status": "unresolved", "to": None, "basis": "empty import target"}
        entries = module_index.get(target) or []
        if len(entries) == 1:
            return {"status": "resolved-internal", "to": entries[0],
                    "basis": f"module index exact: {target}"}
        if len(entries) > 1:
            return {"status": "ambiguous", "to": None,
                    "basis": f"multiple modules named {target}"}
        if allow_package and "." in target:
            package = target.rsplit(".", 1)[0]
            entries = module_index.get(package) or []
            if len(entries) == 1:
                return {"status": "resolved-internal", "to": entries[0],
                        "basis": f"module index package: {package}"}
        basename = target.split(".")[-1]
        candidates = by_basename.get(basename) or []
        same_dir = [c for c in candidates if Path(c).parent == Path(importer_rel).parent]
        if len(same_dir) == 1:
            return {"status": "resolved-internal", "to": same_dir[0],
                    "basis": f"sibling basename: {basename}"}
        if level:
            return {"status": "unresolved", "to": None,
                    "basis": f"relative import not resolvable: {target}"}
        top = target.split(".")[0]
        if top in STDLIB_MODULES:
            return {"status": "stdlib", "to": None, "basis": f"top-level module {top}"}
        if any(m == top or m.startswith(top + ".") for m in module_index):
            return {"status": "unresolved", "to": None,
                    "basis": f"internal package {top} but target not found"}
        if len(candidates) > 1:
            return {"status": "ambiguous", "to": None,
                    "basis": f"multiple modules named {basename}"}
        return {"status": "external", "to": None, "basis": f"top-level module {top}"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                resolved = resolve(alias.name, 0, rel, allow_package=False)
                records.append({"from": rel, "module": alias.name, "name": None,
                                "alias": alias.asname or alias.name.split(".")[0],
                                "line": node.lineno, **resolved})
                aliases[alias.asname or alias.name.split(".")[0]] = {
                    "module": alias.name, "name": None,
                    "to": resolved.get("to")}
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                resolved = resolve(node.module or "", node.level, rel, alias.name, allow_package=True)
                records.append({"from": rel, "module": node.module, "name": alias.name,
                                "alias": alias.asname or alias.name,
                                "line": node.lineno,
                                "reexport": rel.endswith("__init__.py"),
                                **resolved})
                aliases[alias.asname or alias.name] = {
                    "module": node.module, "name": alias.name,
                    "to": resolved.get("to")}
    for record in records:
        if record["status"] in ("stdlib", "external"):
            external.append({"from": rel, "module": record["module"],
                             "status": record["status"], "basis": record["basis"]})
    return records, external, aliases


def _calls(tree, rel, symbols, aliases, symbols_by_file):
    """Extract supported call sites. Returns (calls, truncated)."""
    functions_by_name = {}
    for symbol in symbols:
        if symbol["kind"] == "function" and symbol.get("parent_id") is None:
            functions_by_name.setdefault(symbol["name"], []).append(symbol)
    by_qual = {}
    for symbol in symbols:
        by_qual.setdefault((symbol["kind"], symbol["qualified_name"]), []).append(symbol)
    calls, truncated = [], False

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def _symbol(self, node, kind):
            qual = ".".join([item["qualified_name"] for item in self.stack] + [node.name]) \
                if self.stack else node.name
            candidates = by_qual.get((kind, qual)) or []
            chosen = next((c for c in candidates
                           if (c["location"]["start_line"] == getattr(node, "lineno", None)
                               and c["location"]["end_line"] == getattr(node, "end_lineno", None))),
                          candidates[0] if candidates else None)
            self.stack.append(chosen or {"id": None, "qualified_name": qual,
                                         "kind": kind, "name": node.name})
            return chosen

        def _pop(self):
            self.stack.pop()

        def visit_FunctionDef(self, node):
            self._symbol(node, "method" if any(
                item["kind"] == "class" for item in self.stack) else "function")
            self.generic_visit(node)
            self._pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ClassDef(self, node):
            self._symbol(node, "class")
            self.generic_visit(node)
            self._pop()

        def _resolve_name(self, name):
            matches = functions_by_name.get(name) or []
            if len(matches) == 1:
                return "resolved-internal", matches[0]["id"], "unique module-level function"
            if len(matches) > 1:
                return "ambiguous", None, "multiple module-level functions"
            alias = aliases.get(name) or {}
            target = alias.get("to")
            imported = alias.get("name")
            if target in symbols_by_file and imported:
                candidates = [s for s in symbols_by_file[target]
                              if s["name"] == imported
                              and s["kind"] in ("function", "class")]
                if len(candidates) == 1:
                    return ("resolved-internal", candidates[0]["id"],
                            "imported name resolved to internal symbol")
            return "unresolved", None, "no deterministic local resolution"

        def _resolve_attribute(self, attr, base):
            alias = aliases.get(base) or {}
            target = alias.get("to")
            if target not in symbols_by_file:
                return "potential", None, "attribute call; receiver type unknown"
            imported = alias.get("name")
            candidates = []
            if imported:
                roots = [s for s in symbols_by_file[target]
                         if s["name"] == imported and s["kind"] == "class"]
                for root_symbol in roots:
                    candidates.extend(s for s in symbols_by_file[target]
                                      if s["name"] == attr
                                      and s["parent_id"] == root_symbol["id"])
            else:
                candidates = [s for s in symbols_by_file[target]
                              if s["name"] == attr and s["kind"] in ("function", "class")]
            if len(candidates) == 1:
                return ("resolved-internal", candidates[0]["id"],
                        "attribute resolved through internal import")
            if len(candidates) > 1:
                return "ambiguous", None, "multiple internal attribute candidates"
            return "potential", None, "attribute not found; receiver type unknown"

        def visit_Call(self, node):
            nonlocal truncated
            if len(calls) >= MAX_CALLS:
                truncated = True
                return
            caller = next((item for item in reversed(self.stack) if item.get("id")), None)
            func = node.func
            if isinstance(func, ast.Name):
                name, expression = func.id, func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
                parts, cursor = [], func
                while isinstance(cursor, ast.Attribute):
                    parts.append(cursor.attr)
                    cursor = cursor.value
                if isinstance(cursor, ast.Name):
                    parts.append(cursor.id)
                expression = ".".join(reversed(parts))
            else:
                name, expression = None, "<expression>"
            if isinstance(func, ast.Name) and name in DYNAMIC_CALLS:
                status, callee_id, basis = "dynamic", None, "dynamic or reflective call"
            elif isinstance(func, ast.Name):
                status, callee_id, basis = self._resolve_name(name)
            elif isinstance(func, ast.Attribute) and func.attr:
                status, callee_id, basis = self._resolve_attribute(
                    func.attr, expression.split(".")[0])
            else:
                status, callee_id, basis = "unresolved", None, "unsupported call expression"
            calls.append({"caller_symbol_id": caller["id"] if caller else None,
                          "caller_file": rel, "expression": expression,
                          "name": name, "line": node.lineno,
                          "status": status, "callee_symbol_id": callee_id,
                          "basis": basis})
            self.generic_visit(node)

    try:
        Visitor().visit(tree)
    except RecursionError:
        truncated = True
    return calls, truncated


def _circular_dependencies(dependencies):
    graph = {}
    for dep in dependencies:
        if dep["status"] == "resolved-internal" and dep.get("to"):
            graph.setdefault(dep["from"], set()).add(dep["to"])
    index, low, stack, on_stack, cycles = {}, {}, [], set(), []
    counter = [0]

    def strongconnect(node):
        index[node] = low[node] = counter[0]
        counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        for neighbour in sorted(graph.get(node, ())):
            if neighbour not in index:
                strongconnect(neighbour)
                low[node] = min(low[node], low[neighbour])
            elif neighbour in on_stack:
                low[node] = min(low[node], index[neighbour])
        if low[node] == index[node]:
            component = []
            while True:
                item = stack.pop()
                on_stack.discard(item)
                component.append(item)
                if item == node:
                    break
            if len(component) > 1 or node in graph.get(node, ()):
                if len(cycles) <= MAX_CYCLES:
                    cycles.append(sorted(component))

    for node in sorted(graph):
        if node not in index:
            strongconnect(node)
    return cycles


def analyze(root, *, tracked_only=False, includes=(), excludes=()):
    """Build the semantic map for ``root``. Returns the map dict."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise MapError("root is not a directory")
    entries, limitations, discovery_incomplete = discover(
        root, tracked_only=tracked_only, includes=includes, excludes=excludes)
    metadata = repository_metadata(root)
    analyzed, files, warnings = [], [], list(limitations)
    if metadata["commit"] is None and (root / ".git").exists():
        warnings.append("Git metadata unavailable; repository identity is unbound")
    total_bytes = 0
    for entry in entries:
        rel = entry["path"]
        record = {"path": rel, "language": entry.get("language"),
                  "eligible": entry["status"] == "candidate",
                  "status": entry["status"], "reason": entry.get("reason"),
                  "sha256": None, "bytes": None, "symbol_count": 0,
                  "import_count": 0, "parse_error": None}
        if entry["status"] != "candidate":
            files.append(record)
            continue
        if len(analyzed) >= MAX_FILES or total_bytes >= MAX_TOTAL_BYTES:
            record.update(status="limit", reason="analysis limit reached")
            warnings.append(f"{rel}: analysis limit reached")
            files.append(record)
            continue
        try:
            raw = artifact_identity.confined_filesystem_bytes(
                root, rel, max_bytes=MAX_SOURCE_BYTES)
        except artifact_identity.ArtifactMissing:
            record.update(status="unreadable", reason="file missing during analysis")
            files.append(record)
            continue
        except artifact_identity.ArtifactTooLarge as exc:
            record.update(status="limit", reason=str(exc))
            warnings.append(f"{rel}: source size limit reached")
            files.append(record)
            continue
        except artifact_identity.ArtifactPathError as exc:
            record.update(status="invalid", reason=str(exc))
            files.append(record)
            continue
        total_bytes += len(raw)
        digest = hashlib.sha256(raw).hexdigest()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            record.update(status="malformed-encoding", sha256=digest, bytes=len(raw))
            warnings.append(f"{rel}: not valid UTF-8")
            files.append(record)
            continue
        try:
            tree = ast.parse(text, filename=rel, type_comments=True)
        except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
            record.update(status="parse-error", sha256=digest, bytes=len(raw),
                          parse_error=str(exc)[:300])
            warnings.append(f"{rel}: parse error: {str(exc)[:200]}")
            files.append(record)
            continue
        visitor = _SymbolVisitor(rel)
        try:
            visitor.exports = _exports(tree)
            visitor.visit(tree)
        except (RecursionError, MemoryError):
            record.update(status="parse-error", sha256=digest, bytes=len(raw),
                          parse_error="analysis recursion or memory limit reached")
            warnings.append(f"{rel}: analysis recursion/memory limit reached")
            files.append(record)
            continue
        if visitor.truncated:
            warnings.append(f"{rel}: symbol limit reached")
        symbols = visitor.symbols
        record.update(status="analyzed", sha256=digest, bytes=len(raw),
                      symbol_count=len(symbols))
        analyzed.append({"file": record, "symbols": symbols})
        files.append(record)
    module_index, by_basename = {}, {}
    for item in analyzed:
        module = _module_name(item["file"]["path"])
        module_index.setdefault(module, []).append(item["file"]["path"])
        by_basename.setdefault(Path(item["file"]["path"]).stem, []).append(
            item["file"]["path"])
    symbols_by_file = {item["file"]["path"]: item["symbols"] for item in analyzed}
    all_symbols, dependencies, external, calls = [], [], [], []
    truncated = (discovery_incomplete
                 or any("limit reached" in warning for warning in warnings))
    for item in analyzed:
        rel = item["file"]["path"]
        room = MAX_RELATIONSHIPS - len(all_symbols)
        if room <= 0:
            item["symbols"] = []
            truncated = True
            warnings.append("symbol limit reached")
        elif len(item["symbols"]) > room:
            item["symbols"] = item["symbols"][:room]
            truncated = True
            warnings.append("symbol limit reached")
        all_symbols.extend(item["symbols"])
        symbols_by_file[rel] = item["symbols"]
        item["file"]["symbol_count"] = len(item["symbols"])
    # Second pass: re-read and re-parse one file at a time so no AST is
    # retained for the whole run.
    for item in analyzed:
        rel = item["file"]["path"]
        try:
            raw_again = artifact_identity.confined_filesystem_bytes(
                root, rel, max_bytes=MAX_SOURCE_BYTES)
        except artifact_identity.ArtifactPathError as exc:
            truncated = True
            warnings.append(f"{rel}: changed during analysis ({exc})")
            continue
        if hashlib.sha256(raw_again).hexdigest() != item["file"]["sha256"]:
            truncated = True
            warnings.append(f"{rel}: changed during analysis")
            continue
        try:
            tree = ast.parse(raw_again.decode("utf-8"), filename=rel,
                             type_comments=True)
        except (UnicodeDecodeError, SyntaxError, ValueError, MemoryError,
                RecursionError):
            truncated = True
            warnings.append(f"{rel}: analysis pass failed")
            continue
        records, _ext, aliases = _imports(tree, rel, module_index, by_basename)
        room = MAX_RELATIONSHIPS - len(dependencies)
        if len(records) > room:
            records = records[:max(0, room)]
            truncated = True
            warnings.append("dependency limit reached")
        dependencies.extend(records)
        item["file"]["import_count"] = len(records)
        try:
            file_calls, call_truncated = _calls(
                tree, rel, item["symbols"], aliases, symbols_by_file)
        except (RecursionError, MemoryError):
            file_calls, call_truncated = [], True
        room = MAX_CALLS - len(calls)
        if call_truncated or len(file_calls) > room:
            truncated = True
            warnings.append("call limit reached")
        calls.extend(file_calls[:room])
    # External references are derived from the capped dependency set, not
    # accumulated independently (bounded by MAX_RELATIONSHIPS).
    external = [{"from": dep["from"], "module": dep["module"],
                 "status": dep["status"], "basis": dep["basis"]}
                for dep in dependencies if dep["status"] in ("stdlib", "external")]
    try:
        cycles = _circular_dependencies(dependencies)
    except (RecursionError, MemoryError):
        cycles = []
        truncated = True
        warnings.append("cycle detection limit reached")
    if len(cycles) > MAX_CYCLES:
        cycles = cycles[:MAX_CYCLES]
        truncated = True
        warnings.append("cycle limit reached")
    config = {"tracked_only": tracked_only, "includes": sorted(includes),
              "excludes": sorted(excludes), "max_files": MAX_FILES,
              "max_source_bytes": MAX_SOURCE_BYTES,
              "max_total_bytes": MAX_TOTAL_BYTES}
    config_digest = _digest(config)
    run_id = "run-" + artifact_identity.sha256_text(
        "\0".join([config_digest, ANALYZER_VERSION]))[:16]
    failed = [f for f in files if f["status"] not in
              ("analyzed", "excluded", "unsupported")]
    completeness_unsupported = sum(1 for f in files if f["status"] == "unsupported")
    completeness = {
        "files_seen": len(files),
        "files_analyzed": sum(1 for f in files if f["status"] == "analyzed"),
        "files_excluded": sum(1 for f in files if f["status"] == "excluded"),
        "files_unsupported": sum(1 for f in files if f["status"] == "unsupported"),
        "files_failed": len(failed),
        "symbols": len(all_symbols),
        "dependencies": len(dependencies),
        "calls": len(calls),
        "truncated": bool(failed) or truncated,
        # Complete = no eligible file failed and no analysis limit was hit.
        # Unsupported languages are counted separately.
        "complete": not failed and not truncated,
        "all_files_supported": completeness_unsupported == 0,
    }
    map_data = {
        "artifact": MAP_ARTIFACT, "schema_version": SCHEMA_VERSION,
        "analyzer": {"name": ANALYZER_NAME, "version": ANALYZER_VERSION,
                     "parsers": [{"language": "python", "parser": "ast",
                                  "version": PYTHON_PARSER_VERSION,
                                  "supported": True}],
                     "unsupported_languages": sorted(UNSUPPORTED_SOURCE_LANGUAGES)},
        "run": {"id": run_id, "generated_at": None,
                "config": config, "config_digest": config_digest},
        "repository": {"root": str(root), "commit": metadata["commit"],
                       "dirty": metadata["dirty"]},
        "files": files,
        "symbols": all_symbols,
        "dependencies": dependencies,
        "external_dependencies": external,
        "calls": calls,
        "cycles": cycles,
        "warnings": sorted(set(warnings)),
        "limitations": [
            "Python is parsed with ast; other languages are unsupported.",
            "Internal import resolution is name/path based and may be ambiguous.",
            "Call relationships are syntactic or name-resolved, not a runtime call graph.",
            "Dynamic dispatch, reflection, dependency injection and generated code are not resolved.",
            "The map describes static structure, not runtime behavior or code quality.",
        ],
        "completeness": completeness,
        "digest": None,
    }
    import datetime
    map_data["run"]["generated_at"] = datetime.datetime.now(
        datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    map_data["digest"] = map_digest(map_data)
    return map_data


def _identity_body(map_data):
    body = {key: value for key, value in map_data.items() if key != "digest"}
    if isinstance(body.get("run"), dict):
        body["run"] = {key: value for key, value in body["run"].items()
                       if key not in ("generated_at", "id")}
    body.pop("repository", None)  # location/commit/dirty are checked by validate
    return body


def map_digest(map_data):
    """Canonical digest of content/config; excludes run metadata and repository state."""
    return _digest(_identity_body(map_data))


def validate_map(map_data, root):
    """Return errors if the map is malformed, stale or substituted."""
    errs = []
    if not isinstance(map_data, dict):
        return ["map is not an object"]
    if map_data.get("artifact") != MAP_ARTIFACT:
        errs.append(f"artifact must be {MAP_ARTIFACT!r}")
    if map_data.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    analyzer = map_data.get("analyzer")
    analyzer = analyzer if isinstance(analyzer, dict) else {}
    if analyzer.get("name") != ANALYZER_NAME or analyzer.get("version") != ANALYZER_VERSION:
        errs.append("analyzer identity mismatch")
    parsers = analyzer.get("parsers")
    parsers = parsers if isinstance(parsers, list) else []
    python_parsers = [p for p in parsers if isinstance(p, dict)
                      and p.get("language") == "python"]
    if not python_parsers:
        errs.append("parser inventory has no Python parser")
    for parser in python_parsers:
        if parser.get("version") != PYTHON_PARSER_VERSION:
            errs.append("parser version mismatch (Python ast version changed)")
    if map_data.get("digest") != map_digest(map_data):
        errs.append("canonical digest mismatch (map modified or non-canonical)")
    root = Path(root).resolve()
    metadata = repository_metadata(root)
    repo = map_data.get("repository")
    repo = repo if isinstance(repo, dict) else {}
    if repo.get("commit") != metadata["commit"]:
        errs.append("target commit mismatch (map is for another commit)")
    if repo.get("dirty") != metadata["dirty"]:
        errs.append("working-tree state mismatch (map is stale)")
    run = map_data.get("run")
    run = run if isinstance(run, dict) else {}
    config = run.get("config")
    config = config if isinstance(config, dict) else {}
    if run.get("config_digest") != _digest(config):
        errs.append("configuration digest mismatch (map configuration edited)")
    max_source = config.get("max_source_bytes", MAX_SOURCE_BYTES)
    if not isinstance(max_source, int) or isinstance(max_source, bool) or max_source <= 0:
        errs.append("configuration max_source_bytes is invalid")
        max_source = MAX_SOURCE_BYTES
    max_source = min(max_source, MAX_SOURCE_BYTES)
    entries, _limitations, _incomplete = discover(
        root, tracked_only=bool(config.get("tracked_only")),
        includes=config.get("includes") or (), excludes=config.get("excludes") or ())
    current = {e["path"] for e in entries if e["status"] == "candidate"}
    records = map_data.get("files")
    records = records if isinstance(records, list) else []
    if len(records) > MAX_INVENTORY:
        errs.append("files array exceeds the inventory limit")
        records = records[:MAX_INVENTORY]
    if not isinstance(map_data.get("files"), list):
        errs.append("files must be a list")
    recorded = {f["path"] for f in records
                if isinstance(f, dict) and f.get("eligible")
                and isinstance(f.get("path"), str)}
    if current != recorded:
        errs.append(f"analyzed file set changed (added={sorted(current - recorded)[:5]}, "
                    f"removed={sorted(recorded - current)[:5]})")
    analyzed_count = 0
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            errs.append("file record is malformed")
            continue
        status = record.get("status")
        if status == "analyzed":
            analyzed_count += 1
        digest = record.get("sha256")
        if digest is None:
            if status in ("analyzed", "parse-error", "malformed-encoding"):
                errs.append(f"{record['path']}: no recorded source hash")
            continue
        try:
            actual = artifact_identity.confined_filesystem_sha256(
                root, record["path"], max_bytes=max_source)
        except artifact_identity.ArtifactPathError as exc:
            errs.append(f"{record['path']}: {exc}")
            continue
        if actual != digest:
            errs.append(f"{record['path']}: source content changed")
    max_files = config.get("max_files", MAX_FILES)
    if isinstance(max_files, int) and analyzed_count > max_files:
        errs.append("analyzed file count exceeds the recorded configuration limit")
    return errs


def _resolved_dependencies(map_data):
    return [d for d in map_data.get("dependencies") or []
            if d.get("status") == "resolved-internal" and d.get("to")]


def direct_dependents(map_data, path):
    return sorted({d["from"] for d in _resolved_dependencies(map_data)
                   if d["to"] == path})


def transitive_dependents(map_data, path):
    seen, frontier = set(), deque([path])
    while frontier:
        current = frontier.popleft()
        for dependent in direct_dependents(map_data, current):
            if dependent not in seen:
                seen.add(dependent)
                frontier.append(dependent)
    return sorted(seen)


def symbols_in_file(map_data, path):
    return [s for s in map_data.get("symbols") or [] if s.get("file") == path]


def callers_of(map_data, symbol_id):
    return [c for c in map_data.get("calls") or []
            if c.get("status") == "resolved-internal"
            and c.get("callee_symbol_id") == symbol_id]


def impact_of_file(map_data, path, transitive=True):
    affected = (transitive_dependents(map_data, path) if transitive
                else direct_dependents(map_data, path))
    affected_symbols = [s for s in map_data.get("symbols") or []
                        if s.get("file") in affected]
    affected_ids = {s["id"] for s in affected_symbols}
    calls = map_data.get("calls") or []
    callers = [c for c in calls if c.get("callee_symbol_id") in affected_ids]
    uncertain_calls = [c for c in calls
                       if c.get("status") in ("unresolved", "ambiguous", "dynamic",
                                              "potential")]
    affected_uncertain = [c for c in uncertain_calls
                          if c.get("caller_file") in affected
                          or c.get("caller_file") == path]
    limiting = [d for d in map_data.get("dependencies") or []
                if d.get("from") in affected
                and d.get("status") in ("unresolved", "ambiguous")]
    completeness = map_data.get("completeness") or {}
    return {
        "file": path, "transitive": transitive, "affected_files": affected,
        "affected_symbol_count": len(affected_symbols),
        "callers": [{"caller_file": c["caller_file"], "name": c.get("name"),
                     "line": c.get("line")} for c in callers],
        "map": {"digest": map_data.get("digest"),
                "commit": (map_data.get("repository")
                           if isinstance(map_data.get("repository"), dict) else {}).get("commit")},
        "unresolved_relationships": len(limiting) + len(affected_uncertain),
        "coverage": {
            "complete": bool(completeness.get("complete"))
            and not completeness.get("truncated"),
            "truncated": completeness.get("truncated"),
            "all_files_supported": completeness.get("all_files_supported"),
            "uncertain_calls_in_affected": len(affected_uncertain),
            "limiting_calls": [{"file": c.get("caller_file"), "line": c.get("line"),
                                "name": c.get("name"), "status": c.get("status")}
                               for c in affected_uncertain[:50]],
            "limitations": map_data.get("limitations") or []},
    }


def _summary(map_data):
    completeness = map_data.get("completeness") or {}
    return {"artifact": map_data.get("artifact"),
            "repository": {k: v for k, v in (
                map_data.get("repository")
                if isinstance(map_data.get("repository"), dict) else {}).items()
                if k != "root"},
            "analyzer": (map_data.get("analyzer") or {}).get("name"),
            "analyzer_version": (map_data.get("analyzer") or {}).get("version"),
            "digest": map_data.get("digest"),
            "completeness": completeness,
            "languages": sorted({f.get("language") for f in map_data.get("files") or []
                                 if f.get("language")}),
            "cycles": len(map_data.get("cycles") or []),
            "warnings": len(map_data.get("warnings") or [])}


def _fixture_repo(tmp):
    root = tmp / "repo"
    (root / "pkg").mkdir(parents=True)
    (root / ".git").mkdir()
    (root / "pkg" / "__init__.py").write_text(
        "from .core import run\n", encoding="utf-8")
    (root / "pkg" / "core.py").write_text(
        "import json\nfrom .util import helper\n\nCONST = 1\n\n"
        "class Engine:\n    def run(self):\n        return helper()\n\n"
        "def run():\n    return Engine().run()\n", encoding="utf-8")
    (root / "pkg" / "util.py").write_text(
        "def helper():\n    return json.dumps({'ok': True})\n", encoding="utf-8")
    (root / "app.py").write_text(
        "from pkg import run\n\nif __name__ == '__main__':\n    run()\n", encoding="utf-8")
    (root / "README.md").write_text("# fixture\n", encoding="utf-8")
    (root / "bad.py").write_text("def broken(:\n", encoding="utf-8")
    return root


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="semantic_map_"))
    try:
        root = _fixture_repo(tmp)
        map_data = analyze(root)
        assert map_data["artifact"] == MAP_ARTIFACT
        assert map_data["digest"] == map_digest(map_data)
        assert map_data["completeness"]["files_analyzed"] >= 4, map_data["completeness"]
        assert map_data["completeness"]["complete"] is False  # bad.py parse error
        names = {(s["file"], s["name"], s["kind"]) for s in map_data["symbols"]}
        assert ("pkg/core.py", "Engine", "class") in names
        assert ("pkg/core.py", "run", "method") in names
        assert ("pkg/core.py", "run", "function") in names
        assert any(d["status"] == "resolved-internal" and d["to"] == "pkg/util.py"
                   for d in map_data["dependencies"]), map_data["dependencies"]
        assert any(d["status"] == "stdlib" for d in map_data["dependencies"])
        assert any(c["status"] in ("resolved-internal", "potential", "unresolved")
                   for c in map_data["calls"]), map_data["calls"]
        assert direct_dependents(map_data, "pkg/util.py") == ["pkg/core.py"]
        assert transitive_dependents(map_data, "pkg/util.py")
        assert symbols_in_file(map_data, "pkg/core.py")
        symbol = next(s for s in map_data["symbols"]
                      if s["file"] == "pkg/core.py" and s["name"] == "run"
                      and s["kind"] == "function")
        assert isinstance(callers_of(map_data, symbol["id"]), list)
        impact = impact_of_file(map_data, "pkg/util.py")
        assert "pkg/core.py" in impact["affected_files"], impact
        # Canonical and location-independent identity.
        relocated = tmp / "relocated"
        shutil.copytree(root, relocated, symlinks=True)
        relocated_map = analyze(relocated)
        assert relocated_map["digest"] == map_data["digest"], (
            relocated_map["digest"], map_data["digest"])
        assert validate_map(map_data, root) == []
        (root / "pkg" / "util.py").write_text("def helper():\n    return 1\n",
                                             encoding="utf-8")
        assert any("source content changed" in e for e in validate_map(map_data, root))
        summary = _summary(map_data)
        assert summary["artifact"] == MAP_ARTIFACT
        print("semantic_map self-test OK (discovery, symbols, imports, calls, impact, "
              "canonical digest, relocation independence, stale detection, summary)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _load_json(path, label):
    try:
        target = Path(path)
        info = target.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise MapError(f"{label} must be a regular file")
        if info.st_size > MAX_MAP_BYTES:
            raise MapError(f"{label} exceeds the {MAX_MAP_BYTES}-byte input limit")
        return json.loads(target.read_text(encoding="utf-8"))
    except MapError:
        raise
    except (OSError, ValueError, RecursionError) as exc:
        raise MapError(f"cannot read {label}: {exc}") from exc


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="semantic_map.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_build = sub.add_parser("build")
    p_build.add_argument("--root", default=".")
    p_build.add_argument("--output", required=True)
    p_build.add_argument("--tracked-only", action="store_true")
    p_build.add_argument("--include", action="append", default=[])
    p_build.add_argument("--exclude", action="append", default=[])
    p_build.add_argument("--force", action="store_true")
    p_val = sub.add_parser("validate")
    p_val.add_argument("--map", required=True); p_val.add_argument("--root", default=".")
    p_sum = sub.add_parser("summary"); p_sum.add_argument("--map", required=True)
    p_sym = sub.add_parser("symbols"); p_sym.add_argument("--map", required=True)
    p_sym.add_argument("--file"); p_sym.add_argument("--query")
    p_dep = sub.add_parser("deps"); p_dep.add_argument("--map", required=True)
    p_dep.add_argument("--file", required=True)
    p_imp = sub.add_parser("impact"); p_imp.add_argument("--map", required=True)
    p_imp.add_argument("--file", required=True); p_imp.add_argument("--direct", action="store_true")
    p_call = sub.add_parser("callers"); p_call.add_argument("--map", required=True)
    p_call.add_argument("--symbol", required=True)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "build":
            map_data = analyze(args.root, tracked_only=args.tracked_only,
                               includes=args.include, excludes=args.exclude)
            output = Path(args.output)
            if output.exists() and not args.force:
                raise MapError("output exists; pass --force to replace it")
            output.parent.mkdir(parents=True, exist_ok=True)
            rendered = (json.dumps(map_data, indent=2, sort_keys=True) + "\n").encode("utf-8")
            if len(rendered) > MAX_MAP_BYTES:
                raise MapError("map exceeds the readable size limit; reduce analysis scope")
            output.write_bytes(rendered)
            print(json.dumps(_summary(map_data), indent=2))
            return 0 if map_data["completeness"]["complete"] else 1
        map_data = _load_json(args.map, "map")
        if args.cmd == "validate":
            errs = validate_map(map_data, args.root)
            print(json.dumps({"valid": not errs, "errors": errs}, indent=2))
            return 0 if not errs else 1
        if args.cmd == "summary":
            print(json.dumps(_summary(map_data), indent=2)); return 0
        if args.cmd == "symbols":
            rows = map_data.get("symbols") or []
            if args.file:
                rows = [s for s in rows if s.get("file") == args.file]
            if args.query:
                needle = args.query.lower()
                rows = [s for s in rows if needle in str(s.get("qualified_name", "")).lower()]
            print(json.dumps(rows, indent=2)); return 0
        if args.cmd == "deps":
            rows = [d for d in map_data.get("dependencies") or []
                    if d.get("from") == args.file]
            print(json.dumps(rows, indent=2)); return 0
        if args.cmd == "impact":
            print(json.dumps(impact_of_file(map_data, args.file,
                                            transitive=not args.direct), indent=2))
            return 0
        if args.cmd == "callers":
            print(json.dumps(callers_of(map_data, args.symbol), indent=2))
            return 0
        return 2
    except (MapError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
