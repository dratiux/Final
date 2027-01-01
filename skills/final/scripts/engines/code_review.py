#!/usr/bin/env python3
"""Deterministic diff-aware code review engine (stdlib only).

Reviews an explicit Git change set against a validated WU-07 semantic map,
runs a bounded deterministic Python rule registry, validates every finding
against the actual source bytes, records impact context, and emits the
canonical ``final.code-review/1`` artifact.

It never executes repository code, never writes workflow state, and never
creates an approval. A clean review means only that the configured rules
found nothing in their documented coverage.

Usage:
    python3 code_review.py review --root REPO --base REV (--target REV | --working-tree)
        [--merge-base] [--semantic-map MAP.json] --output OUT.json [--force]
    python3 code_review.py validate --artifact OUT.json --root REPO
    python3 code_review.py replay --artifact OUT.json --root REPO
    python3 code_review.py findings --artifact OUT.json [--severity S]
    python3 code_review.py impact --artifact OUT.json [--file PATH]
    python3 code_review.py --self-test
Exit codes: 0 ok, 1 review not complete/invalid or findings at/above
``fail_on_severity`` in ``.final.yml``, 2 invalid input.
"""
import argparse
import ast
import copy
import datetime
import difflib
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import tokenize
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import artifact_identity  # noqa: E402
import final_config  # noqa: E402
import semantic_map  # noqa: E402
import validate_findings  # noqa: E402

ARTIFACT = "final.code-review/1"
SCHEMA_VERSION = 1
ANALYZER_NAME = "final-code-review"
ANALYZER_VERSION = "1"
RULE_SET_VERSION = "2"
# Every source language the classifier can name: the supported one (python)
# plus the unsupported ones. Drives the blocked/not-reviewed cascade so a
# source-language file the review cannot cover is never a clean pass.
SOURCE_LANGUAGES = (semantic_map.SUPPORTED_SOURCE_LANGUAGES
                    | semantic_map.UNSUPPORTED_SOURCE_LANGUAGES)
COMPLETENESS = ("complete", "partial", "blocked", "invalid", "not-reviewed")
VERDICT_BY_STATUS = {"complete": "COMPLETE", "partial": "PARTIAL",
                     "blocked": "BLOCKED", "invalid": "INVALID",
                     "not-reviewed": "NOT REVIEWED"}

MAX_CHANGED_FILES = 5000
MAX_SOURCE_BYTES = semantic_map.MAX_SOURCE_BYTES
MAX_TOTAL_BYTES = semantic_map.MAX_TOTAL_BYTES
MAX_FINDINGS = 10000
MAX_IMPACT = 50000
MAX_DIFF_LINES = 20000
MAX_REVIEW_BYTES = 256 * 1024 * 1024

SECRET_NAME_RE = re.compile(r"(?i)(password|passwd|secret|token|api[_-]?key|apikey)")
_PLACEHOLDER_EXACT = frozenset({
    "changeme", "change_me", "change-me", "placeholder", "example", "dummy",
    "secret", "password", "your_api_key", "your-api-key", "your_secret",
    "your_token", "xxx", "xxxxxxxx", "todo", "tbd", "none", "null",
})
_PLACEHOLDER_PREFIXES = (
    "env:", "${", "your_", "your-", "example", "placeholder", "changeme",
    "change_me", "change-me", "dummy", "fake", "sample", "test_", "mock_",
    "replace_", "replace-",
)
_SQL_VERB_RE = re.compile(
    r"(?is)\b(select|insert|update|delete|drop|alter|create)\b"
)
_SAFE_YAML_LOADERS = frozenset({
    "SafeLoader", "CSafeLoader", "yaml.SafeLoader", "yaml.CSafeLoader",
})
INLINE_IGNORE_RE = re.compile(
    r"^\s*#\s*final:\s*ignore\b(.*)$",
    re.IGNORECASE,
)
RULE_ID_TOKEN_RE = re.compile(r"\bWU\d{2}-[A-Z]+-\d{3}\b")
SEVERITY_RANK = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1,
                 "Informational": 0}


class ReviewError(Exception):
    """Invalid or unsafe review input."""


# Rule IDs disabled by the repository's .final.yml for the review currently
# running. The CLI is single-threaded and reviews are sequential, so a module
# scope scoped to one review() call is the simplest correct threading; it is
# reset at the start of every review. Validation (validate/replay) does not
# re-run the rules, so the registry alone determines what findings may exist.
_disabled = frozenset()
# .final.yml problems recorded for the current review() call (reset each run):
# parse/fallback warnings and the ignored-file notices. Surfaced as
# limitations so a review with an applied/attempted config documents it.
_review_config_errors = {"yml": (), "ignored": ()}


RULES = (
    {"rule_id": "WU08-SEC-001", "version": "2", "title": "Dynamic code execution",
     "category": "Security", "severity": "High", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "eval()/exec()/compile()/__import__() executes or compiles dynamically constructed code.",
     "limitations": "Dynamic dispatch through other APIs or getattr chains is out of scope.",
     "false_positives": "Sanctioned sandboxes or plugin loaders may use these deliberately.",
     "recommended_fix": "Replace dynamic execution with an explicit typed dispatch.",
     "preventive_recommendation": "Ban dynamic execution in reviewed code."},
    {"rule_id": "WU08-SEC-002", "version": "2", "title": "Insecure deserialization",
     "category": "Security", "severity": "High", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "pickle/marshal/shelve/unsafe yaml.load can execute arbitrary constructors from untrusted data.",
     "limitations": "Simple module and from-import aliases are tracked; dynamic calls are out of scope.",
     "false_positives": "Trusted local caches may accept pickle; yaml.SafeLoader/CSafeLoader are allowed.",
     "recommended_fix": "Use a data-only format (JSON) or yaml.safe_load/SafeLoader/CSafeLoader.",
     "preventive_recommendation": "Never deserialize untrusted input with pickle, marshal, shelve, or unsafe YAML loaders."},
    {"rule_id": "WU08-SEC-003", "version": "2", "title": "Subprocess shell invocation",
     "category": "Security", "severity": "High", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "subprocess with shell=True or getoutput/getstatusoutput interprets a command string via a shell.",
     "limitations": "Only literal shell=True keywords and direct/aliased subprocess helpers are recognized.",
     "false_positives": "A fully constant, non-user-controlled command may be acceptable.",
     "recommended_fix": "Pass an argument list with shell=False.",
     "preventive_recommendation": "Never build shell strings from input."},
    {"rule_id": "WU08-SEC-004", "version": "2", "title": "OS shell command execution",
     "category": "Security", "severity": "High", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "os.system/os.popen passes a string to the platform shell.",
     "limitations": "Only direct/aliased os.system and os.popen calls are recognized.",
     "false_positives": "A constant command with no input is still shell-interpreted.",
     "recommended_fix": "Use subprocess with an argument list and shell=False.",
     "preventive_recommendation": "Avoid os.system and os.popen entirely."},
    {"rule_id": "WU08-SEC-005", "version": "2", "title": "Hardcoded credential",
     "category": "Security", "severity": "Medium",
     "classification": "Security Vulnerability", "confidence": "High",
     "status": "Detected",
     "description": "A credential-shaped variable, attribute, or dict key is assigned a non-trivial string literal.",
     "limitations": "Obvious placeholder literals are filtered; indirect construction is out of scope.",
     "false_positives": "Documented fake/test fixtures that do not use placeholder prefixes may match.",
     "recommended_fix": "Load the value from an owner-controlled secret source or environment variable.",
     "preventive_recommendation": "Scan and rotate committed credentials."},
    {"rule_id": "WU08-SEC-006", "version": "1", "title": "SQL string construction in execute",
     "category": "Security", "severity": "High", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "A SQL query built via f-string, .format(), % formatting, or + concatenation is passed directly to execute/executemany.",
     "limitations": "Only inline string expressions containing a SQL verb are matched; queries built in prior variables are out of scope.",
     "false_positives": "Queries that only interpolate trusted table/column constants still trigger.",
     "recommended_fix": "Use parameterized queries with driver placeholders instead of string interpolation.",
     "preventive_recommendation": "Enforce parameterized SQL queries in data-access layers."},
    {"rule_id": "WU08-SEC-007", "version": "1", "title": "Weak hash algorithm",
     "category": "Security", "severity": "Medium", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "hashlib.md5()/sha1() is used without usedforsecurity=False.",
     "limitations": "Only direct/aliased hashlib.md5 and hashlib.sha1 calls are recognized.",
     "false_positives": "Non-cryptographic checksums or cache keys should pass usedforsecurity=False.",
     "recommended_fix": "Use SHA-256/SHA-3 for security contexts, or pass usedforsecurity=False for non-security digests.",
     "preventive_recommendation": "Reserve MD5/SHA-1 strictly for legacy non-security compatibility."},
    {"rule_id": "WU08-SEC-008", "version": "1", "title": "Disabled TLS verification",
     "category": "Security", "severity": "High", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "TLS certificate verification is disabled via requests/httpx verify=False or ssl._create_unverified_context().",
     "limitations": "Only literal verify=False and direct/aliased ssl._create_unverified_context calls are recognized.",
     "false_positives": "Isolated local test harnesses using self-signed certificates may suppress inline with a reason.",
     "recommended_fix": "Keep verify=True and configure a trusted CA bundle path when using internal CAs.",
     "preventive_recommendation": "Never ship disabled TLS verification to production."},
    {"rule_id": "WU08-SEC-009", "version": "1", "title": "Insecure temporary file creation",
     "category": "Security", "severity": "Medium", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "tempfile.mktemp() returns a filename without atomically creating it, exposing a TOCTOU race.",
     "limitations": "Only direct/aliased tempfile.mktemp calls are recognized.",
     "false_positives": "Rare cases requiring only a unique non-file name still match.",
     "recommended_fix": "Use tempfile.mkstemp(), NamedTemporaryFile(), or TemporaryDirectory().",
     "preventive_recommendation": "Never use tempfile.mktemp()."},
    {"rule_id": "WU08-SEC-010", "version": "1", "title": "Unsafe XML parsing",
     "category": "Security", "severity": "Medium", "classification": "Security Vulnerability",
     "confidence": "High", "status": "Detected",
     "description": "xml.etree.ElementTree, xml.dom.minidom, or xml.sax parses XML without entity-expansion protections.",
     "limitations": "Only parse, fromstring, and parseString calls on those stdlib XML modules are recognized.",
     "false_positives": "Parsing strictly trusted static XML generated internally still matches.",
     "recommended_fix": "Use defusedxml (for example defusedxml.ElementTree) for untrusted XML input.",
     "preventive_recommendation": "Prefer defusedxml or strict data formats such as JSON."},
    {"rule_id": "WU08-ERR-001", "version": "2", "title": "Exception swallowed",
     "category": "Error Handling", "severity": "Medium", "classification": "Potential Defect",
     "confidence": "High", "status": "Detected",
     "description": "An exception handler contains only pass or ellipsis (...).",
     "limitations": "A handler that logs or returns a sentinel is not flagged.",
     "false_positives": "Intentional best-effort cleanup may do this.",
     "recommended_fix": "Record the error or re-raise a narrower exception.",
     "preventive_recommendation": "Never silently discard unexpected exceptions."},
    {"rule_id": "WU08-ERR-002", "version": "1", "title": "Bare exception handler",
     "category": "Error Handling", "severity": "Medium", "classification": "Potential Defect",
     "confidence": "High", "status": "Detected",
     "description": "A bare except catches BaseException including exits and interrupts.",
     "limitations": "Only ast.ExceptHandler with no type is recognized.",
     "false_positives": "Top-level supervisors may intentionally catch everything.",
     "recommended_fix": "Catch the specific expected exception types.",
     "preventive_recommendation": "Never use a bare except."},
    {"rule_id": "WU08-COR-001", "version": "1", "title": "Unreachable statement",
     "category": "Correctness", "severity": "Low", "classification": "Potential Defect",
     "confidence": "High", "status": "Detected",
     "description": "A statement follows an unconditional return/raise/break/continue.",
     "limitations": "Only statements in the same AST body are recognized.",
     "false_positives": "None expected for the same block.",
     "recommended_fix": "Remove or move the unreachable statement.",
     "preventive_recommendation": "Keep control flow explicit."},
    {"rule_id": "WU08-CON-001", "version": "1", "title": "Removed symbol still referenced",
     "category": "Change Consistency", "severity": "Medium",
     "classification": "Engineering Recommendation", "confidence": "Moderate",
     "status": "Needs Verification",
     "description": "A changed file removed a definition still referenced by a mapped caller.",
     "limitations": "Name-based semantic-map resolution; dynamic callers are not proven.",
     "false_positives": "The caller may be dead code or the name may be shadowed.",
     "recommended_fix": "Update or remove the remaining callers.",
     "preventive_recommendation": "Search references before removing public symbols."},
)
RULE_BY_ID = {rule["rule_id"]: rule for rule in RULES}


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(obj):
    return "sha256:" + artifact_identity.sha256_text(_canonical(obj))


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_rel(path):
    if not isinstance(path, str) or not path or "\x00" in path:
        return False
    if os.name == "nt" and "\\" in path:
        return False
    candidate = Path(path)
    return not candidate.is_absolute() and ".." not in candidate.parts


