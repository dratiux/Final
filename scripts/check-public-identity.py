#!/usr/bin/env python3
"""Former-identity scan for Final's public surface.

Fails when a retired product identity appears in the public documentation or
metadata outside a narrow, explicit allowlist of historical/legal records.
Also validates `skills.sh.json`, which controls only the skills.sh display
grouping: it cannot hide a skill from the public index.

Scanned: README, CHANGELOG, CONTRIBUTING, SECURITY, SUPPORT, SUPPORTED,
CODE_OF_CONDUCT, LICENSE, docs/ (excluding internal/historical dirs),
.github/, hosts/, .opencode/, plugin metadata, and every skill's SKILL.md.

Allowlisted (historical or internal records, never current product identity):
archive/, docs/p20-architecture-security-proof/, docs/p32-v7-architecture-blueprint/,
docs/v7-implementation/, docs/internal/, specs/ (internal contracts),
skills/*/references/ and skills/*/scripts/ (internal engine material),
git history and published releases.

Usage:
    python3 scripts/check-public-identity.py [--root DIR] [--verbose]
Exit codes: 0 clean - 1 retired identity found - 2 input error. Stdlib only.
"""
import argparse
import json
import re
import sys

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FILES = (
    "README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md",
    "SUPPORT.md", "SUPPORTED.md", "CODE_OF_CONDUCT.md", "LICENSE",
)
PUBLIC_DIRS = ("docs", ".github", "hosts", ".opencode")
PLUGIN_FILES = ("plugin/README.md", "plugin/package.json")
SKILL_GLOB = "skills/*/SKILL.md"
INTERNAL_DIRS = (
    "docs/p20-architecture-security-proof",
    "docs/p32-v7-architecture-blueprint",
    "docs/v7-implementation",
    "docs/internal",
)
SCANNED_SUFFIXES = (".md", ".yml", ".yaml", ".json", ".toml", ".js", ".mjs")
RETIRED = re.compile(
    r"\b(finalcode|finalharness|finalverify|finalreview|finalsecurity|finaldeploy)\b"
    r"|seven-capability", re.IGNORECASE)
INDEX_CONFIG = "skills.sh.json"
RETIRED_SLUGS = ("finalcode", "finaldeploy", "finalharness",
                 "finalreview", "finalsecurity", "finalverify")


def _iter_files(root):
    root = Path(root)
    for rel in PUBLIC_FILES:
        p = root / rel
        if p.is_file():
            yield p
    for rel in PUBLIC_DIRS:
        base = root / rel
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix not in SCANNED_SUFFIXES:
                continue
            relposix = p.relative_to(root).as_posix()
            if any(relposix == d or relposix.startswith(d + "/") for d in INTERNAL_DIRS):
                continue
            yield p
    for rel in PLUGIN_FILES:
        p = root / rel
        if p.is_file():
            yield p
    for p in sorted(root.glob(SKILL_GLOB)):
        yield p


def scan(root):
    hits = []
    for path in _iter_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in RETIRED.finditer(line):
                hits.append({"file": path.relative_to(root).as_posix(),
                             "line": lineno, "match": match.group(0),
                             "snippet": line.strip()[:120]})
    return hits


def _active_slugs(root):
    return {p.parent.name for p in Path(root).glob("skills/*/SKILL.md")}


