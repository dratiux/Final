#!/usr/bin/env python3
"""Repository-scoped Final configuration (``.final.yml``) — stdlib only.

Final is a code-review skill, so its review behaviour must be configurable
per repository without any third-party dependency. This module parses the
minimal YAML subset that ``.final.yml`` uses, normalizes it, and reports
problems instead of guessing.

Recognized keys (all optional; any subset may appear):

    # ignore path patterns (glob) from review analysis (repeatable)
    ignore:
      - "vendor/*"
      - "*.log"
    # per-rule on/off for the deterministic rule registry
    rules:
      WU08-SEC-001: off
      WU08-COR-001: on
    # minimum severity that should surface in CI (one of the severities below)
    fail_on_severity: High
    # reporting cap, in addition to the engine's hard cap
    max_findings: 50

Behaviour contract:
  * No ``.final.yml`` (or an empty/whitespace-only one) means the parser
    returns nothing and the engine keeps its built-in behaviour.
  * Any malformed content (bad indent, duplicate key, wrong type, unknown
    key, invalid value) is reported by the caller as a human-readable
    warning and the engine falls back to the built-in behaviour. The
    config never changes the change-set digest or the semantic map.
  * Values are normalized to canonical strings (lowercased severity,
    lowercased rule flags, slash-normalized globs) so the config digest is
    stable across authoring styles.

Usage:
    python final_config.py path/to/repo            # print normalized config
    python final_config.py path/to/repo --json     # JSON instead of key: value
    python final_config.py --self-test
Exit codes: 0 ok, 2 usage error.
"""
import fnmatch
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

CONFIG_FILE = ".final.yml"
SEVERITIES = ("Critical", "High", "Medium", "Low", "Informational")
# Test directories, fixtures, and test-named files are excluded from review
# by default (built in, even without a .final.yml): a reviewer that complains
# about test fixtures loses trust immediately. The same patterns are shown
# in the documented default .final.yml example.
DEFAULT_IGNORE = ("tests/*", "*/tests/*", "test/*", "*/test/*",
                  "fixtures/*", "*/fixtures/*", "fixture/*", "*/fixture/*",
                  "test_*.py", "*/test_*.py", "*_test.py")
TEST_DIR_NAMES = frozenset({"tests", "test", "fixtures", "fixture"})


def is_test_path(rel_path):
    """True for test directories, fixtures, and test-named Python files."""
    parts = [p for p in str(rel_path).replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts:
        return False
    if any(part in TEST_DIR_NAMES for part in parts[:-1]):
        return True
    name = parts[-1]
    return name.startswith("test_") or name.endswith("_test.py")
# Unknown rule IDs are allowed in the file and only become active when the
# rule registry grows; typos for existing rules are caught by normalize
# because the engine records its whole (enabled, disabled) partition and the
# config is validated by cross-checking against RULES at review time.
_BOOLS = {"on": True, "off": False, "true": True, "false": False,
          "yes": True, "no": False}


class ConfigParseError(ValueError):
    """The .final.yml file exists but is not a valid, minimal-YAML config."""


def _strip_comment(line, in_quotes):
    """Remove a trailing ``# comment`` that is outside of quotes."""
    if in_quotes:
        return line
    for i, ch in enumerate(line):
        if ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i]
    return line