def _rev(root, value):
    data = semantic_map.git_read(root, "rev-parse", "--verify", f"{value}^{{commit}}")
    if not data:
        raise ReviewError(f"unknown Git revision {value!r}")
    text = data.decode("utf-8", "replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", text):
        raise ReviewError(f"invalid Git revision {value!r}")
    return text


def _git_diff_changes(root, base, target=None):
    args = ["diff", "--name-status", "-z", "--find-renames", "--find-copies",
            "--no-ext-diff", "--no-textconv", "--ignore-submodules=all", base]
    if target:
        args.append(target)
    raw = semantic_map.git_read(root, *args)
    if raw is None:
        raise ReviewError("Git diff unavailable")
    tokens = [t for t in raw.split(b"\0")]
    changes, index = [], 0
    while index < len(tokens):
        token = tokens[index]
        if not token:
            index += 1
            continue
        status = token.decode("utf-8", "replace")
        code = status[:1]
        index += 1
        if code in ("R", "C"):
            if index + 1 >= len(tokens):
                raise ReviewError("malformed Git rename output")
            old_path = tokens[index].decode("utf-8", "replace")
            new_path = tokens[index + 1].decode("utf-8", "replace")
            index += 2
        else:
            if index >= len(tokens):
                raise ReviewError("malformed Git diff output")
            old_path = new_path = tokens[index].decode("utf-8", "replace")
            index += 1
        changes.append({"git_status": status, "change_type":
                        {"A": "added", "M": "modified", "D": "deleted",
                         "R": "renamed", "C": "copied", "T": "type-changed"}.get(code, "other"),
                        "old_path": old_path, "new_path": new_path})
    if target is None:
        untracked = semantic_map.git_read(root, "ls-files", "-o", "--exclude-standard", "-z")
        for item in (untracked or b"").split(b"\0"):
            if item:
                path = item.decode("utf-8", "replace")
                changes.append({"git_status": "A", "change_type": "added",
                                "old_path": path, "new_path": path})
    return changes


def _target_bytes(root, path, target_commit):
    if target_commit is None:
        return artifact_identity.confined_filesystem_bytes(
            root, path, max_bytes=MAX_SOURCE_BYTES)
    raw = semantic_map.git_read(root, "show", f"{target_commit}:{path}")
    if raw is None:
        raise ReviewError(f"target blob unavailable: {path}")
    if len(raw) > MAX_SOURCE_BYTES:
        raise ReviewError(f"target blob exceeds the source limit: {path}")
    return raw


def _base_bytes(root, path, base_commit):
    raw = semantic_map.git_read(root, "show", f"{base_commit}:{path}")
    if raw is None:
        raise ReviewError(f"base blob unavailable: {path}")
    if len(raw) > MAX_SOURCE_BYTES:
        raise ReviewError(f"base blob exceeds the source limit: {path}")
    return raw


def _line_ranges(base_text, target_text):
    base_lines = base_text.splitlines(keepends=True)
    target_lines = target_text.splitlines(keepends=True)
    if len(base_lines) + len(target_lines) > MAX_DIFF_LINES:
        # Bounded deterministic fallback: multiset line matching, no
        # quadratic alignment. It may over-report moved lines.
        def hashes(lines):
            counts = {}
            for line in lines:
                key = hashlib.sha256(line.encode("utf-8", "surrogatepass")).hexdigest()
                counts[key] = counts.get(key, 0) + 1
            return counts
        base_counts, target_counts = hashes(base_lines), hashes(target_lines)
        remaining_base, remaining_target = dict(base_counts), dict(target_counts)
        added = set()
        for index, line in enumerate(target_lines, 1):
            key = hashlib.sha256(line.encode("utf-8", "surrogatepass")).hexdigest()
            if remaining_base.get(key, 0) > 0:
                remaining_base[key] -= 1
            else:
                added.add(index)
        deleted = set()
        for index, line in enumerate(base_lines, 1):
            key = hashlib.sha256(line.encode("utf-8", "surrogatepass")).hexdigest()
            if remaining_target.get(key, 0) > 0:
                remaining_target[key] -= 1
            else:
                deleted.add(index)
        return {"algorithm": "bounded-hash-multiset", "autojunk": False,
                "added_lines": sorted(added), "deleted_lines": sorted(deleted),
                "changed_ranges": []}
    matcher = difflib.SequenceMatcher(None, base_lines, target_lines, autojunk=False)
    added, deleted, ranges = set(), set(), []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ("insert", "replace"):
            ranges.append({"start": j1 + 1, "end": j2})
            added.update(range(j1 + 1, j2 + 1))
        if tag in ("delete", "replace"):
            deleted.update(range(i1 + 1, i2 + 1))
    return {"algorithm": "difflib.SequenceMatcher", "autojunk": False,
            "added_lines": sorted(added), "deleted_lines": sorted(deleted),
            "changed_ranges": ranges}


def _overlaps(node, lines):
    start = getattr(node, "lineno", None)
    end = getattr(node, "end_lineno", start)
    if start is None:
        return False
    return any(line in lines for line in range(start, (end or start) + 1))


def _module_symbols(tree):
    names = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            args = ()
            if kind == "function":
                args = tuple(a.arg for a in node.args.args)
            names[node.name] = {"kind": kind, "line": node.lineno,
                                "args": args}
    return names


def _import_aliases(tree):
    """Collect simple module and from-import aliases from an AST."""
    module_aliases = {}
    name_aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if alias.asname:
                    module_aliases[bound] = alias.name
                else:
                    module_aliases[bound] = bound
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for alias in node.names:
                if alias.name == "*":
                    continue
                bound = alias.asname or alias.name
                name_aliases[bound] = f"{node.module}.{alias.name}"
    return module_aliases, name_aliases


def _attr_chain(node):
    parts = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return list(reversed(parts))
    return None


def _resolve_symbol(node, module_aliases, name_aliases):
    """Resolve a Name or Attribute AST node to a canonical dotted name."""
    if isinstance(node, ast.Name):
        if name_aliases and node.id in name_aliases:
            return name_aliases[node.id]
        return node.id
    chain = _attr_chain(node)
    if not chain:
        return None
    head = chain[0]
    rest = ".".join(chain[1:])
    if name_aliases and head in name_aliases:
        return f"{name_aliases[head]}.{rest}"
    if module_aliases and head in module_aliases:
        return f"{module_aliases[head]}.{rest}"
    return ".".join(chain)


def _is_placeholder_secret(value):
    stripped = value.strip()
    low = stripped.lower()
    if low in _PLACEHOLDER_EXACT:
        return True
    if low.startswith(_PLACEHOLDER_PREFIXES):
        return True
    if low.startswith("<") and low.endswith(">"):
        return True
    if set(low) <= set("x*-_."):
        return True
    return False


