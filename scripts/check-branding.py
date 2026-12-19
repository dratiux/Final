#!/usr/bin/env python3
"""Single-brand identity check for Final.

Enforces:
  * the canonical logo `assets/final-logo-dark.png` exists and is a valid PNG;
  * `assets/` contains exactly the canonical logo (no second logo directory);
  * no `branding/` directory exists anywhere in the repository;
  * no active public surface references an obsolete logo path;
  * the README references the canonical logo with a valid relative path;
  * no stage-specific logo asset exists under any stage skill.

Usage:
    python3 scripts/check-branding.py [--root DIR] [--self-test]
Exit codes: 0 consistent - 1 violation - 2 input error. Stdlib only.
"""
import argparse
import re
import struct
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CANONICAL = "assets/final-logo-dark.png"
APPROVED_VARIANTS = ("assets/final-logo-dark.png", "assets/final-logo-light.png")
OBSOLETE = re.compile(r"assets/branding|finalcode-logo\.svg|branding/")
PUBLIC_FILES = ("README.md", "CONTRIBUTING.md", "SECURITY.md", "SUPPORT.md",
                "SUPPORTED.md", "CODE_OF_CONDUCT.md")
PUBLIC_DIRS = ("docs", ".github", "hosts", ".opencode")
INTERNAL_DIRS = ("docs/p20-architecture-security-proof",
                 "docs/p32-v7-architecture-blueprint",
                 "docs/v7-implementation", "docs/internal")
SCANNED_SUFFIXES = (".md", ".yml", ".yaml", ".json", ".toml", ".js", ".mjs")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_dimensions(path):
    """(width, height) for a valid PNG, or raise ValueError."""
    data = Path(path).read_bytes()
    if not data.startswith(PNG_SIGNATURE) or len(data) < 24:
        raise ValueError("not a PNG (bad signature)")
    if data[12:16] != b"IHDR":
        raise ValueError("not a PNG (missing IHDR)")
    width, height = struct.unpack(">II", data[16:24])
    if width <= 0 or height <= 0:
        raise ValueError("invalid PNG dimensions")
    return width, height


def _public_files(root):
    root = Path(root)
    for rel in PUBLIC_FILES:
        if (root / rel).is_file():
            yield root / rel
    for rel in PUBLIC_DIRS:
        base = root / rel
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix not in SCANNED_SUFFIXES:
                continue
            posix = p.relative_to(root).as_posix()
            if any(posix == d or posix.startswith(d + "/") for d in INTERNAL_DIRS):
                continue
            yield p
    for p in sorted(root.glob("skills/*/SKILL.md")):
        yield p


def check(root):
    root = Path(root)
    errors = []
    logo = root / CANONICAL
    if not logo.is_file():
        errors.append(f"canonical logo missing: {CANONICAL}")
    else:
        try:
            width, height = png_dimensions(logo)
            if width < height:
                errors.append(f"canonical logo looks unsuitable ({width}x{height})")
        except ValueError as exc:
            errors.append(f"canonical logo invalid: {exc}")
    assets = root / "assets"
    if assets.is_dir():
        extra = sorted(p.relative_to(root).as_posix() for p in assets.rglob("*")
                       if p.is_file() and p.relative_to(root).as_posix() not in APPROVED_VARIANTS)
        if extra:
            errors.append(f"assets/ contains files other than the approved logo variants: {extra}")
    else:
        errors.append("assets/ directory is missing")
    for branding in root.rglob("branding"):
        if branding.is_dir() and ".git" not in branding.parts:
            errors.append(f"branding/ directory still exists: {branding.relative_to(root)}")
    for stage_logo in root.glob("skills/final-*/**/*logo*"):
        if stage_logo.is_file():
            errors.append(f"stage-specific logo asset: {stage_logo.relative_to(root)}")
    readme = root / "README.md"
    readme_text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    for variant in APPROVED_VARIANTS:
        if variant not in readme_text:
            errors.append(f"README does not reference {variant}")
        elif not (root / variant).is_file():
            errors.append(f"README references a missing asset: {variant}")
    for path in _public_files(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if OBSOLETE.search(line):
                errors.append(f"{path.relative_to(root).as_posix()}:{lineno}: obsolete logo reference")
    return errors


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="final_branding_"))
    try:
        (tmp / "assets").mkdir()
        # Minimal valid 2x1 PNG (signature + IHDR only is enough for the parser).
        png = (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
               + struct.pack(">II", 2, 1) + b"\x08\x06\x00\x00\x00" + b"\x00" * 4)
        (tmp / "assets" / "final-logo-dark.png").write_bytes(png)
        (tmp / "assets" / "final-logo-light.png").write_bytes(png)
        (tmp / "README.md").write_text(
            "<picture><source srcset=\"assets/final-logo-dark.png\" />"
            "<img src=\"assets/final-logo-light.png\" /></picture>\n", encoding="utf-8")
        assert check(tmp) == [], check(tmp)
        # Missing one approved variant reference is a violation.
        (tmp / "README.md").write_text("<img src=\"assets/final-logo-dark.png\" />\n", encoding="utf-8")
        assert any("final-logo-light.png" in e for e in check(tmp))
        (tmp / "README.md").write_text(
            "<picture><source srcset=\"assets/final-logo-dark.png\" />"
            "<img src=\"assets/final-logo-light.png\" /></picture>\n", encoding="utf-8")
        # A second logo file violates the single-logo rule.
        (tmp / "assets" / "other.png").write_bytes(png)
        assert any("other.png" in e for e in check(tmp))
        (tmp / "assets" / "other.png").unlink()
        # A branding directory violates it.
        (tmp / "assets" / "branding").mkdir()
        assert any("branding/" in e for e in check(tmp))
        (tmp / "assets" / "branding").rmdir()
        # An obsolete reference in a public surface violates it.
        (tmp / "docs").mkdir()
        (tmp / "docs" / "page.md").write_text("![x](assets/branding/final/logo.png)\n", encoding="utf-8")
        assert any("obsolete logo reference" in e for e in check(tmp))
        (tmp / "docs" / "page.md").unlink()
        # An invalid PNG is rejected.
        (tmp / "assets" / "final-logo-dark.png").write_bytes(b"not a png")
        assert any("invalid" in e for e in check(tmp))
        print("check-branding self-test OK (canonical PNG, single-logo rule, branding removal, obsolete refs)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="check-branding.py")
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not Path(args.root).is_dir():
        print(f"not a directory: {args.root}", file=sys.stderr)
        return 2
    errors = check(args.root)
    if errors:
        for err in errors:
            print(f"branding: {err}")
        return 1
    print("single-brand identity OK (canonical logo, no stage/branding assets, no obsolete references)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