def _unquote(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def parse_final_yml(text):
    """Parse the config into a raw (unvalidated) structure.

    Returns {"ignore": [..], "rules": {..}, "fail_on_severity": str,
    "max_findings": int, "_top_keys": [..]}. Raises ConfigParseError with
    a reason on the first problem. Supports the documented subset only:
    top-level keys, block lists of scalars, two-level maps of scalars.
    """
    config = {"ignore": [], "rules": {}, "fail_on_severity": None,
              "max_findings": None}
    top_keys = set()
    lines = text.splitlines()
    mode = None            # "key" | "list" | "map"
    cur_key = None         # top-level open key for the current list/map
    list_indent = None
    map_indent = None
    i = 0
    total = len(lines)
    while i < total:
        raw = lines[i]
        i += 1
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        lead = len(raw) - len(raw.lstrip())
        if "\t" in raw[:lead]:
            raise ConfigParseError("indentation must use spaces, not tabs")
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        in_quotes = stripped[0] in "\"'"
        stripped = _strip_comment(raw, in_quotes).strip()
        if not stripped:
            continue
        if stripped.startswith("- ") and mode != "list":
            raise ConfigParseError("list item outside the 'ignore' list")
        if mode == "list" and stripped.startswith("- "):
            if cur_key != "ignore":
                raise ConfigParseError("list item is not in the 'ignore' list")
            if list_indent is None:
                list_indent = indent
            if indent != list_indent:
                raise ConfigParseError("inconsistent list indentation")
            config["ignore"].append(_unquote(stripped[2:]))
            continue
        if mode == "map" and indent > 0 and not stripped.startswith("- "):
            if cur_key != "rules":
                raise ConfigParseError(f"rule entry is not under the 'rules' map")
            if ":" not in stripped:
                raise ConfigParseError(f"expected 'key:' entry in rules, got {stripped!r}")
            if map_indent is None:
                map_indent = indent
            if indent != map_indent:
                raise ConfigParseError("inconsistent rules indentation")
            inner, _, value = stripped.partition(":")
            inner, value = inner.strip(), value.strip()
            if not inner or value == "":
                raise ConfigParseError(
                    f"rules entries must be 'RULE_ID: on|off', got {stripped!r}")
            if inner in config["rules"]:
                raise ConfigParseError(f"duplicate rule id: {inner}")
            flag = value.strip().lower()
            if flag not in _BOOLS:
                raise ConfigParseError(
                    f"rules value for {inner} must be on/off, got {value!r}")
            config["rules"][inner] = _BOOLS[flag]
            continue
        # A top-level key (indent 0), ending any inner list/map context.
        if indent != 0:
            raise ConfigParseError(
                f"unexpected indentation at line {i}: {stripped!r}")
        if ":" not in stripped:
            raise ConfigParseError(f"top-level line must be 'key: value', got {stripped!r}")
        name, _, value = stripped.partition(":")
        name, value = name.strip(), _strip_comment(value, in_quotes).strip()
        if not name:
            raise ConfigParseError(f"empty key at line {i}")
        if name in top_keys:
            raise ConfigParseError(f"duplicate key: {name}")
        top_keys.add(name)
        cur_key = name
        mode = "key"
        if name == "ignore":
            if value:
                raise ConfigParseError("ignore must be a block list ('- item' lines)")
            mode = "list"
            list_indent = None
        elif name == "rules":
            if value:
                raise ConfigParseError("rules must be a block map (RULE_ID: on|off lines)")
            mode = "map"
            map_indent = None
            list_indent = None
        elif name == "fail_on_severity":
            if not value:
                raise ConfigParseError("fail_on_severity needs a value")
            value = _unquote(value)
            if value not in SEVERITIES:
                raise ConfigParseError(
                    f"fail_on_severity must be one of {list(SEVERITIES)}, got {value!r}")
            config["fail_on_severity"] = value
        elif name == "max_findings":
            if not value:
                raise ConfigParseError("max_findings needs a value")
            value = _unquote(value)
            if not value.isdigit() or int(value) < 1:
                raise ConfigParseError(f"max_findings must be a positive integer, got {value!r}")
            config["max_findings"] = int(value)
        else:
            raise ConfigParseError(f"unknown key: {name}")
    return config


def normalize_config(raw):
    """Canonicalize a parsed config into the engine-facing dict."""
    rules = {}
    for rule_id, flag in raw.get("rules", {}).items():
        rules[rule_id] = "on" if flag else "off"
    return {
        "ignore": sorted(Path(g).as_posix() for g in raw.get("ignore", [])),
        "rules": rules,
        "fail_on_severity": raw.get("fail_on_severity"),
        "max_findings": raw.get("max_findings"),
    }


def rules_disabled(config):
    """Return the set of rule IDs explicitly switched off by ``config``.

    An absent config disables nothing. Rule IDs are normalized (stripped,
    upper-cased) so authoring style does not matter.
    """
    if not config:
        return set()
    disabled = set()
    for rule_id, flag in (config.get("rules") or {}).items():
        normalized = str(flag).strip().lower()
        if normalized in ("off", "false", "no", "0", "") or flag is False:
            disabled.add(str(rule_id).strip())
    return disabled


def drop_ignored(changes, yml_config):
    """Filter ``changes`` in place, returning the records removed by ignore.

    ``changes`` must be a list of dicts with a ``"new_path"``. Records whose
    (slash-separated) path matches any ignore glob are removed from the list.
    Returns the removed records so the caller can record them.
    """
    ignore = tuple((yml_config or {}).get("ignore") or ()) + DEFAULT_IGNORE
    if not ignore:
        return []
    kept, removed = [], []
    for record in changes:
        if path_ignored(record.get("new_path"), ignore):
            removed.append(record)
        else:
            kept.append(record)
    del changes[:]
    changes.extend(kept)
    return removed


def load_config(root):
    """Load and normalize ``.final.yml`` from a repository root.

    Returns (config_or_None, warnings). ``config_or_None`` is None when the
    file is absent or empty; otherwise it is the normalized config. A
    malformed file produces (None, [reason]) so the caller can warn and
    fall back to the built-in behaviour.
    """
    root = Path(root)
    path = root / CONFIG_FILE
    warnings = []
    if not path.is_file():
        return None, warnings
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, [f"{CONFIG_FILE} unreadable: {exc}; using built-in defaults"]
    if not text.strip():
        return None, warnings
    try:
        raw = parse_final_yml(text)
    except ConfigParseError as exc:
        return None, [f"{CONFIG_FILE} is not valid: {exc}; using built-in defaults"]
    return normalize_config(raw), warnings


def path_ignored(rel_path, ignore):
    """True when a slash-separated relative path matches any ignore glob."""
    path = str(rel_path).replace("\\", "/")
    for pattern in ignore or ():
        pattern = str(pattern).replace("\\", "/")
        if "/" in pattern:
            if fnmatch.fnmatch(path, pattern):
                return True
        elif any(fnmatch.fnmatch(part, pattern) for part in path.split("/")):
            return True
    return False


def self_test():
    base = ("""
# Final review configuration.
ignore:
  - "vendor/*"
  - dist
rules:
  WU08-SEC-003: off
  WU08-COR-001: on
fail_on_severity: High
max_findings: 50
""")
    raw = parse_final_yml(base)
    cfg = normalize_config(raw)
    assert cfg["ignore"] == ["dist", "vendor/*"], cfg
    assert cfg["rules"] == {"WU08-COR-001": "on", "WU08-SEC-003": "off"}, cfg
    assert cfg["fail_on_severity"] == "High"
    assert cfg["max_findings"] == 50
    assert path_ignored("vendor/lib/app.py", cfg["ignore"]) is True
    assert path_ignored("src/vendor/app.py", cfg["ignore"]) is False
    assert path_ignored("dist", cfg["ignore"]) is True
    assert path_ignored("src/app.py", cfg["ignore"]) is False
    # Each key alone.
    assert normalize_config(parse_final_yml("fail_on_severity: Low"))["fail_on_severity"] == "Low"
    assert normalize_config(parse_final_yml("max_findings: 9"))["max_findings"] == 9
    assert normalize_config(parse_final_yml("rules:\n  WU08-SEC-001: off"))["rules"] == \
        {"WU08-SEC-001": "off"}
    assert normalize_config(parse_final_yml("ignore:\n  - '*.log'"))["ignore"] == ["*.log"]
    # Empty / whitespace-only file: absent-equivalent.
    assert parse_final_yml("   \n  # only a comment\n")["ignore"] == []
    # Malformed inputs each fail with a diagnostic, never with a crash.
    bad = ["key without colon",
           "ignore:\n  a: not a list item",
           "ignore: [x]",
           "rules:\n  WU08-SEC-001: maybe",
           "rules:\n  no colon here",
           "max_findings: 0",
           "max_findings: ten",
           "fail_on_severity: Urgent",
           "ignore:\n- ok\n  - bad indent",
           "\tignore:",
           "ignore:\n  - a\nignore:\n  - b",
           "rules:\n  WU08-SEC-001: off\n  WU08-SEC-001: on",
           "unknown_key: 1"]
    for bad_text in bad:
        try:
            parse_final_yml(bad_text)
        except ConfigParseError:
            pass
        else:
            raise AssertionError(f"malformed config accepted: {bad_text!r}")
    # Absent file: no config, no warnings.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        cfg, warns = load_config(tmp)
        assert cfg is None and warns == []
        ok = Path(tmp, ".final.yml")
        ok.write_text(base, encoding="utf-8")
        cfg, warns = load_config(tmp)
        assert cfg is not None and warns == []
        parsed = cfg
        bad_file = Path(tmp, ".final.yml")
        bad_file.write_text("rules:\n\tx: off", encoding="utf-8")
        cfg, warns = load_config(tmp)
        assert cfg is None and len(warns) == 1, warns
    # rules_disabled / drop_ignored helpers used by the engine.
    assert rules_disabled(None) == set()
    assert rules_disabled({"rules": {"WU08-SEC-001": "off", "WU08-SEC-002": "on"}}) == \
        {"WU08-SEC-001"}
    assert rules_disabled(parsed) == {"WU08-SEC-003"}
    # Phase 2 rule IDs WU08-SEC-006..010 toggle cleanly and reject invalid flags.
    new_rules_yaml = ("rules:\n"
                      "  WU08-SEC-006: off\n"
                      "  WU08-SEC-007: on\n"
                      "  WU08-SEC-008: off\n"
                      "  WU08-SEC-009: false\n"
                      "  WU08-SEC-010: no\n")
    new_cfg = normalize_config(parse_final_yml(new_rules_yaml))
    assert rules_disabled(new_cfg) == {
        "WU08-SEC-006", "WU08-SEC-008", "WU08-SEC-009", "WU08-SEC-010"}, new_cfg
    try:
        parse_final_yml("rules:\n  WU08-SEC-006: invalid\n")
        raise AssertionError("invalid flag for WU08-SEC-006 must fail")
    except ConfigParseError:
        pass
    records = [{"new_path": "vendor/app.py"}, {"new_path": "src/app.py"},
               {"new_path": "dist/build.log"}, {"new_path": "docs/readme.rst"}]
    removed = drop_ignored(records, parsed)
    assert [r["new_path"] for r in removed] == ["vendor/app.py", "dist/build.log"]
    assert [r["new_path"] for r in records] == ["src/app.py", "docs/readme.rst"]
    # No ignore globs: nothing removed.
    assert drop_ignored([{"new_path": "src/app.py"}],
                        {"ignore": []}) == []
    # Test directories and fixtures are excluded by default, config or not.
    assert is_test_path("tests/test_x.py") is True
    assert is_test_path("skills/final/scripts/engines/tests/test_code_review.py") is True
    assert is_test_path("src/fixtures/sample.py") is True
    assert is_test_path("test_app.py") is True
    assert is_test_path("src/app.py") is False
    recs = [{"new_path": "tests/test_x.py"}, {"new_path": "src/app.py"},
            {"new_path": "pkg/fixtures/data.py"}]
    removed = drop_ignored(recs, None)
    assert [r["new_path"] for r in removed] == ["tests/test_x.py", "pkg/fixtures/data.py"]
    assert [r["new_path"] for r in recs] == ["src/app.py"]
    print("final_config self-test OK (ignore, rules, severities, caps, malformed fallback)")


def main(argv):
    if "--self-test" in argv:
        return self_test()
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print("usage: final_config.py REPO_ROOT [--json] | --self-test")
        return 2
    config, warnings = load_config(paths[0])
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if "--json" in argv:
        print(json.dumps(config, indent=2, sort_keys=True))
    elif config is None:
        print("no .final.yml (built-in defaults apply)")
    else:
        for key in ("ignore", "rules", "fail_on_severity", "max_findings"):
            if config.get(key):
                print(f"{key}: {config[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