def _secret_target_label(target):
    if isinstance(target, ast.Name) and SECRET_NAME_RE.search(target.id):
        return target.id
    if isinstance(target, ast.Attribute) and SECRET_NAME_RE.search(target.attr):
        return f".{target.attr}" if not isinstance(target.value, ast.Name) else f"{target.value.id}.{target.attr}"
    return None


def _is_sql_constant(node):
    return (isinstance(node, ast.Constant) and isinstance(node.value, str)
            and bool(_SQL_VERB_RE.search(node.value)))


def _flatten_add(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _flatten_add(node.left) + _flatten_add(node.right)
    return [node]


def _sql_construction_kind(arg):
    """Return a description if arg dynamically builds SQL, else None."""
    if isinstance(arg, ast.JoinedStr):
        static = "".join(
            p.value for p in arg.values
            if isinstance(p, ast.Constant) and isinstance(p.value, str))
        has_dynamic = any(isinstance(p, ast.FormattedValue) for p in arg.values)
        if has_dynamic and _SQL_VERB_RE.search(static):
            return "f-string"
        return None
    if (isinstance(arg, ast.Call) and isinstance(arg.func, ast.Attribute)
            and arg.func.attr == "format" and _is_sql_constant(arg.func.value)):
        return ".format()"
    if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Mod) \
            and _is_sql_constant(arg.left):
        return "% formatting"
    if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
        parts = _flatten_add(arg)
        has_sql = any(_is_sql_constant(p) for p in parts)
        has_non_const = any(not isinstance(p, ast.Constant) for p in parts)
        if has_sql and has_non_const:
            return "+ concatenation"
    return None


def _is_ellipsis_stmt(stmt):
    return (isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Constant)
            and stmt.value.value is Ellipsis)


def _rule_match(rule_id, node, lines, module_aliases=None, name_aliases=None):
    """Return (start, end, evidence, root_cause) or None for one AST node."""
    if not _overlaps(node, lines):
        return None
    mod_aliases = module_aliases or {}
    nm_aliases = name_aliases or {}
    if rule_id == "WU08-SEC-001" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved in ("eval", "exec", "compile", "__import__",
                        "builtins.eval", "builtins.exec",
                        "builtins.compile", "builtins.__import__"):
            short = resolved.split(".")[-1]
            return (node.lineno, node.end_lineno, f"{resolved}() call",
                    f"Dynamic execution or compilation via {short}().")
    if rule_id == "WU08-SEC-002" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved in ("pickle.load", "pickle.loads",
                        "marshal.load", "marshal.loads",
                        "shelve.open", "yaml.unsafe_load"):
            return (node.lineno, node.end_lineno,
                    f"{resolved}() deserialization",
                    "Deserializing untrusted bytes can execute constructors.")
        if resolved == "yaml.load":
            safe = False
            for kw in node.keywords:
                if kw.arg == "Loader":
                    loader = _resolve_symbol(kw.value, mod_aliases, nm_aliases)
                    if loader in _SAFE_YAML_LOADERS:
                        safe = True
                        break
            if not safe:
                return (node.lineno, node.end_lineno,
                        "yaml.load() deserialization",
                        "Deserializing YAML without SafeLoader/CSafeLoader can execute constructors.")
    if rule_id == "WU08-SEC-003" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved in ("subprocess.getoutput", "subprocess.getstatusoutput"):
            return (node.lineno, node.end_lineno,
                    f"{resolved}()",
                    "A shell interprets the command string.")
        if resolved in ("subprocess.run", "subprocess.call", "subprocess.Popen",
                        "subprocess.check_output", "subprocess.check_call"):
            for keyword in node.keywords:
                if keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) \
                        and keyword.value.value is True:
                    return (node.lineno, node.end_lineno,
                            f"{resolved}(shell=True)",
                            "A shell interprets the command string.")
    if rule_id == "WU08-SEC-004" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved in ("os.system", "os.popen"):
            return (node.lineno, node.end_lineno, f"{resolved}()",
                    "The platform shell executes the string.")
    if rule_id == "WU08-SEC-005":
        if isinstance(node, ast.Assign) \
                and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str) \
                and len(node.value.value) >= 8 \
                and not _is_placeholder_secret(node.value.value):
            for target in node.targets:
                label = _secret_target_label(target)
                if label:
                    return (node.lineno, node.end_lineno,
                            f"{label} = <{len(node.value.value)}-char literal>",
                            "A credential-shaped value is committed in source.")
        if isinstance(node, ast.AnnAssign) \
                and node.value is not None \
                and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str) \
                and len(node.value.value) >= 8 \
                and not _is_placeholder_secret(node.value.value):
            label = _secret_target_label(node.target)
            if label:
                return (node.lineno, node.end_lineno,
                        f"{label} = <{len(node.value.value)}-char literal>",
                        "A credential-shaped value is committed in source.")
        if isinstance(node, ast.Dict):
            for key, val in zip(node.keys, node.values):
                if (isinstance(key, ast.Constant) and isinstance(key.value, str)
                        and SECRET_NAME_RE.search(key.value)
                        and isinstance(val, ast.Constant) and isinstance(val.value, str)
                        and len(val.value) >= 8
                        and not _is_placeholder_secret(val.value)
                        and _overlaps(val, lines)):
                    return (key.lineno, val.end_lineno,
                            f"{key.value}: <{len(val.value)}-char literal>",
                            "A credential-shaped value is committed in source.")
    if rule_id == "WU08-SEC-006" and isinstance(node, ast.Call) \
            and isinstance(node.func, ast.Attribute) \
            and node.func.attr in ("execute", "executemany") \
            and node.args:
        kind = _sql_construction_kind(node.args[0])
        if kind:
            return (node.lineno, node.end_lineno,
                    f".{node.func.attr}() with SQL {kind}",
                    "Dynamic SQL string construction risks SQL injection.")
    if rule_id == "WU08-SEC-007" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved in ("hashlib.md5", "hashlib.sha1"):
            non_sec = any(
                kw.arg == "usedforsecurity"
                and isinstance(kw.value, ast.Constant)
                and kw.value.value is False
                for kw in node.keywords)
            if not non_sec:
                return (node.lineno, node.end_lineno,
                        f"{resolved}() without usedforsecurity=False",
                        "MD5 and SHA-1 are cryptographically weak hash algorithms.")
    if rule_id == "WU08-SEC-008" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved == "ssl._create_unverified_context":
            return (node.lineno, node.end_lineno,
                    "ssl._create_unverified_context()",
                    "TLS certificate verification is disabled.")
        if resolved and (resolved.startswith("requests.")
                         or resolved.startswith("httpx.")):
            if any(kw.arg == "verify"
                   and isinstance(kw.value, ast.Constant)
                   and kw.value.value is False
                   for kw in node.keywords):
                return (node.lineno, node.end_lineno,
                        f"{resolved}(verify=False)",
                        "TLS certificate verification is disabled.")
    if rule_id == "WU08-SEC-009" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved == "tempfile.mktemp":
            return (node.lineno, node.end_lineno,
                    "tempfile.mktemp()",
                    "mktemp() creates a race condition (TOCTOU) before file creation.")
    if rule_id == "WU08-SEC-010" and isinstance(node, ast.Call):
        resolved = _resolve_symbol(node.func, mod_aliases, nm_aliases)
        if resolved in (
                "xml.etree.ElementTree.parse",
                "xml.etree.ElementTree.fromstring",
                "xml.dom.minidom.parse",
                "xml.dom.minidom.parseString",
                "xml.sax.parse",
                "xml.sax.parseString"):
            return (node.lineno, node.end_lineno,
                    f"{resolved}() unsafe XML parse",
                    "Stdlib XML parsers do not protect against entity-expansion attacks.")
    if rule_id == "WU08-ERR-001" and isinstance(node, ast.ExceptHandler) \
            and node.body and all(isinstance(stmt, ast.Pass)
                                  or _is_ellipsis_stmt(stmt)
                                  for stmt in node.body):
        has_pass = any(isinstance(stmt, ast.Pass) for stmt in node.body)
        has_ellipsis = any(_is_ellipsis_stmt(stmt) for stmt in node.body)
        label = ("except ...: pass/..." if (has_pass and has_ellipsis)
                 else ("except ...: ..." if has_ellipsis else "except ...: pass"))
        return (node.lineno, node.end_lineno, label,
                "The error is silently discarded.")
    if rule_id == "WU08-ERR-002" and isinstance(node, ast.ExceptHandler) \
            and node.type is None:
        return (node.lineno, node.end_lineno, "bare except:",
                "BaseException, including interrupts and exits, is caught.")
    return None


def _parse_suppressions(source_text, path):
    """Parse strict `# final: ignore <RULE_ID[, ...]> [-- reason]` comments.

    Uses ``tokenize`` so comment-like strings inside literals are ignored.
    Comment-only lines apply to the line immediately below; trailing inline
    comments apply to the same line. Blanket ignores with no rule IDs are
    rejected and returned as limitation warnings.
    """
    suppressions = {}
    warnings = []
    source_lines = source_text.splitlines()
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source_text).readline))
    except (tokenize.TokenError, IndentationError):
        return suppressions, warnings
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        row = tok.start[0]
        match = INLINE_IGNORE_RE.match(tok.string)
        if not match:
            continue
        body = match.group(1) or ""
        if " -- " in body:
            ids_part, _, reason_part = body.partition(" -- ")
            ids_part, reason = ids_part.strip(), reason_part.strip()
        elif body.strip().startswith("--"):
            ids_part, reason = "", body.strip()[2:].strip()
        else:
            ids_part, reason = body.strip(), ""
        rule_ids = sorted(set(RULE_ID_TOKEN_RE.findall(ids_part.upper())))
        if not rule_ids:
            warnings.append(
                f"{path}:{row}: blanket '# final: ignore' without rule IDs "
                "is not allowed and was ignored")
            continue
        line_text = source_lines[row - 1] if 1 <= row <= len(source_lines) else ""
        target_line = (row + 1) if line_text.lstrip().startswith("#") else row
        for rule_id in rule_ids:
            if rule_id not in RULE_BY_ID:
                warnings.append(
                    f"{path}:{row}: inline ignore references unknown rule {rule_id}")
                continue
            suppressions[(target_line, rule_id)] = {
                "file": path,
                "line": target_line,
                "rule_id": rule_id,
                "reason": reason,
            }
    return suppressions, warnings