def validate_index_config(root):
    """Validate skills.sh.json against the documented display-only schema."""
    root = Path(root)
    path = root / INDEX_CONFIG
    if not path.is_file():
        return [f"{INDEX_CONFIG}: missing"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{INDEX_CONFIG}: unreadable: {exc}"]
    if not isinstance(data, dict):
        return [f"{INDEX_CONFIG}: top level must be an object"]
    errors = []
    allowed = {"$schema", "schema", "notGrouped", "groupings", "paths"}
    unknown = sorted(set(data) - allowed)
    if unknown:
        errors.append(f"{INDEX_CONFIG}: unknown top-level fields: {unknown}")
    for field in ("$schema", "schema"):
        if field in data and not isinstance(data[field], str):
            errors.append(f"{INDEX_CONFIG}: {field} must be a string")
    if data.get("notGrouped", "bottom") not in ("top", "bottom"):
        errors.append(f"{INDEX_CONFIG}: notGrouped must be 'top' or 'bottom'")
    active = _active_slugs(root)
    groups = data.get("groupings")
    if not isinstance(groups, list) or not groups:
        errors.append(f"{INDEX_CONFIG}: groupings must be a non-empty array")
    elif len(groups) > 50:
        errors.append(f"{INDEX_CONFIG}: groupings exceeds 50 groups")
    else:
        seen = set()
        for number, group in enumerate(groups, start=1):
            if not isinstance(group, dict):
                errors.append(f"{INDEX_CONFIG}: grouping {number} is not an object")
                continue
            unknown_group = sorted(set(group) - {"title", "description", "skills"})
            if unknown_group:
                errors.append(f"{INDEX_CONFIG}: grouping {number} has unknown fields: "
                              f"{unknown_group}")
            title = group.get("title")
            if not isinstance(title, str) or not title.strip():
                errors.append(f"{INDEX_CONFIG}: grouping {number} has no title")
                title = ""
            elif len(title) > 120:
                errors.append(f"{INDEX_CONFIG}: grouping {number} title exceeds 120 characters")
            description = group.get("description")
            if description is not None and (not isinstance(description, str)
                                            or len(description) > 500):
                errors.append(f"{INDEX_CONFIG}: grouping {number} description is invalid")
            skills = group.get("skills")
            if not isinstance(skills, list) or not skills:
                errors.append(f"{INDEX_CONFIG}: grouping {number} has no skills")
                continue
            if len(skills) > 500:
                errors.append(f"{INDEX_CONFIG}: grouping {number} exceeds 500 skills")
            for slug in skills:
                if not isinstance(slug, str) or not slug:
                    errors.append(f"{INDEX_CONFIG}: grouping {number} has a non-string skill")
                    continue
                if len(slug) > 120:
                    errors.append(f"{INDEX_CONFIG}: skill {slug!r} exceeds 120 characters")
                if slug in seen:
                    errors.append(f"{INDEX_CONFIG}: duplicate skill {slug!r}")
                seen.add(slug)
                retired_group = bool(re.search(r"retir|historical|legacy", title,
                                               re.IGNORECASE))
                if slug in active:
                    if retired_group:
                        errors.append(f"{INDEX_CONFIG}: active skill {slug!r} is inside "
                                      "a retired/historical group")
                    continue
                if slug in RETIRED_SLUGS:
                    if not retired_group:
                        errors.append(f"{INDEX_CONFIG}: retired skill {slug!r} "
                                      "is outside a retired group")
                else:
                    errors.append(f"{INDEX_CONFIG}: unknown skill {slug!r}")
        missing = sorted(active - seen)
        if missing:
            errors.append(f"{INDEX_CONFIG}: active skills not grouped: {missing}")
    paths = data.get("paths")
    if paths is not None:
        if not isinstance(paths, list) or not paths:
            errors.append(f"{INDEX_CONFIG}: paths must be a non-empty array")
        else:
            resolved_root = root.resolve()
            seen_paths = set()
            for entry in paths:
                if not isinstance(entry, str):
                    errors.append(f"{INDEX_CONFIG}: path {entry!r} must be a string")
                    continue
                if entry in seen_paths:
                    errors.append(f"{INDEX_CONFIG}: duplicate path {entry!r}")
                seen_paths.add(entry)
                if not entry.startswith("./"):
                    errors.append(f"{INDEX_CONFIG}: path {entry!r} must start with './'")
                    continue
                if entry == "./" or "\\" in entry:
                    errors.append(f"{INDEX_CONFIG}: path {entry!r} must name an in-repo "
                                  "subdirectory with '/' separators")
                    continue
                target = (root / entry).resolve()
                try:
                    target.relative_to(resolved_root)
                except ValueError:
                    errors.append(f"{INDEX_CONFIG}: path {entry!r} leaves the repository")
                    continue
                if not target.is_dir():
                    errors.append(f"{INDEX_CONFIG}: path {entry!r} is not a directory")
    return errors


def self_test():
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="final_identity_"))
    try:
        (tmp / "README.md").write_text("Final is the product.\n", encoding="utf-8")
        assert scan(tmp) == []
        (tmp / "README.md").write_text("FinalCode was here.\n", encoding="utf-8")
        hits = scan(tmp)
        assert len(hits) == 1 and hits[0]["match"].lower() == "finalcode", hits
        # Internal/historical dirs are allowlisted.
        (tmp / "README.md").write_text("Final is the product.\n", encoding="utf-8")
        internal = tmp / "docs" / "p20-architecture-security-proof"
        internal.mkdir(parents=True)
        (internal / "ADR.md").write_text("FinalCode historical record.\n", encoding="utf-8")
        assert scan(tmp) == []
        # A retired name in a public docs page is still caught.
        (tmp / "docs" / "public.md").write_text("Use FinalSecurity now.\n", encoding="utf-8")
        assert len(scan(tmp)) == 1

        # skills.sh.json is display configuration only; validate it.
        for slug in ("final", "final-verification"):
            (tmp / "skills" / slug).mkdir(parents=True)
            (tmp / "skills" / slug / "SKILL.md").write_text(
                f"---\nname: {slug}\n---\n", encoding="utf-8")
        config = tmp / INDEX_CONFIG
        valid = {
            "$schema": "https://skills.sh/schemas/skills.sh.schema.json",
            "notGrouped": "bottom",
            "groupings": [
                {"title": "Current", "skills": ["final", "final-verification"]},
                {"title": "Retired (historical)", "skills": ["finalcode"]},
            ],
        }
        config.write_text(json.dumps(valid), encoding="utf-8")
        assert validate_index_config(tmp) == [], validate_index_config(tmp)
        invalid_cases = [
            ({**valid, "groupings": [{"title": "Current",
                                      "skills": ["final"]}]}, "not grouped"),
            ({**valid, "groupings": [{"title": "Current",
                                      "skills": ["final", "final-verification",
                                                 "unknown"]}]}, "unknown skill"),
            ({**valid, "groupings": [{"title": "Current",
                                      "skills": ["final", "final-verification",
                                                 "finalcode"]}]}, "retired"),
            ({**valid, "groupings": [{"title": "Current",
                                      "skills": ["final", "final"]},
                                     {"title": "Retired", "skills": ["finalcode"]}]},
             "duplicate"),
            ({**valid, "groupings": [{"title": "Retired (historical)",
                                      "skills": ["final", "finalcode"]},
                                     {"title": "Current",
                                      "skills": ["final-verification"]}]},
             "active skill"),
            ({**valid, "paths": ["../outside"]}, "must start"),
            ({**valid, "paths": ["./../outside"]}, "leaves the repository"),
            ({**valid, "paths": ["./missing-dir"]}, "not a directory"),
            ({**valid, "notGrouped": "middle"}, "notGrouped"),
            ({**valid, "unexpected": True}, "unknown top-level"),
            ({**valid, "$schema": 5}, "must be a string"),
            ({**valid, "paths": [{}]}, "must be a string"),
            ({**valid, "paths": ["./"]}, "subdirectory"),
            ({**valid, "paths": ["./skills\\sub"]}, "subdirectory"),
            ({**valid, "schema": 5}, "must be a string"),
            ({**valid, "groupings": [{"title": "x" * 121,
                                      "skills": ["final", "final-verification"]}]},
             "title exceeds"),
            ({**valid, "groupings": [{"title": "Current", "bogus": 1,
                                      "skills": ["final", "final-verification"]},
                                     {"title": "Retired", "skills": ["finalcode"]}]},
             "unknown fields"),
        ]
        for bad, needle in invalid_cases:
            config.write_text(json.dumps(bad), encoding="utf-8")
            errors = validate_index_config(tmp)
            assert errors and needle in " ".join(errors), (bad, errors)
        config.unlink()
        assert "missing" in " ".join(validate_index_config(tmp))
        print("check-public-identity self-test OK (clean, hit, allowlist, public docs; "
              "index config valid/missing/unknown/retired/active-in-retired/duplicate/path)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="check-public-identity.py")
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    root = Path(args.root)
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    hits = scan(root)
    config_errors = validate_index_config(root)
    if args.json:
        print(json.dumps({"ok": not hits and not config_errors, "hits": hits,
                          "index_config_errors": config_errors}, indent=2))
    elif hits or config_errors:
        for hit in hits:
            print(f"{hit['file']}:{hit['line']}: {hit['match']!r} - {hit['snippet']}")
        for error in config_errors:
            print(error)
    else:
        print("public identity OK: no retired identity on the public surface; "
              "skills.sh.json valid")
    return 0 if not hits and not config_errors else 1


if __name__ == "__main__":
    sys.exit(main())
