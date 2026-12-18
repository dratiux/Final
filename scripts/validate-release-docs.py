#!/usr/bin/env python3
"""Validate the release rollback policy documentation.

Ensures `docs/upgrading.md` covers every publication phase distinctly and that
the release-candidate procedure references the policy, and rejects forbidden
history-rewriting instructions (force-push / moved tags).

Usage:
    python3 scripts/validate-release-docs.py [--root DIR]
Exit codes: 0 valid - 1 invalid - 2 input error. Stdlib only.
"""
import argparse
import re
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REQUIRED_PHASES = (
    "Before a release tag exists",
    "Local tag exists but has not been pushed",
    "Tag has been pushed",
    "GitHub Release has been published",
    "Runtime and Project State recovery",
    "Trusted installation recovery",
)
FORBIDDEN = re.compile(r"(push\s+--force|push\s+-f\b|tag\s+-f\b|force-push|git reset --hard)",
                       re.IGNORECASE)


def check(root):
    root = Path(root)
    errors = []
    upgrading = root / "docs" / "upgrading.md"
    rc_doc = root / "docs" / "v7-implementation" / "release" / "RELEASE-CANDIDATE.md"
    text = upgrading.read_text(encoding="utf-8") if upgrading.is_file() else ""
    if not text:
        errors.append("docs/upgrading.md is missing")
    for phase in REQUIRED_PHASES:
        if phase not in text:
            errors.append(f"upgrading.md does not cover phase: {phase}")
    match = FORBIDDEN.search(text)
    if match:
        errors.append(f"upgrading.md contains a forbidden history-rewriting instruction: {match.group(0)!r}")
    rc_text = rc_doc.read_text(encoding="utf-8") if rc_doc.is_file() else ""
    if rc_text:
        if "docs/upgrading.md" not in rc_text:
            errors.append("release candidate does not reference docs/upgrading.md")
        if "P44-ROLLBACK-CORRECTION.md" not in rc_text:
            errors.append("release candidate does not reference the P44 rollback policy record")
        rc_match = FORBIDDEN.search(rc_text)
        if rc_match:
            errors.append(f"release candidate contains a forbidden instruction: {rc_match.group(0)!r}")
    return errors


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="final_release_docs_"))
    try:
        (tmp / "docs" / "v7-implementation" / "release").mkdir(parents=True)
        good = "## Rollback\n\n" + "\n".join(f"### {p}\n" for p in REQUIRED_PHASES)
        (tmp / "docs" / "upgrading.md").write_text(good, encoding="utf-8")
        (tmp / "docs" / "v7-implementation" / "release" / "RELEASE-CANDIDATE.md").write_text(
            "See docs/upgrading.md and P44-ROLLBACK-CORRECTION.md\n", encoding="utf-8")
        assert check(tmp) == [], check(tmp)
        (tmp / "docs" / "upgrading.md").write_text(
            good.replace("### Tag has been pushed", "### Tag\n\ngit push --force origin v7.0.0"),
            encoding="utf-8")
        errs = check(tmp)
        assert any("Tag has been pushed" in e for e in errs), errs
        assert any("forbidden" in e for e in errs), errs
        (tmp / "docs" / "upgrading.md").write_text(good, encoding="utf-8")
        (tmp / "docs" / "v7-implementation" / "release" / "RELEASE-CANDIDATE.md").write_text(
            "no references\n", encoding="utf-8")
        assert len(check(tmp)) == 2, check(tmp)
        print("validate-release-docs self-test OK (phase coverage, forbidden instructions, cross-references)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="validate-release-docs.py")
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
            print(f"release-docs: {err}")
        return 1
    print("release rollback documentation OK (all publication phases, no history rewriting)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
