#!/usr/bin/env python3
"""Version synchronization validator for Final.

`version.json` is the single product-version authority. This validator checks
every product-version carrier agrees with it:

  * CHANGELOG.md's newest release heading
  * every skills/*/SKILL.md "Version: X.Y.Z" line
  * docs/releases/v<version>.md existence
  * SECURITY.md supported-version row ("<major>.0.x")
  * the exact git tag, when HEAD is tagged (skippable with --no-git)

Independent versions are intentionally excluded: plugin package version,
spec registry version, and contract/schema versions.

Usage:
    python3 scripts/validate-version-sync.py [--root DIR] [--no-git] [--self-test]
Exit codes: 0 synchronized - 1 mismatch - 2 input error. Stdlib only.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"\d+\.\d+\.\d+")
CHANGELOG_HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\]", re.MULTILINE)
SKILL_VERSION = re.compile(r"(?im)^\s*Version:\s*(\d+\.\d+\.\d+)\s*$")


def load_version(root):
    path = Path(root) / "version.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    version = data.get("version")
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        raise ValueError(f"invalid product version {version!r}")
    if data.get("product") != "Final":
        raise ValueError("version.json product must be 'Final'")
    return version


def carriers(root):
    """Return [(label, value or None, ok)] for every product-version carrier."""
    root = Path(root)
    version = load_version(root)
    rows = [("version.json", version, True)]

    changelog = root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    match = CHANGELOG_HEADING.search(text)
    rows.append(("CHANGELOG.md newest heading", match.group(1) if match else None,
                 bool(match) and match.group(1) == version))

    skills = sorted(root.glob("skills/*/SKILL.md"))
    if not skills:
        rows.append(("skills/*/SKILL.md", None, False))
    for skill in skills:
        m = SKILL_VERSION.search(skill.read_text(encoding="utf-8", errors="replace"))
        rows.append((f"{skill.relative_to(root)}", m.group(1) if m else None,
                     bool(m) and m.group(1) == version))

    release = root / "docs" / "releases" / f"v{version}.md"
    rows.append((f"docs/releases/v{version}.md", "present" if release.is_file() else None,
                 release.is_file()))

    security = root / "SECURITY.md"
    sec_text = security.read_text(encoding="utf-8", errors="replace") if security.is_file() else ""
    major, minor = version.split(".")[:2]
    supported = f"{major}.{minor}.x"
    sec_ok = re.search(rf"\|\s*{re.escape(supported)}\s*\|\s*Yes\s*\|", sec_text) is not None
    rows.append(("SECURITY.md supported line", supported if sec_ok else None, sec_ok))
    return version, rows


def check_git_tag(root, version):
    try:
        proc = subprocess.run(["git", "-C", str(root), "describe", "--tags", "--exact-match"],
                              capture_output=True, text=True)
    except OSError:
        return ("git tag", "git unavailable", True)
    if proc.returncode != 0:
        return ("git tag", "HEAD not tagged (release not cut)", True)
    tag = proc.stdout.strip()
    return ("git tag", tag, tag == f"v{version}")


def validate(root, use_git=True):
    version, rows = carriers(root)
    if use_git:
        rows.append(check_git_tag(root, version))
    return version, [r for r in rows if not r[2]]


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="final_version_sync_"))
    try:
        (tmp / "skills" / "final").mkdir(parents=True)
        (tmp / "docs" / "releases").mkdir(parents=True)
        (tmp / "version.json").write_text('{"product": "Final", "version": "7.0.0", "schema_version": 1}\n', encoding="utf-8")
        (tmp / "CHANGELOG.md").write_text("# Changelog\n\n## [7.0.0] - Unreleased\n", encoding="utf-8")
        (tmp / "skills" / "final" / "SKILL.md").write_text("# Final\n\nVersion: 7.0.0\n", encoding="utf-8")
        (tmp / "docs" / "releases" / "v7.0.0.md").write_text("# Final v7.0.0\n", encoding="utf-8")
        (tmp / "SECURITY.md").write_text("| 7.0.x | Yes |\n", encoding="utf-8")
        version, bad = validate(tmp, use_git=False)
        assert version == "7.0.0" and bad == [], bad

        (tmp / "CHANGELOG.md").write_text("# Changelog\n\n## [6.2.1]\n", encoding="utf-8")
        assert any("CHANGELOG" in r[0] for r in validate(tmp, use_git=False)[1])
        (tmp / "CHANGELOG.md").write_text("# Changelog\n\n## [7.0.0]\n", encoding="utf-8")

        (tmp / "skills" / "final" / "SKILL.md").write_text("# Final\n\nVersion: 6.2.1\n", encoding="utf-8")
        assert any("SKILL.md" in r[0] for r in validate(tmp, use_git=False)[1])
        (tmp / "skills" / "final" / "SKILL.md").write_text("# Final\n\nVersion: 7.0.0\n", encoding="utf-8")

        (tmp / "docs" / "releases" / "v7.0.0.md").unlink()
        assert any("releases" in r[0] for r in validate(tmp, use_git=False)[1])
        (tmp / "docs" / "releases" / "v7.0.0.md").write_text("x\n", encoding="utf-8")

        (tmp / "SECURITY.md").write_text("| 6.0.x | Yes |\n", encoding="utf-8")
        assert any("SECURITY" in r[0] for r in validate(tmp, use_git=False)[1])
        (tmp / "SECURITY.md").write_text("| 7.0.x | Yes |\n", encoding="utf-8")

        (tmp / "version.json").write_text('{"product": "Final", "version": "banana"}\n', encoding="utf-8")
        try:
            validate(tmp, use_git=False)
            raise AssertionError("invalid version must fail")
        except ValueError:
            pass
        print("validate-version-sync self-test OK (authority, changelog, skills, release notes, security major, tamper)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="validate-version-sync.py")
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not Path(args.root).is_dir():
        print(f"not a directory: {args.root}", file=sys.stderr)
        return 2
    try:
        version, bad = validate(args.root, use_git=not args.no_git)
    except ValueError as exc:
        print(f"version-sync error: {exc}", file=sys.stderr)
        return 2
    if bad:
        for label, value, _ in bad:
            print(f"version mismatch: {label} = {value!r} (authority {version})")
        return 1
    print(f"version sync OK: {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
