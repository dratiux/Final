#!/usr/bin/env python3
"""Synchronize Final's product-version carriers. Stdlib only.

``version.json`` is the authority. Carriers are defined once in
``version_carriers.py`` and validated by ``validate-version-sync.py``.
Synchronization is a dry run unless ``--apply`` is given, is idempotent, and
refuses conflicting values, malformed metadata or missing carriers rather than
guessing. It never touches historical CHANGELOG entries, release notes for
older versions, tags or Git history.

Usage:
    python3 scripts/sync_version.py --version X.Y.Z [--root DIR] [--apply] [--self-test]
Exit codes: 0 synchronized/planned - 1 refused - 2 usage. Stdlib only.
"""
import argparse
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
from version_carriers import apply_sync, carriers, plan_sync  # noqa: E402


def _public(changes):
    return [{key: change[key] for key in ("path", "old", "new")} for change in changes]


def self_test():
    with tempfile.TemporaryDirectory(prefix="final_sync_version_") as tmp:
        root = Path(tmp)
        (root / "skills" / "final").mkdir(parents=True)
        (root / "docs" / "releases").mkdir(parents=True)
        (root / "version.json").write_text(
            '{"product": "Final", "version": "7.0.0", "schema_version": 1}\n', encoding="utf-8")
        (root / "CHANGELOG.md").write_text(
            "# Changelog\n\n## [7.0.0] - Unreleased\n\n## [6.2.1] - Old\n- historical entry\n",
            encoding="utf-8")
        (root / "skills" / "final" / "SKILL.md").write_text(
            "# Final\n\nVersion: 7.0.0\n", encoding="utf-8")
        (root / "docs" / "releases" / "v7.0.0.md").write_text("# v7\n", encoding="utf-8")
        (root / "docs" / "releases" / "v7.1.0.md").write_text("# v7.1\n", encoding="utf-8")
        (root / "SECURITY.md").write_text(
            "| Version | Supported |\n|---|---|\n| 7.0.x | Yes |\n", encoding="utf-8")
        (root / "pyproject.toml").write_text(
            '[project]\nname = "final-cli"\nversion = "7.0.0"\n', encoding="utf-8")
        os.chmod(root / "SECURITY.md", 0o644)
        (root / "unrelated.txt").write_text("keep me\n", encoding="utf-8")
        (root / "CHANGELOG.md").write_text(
            (root / "CHANGELOG.md").read_text(encoding="utf-8")
            + "\n## [7.0.0] - duplicate historical\n- older duplicate\n", encoding="utf-8")

        # Dry run touches nothing.
        plan = plan_sync(root, "7.1.0")
        assert plan, "expected planned changes"
        assert json.loads((root / "version.json").read_text())["version"] == "7.0.0"

        # Apply and verify every carrier.
        apply_sync(root, "7.1.0")
        version, rows = carriers(root)
        assert version == "7.1.0"
        assert all(row[2] for row in rows), [row for row in rows if not row[2]]
        changelog = (root / "CHANGELOG.md").read_text()
        assert "## [7.1.0]" in changelog and "## [6.2.1] - Old" in changelog
        assert "- historical entry" in changelog
        assert (root / "unrelated.txt").read_text() == "keep me\n"
        security_text = (root / "SECURITY.md").read_text()
        assert "| 7.1.x | Yes |" in security_text
        assert "| 7.0.x | Security fixes only |" in security_text
        assert os.stat(root / "SECURITY.md").st_mode & 0o777 == 0o644
        assert "duplicate historical" in (root / "CHANGELOG.md").read_text()
        assert (root / "CHANGELOG.md").read_text().count("## [7.1.0]") == 1

        # Idempotent no-op.
        assert plan_sync(root, "7.1.0") == []

        # A patch release keeps the same supported tag: SECURITY is untouched.
        (root / "docs" / "releases" / "v7.1.1.md").write_text("# v7.1.1\n", encoding="utf-8")
        security_before = (root / "SECURITY.md").read_text()
        assert all("SECURITY.md" not in change["path"] for change in plan_sync(root, "7.1.1"))
        apply_sync(root, "7.1.1")
        assert (root / "SECURITY.md").read_text() == security_before

        # A failed rename rolls every carrier back.
        (root / "docs" / "releases" / "v7.2.0.md").write_text("# v7.2\n", encoding="utf-8")
        real_replace = os.replace
        calls = {"n": 0}

        def flaky_replace(source, target):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("injected rename failure")
            return real_replace(source, target)

        os.replace = flaky_replace
        try:
            try:
                apply_sync(root, "7.2.0")
                raise AssertionError("injected rename failure must surface")
            except OSError:
                pass
        finally:
            os.replace = real_replace
        version_now, rows_now = carriers(root)
        assert version_now == "7.1.1", version_now
        assert all(row[2] for row in rows_now), [r for r in rows_now if not r[2]]

        # CLI dry run writes nothing.
        before = (root / "version.json").read_text()
        assert main(["--version", "7.2.0", "--root", str(root)]) == 0
        assert (root / "version.json").read_text() == before

        # Conflicting carrier values are refused.
        (root / "skills" / "final" / "SKILL.md").write_text(
            "# Final\n\nVersion: 9.9.9\n", encoding="utf-8")
        try:
            plan_sync(root, "7.2.0")
            raise AssertionError("conflicting carriers must refuse")
        except ValueError as exc:
            assert "conflicting carrier values" in str(exc)

        # Malformed authority.
        (root / "version.json").write_text('{"product": "Final", "version": "banana"}\n',
                                          encoding="utf-8")
        try:
            plan_sync(root, "7.2.0")
            raise AssertionError("malformed version must refuse")
        except ValueError:
            pass
        (root / "version.json").write_text(
            '{"product": "Final", "version": "7.1.1"}\n', encoding="utf-8")
        (root / "skills" / "final" / "SKILL.md").write_text(
            "# Final\n\nVersion: 7.1.1\n", encoding="utf-8")

        # Missing carriers are refused.
        (root / "SECURITY.md").unlink()
        try:
            plan_sync(root, "7.2.0")
            raise AssertionError("missing SECURITY.md must refuse")
        except ValueError as exc:
            assert "SECURITY.md" in str(exc)

        # Missing release notes are refused.
        (root / "SECURITY.md").write_text("| 7.1.x | Yes |\n", encoding="utf-8")
        try:
            plan_sync(root, "7.3.0")
            raise AssertionError("missing release notes must refuse")
        except ValueError as exc:
            assert "release notes" in str(exc)

    print("sync_version self-test OK (dry-run, apply, idempotency, conflict, malformed, "
          "missing carrier, historical preservation)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sync_version.py")
    ap.add_argument("--version")
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not args.version:
        ap.print_help()
        return 2
    root = Path(args.root)
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    try:
        changes = (apply_sync(root, args.version) if args.apply
                   else plan_sync(root, args.version))
    except (ValueError, OSError) as exc:
        print(f"version-sync: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"root": str(root), "target": args.version,
                      "applied": args.apply, "changes": _public(changes)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
