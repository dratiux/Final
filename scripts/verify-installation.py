#!/usr/bin/env python3
"""Post-installation verifier and read-only install scanner for Final.

Read-only tools shared by every install method (Skills CLI, the
multi-host installer, manual copy).

`verify` — the verdict. It checks an *installed* skills directory (a
directory that contains the skill directories), not a repository
checkout:

1. exactly the nine expected skill directories are present, each with a
   SKILL.md (missing skills and unexpected directories both fail; a
   partial pre-existing install is reported as missing, never repaired);
2. each SKILL.md frontmatter `name:` matches its directory name and a
   non-empty `description:` is present;
3. every SKILL.md carries a `Version:` line;
4. version coherence: all nine versions agree, and when --version is
   given they all equal it;
5. drift: when a Final checkout is available (auto-detected as this
   script's repository, or passed via --repo), every file the checkout
   ships for a given skill must byte-match the installed copy — a
   mismatch is drift (user-modified or partially installed), and it is
   reported, never "fixed";
6. references: backticked two-or-more-component relative paths and
   markdown link targets inside each SKILL.md (http(s):, mailto:,
   #anchors, and <placeholder> forms excluded) must resolve to a file
   inside the installed skill directory or the skills root — the same
   rule the repository's own integrity engine applies to source trees;
7. hidden Unicode (trojan-source class: soft hyphen, BOM, zero-width
   characters outside legitimate Arabic/Indic/emoji contexts, bidi
   controls) in SKILL.md — the same policy and ranges the repository
   integrity engine enforces.

Exit codes: 0 verified · 1 one or more problems (all listed) · 2 input
error (missing/unreadable skills directory, bad arguments). Stdlib only.

Usage:
    python3 scripts/verify-installation.py --skills-dir DIR
        [--version 0.4.0] [--repo DIR] [--json] [--json-output FILE]
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPECTED = ("final", "final-architecture", "final-delivery", "final-design",
            "final-development", "final-discovery", "final-planning",
            "final-requirements", "final-verification")

NAME_RE = re.compile(r"^name:\s*([A-Za-z0-9_-]+)\s*$")
DESC_RE = re.compile(r"^description:\s*(\S.*)$")
VERSION_RE = re.compile(r"^Version:\s*(\S+)", re.M)
PATH_REF_RE = re.compile(r"`((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.[A-Za-z0-9]+)`")
MD_LINK_RE = re.compile(r"\]\(\s*<?([^)>\s]+)>?(?:\s+\"[^\"]*\")?\s*\)")

# Hidden-format characters rejected in distributable skill text. Policy,
# ranges, and emoji/Indic context tests are mirrored from
# skills/final/scripts/engines/validate_skill_integrity.py.
PROHIBITED_UNICODE = {
    "\u00ad": "SOFT HYPHEN",
    "\u200b": "ZERO WIDTH SPACE",
    "\u2060": "WORD JOINER",
    "\ufeff": "ZERO WIDTH NO-BREAK SPACE (BOM)",
    "\u202a": "LEFT-TO-RIGHT EMBEDDING",
    "\u202b": "RIGHT-TO-LEFT EMBEDDING",
    "\u202c": "POP DIRECTIONAL FORMATTING",
    "\u202d": "LEFT-TO-RIGHT OVERRIDE",
    "\u202e": "RIGHT-TO-LEFT OVERRIDE",
    "\u2066": "LEFT-TO-RIGHT ISOLATE",
    "\u2067": "RIGHT-TO-LEFT ISOLATE",
    "\u2068": "FIRST-STRONG ISOLATE",
    "\u2069": "POP DIRECTIONAL ISOLATE",
}
CONTEXTUAL_UNICODE = {
    "\u200c": "ZERO WIDTH NON-JOINER",
    "\u200d": "ZERO WIDTH JOINER",
}
_ARABIC_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
                  (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))
_INDIC_RANGES = ((0x0900, 0x097F), (0x0980, 0x09FF), (0x0A00, 0x0A7F),
                 (0x0A80, 0x0AFF), (0x0B00, 0x0B7F), (0x0B80, 0x0BFF),
                 (0x0C00, 0x0C7F), (0x0C80, 0x0CFF), (0x0D00, 0x0D7F),
                 (0x0D80, 0x0DFF))


def _in_ranges(ch, ranges):
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in ranges)


def _joiner_legitimate(line, idx, ch):
    """Context test for U+200C/U+200D (see policy in the integrity engine)."""
    if idx == 0 or idx + 1 >= len(line):
        return False
    prev_ch, next_ch = line[idx - 1], line[idx + 1]
    if ch == "\u200d":
        def _emoji(c):
            cp = ord(c)
            return cp >= 0x1F000 or 0x2600 <= cp <= 0x27BF or 0x2300 <= cp <= 0x23FF
        if _emoji(prev_ch) and _emoji(next_ch):
            return True
        return _in_ranges(prev_ch, _INDIC_RANGES) and _in_ranges(next_ch, _INDIC_RANGES)
    return _in_ranges(prev_ch, _ARABIC_RANGES) and _in_ranges(next_ch, _ARABIC_RANGES)


def _hidden_chars(text):
    """[(line_no, label)] for every prohibited/contextual hit in `text`."""
    hits = []
    for line_no, line in enumerate(text.split("\n"), 1):
        for idx, ch in enumerate(line):
            if ch in PROHIBITED_UNICODE:
                hits.append((line_no, PROHIBITED_UNICODE[ch]))
            elif ch in CONTEXTUAL_UNICODE and not _joiner_legitimate(line, idx, ch):
                hits.append((line_no, CONTEXTUAL_UNICODE[ch]
                             + " outside legitimate context"))
    return hits


def _frontmatter(text):
    """Parse the leading `---` block; returns dict with name/description."""
    lines = text.split("\n")
    out = {}
    if not lines or lines[0].strip() != "---":
        return out
    for line in lines[1:]:
        if line.strip() == "---":
            break
        s = line.strip()
        m = NAME_RE.match(s)
        if m:
            out["name"] = m.group(1)
        m = DESC_RE.match(s)
        if m:
            out["description"] = m.group(1).strip().strip("\"'")
    return out


def _ref_targets(text):
    refs = []
    for m in PATH_REF_RE.finditer(text):
        refs.append(m.group(1))
    for m in MD_LINK_RE.finditer(text):
        target = m.group(1)
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        target = target.split("#", 1)[0]
        if not target:
            continue
        refs.append(target)
    return refs


def verify(skills_dir, expected_version=None, repo_root=None, expected=None):
    """Verify an installed skills directory. Returns (problems, report)."""
    expected = tuple(expected) if expected is not None else EXPECTED
    skills_dir = Path(skills_dir)
    problems = []
    skills_report = {}

    def fail(msg):
        problems.append(msg)

    if not skills_dir.is_dir():
        fail(f"skills dir missing or not a directory: {skills_dir}")
        return problems, {"ok": False, "skills": {}, "version": None,
                          "version_expected": expected_version,
                          "dir": str(skills_dir), "problems": problems,
                          "missing_dir": True}

    present_dirs = sorted(p.name for p in skills_dir.iterdir()
                          if p.is_dir() and not p.name.startswith("."))

    for cap in expected:
        if not (skills_dir / cap).is_dir():
            fail(f"MISSING {cap}: expected skill directory, not present")
        elif not (skills_dir / cap / "SKILL.md").is_file():
            fail(f"MISSING {cap}/SKILL.md: directory present but skill file absent")
    for name in present_dirs:
        if name not in expected:
            fail(f"UNEXPECTED {name}: skill directory not part of the Final unit")

    versions = {}
    repo_root = Path(repo_root) if repo_root else REPO_ROOT
    repo_has_skills = (repo_root / "skills").is_dir()

    for cap in expected:
        cap_dir = skills_dir / cap
        if not cap_dir.is_dir():
            continue
        skill_md = cap_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        try:
            text = skill_md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            fail(f"{cap}: SKILL.md unreadable: {exc}")
            continue
        entry = {"name_ok": False, "description_ok": False, "version": None,
                 "references_ok": True, "hidden_ok": True, "drift": []}
        fm = _frontmatter(text)
        entry["name_ok"] = fm.get("name") == cap
        if not entry["name_ok"]:
            fail(f"{cap}: SKILL.md frontmatter name "
                 f"`{fm.get('name')}` does not match directory name `{cap}`")
        entry["description_ok"] = bool(fm.get("description"))
        if not entry["description_ok"]:
            fail(f"{cap}: SKILL.md frontmatter has no non-empty description")
        m = VERSION_RE.search(text)
        if m:
            entry["version"] = m.group(1)
            versions[cap] = m.group(1)
        else:
            fail(f"{cap}: SKILL.md has no `Version:` line")

        for ref in _ref_targets(text):
            if not ((cap_dir / ref).is_file() or (skills_dir / ref).is_file()):
                entry["references_ok"] = False
                fail(f"{cap}: reference `{ref}` does not resolve "
                     f"inside the installed skills directory")

        for line_no, label in _hidden_chars(text):
            entry["hidden_ok"] = False
            fail(f"{cap}: hidden character in SKILL.md line {line_no}: {label}")

        if repo_has_skills and (repo_root / "skills" / cap).is_dir():
            src = repo_root / "skills" / cap
            # Bytecode caches and dot-files are build artifacts, not shipped
            # content: comparing them would turn local Python runs into
            # spurious drift.
            shipped = [p for p in src.rglob("*")
                       if p.is_file()
                       and "__pycache__" not in p.relative_to(src).parts
                       and not p.name.startswith(".")]
            for f in sorted(shipped):
                rel = f.relative_to(src)
                dest = cap_dir / rel
                if not dest.is_file():
                    entry["drift"].append(f"missing {rel}")
                    fail(f"{cap}: DRIFT {rel}: present in checkout, absent in install")
                elif dest.read_bytes() != f.read_bytes():
                    entry["drift"].append(f"modified {rel}")
                    fail(f"{cap}: DRIFT {rel}: installed copy differs from "
                         f"checkout (user-modified or partially installed)")
        skills_report[cap] = entry

    distinct = sorted(set(versions.values()))
    if len(distinct) > 1:
        fail("VERSION INCOHERENT: installed skills disagree: "
             + ", ".join(distinct))
    if expected_version and versions and \
            any(v != expected_version for v in versions.values()):
        bad = "; ".join(f"{c}: {v}" for c, v in sorted(versions.items())
                        if v != expected_version)
        fail(f"VERSION MISMATCH: expected {expected_version} for all skills; found {bad}")
    if expected_version and not versions:
        fail(f"VERSION MISMATCH: expected {expected_version}; "
             f"no installed skill carried a Version line")

    report = {
        "ok": not problems,
        "skills": skills_report,
        "version": distinct[0] if len(distinct) == 1 else None,
        "version_expected": expected_version,
        "dir": str(skills_dir),
        "problems": list(problems),
    }
    return problems, report


def _self_test():
    def _write_skill(root, cap, version="0.4.0", name=None, desc=True):
        d = root / cap
        d.mkdir(parents=True, exist_ok=True)
        n = name if name is not None else cap
        desc_line = f'description: "The {cap} capability.\n' if desc else ""
        (d / "SKILL.md").write_text(
            f"---\nname: {n}\n{desc_line}---\n\n# {cap}\nVersion: {version}\n\n"
            "Body.\n", encoding="utf-8")

    tmp = tempfile.TemporaryDirectory(prefix="verify_install_")
    root = Path(tmp.name)
    try:
        skills = root / "skills"
        skills.mkdir()
        for cap in EXPECTED:
            _write_skill(skills, cap)

        # 1) clean full install verifies
        problems, rep = verify(skills, expected_version="0.4.0",
                               repo_root=root)  # no checkout: repo_root/skills absent
        assert not problems and rep["ok"] and rep["version"] == "0.4.0", (problems, rep)
        assert len(rep["skills"]) == 9
        assert all(e["name_ok"] and e["description_ok"] and e["hidden_ok"]
                   and e["references_ok"] for e in rep["skills"].values())

        # 2) missing a skill → fail, no other problems
        shutil.rmtree(skills / "final-delivery")
        problems, rep = verify(skills, repo_root=root)
        assert not rep["ok"]
        assert any(p.startswith("MISSING final-delivery: expected skill directory")
                   for p in problems), problems
        assert len(problems) == 1, problems
        _write_skill(skills, "final-delivery")

        # 2b) directory present but SKILL.md absent
        md = skills / "final-planning" / "SKILL.md"
        md.unlink()
        problems, rep = verify(skills, repo_root=root)
        assert any(p == "MISSING final-planning/SKILL.md: directory present "
                   "but skill file absent" for p in problems), problems
        _write_skill(skills, "final-planning")

        # 3) unexpected directory → fail
        (skills / "final-extra").mkdir()
        problems, rep = verify(skills, repo_root=root)
        assert any(p.startswith("UNEXPECTED final-extra") for p in problems), problems
        shutil.rmtree(skills / "final-extra")

        # 4) version mismatch (single) and incoherence (without --version)
        text = (skills / "final-design" / "SKILL.md").read_text(encoding="utf-8")
        (skills / "final-design" / "SKILL.md").write_text(
            text.replace("Version: 0.4.0", "Version: 0.3.9"), encoding="utf-8")
        problems, rep = verify(skills, expected_version="0.4.0", repo_root=root)
        assert any("VERSION MISMATCH" in p and "final-design: 0.3.9" in p
                   for p in problems), problems
        problems, rep = verify(skills, repo_root=root)
        assert any("VERSION INCOHERENT" in p and "0.3.9" in p for p in problems), problems
        (skills / "final-design" / "SKILL.md").write_text(text, encoding="utf-8")

        # 4b) no Version line at all
        (skills / "final-development" / "SKILL.md").write_text(
            text.replace("# final-design", "# final-development")
            .replace("Version: 0.4.0\n", ""), encoding="utf-8")
        problems, rep = verify(skills, expected_version="0.4.0", repo_root=root)
        assert any("no `Version:` line" in p and "final-development" in p
                   for p in problems), problems
        assert rep["skills"]["final-development"]["version"] is None
        _write_skill(skills, "final-development")

        # 5) drift against a checkout
        repo = root / "repo"
        (repo / "skills").mkdir(parents=True)
        for cap in EXPECTED:
            d = repo / "skills" / cap
            d.mkdir(parents=True)
            (d / "SKILL.md").write_bytes((skills / cap / "SKILL.md").read_bytes())
        (repo / "skills" / "final" / "extra.py").write_text("print(1)\n", encoding="utf-8")
        problems, rep = verify(skills, repo_root=repo)
        assert any("DRIFT extra.py" in p and "absent in install" in p
                   for p in problems), problems
        (skills / "final" / "extra.py").write_text("print(1)\n", encoding="utf-8")
        problems, rep = verify(skills, repo_root=repo)
        assert not problems, problems
        (repo / "skills" / "final" / "SKILL.md").write_text("tampered\n", encoding="utf-8")
        problems, rep = verify(skills, repo_root=repo)
        assert any("DRIFT SKILL.md" in p and "differs from checkout" in p
                   for p in problems), problems
        dr = rep["skills"]["final"]["drift"]
        assert dr == ["modified SKILL.md"], dr
        (repo / "skills" / "final" / "SKILL.md").write_bytes(
            (skills / "final" / "SKILL.md").read_bytes())
        # build artifacts in the checkout must not create drift
        (repo / "skills" / "final" / "scripts" / "__pycache__").mkdir(parents=True)
        (repo / "skills" / "final" / "scripts" / "__pycache__" / "x.cpython-314.pyc") \
            .write_bytes(b"fake")
        (repo / "skills" / "final" / "extra-dot.txt").write_text("no\n", encoding="utf-8")
        (skills / "final" / "extra-dot.txt").write_text("no\n", encoding="utf-8")
        (repo / "skills" / "final" / ".hidden").write_text("no\n", encoding="utf-8")
        (repo / "skills" / "final" / ".hidden")  # dot-file: ignored by drift scan
        problems, rep = verify(skills, expected_version="0.4.0", repo_root=repo)
        assert not problems, problems  # __pycache__ + dot files not flagged
        shutil.rmtree(repo / "skills" / "final" / "scripts" / "__pycache__")
        (skills / "final" / "extra-dot.txt").unlink()
        (repo / "skills" / "final" / ".hidden").unlink()

        # 6) reference resolution: working + broken, backticked + markdown
        text = (skills / "final-discovery" / "SKILL.md").read_text(encoding="utf-8")
        refs = skills / "final-discovery" / "references"
        refs.mkdir(parents=True, exist_ok=True)
        (refs / "discovery.md").write_text("ok\n", encoding="utf-8")
        (skills / "final-discovery" / "SKILL.md").write_text(
            text + "\nSee `references/discovery.md` and `references/gone.md`. "
            "Also [ok](references/discovery.md), [gone](notes/missing.md) "
            "and [ext](https://example.com/x.md) and [an](#anchor).\n",
            encoding="utf-8")
        problems, rep = verify(skills, repo_root=root)
        assert not rep["skills"]["final-discovery"]["references_ok"]
        assert any("`references/gone.md`" in p for p in problems), problems
        assert any("`notes/missing.md`" in p for p in problems), problems
        assert not any("example.com" in p or "anchor" in p for p in problems), problems
        (skills / "final-discovery" / "SKILL.md").write_text(text, encoding="utf-8")

        # 7) hidden Unicode: prohibited + isolated joiners fail; Arabic zwj ok
        text = (skills / "final-verification" / "SKILL.md").read_text(encoding="utf-8")
        body = text + "\n\u00ad\nisolate \u202a x\n" + "خ\u200cب\n" + "a\u200cb\n"
        (skills / "final-verification" / "SKILL.md").write_text(body, encoding="utf-8")
        problems, rep = verify(skills, repo_root=root)
        hv = [p for p in problems if "final-verification" in p and "hidden" in p]
        assert any("SOFT HYPHEN" in p for p in hv), problems
        assert any("LEFT-TO-RIGHT EMBEDDING" in p for p in hv), problems
        assert any("ZERO WIDTH NON-JOINER" in p for p in hv), problems
        # the Arabic-script zwj line (line 13 of `body`) must NOT hit
        assert not any("line 13" in p for p in hv), problems
        assert not rep["skills"]["final-verification"]["hidden_ok"]
        emoji = (skills / "final" / "SKILL.md").read_text(encoding="utf-8")
        emoji = emoji + "\n\u200d\n"  # isolated zero-width joiner in `final`
        (skills / "final" / "SKILL.md").write_text(emoji, encoding="utf-8")
        problems, rep = verify(skills, repo_root=root)
        assert any("ZERO WIDTH JOINER" in p and "final:" in p for p in problems), problems
        (skills / "final" / "SKILL.md").write_text(
            emoji.replace("\n\u200d\n", ""), encoding="utf-8")
        (skills / "final-verification" / "SKILL.md").write_text(text, encoding="utf-8")

        # 8) JSON payload round-trips and is stable in shape
        problems, rep = verify(skills, expected_version="0.4.0", repo_root=root)
        assert not problems
        payload = json.dumps({"ok": rep["ok"], "version": rep["version"],
                              "version_expected": rep["version_expected"],
                              "problems": rep["problems"]})
        assert json.loads(payload)["ok"] is True
        assert rep["version"] == "0.4.0"

        # 9) skills dir missing → hard fail, exit-2 class
        problems, rep = verify(root / "nowhere")
        assert problems and not rep["ok"] and "not a directory" in problems[-1]
        assert rep["missing_dir"] is True

        # 9b) existing but empty skills dir → problem (exit-1 class), not input error
        empty = root / "empty"
        empty.mkdir()
        problems, rep = verify(empty, repo_root=root)
        assert not rep.get("missing_dir") and not rep["ok"]
        assert len(problems) == 9  # the nine MISSING lines

        # 10) frontmatter: wrong name / missing description fail the run
        (skills / "final-requirements" / "SKILL.md").unlink()
        _write_skill(skills, "final-requirements",
                     name="other-name", desc=False)
        problems, rep = verify(skills, repo_root=root)
        assert not rep["ok"]
        assert any("frontmatter name" in p and "other-name" in p
                   for p in problems), problems
        assert any("no non-empty description" in p and "final-requirements" in p
                   for p in problems), problems
        assert rep["skills"]["final-requirements"]["name_ok"] is False
        assert rep["skills"]["final-requirements"]["description_ok"] is False
        _write_skill(skills, "final-requirements")
        problems, rep = verify(skills, expected_version="0.4.0", repo_root=root)
        assert not problems and rep["ok"], problems

        # 11) custom unit (subset of the nine) is respected by verify()
        subset = root / "subset"
        for cap in ("final", "final-discovery"):
            shutil.copytree(skills / cap, subset / cap)
        problems, rep = verify(subset, expected_version="0.4.0", repo_root=root,
                               expected=("final", "final-discovery"))
        assert not problems and rep["ok"], problems
        assert set(rep["skills"]) == {"final", "final-discovery"}
        # the same directory against the full unit reports the missing seven
        problems, rep = verify(subset, repo_root=root)
        assert rep["ok"] is False and len(problems) == 7
        assert all(p.startswith("MISSING final-") for p in problems), problems
        # ...and against a full directory the seven non-subset dirs are flagged
        problems, rep = verify(skills, repo_root=root,
                               expected=("final", "final-discovery"))
        assert all(p.startswith("UNEXPECTED final-") for p in problems) \
            and len(problems) == 7, problems
    finally:
        tmp.cleanup()
    return "verify-installation self-test OK (clean install, missing skill/directory/" \
           "file, unexpected dir, version mismatch + incoherence + missing line, " \
           "drift matrix vs checkout, reference resolution incl. external/anchors, " \
           "hidden Unicode incl. Arabic zwj and isolated joiner, json, " \
           "bad dir, frontmatter, custom unit)"


def main(argv):
    parser = argparse.ArgumentParser(
        description="Verify an installed Final skills directory (read-only).")
    parser.add_argument("--self-test", action="store_true",
                        help="run the internal test suite (no --skills-dir needed)")
    parser.add_argument("--skills-dir", default=None,
                        help="directory that CONTAINS the skill directories")
    parser.add_argument("--version", default=None,
                        help="expected version for all nine skills (e.g. 0.4.0)")
    parser.add_argument("--repo", default=None,
                        help="Final repository root for drift checks "
                             "(default: this script's repository)")
    parser.add_argument("--json", action="store_true",
                        help="machine-readable report to stdout")
    parser.add_argument("--json-output", default=None,
                        help="write the JSON report to FILE (in addition)")
    args, extra = parser.parse_known_args(argv)
    if extra:
        parser.error(f"unrecognized arguments: {extra}")

    if args.self_test:
        print(_self_test())
        return 0

    if not args.skills_dir:
        parser.error("--skills-dir is required (or use --self-test)")

    try:
        problems, report = verify(Path(args.skills_dir),
                                  expected_version=args.version,
                                  repo_root=args.repo)
    except Exception as exc:  # input errors: bad path encoding etc.
        if args.json:
            print(json.dumps({"ok": False,
                              "problems": [f"input error: {exc}"]}))
        else:
            print(f"input error: {exc}", file=sys.stderr)
        return 2

    if report.get("missing_dir"):
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"input error: {report['problems'][0]}", file=sys.stderr)
        return 2

    if args.json:
        out = json.dumps(report, indent=2)
        if args.json_output:
            Path(args.json_output).write_text(out + "\n", encoding="utf-8")
        print(out)
    else:
        for p in report["problems"]:
            print(f"VERIFY FAIL {p}", file=sys.stderr)
        if problems:
            print(f"verify FAILED: {len(problems)} problem(s) in {args.skills_dir}",
                  file=sys.stderr)
        else:
            v = report.get("version")
            print("verify ok: 9/9 skills present, metadata valid"
                  + (f", version {v}" if v else "")
                  + f" — {args.skills_dir}")
        if args.json_output:
            # write even on failure: callers may want the report for triage
            Path(args.json_output).write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
