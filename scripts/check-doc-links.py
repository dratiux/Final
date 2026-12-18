#!/usr/bin/env python3
"""Relative-link checker for Final's public documentation.

Verifies that every relative Markdown link and image target in the public
documentation resolves to an existing file or directory. External URLs,
mailto links and pure #anchors are skipped (anchor validity is not checked).

Usage:
    python3 scripts/check-doc-links.py [--root DIR] [--verbose]
Exit codes: 0 all resolve - 1 broken links - 2 input error. Stdlib only.
"""
import argparse
import re
import sys

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FILES = ("README.md", "CONTRIBUTING.md", "SECURITY.md", "SUPPORT.md",
                "SUPPORTED.md", "CODE_OF_CONDUCT.md")
PUBLIC_DIRS = ("docs", ".github")
INTERNAL_DIRS = ("docs/p20-architecture-security-proof",
                 "docs/p32-v7-architecture-blueprint",
                 "docs/v7-implementation", "docs/internal")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "#")


def _files(root):
    root = Path(root)
    for rel in PUBLIC_FILES:
        if (root / rel).is_file():
            yield root / rel
    for rel in PUBLIC_DIRS:
        base = root / rel
        if not base.exists():
            continue
        for p in sorted(base.rglob("*.md")):
            posix = p.relative_to(root).as_posix()
            if any(posix == d or posix.startswith(d + "/") for d in INTERNAL_DIRS):
                continue
            yield p


def check(root):
    root = Path(root)
    broken = []
    checked = 0
    for path in _files(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in LINK_RE.finditer(line):
                target = match.group(1)
                if target.startswith(SKIP_PREFIXES):
                    continue
                target = target.split("#", 1)[0]
                if not target:
                    continue
                checked += 1
                candidate = (path.parent / target).resolve()
                alternative = (root / target).resolve()
                if candidate.exists() or alternative.exists():
                    continue
                broken.append({"file": path.relative_to(root).as_posix(),
                               "line": lineno, "target": match.group(1)})
    return {"checked": checked, "broken": broken, "ok": not broken}


def self_test():
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix="final_links_"))
    try:
        (tmp / "README.md").write_text(
            "[ok](docs/a.md) [bad](docs/missing.md) [ext](https://example.com) [anchor](#x)\n",
            encoding="utf-8")
        (tmp / "docs").mkdir()
        (tmp / "docs" / "a.md").write_text("[up](../README.md) [bad](../nope.md)\n", encoding="utf-8")
        result = check(tmp)
        assert result["checked"] == 4, result  # two in README + two in a.md; ext/anchor skipped
        targets = sorted(b["target"] for b in result["broken"])
        assert targets == ["../nope.md", "docs/missing.md"], targets
        (tmp / "docs" / "missing.md").write_text("x\n", encoding="utf-8")
        (tmp / "nope.md").write_text("x\n", encoding="utf-8")
        assert check(tmp)["ok"]
        print("check-doc-links self-test OK (relative links, broken detection, external/anchor skip)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="check-doc-links.py")
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not Path(args.root).is_dir():
        print(f"not a directory: {args.root}", file=sys.stderr)
        return 2
    result = check(args.root)
    if result["broken"]:
        for item in result["broken"]:
            print(f"{item['file']}:{item['line']}: broken link -> {item['target']}")
    else:
        print(f"documentation links OK ({result['checked']} relative links checked)")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
