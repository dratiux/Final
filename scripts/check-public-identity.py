#!/usr/bin/env python3
"""Former-identity scan for Final's public surface.

Fails when a retired product identity appears in the public documentation or
metadata outside a narrow, explicit allowlist of historical/legal records.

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
        print("check-public-identity self-test OK (clean, hit, allowlist, public docs)")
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
    if args.json:
        print(json.dumps({"ok": not hits, "hits": hits}, indent=2))
    elif hits:
        for hit in hits:
            print(f"{hit['file']}:{hit['line']}: {hit['match']!r} - {hit['snippet']}")
    else:
        print("public identity OK: no retired identity on the public surface")
    return 0 if not hits else 1


if __name__ == "__main__":
    sys.exit(main())