def _matching_suppression(suppressions, rule_id, start, end):
    if not suppressions or start is None:
        return None
    for line in range(start, (end or start) + 1):
        entry = suppressions.get((line, rule_id))
        if entry is not None:
            return entry
    return None


def _unreachable(tree, lines):
    found = []
    for node in ast.walk(tree):
        for _field, value in ast.iter_fields(node):
            if not isinstance(value, list) or not value:
                continue
            if not all(isinstance(item, ast.stmt) for item in value):
                continue
            for index, statement in enumerate(value[:-1]):
                if isinstance(statement, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    following = value[index + 1]
                    if _overlaps(following, lines):
                        found.append((following.lineno, following.end_lineno,
                                      "statement after unconditional control flow",
                                      "This statement cannot execute."))
    return found


def _excerpt(source_lines, start, end, limit=500):
    if not source_lines or start is None:
        return ""
    text = "\n".join(source_lines[max(0, start - 1):min(len(source_lines), end or start)])
    return text[:limit]


def _finding(rule, path, side, start, end, evidence, root_cause, source_lines,
             file_sha, changed, impact=False, symbol_id=None, related=None,
             target=None, change_digest=None, map_digest=None, node=None,
             severity=None):
    return {
        "id": None,
        "rule_id": rule["rule_id"], "rule_version": rule["version"],
        "classification": rule["classification"],
        "severity": severity or rule["severity"],
        "status": rule["status"], "category": rule["category"],
        "confidence": rule["confidence"], "title": rule["title"],
        "description": rule["description"],
        "evidence": evidence, "affected_files": [path],
        "impact": "Potential impact requires review.",
        "root_cause": root_cause,
        "preventive_recommendation": rule["preventive_recommendation"],
        "recommended_fix": rule["recommended_fix"],
        "verification_method": "Deterministic AST rule plus source-byte validation.",
        "file": path, "side": side, "start_line": start, "end_line": end,
        "start_col": getattr(node, "col_offset", None),
        "end_col": getattr(node, "end_col_offset", None),
        "changed_line_overlap": bool(changed), "impact_finding": bool(impact),
        "excerpt": _excerpt(source_lines, start, end), "file_sha256": file_sha,
        "symbol_id": symbol_id, "related": list(related or []),
        "target": target, "change_set_digest": change_digest,
        "semantic_map_digest": map_digest,
    }


def _run_local_rules(tree, path, side, lines, source_lines, file_sha, target,
                     change_digest, map_digest, disabled,
                     effective_cap=MAX_FINDINGS, suppressions=None,
                     applied_suppressions=None):
    local_findings = []
    module_aliases, name_aliases = _import_aliases(tree)
    for rule in RULES:
        if rule["rule_id"] == "WU08-CON-001" or rule["rule_id"] in disabled:
            continue
        if rule["rule_id"] == "WU08-COR-001":
            for start, end, evidence, cause in _unreachable(tree, lines):
                sup = _matching_suppression(suppressions, rule["rule_id"], start, end)
                if sup is not None:
                    if applied_suppressions is not None:
                        applied_suppressions.append(dict(sup))
                    continue
                local_findings.append(_finding(rule, path, side, start, end,
                                               evidence, cause, source_lines,
                                               file_sha, True,
                                               target=target,
                                               change_digest=change_digest,
                                               map_digest=map_digest))
            continue
        for node in ast.walk(tree):
            match = _rule_match(rule["rule_id"], node, lines,
                                module_aliases=module_aliases,
                                name_aliases=name_aliases)
            if match:
                start, end, evidence, cause = match
                sup = _matching_suppression(suppressions, rule["rule_id"], start, end)
                if sup is not None:
                    if applied_suppressions is not None:
                        applied_suppressions.append(dict(sup))
                    continue
                # `except ...: pass` / `...` inside a tests/ path is Informational
                # at most: test fixtures use it deliberately. (Test paths
                # are also excluded by default in drop_ignored; this caps
                # severity if such a file is ever reviewed directly.)
                sev = None
                if rule["rule_id"] == "WU08-ERR-001" and \
                        final_config.is_test_path(path):
                    sev = "Informational"
                local_findings.append(_finding(rule, path, side, start, end,
                                               evidence, cause, source_lines,
                                               file_sha, True,
                                               target=target,
                                               change_digest=change_digest,
                                               map_digest=map_digest, node=node,
                                               severity=sev))
    return local_findings


def _config_digest(config):
    return _digest(config)


def _finding_limit_note(cap):
    if cap == MAX_FINDINGS:
        return "finding limit reached"
    return f"finding limit reached (.final.yml max_findings {cap})"


def _change_digest(mode, base_commit, target_commit, changes):
    material = {"mode": mode, "base": base_commit,
                "target": target_commit or "working-tree",
                "files": sorted(({"status": c.get("change_type"),
                                  "old": c.get("old_path"), "new": c.get("new_path"),
                                  "old_sha256": c.get("old_sha256"),
                                  "new_sha256": c.get("new_sha256"),
                                  "old_language": c.get("old_language"),
                                  "new_language": c.get("new_language")}
                                 for c in changes),
                                key=lambda c: (str(c["new"]), str(c["old"]), str(c["status"])))}
    return _digest(material)


def _collect_changes(root, base_commit, target_commit):
    """Hydrate a Git change set under one shared policy (used by run and validate)."""
    raw_changes = _git_diff_changes(root, base_commit, target_commit)
    truncated = len(raw_changes) > MAX_CHANGED_FILES
    if truncated:
        raw_changes = raw_changes[:MAX_CHANGED_FILES]
    changes, invalid = [], []
    for raw in raw_changes:
        record = {"git_status": raw["git_status"], "change_type": raw["change_type"],
                  "old_path": raw["old_path"], "new_path": raw["new_path"],
                  "old_sha256": None, "new_sha256": None,
                  "old_language": None, "new_language": None,
                  "parse_status": "not-parsed", "changed_lines": None,
                  "binary": False, "limitation": None}
        if not (_safe_rel(record["old_path"]) and _safe_rel(record["new_path"])):
            record["limitation"] = "unsafe path from Git metadata"
            invalid.append(record)
            changes.append(record)
            continue
        record["old_language"] = semantic_map.classify_language(record["old_path"])[0]
        record["new_language"] = semantic_map.classify_language(record["new_path"])[0]
        try:
            if record["change_type"] != "added":
                old = _base_bytes(root, record["old_path"], base_commit)
                record["old_sha256"] = hashlib.sha256(old).hexdigest()
            if record["change_type"] != "deleted":
                new = _target_bytes(root, record["new_path"], target_commit)
                record["new_sha256"] = hashlib.sha256(new).hexdigest()
        except (ReviewError, artifact_identity.ArtifactPathError) as exc:
            record["limitation"] = str(exc)
            invalid.append(record)
            changes.append(record)
            continue
        changes.append(record)
    return changes, invalid, truncated


def _module_reference(map_data, caller_file, old_path):
    """True when the caller imports the removed module (path or module stem)."""
    stem = Path(old_path).stem
    if caller_file == old_path:
        return True
    for dep in map_data.get("dependencies") or []:
        if dep.get("from") != caller_file:
            continue
        if dep.get("to"):
            if dep.get("to") == old_path:
                return True
            continue
        module = dep.get("module")
        if isinstance(module, str) and module.split(".")[-1] == stem:
            return True
    return False


def _removed_symbol_findings(map_data, root, target_commit, old_path, removed_names,
                             target_identity, change_digest, map_digest,
                             changed_lines_by_file, disabled=frozenset()):
    """Impact findings for removed definitions referenced by mapped callers.

    Returns (findings, truncated). WU08-CON-001 is skipped when its rule id
    is in `disabled` (a .final.yml `rules: off` entry).
    """
    out = []
    truncated = False
    for name in sorted(removed_names):
        callers = [c for c in map_data.get("calls") or []
                   if c.get("name") == name
                   and c.get("status") in ("resolved-internal", "ambiguous",
                                           "unresolved", "potential")]
        kept = 0
        for caller in callers:
            caller_file = caller.get("caller_file")
            if not caller_file:
                continue
            callee_id = caller.get("callee_symbol_id")
            if callee_id:
                symbol = next((s for s in map_data.get("symbols") or []
                               if s.get("id") == callee_id), None)
                if (symbol and symbol.get("file") != old_path
                        and not _module_reference(map_data, caller_file, old_path)):
                    continue
            elif not _module_reference(map_data, caller_file, old_path):
                continue
            kept += 1
            if kept > 20:
                truncated = True
                break
            try:
                raw = _target_bytes(root, caller_file, target_commit)
                text = raw.decode("utf-8")
                sha = hashlib.sha256(raw).hexdigest()
            except (ReviewError, artifact_identity.ArtifactPathError,
                    UnicodeDecodeError):
                continue
            line = caller.get("line") or 1
            lines = text.splitlines()
            if line < 1 or line > len(lines):
                continue
            overlap = line in changed_lines_by_file.get(caller_file, set())
            finding = _finding(
                RULE_BY_ID["WU08-CON-001"], caller_file, "target", line, line,
                f"removed {old_path}:{name}; caller classified "
                f"{caller.get('status')} in the semantic map",
                "A removed symbol still has an internal reference.",
                lines, sha, overlap, impact=True, related=[old_path],
                target=target_identity, change_digest=change_digest,
                map_digest=map_digest)
            finding["confidence"] = (
                "Moderate" if caller.get("status") in
                ("resolved-internal", "ambiguous") else "Weak")
            if finding["rule_id"] in disabled:
                continue
            out.append(finding)
    return out, truncated


def review(root, base, *, target=None, working_tree=False, merge_base=False,
           semantic_map_path=None):
    """Run one deterministic review. Returns the canonical artifact."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise ReviewError("root is not a directory")
    if bool(target) == bool(working_tree):
        raise ReviewError("select exactly one of --target or --working-tree")
    if merge_base and not target:
        raise ReviewError("--merge-base requires --target")
    base_requested = base
    base_commit = _rev(root, base)
    target_commit = _rev(root, target) if target else None
    if merge_base:
        merge = semantic_map.git_read(root, "merge-base", base_commit, target_commit)
        if not merge:
            raise ReviewError("no merge base")
        merge_commit = merge.decode("utf-8", "replace").strip()
        if not re.fullmatch(r"[0-9a-f]{40}", merge_commit):
            raise ReviewError("invalid merge-base output")
        base_commit = merge_commit
    mode = ("base-working-tree" if working_tree else
            ("merge-base-target" if merge_base else "base-target"))
    # .final.yml repository configuration (optional; see final_config.py).
    # Absent or empty means built-in behaviour; malformed warns and falls
    # back without ever affecting the change-set or semantic-map digests.
    global _disabled, _review_config_errors
    yml_config, yml_warnings = final_config.load_config(root)
    _disabled = frozenset(final_config.rules_disabled(yml_config))
    _review_config_errors = {"yml": tuple(w for w in yml_warnings), "ignored": ()}
    final_yml = {
        "present": yml_config is not None,
        "config": (yml_config if yml_config else None),
        "warnings": yml_warnings,
        "disabled_rules": sorted(final_config.rules_disabled(yml_config)),
    }
    changes, invalid, truncated_changes = _collect_changes(root, base_commit,
                                                             target_commit)
    # ignore: drop matching changed files out of the analyzed change set.
    # They are excluded before the change-set digest, so the digest (and the
    # run id) reflects what was actually reviewed. The config block below
    # records the full normalized file for transparency.
    yml_ignored = final_config.drop_ignored(changes, yml_config)
    _ignored_notices = tuple(
        f".final.yml ignore: {r.get('new_path')} excluded from review"
        for r in yml_ignored)
    _review_config_errors["ignored"] = _ignored_notices
    change_digest = _change_digest(mode, base_commit, target_commit, changes)
    config = {"mode": mode, "merge_base": bool(merge_base),
              "max_changed_files": MAX_CHANGED_FILES,
              "max_source_bytes": MAX_SOURCE_BYTES,
              "max_total_bytes": MAX_TOTAL_BYTES,
              "max_findings": MAX_FINDINGS, "max_impact": MAX_IMPACT,
              "max_review_bytes": MAX_REVIEW_BYTES,
              "max_diff_lines": MAX_DIFF_LINES,
              "final_yml": final_yml,
              "rule_set_version": RULE_SET_VERSION,
              "analyzer_version": ANALYZER_VERSION}
    config_digest = _config_digest(config)
    run_id = "review-" + artifact_identity.sha256_text(
        "\0".join([config_digest, change_digest]))[:16]

    # Semantic map: built from the working tree, or supplied and validated.
    map_reasons = []
    if semantic_map_path:
        try:
            map_bytes = artifact_identity.confined_filesystem_bytes(
                Path(semantic_map_path).parent, Path(semantic_map_path).name,
                max_bytes=MAX_REVIEW_BYTES)
            map_data = json.loads(map_bytes.decode("utf-8"))
        except (artifact_identity.ArtifactPathError, ValueError, RecursionError) as exc:
            raise ReviewError(f"semantic map unreadable: {exc}") from exc
        map_source = "supplied"
    else:
        map_data = semantic_map.analyze(root)
        map_source = "built"
    if not isinstance(map_data, dict):
        raise ReviewError("semantic map must be a JSON object")
    try:
        map_reasons.extend(semantic_map.validate_map(map_data, root))
    except Exception as exc:  # malformed map must not crash the review
        map_reasons.append(f"semantic map validation failed: {exc}")
    if target_commit is not None:
        if (map_data.get("repository") or {}).get("commit") != target_commit:
            map_reasons.append("semantic map commit does not match the review target")
        if (map_data.get("repository") or {}).get("dirty") is not False:
            map_reasons.append("semantic map represents a dirty working tree")
    elif (map_data.get("repository") or {}).get("dirty") is None:
        map_reasons.append("semantic map working-tree state is unknown")
    if target_commit is not None and isinstance(map_data, dict):
        map_files = {f.get("path"): f for f in map_data.get("files") or []
                     if isinstance(f, dict)}
        for change in changes:
            path = change.get("new_path")
            if not path or change.get("change_type") == "deleted":
                continue
            record = map_files.get(path)
            if record is None:
                if change.get("new_language") == "python":
                    map_reasons.append(f"changed file absent from semantic map: {path}")
            elif (record.get("sha256") is not None
                    and record.get("status") != "unsupported"):
                # A changed file the map could not parse (non-Python docs,
                # unsupported source, a file the analyzer skipped) carries no
                # source hash. The map can only attest to files it analyzed, so
                # these must not be treated as a stale/changed source. A changed
                # file the map DID analyze (sha256 set, analyzable status) is
                # still compared byte-for-byte.
                if record.get("sha256") != change.get("new_sha256"):
                    map_reasons.append(
                        f"semantic map source hash differs from the target: {path}")
    map_usable = not map_reasons
    map_digest = map_data.get("digest")
    repo_meta = semantic_map.repository_metadata(root)
    target_identity = ({"mode": "working-tree",
                        "id": f"worktree@{repo_meta.get('commit') or 'unknown'}"}
                       if working_tree else
                       {"mode": "commit", "id": f"{target_commit}"})

    findings, impact, limitations, applied_suppressions = [], [], [], []
    total_bytes = 0
    impact_budget = MAX_IMPACT
    # max_findings (from .final.yml) is a reporting cap applied at the
    # deterministic dedup boundary, in addition to the engine hard cap.
    configured_cap = (yml_config or {}).get("max_findings")
    effective_cap = min(MAX_FINDINGS, configured_cap or MAX_FINDINGS)
    changed_lines_by_file = {}
    if truncated_changes:
        limitations.append(f"changed-file limit {MAX_CHANGED_FILES} reached")
    for record in invalid:
        limitations.append(f"{record['new_path'] or record['old_path']}: {record['limitation']}")
    analyzed_python = 0
    invalid_ids = {id(record) for record in invalid}
    for record in changes:
        if id(record) in invalid_ids:
            continue
        path = record["new_path"]
        old_path = record["old_path"]
        if record["change_type"] == "deleted":
            record["parse_status"] = "deleted"
            try:
                base_raw = _base_bytes(root, old_path, base_commit)
                total_bytes += len(base_raw)
                base_tree = ast.parse(base_raw.decode("utf-8"), filename=old_path)
            except (ReviewError, UnicodeDecodeError, SyntaxError, ValueError,
                    MemoryError, RecursionError) as exc:
                record["limitation"] = f"base file could not be parsed: {exc}"
                limitations.append(f"{old_path}: {record['limitation']}")
                continue
            if map_usable:
                removed_findings, removed_truncated = _removed_symbol_findings(
                    map_data, root, target_commit, old_path,
                    set(_module_symbols(base_tree)), target_identity,
                    change_digest, map_digest, changed_lines_by_file,
                    _disabled)
                findings.extend(removed_findings)
                if removed_truncated:
                    limitations.append("removed-symbol caller list truncated")
                if impact_budget > 0:
                    affected = sorted(set(
                        semantic_map.direct_dependents(map_data, old_path)))
                    kept = affected[:impact_budget]
                    impact_budget -= len(kept)
                    impact.append({"file": old_path, "affected_files": kept,
                                   "affected_count": len(kept),
                                   "truncated": len(affected) > len(kept)})
                else:
                    impact.append({"file": old_path, "affected_files": [],
                                   "affected_count": 0, "truncated": True})
            continue
        try:
            target_raw = _target_bytes(root, path, target_commit)
        except (ReviewError, artifact_identity.ArtifactPathError) as exc:
            record["limitation"] = str(exc)
            limitations.append(f"{path}: {exc}")
            continue
        if record["change_type"] == "added":
            base_raw = b""
        else:
            try:
                base_raw = _base_bytes(root, old_path, base_commit)
            except ReviewError as exc:
                record["limitation"] = str(exc)
                limitations.append(f"{old_path}: {exc}")
                continue
        if semantic_map.classify_language(path)[0] == "binary":
            record["binary"] = True
        total_bytes += len(target_raw) + len(base_raw)
        if total_bytes > MAX_TOTAL_BYTES:
            limitations.append("total analyzed byte limit reached")
            break
        language = semantic_map.classify_language(path)[0]
        record["new_language"] = language
        if language != "python":
            if language in semantic_map.UNSUPPORTED_SOURCE_LANGUAGES or language == "unknown":
                limitations.append(f"{path}: unsupported source language {language}")
            continue
        try:
            target_text = target_raw.decode("utf-8")
            base_text = base_raw.decode("utf-8")
        except UnicodeDecodeError:
            record["parse_status"] = "malformed-encoding"
            limitations.append(f"{path}: not valid UTF-8")
            continue
        try:
            target_tree = ast.parse(target_text, filename=path)
        except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
            record["parse_status"] = "parse-error"
            limitations.append(f"{path}: parse error: {str(exc)[:200]}")
            continue
        base_tree = None
        if base_raw:
            try:
                base_tree = ast.parse(base_text, filename=old_path)
            except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
                limitations.append(f"{old_path}: base parse error: {str(exc)[:200]}")
        record["parse_status"] = "parsed"
        analyzed_python += 1
        ranges = _line_ranges(base_text, target_text)
        record["changed_lines"] = {"added": len(ranges["added_lines"]),
                                   "deleted": len(ranges["deleted_lines"]),
                                   "ranges": ranges["changed_ranges"][:200]}
        if len(ranges["changed_ranges"]) > 200:
            limitations.append(f"{path}: changed-line range list truncated")
        if ranges.get("algorithm") == "bounded-hash-multiset":
            limitations.append(f"{path}: bounded hash-multiset diff used")
        source_lines = target_text.splitlines()
        file_suppressions, sup_warnings = _parse_suppressions(target_text, path)
        limitations.extend(sup_warnings)
        findings.extend(_run_local_rules(
            target_tree, path, "target", set(ranges["added_lines"]), source_lines,
            record["new_sha256"], target_identity, change_digest, map_digest,
            _disabled, effective_cap=effective_cap,
            suppressions=file_suppressions,
            applied_suppressions=applied_suppressions))
        # Change-consistency rule against the semantic map.
        changed_lines_by_file[path] = set(ranges["added_lines"])
        if map_usable:
            base_symbols = _module_symbols(base_tree) if base_tree else {}
            target_symbols = _module_symbols(target_tree)
            removed_findings, removed_truncated = _removed_symbol_findings(
                map_data, root, target_commit, old_path,
                set(base_symbols) - set(target_symbols), target_identity,
                change_digest, map_digest, changed_lines_by_file,
                _disabled)
            findings.extend(removed_findings)
            if removed_truncated:
                limitations.append("removed-symbol caller list truncated")
        if map_usable and impact_budget > 0:
            affected = sorted(set(semantic_map.transitive_dependents(map_data, path)))
            kept = affected[:impact_budget]
            impact_budget -= len(kept)
            impact.append({"file": path, "affected_files": kept,
                           "affected_count": len(kept),
                           "truncated": len(affected) > len(kept)})
        elif map_usable:
            impact.append({"file": path, "affected_files": [], "affected_count": 0,
                           "truncated": True})
    if any(entry.get("truncated") for entry in impact):
        limitations.append("impact traversal limit reached")
    # Deterministic IDs after sorting.
    findings.sort(key=lambda f: (f["file"], f["side"], f["start_line"], f["rule_id"],
                                 f["evidence"]))
    deduped, seen = [], set()
    for finding in findings:
        key = (finding["rule_id"], finding["file"], finding["side"],
               finding["start_line"], finding["end_line"], finding["evidence"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(finding)
        if len(deduped) >= effective_cap:
            limitations.append(_finding_limit_note(effective_cap))
            break
    for index, finding in enumerate(deduped, 1):
        finding["id"] = f"FC-REV-{index:03d}"

    deduped_suppressions = []
    seen_sup = set()
    for sup in sorted(applied_suppressions,
                      key=lambda s: (s["file"], s["line"], s["rule_id"], s["reason"])):
        key = (sup["file"], sup["line"], sup["rule_id"], sup["reason"])
        if key not in seen_sup:
            seen_sup.add(key)
            deduped_suppressions.append(sup)

    reasons = list(limitations) + [f"semantic map: {r}" for r in map_reasons]
    unsupported_languages = sorted({
        c.get("new_language") for c in changes
        if c.get("change_type") != "deleted" and not c.get("binary")
        and c.get("new_language") in semantic_map.UNSUPPORTED_SOURCE_LANGUAGES})
    has_python_change = any(
        c.get("change_type") != "deleted" and not c.get("binary")
        and c.get("new_language") == "python" for c in changes)
    if unsupported_languages and analyzed_python == 0 and not has_python_change:
        for lang in unsupported_languages:
            note = f"No rules for {lang} yet; nothing was reviewed"
            if note not in limitations:
                limitations.append(note)
        reasons = list(limitations) + [f"semantic map: {r}" for r in map_reasons]
    if invalid:
        status = "invalid"
    elif unsupported_languages and analyzed_python == 0 and not has_python_change:
        status = "not-reviewed"
    elif reasons:
        status = "partial"
    elif analyzed_python == 0 and any(
            change.get("change_type") != "deleted" and not change.get("binary")
            and (change.get("new_language") in SOURCE_LANGUAGES
                 or change.get("old_language") in SOURCE_LANGUAGES)
            for change in changes):
        status = "blocked"
    else:
        status = "complete"
    if map_reasons and status == "complete":
        status = "partial"
    artifact = {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION,
        "analyzer": {"name": ANALYZER_NAME, "version": ANALYZER_VERSION,
                     "rule_set_version": RULE_SET_VERSION,
                     "rules": [{"rule_id": r["rule_id"], "version": r["version"]}
                               for r in RULES]},
        "run": {"id": run_id, "generated_at": _now(), "config": config,
                "config_digest": config_digest},
        "repository": {"root": str(root), "commit": repo_meta["commit"],
                       "dirty": repo_meta["dirty"]},
        "base": {"commit": base_commit, "requested": base_requested, "mode": mode},
        "target": target_identity,
        "change_set": {"digest": change_digest, "files": changes,
                       "truncated": truncated_changes},
        "semantic_map": {"source": map_source,
                         "path": (str(Path(semantic_map_path).resolve())
                                  if semantic_map_path else None),
                         "digest": map_digest,
                         "commit": (map_data.get("repository") or {}).get("commit"),
                         "dirty": (map_data.get("repository") or {}).get("dirty"),
                         "config": (map_data.get("run") or {}).get("config"),
                         "usable": map_usable, "reasons": map_reasons,
                         "completeness": map_data.get("completeness")},
        "findings": deduped, "suppressions": deduped_suppressions, "impact": impact,
        # "unresolved" lists findings that are not proven by execution. The
        # "Detected" rules are evidence-checked but not executed, so they are
        # resolved-in-report; only "Needs Verification" heuristics (and the
        # reserved "Not Verified") remain unresolved. "Confirmed" is reserved
        # for human-verified, executed evidence and is never emitted by this
        # rule engine.
        "unresolved": [f for f in deduped if f["status"] not in
                       ("Detected", "Confirmed")],
        "limitations": sorted(set(limitations) | set(_review_config_errors["yml"])
                              | set(_ignored_notices)),
        "completeness": {"status": status, "reasons": sorted(set(reasons)),
                         "analyzed_python_files": analyzed_python,
                         "changed_files": len(changes)},
        "verdict": {"review": VERDICT_BY_STATUS.get(status, status.upper()),
                    "findings": len(deduped),
                    "no_changes": not changes,
                    "reviewed_source_files": analyzed_python,
                    # "clean" means the complete review found no findings. The
                    # completeness gate above already certifies that the whole
                    # change set was processed under a usable map, so a docs-only
                    # (no analyzed Python) complete, zero-finding review is
                    # legitimately clean, not implicitly suspect.
                    "clean": (status == "complete" and not deduped),
                    "approval": "none (review findings never approve lifecycle work)"},
        "digest": None,
    }
    artifact["digest"] = review_digest(artifact)
    return artifact


def _identity_body(artifact):
    body = {key: value for key, value in artifact.items() if key != "digest"}
    if isinstance(body.get("run"), dict):
        body["run"] = {key: value for key, value in body["run"].items()
                       if key not in ("generated_at", "id")}
    if isinstance(body.get("repository"), dict):
        body["repository"] = {key: value for key, value in body["repository"].items()
                              if key != "root"}
    if isinstance(body.get("semantic_map"), dict):
        body["semantic_map"] = {key: value for key, value in body["semantic_map"].items()
                                if key != "path"}
    if isinstance(body.get("base"), dict):
        body["base"] = {key: value for key, value in body["base"].items()
                        if key != "requested"}
    return body


def review_digest(artifact):
    return _digest(_identity_body(artifact))


def validate_review(artifact, root):
    """Return errors for a review artifact against the actual repository."""
    errs = []
    if not isinstance(artifact, dict):
        return ["review artifact is not an object"]
    if artifact.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if artifact.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    analyzer = artifact.get("analyzer")
    analyzer = analyzer if isinstance(analyzer, dict) else {}
    if analyzer.get("name") != ANALYZER_NAME or analyzer.get("version") != ANALYZER_VERSION:
        errs.append("analyzer identity mismatch")
    if analyzer.get("rule_set_version") != RULE_SET_VERSION:
        errs.append("rule-set version mismatch")
    declared_rules = {r.get("rule_id"): r.get("version")
                      for r in analyzer.get("rules") or [] if isinstance(r, dict)}
    if declared_rules != {r["rule_id"]: r["version"] for r in RULES}:
        errs.append("rule registry mismatch")
    if artifact.get("digest") != review_digest(artifact):
        errs.append("canonical digest mismatch")
    run = artifact.get("run") if isinstance(artifact.get("run"), dict) else {}
    config = run.get("config") if isinstance(run.get("config"), dict) else {}
    if run.get("config_digest") != _config_digest(config):
        errs.append("configuration digest mismatch")
    # max_findings cap: the artifact must never report more findings than the
    # effective cap recorded in its config, and must carry the truncation
    # limitation when it hit the cap exactly.
    yml_cfg = (config.get("final_yml") or {}).get("config")
    recorded_cap = (yml_cfg or {}).get("max_findings")
    effective_cap = min(MAX_FINDINGS, recorded_cap or MAX_FINDINGS)
    if isinstance(artifact.get("findings"), list) and \
            len(artifact.get("findings")) > effective_cap:
        errs.append("findings exceed the recorded max_findings cap")
    if len(artifact.get("findings") or []) >= effective_cap and \
            _finding_limit_note(effective_cap) not in (artifact.get("limitations") or []):
        errs.append("finding-limit limitation is missing at the recorded cap")
    root = Path(root).resolve()
    metadata = semantic_map.repository_metadata(root)
    repo = artifact.get("repository") if isinstance(artifact.get("repository"), dict) else {}
    base = artifact.get("base") if isinstance(artifact.get("base"), dict) else {}
    target = artifact.get("target") if isinstance(artifact.get("target"), dict) else {}
    try:
        base_commit = _rev(root, base.get("commit"))
    except ReviewError as exc:
        base_commit = None
        errs.append(str(exc))
    target_commit = None
    if target.get("mode") == "commit":
        try:
            target_commit = _rev(root, target.get("id"))
        except ReviewError as exc:
            errs.append(str(exc))
    else:
        if repo.get("commit") != metadata["commit"]:
            errs.append("repository commit mismatch")
        if repo.get("dirty") != metadata["dirty"]:
            errs.append("repository working-tree state mismatch")
    change_set = artifact.get("change_set") if isinstance(
        artifact.get("change_set"), dict) else {}
    files = change_set.get("files") if isinstance(change_set.get("files"), list) else []
    if not all(isinstance(f, dict) for f in files):
        errs.append("change-set inventory entries must be objects")
        files = [f for f in files if isinstance(f, dict)]
    if "findings" in artifact and not isinstance(artifact.get("findings"), list):
        errs.append("findings must be a list")
    if "suppressions" in artifact:
        raw_sup = artifact.get("suppressions")
        if not isinstance(raw_sup, list):
            errs.append("suppressions must be a list")
        else:
            for item in raw_sup:
                if (not isinstance(item, dict)
                        or not isinstance(item.get("file"), str)
                        or not isinstance(item.get("line"), int) or item.get("line") < 1
                        or item.get("rule_id") not in RULE_BY_ID
                        or not isinstance(item.get("reason"), str)):
                    errs.append("invalid suppression entry")
                    break
            else:
                sorted_sup = sorted(
                    raw_sup,
                    key=lambda s: (s["file"], s["line"], s["rule_id"], s["reason"]))
                if raw_sup != sorted_sup:
                    errs.append("suppressions are not in canonical order")
    mode = base.get("mode") or config.get("mode") or "base-target"
    if files and change_set.get("digest") != _change_digest(
            mode, base_commit, target_commit, files):
        errs.append("change-set file inventory does not match its digest")
    if base_commit:
        # Recompute the change set the same way the run did, including the
        # repository's .final.yml ignore filter (recorded in the artifact's
        # config), so an ignore-modified digest is reproducible.
        yml_recorded = (config.get("final_yml") or {}).get("config")
        try:
            recomputed, _invalid, _truncated = _collect_changes(
                root, base_commit, target_commit)
            final_config.drop_ignored(recomputed, yml_recorded)
            expected_digest = _change_digest(mode, base_commit, target_commit,
                                             recomputed)
        except (ReviewError, artifact_identity.ArtifactPathError) as exc:
            errs.append(f"change set cannot be recomputed: {exc}")
        else:
            if change_set.get("digest") != expected_digest:
                errs.append("change-set digest mismatch (stale or substituted change set)")
    recorded_map = artifact.get("semantic_map") if isinstance(
        artifact.get("semantic_map"), dict) else {}
    findings = artifact.get("findings") if isinstance(artifact.get("findings"), list) else []
    contract_errors = validate_findings.validate(findings)
    errs.extend(f"finding contract: {e}" for e in contract_errors)
    by_path = {}
    changed_cache = {}
    for record in files:
        if isinstance(record, dict):
            by_path[record.get("new_path")] = record
            by_path[record.get("old_path")] = record
    for finding in findings:
        if not isinstance(finding, dict):
            errs.append("finding is not an object")
            continue
        rule = RULE_BY_ID.get(finding.get("rule_id"))
        if rule is None:
            errs.append(f"{finding.get('id')}: unknown rule")
            continue
        if finding.get("rule_version") != rule["version"]:
            errs.append(f"{finding.get('id')}: rule version mismatch")
        expected_severity = rule["severity"]
        if rule["rule_id"] == "WU08-ERR-001" and \
                final_config.is_test_path(str(finding.get("file") or "")):
            expected_severity = "Informational"
        if finding.get("severity") != expected_severity:
            errs.append(f"{finding.get('id')}: severity mismatch")
        if finding.get("classification") != rule["classification"]:
            errs.append(f"{finding.get('id')}: classification mismatch")
        if finding.get("status") != rule["status"]:
            errs.append(f"{finding.get('id')}: status mismatch")
        allowed_confidence = {rule["confidence"]}
        if rule["rule_id"] == "WU08-CON-001":
            allowed_confidence.update({"Moderate", "Weak"})
        if finding.get("confidence") not in allowed_confidence:
            errs.append(f"{finding.get('id')}: confidence mismatch")
        for field, expected in (("target", artifact.get("target")),
                                ("change_set_digest", change_set.get("digest")),
                                ("semantic_map_digest", recorded_map.get("digest"))):
            if finding.get(field) != expected:
                errs.append(f"{finding.get('id')}: {field} mismatch")
        path = finding.get("file")
        if path not in by_path and not finding.get("impact_finding"):
            errs.append(f"{finding.get('id')}: file is not in the change set")
            continue
        side = finding.get("side")
        try:
            if side == "base":
                raw = _base_bytes(root, path, base_commit)
            else:
                raw = _target_bytes(root, path, target_commit)
            text = raw.decode("utf-8")
        except (ReviewError, artifact_identity.ArtifactPathError, UnicodeDecodeError) as exc:
            errs.append(f"{finding.get('id')}: source unavailable: {exc}")
            continue
        digest = hashlib.sha256(raw).hexdigest()
        if finding.get("file_sha256") != digest:
            errs.append(f"{finding.get('id')}: source hash mismatch")
        lines = text.splitlines()
        start, end = finding.get("start_line"), finding.get("end_line")
        if (not isinstance(start, int) or not isinstance(end, int)
                or start < 1 or end < start or end > len(lines)):
            errs.append(f"{finding.get('id')}: invalid line range")
            continue
        if _excerpt(lines, start, end) != finding.get("excerpt"):
            errs.append(f"{finding.get('id')}: excerpt does not match source bytes")
        start_col = finding.get("start_col")
        end_col = finding.get("end_col")
        if isinstance(start_col, int) and isinstance(end_col, int):
            start_bytes = len(lines[start - 1].encode("utf-8", "surrogatepass"))
            end_bytes = len(lines[end - 1].encode("utf-8", "surrogatepass"))
            if (start_col > start_bytes or end_col > end_bytes
                    or (start == end and start_col > end_col)):
                errs.append(f"{finding.get('id')}: columns are outside the source line")
        record = by_path.get(path)
        if finding.get("changed_line_overlap") and isinstance(record, dict):
            key = record.get("new_path")
            if key not in changed_cache:
                try:
                    base_text = ("" if record.get("change_type") == "added"
                                 else _base_bytes(root, record.get("old_path"),
                                                  base_commit).decode("utf-8"))
                    target_text = _target_bytes(root, key, target_commit).decode("utf-8")
                    changed_cache[key] = set(
                        _line_ranges(base_text, target_text)["added_lines"])
                    ranges = _line_ranges(base_text, target_text)
                    declared = record.get("changed_lines")
                    if isinstance(declared, dict):
                        if (declared.get("added") != len(ranges["added_lines"])
                                or declared.get("deleted") != len(ranges["deleted_lines"])
                                or declared.get("ranges") != ranges["changed_ranges"][:200]):
                            errs.append(f"{key}: changed-line record does not match "
                                        "the re-derived diff")
                    changed_cache[key] = set(ranges["added_lines"])
                except (ReviewError, artifact_identity.ArtifactPathError,
                        UnicodeDecodeError):
                    changed_cache[key] = None
            if changed_cache[key] is not None and not any(
                    line in changed_cache[key] for line in range(start, end + 1)):
                errs.append(f"{finding.get('id')}: claims changed-line overlap "
                            "outside the recomputed added lines")
    ordered = sorted(findings, key=lambda f: (f.get("file"), f.get("side"),
                                              f.get("start_line"), f.get("rule_id"),
                                              f.get("evidence")))
    if [f.get("id") for f in findings] != [f.get("id") for f in ordered]:
        errs.append("findings are not in canonical order")
    for index, finding in enumerate(ordered, 1):
        if finding.get("id") != f"FC-REV-{index:03d}":
            errs.append("finding IDs are not the canonical deterministic sequence")
            break
    # Columns, when recorded, must be valid for the source lines.
    for finding in findings:
        start_col, end_col = finding.get("start_col"), finding.get("end_col")
        if start_col is None and end_col is None:
            continue
        if (not isinstance(start_col, int) or not isinstance(end_col, int)
                or start_col < 0 or end_col < 0):
            errs.append(f"{finding.get('id')}: invalid column")
    # Semantic-map identity must describe the current working tree.
    recorded_status = ((artifact.get("completeness") or {}).get("status")
                       if isinstance(artifact.get("completeness"), dict) else None)
    can_compare_map = (target.get("mode") == "working-tree"
                       or (target_commit is not None
                           and metadata["commit"] == target_commit
                           and metadata["dirty"] is False))
    if (recorded_map.get("digest") and can_compare_map
            and (recorded_map.get("usable") or recorded_status == "complete")):
        try:
            map_config = recorded_map.get("config")
            map_config = map_config if isinstance(map_config, dict) else {}
            current_map = semantic_map.analyze(
                root, tracked_only=bool(map_config.get("tracked_only")),
                includes=map_config.get("includes") or (),
                excludes=map_config.get("excludes") or ())
        except Exception as exc:
            errs.append(f"semantic map cannot be revalidated: {exc}")
        else:
            if current_map.get("digest") != recorded_map.get("digest"):
                errs.append("semantic-map digest mismatch (stale or substituted map)")
    completeness = artifact.get("completeness") if isinstance(
        artifact.get("completeness"), dict) else {}
    verdict = artifact.get("verdict") if isinstance(artifact.get("verdict"), dict) else {}
    status = completeness.get("status")
    if status not in COMPLETENESS:
        errs.append("invalid completeness status")
    if change_set.get("truncated") is not (len(_git_diff_changes(
            root, base_commit, target_commit)) > MAX_CHANGED_FILES):
        errs.append("change-set truncation flag does not match the recomputed diff")
    completeness = artifact.get("completeness") if isinstance(
        artifact.get("completeness"), dict) else {}
    if completeness.get("changed_files") != len(files):
        errs.append("completeness changed_files does not match the inventory")
    if verdict.get("reviewed_source_files") != sum(
            1 for r in files if isinstance(r, dict) and r.get("parse_status") == "parsed"):
        errs.append("verdict reviewed_source_files does not match parsed records")
    if verdict.get("no_changes") != (not files):
        errs.append("verdict no_changes does not match the inventory")
    if completeness.get("reasons") and status == "complete":
        errs.append("complete review has recorded reasons")
    if (artifact.get("change_set") or {}).get("truncated") and status == "complete":
        errs.append("complete review has a truncated change set")
    if verdict.get("review") != VERDICT_BY_STATUS.get(str(status), str(status).upper()):
        errs.append("verdict review state does not match completeness")
    if verdict.get("findings") != len(findings):
        errs.append("verdict finding count does not match")
    if verdict.get("clean") and (status != "complete" or findings):
        errs.append("verdict claims clean without complete zero-finding coverage")
    for record in files:
        if not isinstance(record, dict) or record.get("change_type") == "deleted":
            continue
        derived_language = semantic_map.classify_language(record.get("new_path") or "")[0]
        if record.get("new_language") != derived_language:
            errs.append(f"{record.get('new_path')}: recorded language does not match the path")
            continue
        if derived_language != "python":
            continue
        if record.get("parse_status") == "not-parsed":
            continue
        try:
            raw = _target_bytes(root, record.get("new_path"), target_commit)
            ast.parse(raw.decode("utf-8"))
        except (ReviewError, artifact_identity.ArtifactPathError,
                UnicodeDecodeError, SyntaxError, ValueError, RecursionError):
            if record.get("parse_status") == "parsed":
                errs.append(f"{record.get('new_path')}: parse status claims success "
                            "for unparseable source")
        else:
            if record.get("parse_status") != "parsed":
                errs.append(f"{record.get('new_path')}: parse status is stale")
    if status == "complete":
        if not (artifact.get("semantic_map") or {}).get("usable"):
            errs.append("complete review requires a usable semantic map")
        for record in files:
            if (isinstance(record, dict) and record.get("new_language") == "python"
                    and record.get("change_type") != "deleted"
                    and record.get("parse_status") != "parsed"):
                errs.append("complete review has an unparsed Python change")
                break
    return errs


def replay_review(artifact, root):
    """Re-run the same review and compare canonical digests."""
    if not isinstance(artifact, dict):
        raise ReviewError("review artifact is not an object")
    base_record = artifact.get("base") or {}
    base = base_record.get("commit")
    target = artifact.get("target") or {}
    if not base:
        raise ReviewError("artifact has no resolved base commit")
    map_record = artifact.get("semantic_map") or {}
    replayed = review(
        root, base,
        target=target.get("id") if target.get("mode") == "commit" else None,
        working_tree=target.get("mode") == "working-tree",
        merge_base=base_record.get("mode") == "merge-base-target",
        semantic_map_path=map_record.get("path"))
    original = review_digest(artifact)
    return {"match": replayed.get("digest") == original,
            "original": original, "recorded": artifact.get("digest"),
            "replayed": replayed.get("digest")}


def _threshold_reached(artifact):
    """True when findings meet or exceed the .final.yml fail_on_severity."""
    final_yml = (((artifact.get("run") or {}).get("config") or {})
                 .get("final_yml") or {})
    threshold = (final_yml.get("config") or {}).get("fail_on_severity")
    rank = SEVERITY_RANK.get(threshold)
    if rank is None:
        return False
    return any(SEVERITY_RANK.get(f.get("severity"), -1) >= rank
               for f in artifact.get("findings") or [])


def _summary(artifact):
    return {"artifact": artifact.get("artifact"),
            "digest": artifact.get("digest"),
            "base": (artifact.get("base") or {}).get("commit"),
            "target": artifact.get("target"),
            "completeness": (artifact.get("completeness") or {}).get("status"),
            "verdict": artifact.get("verdict"),
            "findings": len(artifact.get("findings") or []),
            "suppressed": len(artifact.get("suppressions") or []),
            "rules": sorted({f.get("rule_id") for f in artifact.get("findings") or []})}


def _fixture_repo(tmp):
    repo = tmp / "repo"
    repo.mkdir()
    subprocess = __import__("subprocess")
    def git(*args):
        subprocess.run(["git", "-C", str(repo), *args], check=True,
                       capture_output=True)
    git("init", "-q"); git("config", "user.email", "t@example.com")
    git("config", "user.name", "T")
    (repo / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    (repo / "util.py").write_text("def helper():\n    return 2\n", encoding="utf-8")
    git("add", "."); git("commit", "-qm", "base")
    (repo / "app.py").write_text(
        "from util import helper\n\ndef run():\n"
        "    value = eval('1 + 1')\n"
        "    try:\n        helper()\n    except Exception:\n        pass\n"
        "    return value\n", encoding="utf-8")
    return repo


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="code_review_"))
    try:
        repo = _fixture_repo(tmp)
        base = semantic_map.git_read(repo, "rev-parse", "HEAD").decode().strip()
        artifact = review(repo, base, working_tree=True)
        assert artifact["artifact"] == ARTIFACT
        assert artifact["digest"] == review_digest(artifact)
        rule_ids = {f["rule_id"] for f in artifact["findings"]}
        assert "WU08-SEC-001" in rule_ids, rule_ids
        assert "WU08-ERR-001" in rule_ids, rule_ids
        assert validate_review(artifact, repo) == [], validate_review(artifact, repo)
        again = review(repo, base, working_tree=True)
        assert again["digest"] == artifact["digest"]
        replay = replay_review(artifact, repo)
        assert replay["match"], replay
        tampered = copy.deepcopy(artifact)
        tampered["findings"][0]["excerpt"] = "forged"
        assert any("digest" in e or "excerpt" in e for e in validate_review(tampered, repo))
        assert _summary(artifact)["findings"] >= 2
        print("code_review self-test OK (change set, semantic-map binding, deterministic "
              "rules, evidence-bound findings, validation, replay, determinism)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _load_json(path, label):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(Path(path), flags)
    except OSError as exc:
        raise ReviewError(f"cannot read {label}: {exc}") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_REVIEW_BYTES:
            raise ReviewError(f"{label} must be a bounded regular file")
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            data = handle.read(MAX_REVIEW_BYTES + 1)
    finally:
        if fd >= 0:
            os.close(fd)
    if len(data) > MAX_REVIEW_BYTES:
        raise ReviewError(f"{label} exceeds the input limit")
    try:
        return json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ReviewError(f"cannot read {label}: {exc}") from exc


def _load_review(path):
    artifact = _load_json(path, "review artifact")
    if not isinstance(artifact, dict) or artifact.get("artifact") != ARTIFACT:
        raise ReviewError("not a final.code-review/1 artifact")
    if artifact.get("digest") != review_digest(artifact):
        raise ReviewError("review artifact digest mismatch")
    return artifact


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        self_test()
        return 0
    parser = argparse.ArgumentParser(prog="code_review.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_review = sub.add_parser("review")
    p_review.add_argument("--root", default=".")
    p_review.add_argument("--base", required=True)
    p_review.add_argument("--target")
    p_review.add_argument("--working-tree", action="store_true")
    p_review.add_argument("--merge-base", action="store_true")
    p_review.add_argument("--semantic-map")
    p_review.add_argument("--output", required=True)
    p_review.add_argument("--force", action="store_true")
    p_validate = sub.add_parser("validate")
    p_validate.add_argument("--artifact", required=True); p_validate.add_argument("--root", default=".")
    p_replay = sub.add_parser("replay")
    p_replay.add_argument("--artifact", required=True); p_replay.add_argument("--root", default=".")
    p_find = sub.add_parser("findings")
    p_find.add_argument("--artifact", required=True); p_find.add_argument("--severity")
    p_impact = sub.add_parser("impact")
    p_impact.add_argument("--artifact", required=True); p_impact.add_argument("--file")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "review":
            artifact = review(args.root, args.base, target=args.target,
                              working_tree=args.working_tree,
                              merge_base=args.merge_base,
                              semantic_map_path=args.semantic_map)
            output = Path(args.output)
            if output.is_symlink():
                raise ReviewError("output must not be a symlink")
            resolved_output = output.resolve()
            root = Path(args.root).resolve()
            if resolved_output == root or root in resolved_output.parents:
                raise ReviewError("output must be outside the reviewed repository")
            if resolved_output.exists() and not args.force:
                raise ReviewError("output exists; pass --force to replace it")
            resolved_output.parent.mkdir(parents=True, exist_ok=True)
            rendered = (json.dumps(artifact, indent=2, sort_keys=True) + "\n").encode()
            if len(rendered) > MAX_REVIEW_BYTES:
                raise ReviewError("review artifact exceeds the readable size limit")
            fd, temp_name = tempfile.mkstemp(
                prefix=resolved_output.name + ".", dir=str(resolved_output.parent))
            temporary = Path(temp_name)
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(rendered)
                os.replace(temporary, resolved_output)
            finally:
                if temporary.exists():
                    temporary.unlink()
            print(json.dumps(_summary(artifact), indent=2))
            if artifact["completeness"]["status"] != "complete":
                return 1
            return 1 if _threshold_reached(artifact) else 0
        if args.cmd == "validate":
            artifact = _load_json(args.artifact, "review artifact")
            errs = validate_review(artifact, args.root)
            print(json.dumps({"valid": not errs, "errors": errs}, indent=2))
            return 0 if not errs else 1
        if args.cmd == "replay":
            artifact = _load_json(args.artifact, "review artifact")
            result = replay_review(artifact, args.root)
            print(json.dumps(result, indent=2))
            return 0 if result["match"] else 1
        if args.cmd == "findings":
            artifact = _load_review(args.artifact)
            rows = artifact.get("findings") or []
            if args.severity:
                rows = [f for f in rows if f.get("severity") == args.severity]
            print(json.dumps(rows, indent=2))
            return 0
        if args.cmd == "impact":
            artifact = _load_review(args.artifact)
            rows = artifact.get("impact") or []
            if args.file:
                rows = [r for r in rows if r.get("file") == args.file]
            print(json.dumps(rows, indent=2))
            return 0
        return 2
    except (ReviewError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
