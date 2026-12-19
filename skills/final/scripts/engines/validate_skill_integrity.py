"""Skill integrity validator — deterministic consistency check for the FinalCode skill.

Detects, across SKILL.md and every other ``.md`` file in the skill:

1. broken references  — backticked relative paths or markdown links that
                        resolve to no file (tried skill-root, file-dir, repo-root)
2. outdated versions  — version strings older than the current version in
                        ``SKILL.md`` (e.g. v1.x..v4.x, v5.0/v5.1 when current
                        is 5.2.0); lines inside a clearly marked
                        Version History / Changelog / Release Notes section,
                        and descriptive "introduced-in" tags / examples, are
                        excluded. Remaining hits are WARNINGS, not errors:
                        distinguishing an actually-stale declaration from a
                        legitimate historical behavioral note requires human
                        judgment, so they are reported but do not fail the run.
3. orphaned files     — ``.md`` files not referenced anywhere in ``SKILL.md``
                        (literal or by glob), i.e. unreachable from the router
4. unicode hygiene    — invisible format/control characters (soft hyphen,
                        zero-width space, word joiner, BOM, bidi controls) under
                        ``skills/`` are ERRORS: they render invisibly in review
                        and can alter displayed instruction text (P14.1 F4).
                        U+200C/U+200D are context-sensitive: they are allowed
                        only between Arabic-script or Indic letters (legitimate
                        joining in Persian/Arabic-script and Indic conjuncts)
                        or, for U+200D, between emoji codepoints (emoji
                        sequences); isolated or Latin-word use is rejected.
                        Visible Unicode (dashes, section signs, arrows, box
                        drawing, emoji) is allowed. When the sibling ``final``
                        skill sits beside this package (the published Final
                        ecosystem layout), every sibling skill directory is
                        scanned; a standalone FinalCode copy scans only itself.

Files under ``archive/`` are skipped (archived material is stale by design).
Placeholder paths containing ``<...>`` (e.g. ``plugins/<name>/sdk.md``) are
conceptual examples, not references.

Usage:
    python validate_skill_integrity.py [skill_root] [--self-test]

``skill_root`` defaults to the repository skills root (all skills validated).
Exit 0 when there are no errors (broken references, orphaned files, or
prohibited Unicode characters); outdated-version warnings do not affect the
exit code. Exit 1 when errors exist, 2 on usage/input problems.

Stdlib only.
"""
import json
import os
import re
import sys
from pathlib import Path

# Backtick-quoted relative file references, e.g. `core/decision-engine.md`.
# Captures two-or-more path components so it does not match bare filenames.
PATH_REF_RE = re.compile(r"`((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.[A-Za-z0-9]+)`")

# Markdown link targets: ![alt]([target]) and [text]([target]).
MD_LINK_RE = re.compile(r"\]\(([^)\s]+(?:\s+\"[^\"]*\")?)\)")

# Version strings such as v5.2.0, V5.2, version 3.1, #5.2.0
VERSION_RE = re.compile(r"(?i)(?:^|[^A-Za-z0-9])(?:v|version|release)\s*(\d+(?:\.\d+){1,2})\b")

VERSION_MARKERS = ("Version History", "Changelog", "Release Notes", "CHANGELOG")

# Directories that are never reachable as skill documentation.
NON_DOCUMENTED_SUBDIRS = {"evals"}

# Invisible format/control characters rejected in distributable skill text:
# soft hyphen, zero-width space, word joiner, BOM, and the directional
# embedding/override/isolate controls (hidden-text / Trojan-Source class).
# Visible Unicode — dashes, §, arrows, box drawing, check marks, emoji,
# legitimate multilingual letters — is NOT rejected.
# U+200C/U+200D are CONTEXT-SENSITIVE (P14.3): zero-width non-joiner/joiner are
# legitimate between Arabic-script letters (e.g. Persian joining), between
# Indic letters (conjunct formation), and — for U+200D — between emoji
# codepoints (emoji sequences). They are rejected only outside those contexts
# (isolated, or embedded in Latin/ASCII words), where they render invisibly
# and serve no linguistic purpose.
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
    "\u2068": "FIRST STRONG ISOLATE",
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
    """Context test for U+200C/U+200D at line[idx] (see policy above)."""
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
    # U+200C: legitimate between Arabic-script or Indic letters.
    return ((_in_ranges(prev_ch, _ARABIC_RANGES) and _in_ranges(next_ch, _ARABIC_RANGES))
            or (_in_ranges(prev_ch, _INDIC_RANGES) and _in_ranges(next_ch, _INDIC_RANGES)))
_UNICODE_TEXT_EXTS = {".md", ".py", ".json", ".txt", ".yml", ".yaml", ".toml", ".sh"}


def _version_tuple(token):
    if re.search(r"(?i)version", token):
        return token[0].upper(), re.findall(r"\d+", token)
    return token[0], re.findall(r"\d+", token)


def current_version(skill_root):
    skill_md = os.path.join(skill_root, "SKILL.md")
    try:
        text = open(skill_md, encoding="utf-8").read()
    except OSError:
        return None
    for line in text.splitlines():
        m = re.match(r"^\s*Version:\s*(\d+(?:\.\d+){0,3})", line)
        if m:
            return m.group(1)
    first = re.search(r"VERSION\s+(\d+(?:\.\d+){0,3})", text, re.IGNORECASE)
    return first.group(1) if first else None


def _is_outdated(older, current):
    t_old = re.findall(r"\d+", older)
    t_cur = re.findall(r"\d+", current)
    n = max(len(t_old), len(t_cur))
    a = [int(x) for x in t_old + ["0"] * (n - len(t_old))]
    b = [int(x) for x in t_cur + ["0"] * (n - len(t_cur))]
    return a < b


def _resolve(ref, file_dir, skill_root):
    if ref.startswith("/"):
        return os.path.exists(ref)
    for base in (skill_root, file_dir):
        if os.path.exists(os.path.join(base, ref)):
            return True
    rc = _repo_root(skill_root)
    if rc and os.path.exists(os.path.join(rc, ref)):
        return True
    return False


def _repo_root(skill_root):
    p = skill_root
    for _ in range(10):
        # .git is a directory in a normal checkout and a file in a Git
        # worktree or submodule; both are valid repository roots.
        if os.path.exists(os.path.join(p, ".git")):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            break
        p = parent
    return None


def all_md_files(skill_root):
    out = []
    for dirpath, dirnames, filenames in os.walk(skill_root):
        # Archived material is stale by design (never scanned or required);
        # evals/ holds test artifacts and fixtures, not documentation.
        dirnames[:] = sorted(d for d in dirnames
                             if d != "archive" and d not in NON_DOCUMENTED_SUBDIRS)
        for fn in filenames:
            if fn.endswith(".md"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def _line_starts_table_or_list(line):
    s = line.lstrip()
    return s.startswith(("#", "-", "*", ">", "|", "`", "#"))


def check_broken_references(md_files, skill_root):
    issues = []
    seen = set()
    version_token = current_version(skill_root)
    for path in md_files:
        file_dir = os.path.dirname(path)
        rel = os.path.relpath(path, skill_root)
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), start=1):
            for m in PATH_REF_RE.finditer(line):
                ref = m.group(1)
                if ref.startswith((".", "~")):
                    continue  # runtime artifacts / home paths, not skill docs
                if "<" in ref or ">" in ref:
                    continue  # placeholder/conceptual path (e.g. plugins/<name>/x.md)
                key = (rel, i, "path", ref)
                if key in seen:
                    continue
                seen.add(key)
                if _resolve(ref, file_dir, skill_root):
                    continue
                issues.append({
                    "type": "broken_reference",
                    "file": rel,
                    "line": i,
                    "reference": ref,
                    "snippet": _snippet(line),
                })
            for m in MD_LINK_RE.finditer(line):
                target = m.group(1).split(" \"")[0]
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                key = (rel, i, "link", target)
                if key in seen:
                    continue
                seen.add(key)
                if _resolve(target, file_dir, skill_root):
                    continue
                issues.append({
                    "type": "broken_reference",
                    "file": rel,
                    "line": i,
                    "reference": target,
                    "snippet": _snippet(line),
                })
    return issues


def _snippet(line, width=90):
    s = line.strip()
    return s if len(s) <= width else s[:width - 1] + "…"


def check_outdated_versions(md_files, skill_root, current_ver):
    issues = []
    for path in md_files:
        rel = os.path.relpath(path, skill_root)
        try:
            lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        in_history = False
        for i, line in enumerate(lines, start=1):
            if re.match(r"^\s*#{1,6}\s", line):
                low = line.lower()
                in_history = any(m.lower() in low for m in VERSION_MARKERS)
            if in_history:
                continue
            m = VERSION_RE.search(line)
            if not m:
                continue
            vstr = m.group(1)
            if not _is_outdated(vstr, current_ver):
                continue
            # Skip legitimate in-line version tags that are part of a label,
            # maturity scale, or lifecycle range: 'Label (vX.Y.Z)', 'X.Y.Z: ...',
            # 'vX.Y.Z - vX.Y.Z', 'present', 'v3.x–v4.x' legacy ranges.
            if _is_legit_tag(line, vstr, m.start(1), m.end(1)):
                continue
            issues.append({
                "type": "outdated_version",
                "file": rel,
                "line": i,
                "version": "v" + vstr,
                "current_version": current_ver,
                "snippet": _snippet(line),
            })
    return issues


def _is_legit_tag(line, vstr, digits_start=None, digits_end=None):
    """Heuristic: version is a descriptive tag, not a claim 'this is still vX'.

    ``digits_start``/``digits_end`` locate the matched version digits within
    the line so positional exceptions (Security Gate version) cannot mask a
    genuine FinalCode version claim elsewhere on the same line.
    """
    low = line.lower()
    # feature/section labels: 'Name (v2.2.0)' or 'Name (v2.2.0) — ...'
    if re.search(r"\(\s*v?" + re.escape(vstr) + r"(?:\.\d+)*\s*\)", low):
        return True
    # maturity/lifecycle scale: 'v3.0.0: Initial (30%)'
    if re.search(r"v?" + re.escape(vstr) + r"(?:\.\d+)*\s*:", line):
        return True
    # range: 'v1.0.0 - v1.2.0' or 'version 1.0.0 to 1.2.0'
    if re.search(r"v?" + re.escape(vstr) + r"(?:\.\d+)*\s*[-–]\s*", line) or \
       re.search(r"v?" + re.escape(vstr) + r"(?:\.\d+)*\s+to\s+\d", line, re.I):
        return True
    # 'present' / 'since'
    if re.search(r"v?" + re.escape(vstr) + r"(?:\.\d+)*\s+(?:- present|since|until)\b", line, re.I):
        return True
    # '(v3.x–v4.x, on demand)' range in legacy doc index
    if re.search(r"v\d+\.x\s*[–-]\s*v\d+\.x", low):
        return True
    # Security Gate's own version (Checkpoint E narrowing): only the token
    # immediately governed by "Security Gate" ('Gate 2.0' / 'Gate v2.0'), or a
    # scoped 'v2.0 list' reference on a line that clearly discusses the gate
    # checklist. A FinalCode v2.0 claim elsewhere on the line still warns.
    if vstr == "2.0" and digits_start is not None:
        before = low[:digits_start].rstrip()
        if re.search(r"security gate\s*v?$", before):
            return True
        after = low[digits_end:digits_end + 6] if digits_end is not None else ""
        if after.startswith(" list") and "security gate" in low:
            return True
    # Capability's own version: strict numbered-list shape only, e.g.
    # '1. engineering-review (Analysis) v1.0.0' — not arbitrary '(x) vX.Y.Z'.
    if re.match(r"\s*\d+\.\s+\S+\s+\([^()]+\)\s*v?" + re.escape(vstr) + r"(?:\.\d+)*\s*$", line):
        return True
    return False


def check_orphans(md_files, skill_root):
    skill_md = os.path.join(skill_root, "SKILL.md")
    try:
        text = open(skill_md, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    refs = set()
    bare_names = set()
    for m in PATH_REF_RE.finditer(text):
        refs.add(_norm_path(m.group(1)))
    glob_re = re.compile(r"`((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]*(?:\*|[?])[A-Za-z0-9_.-]*\.[A-Za-z0-9]+)`")
    for m in glob_re.finditer(text):
        refs.add(_norm_path(m.group(1)))  # glob
    # Bare single-component references like `CHANGELOG.md` also count.
    for m in re.finditer(r"`([A-Za-z0-9_.-]*\.[A-Za-z0-9]+)`", text):
        name = m.group(1)
        if "/" not in name and "<" not in name \
                and not any(w in name for w in "*?"):
            bare_names.add(name)
    orphans = []
    for path in md_files:
        if os.path.samefile(path, skill_md):
            continue
        rel = os.path.relpath(path, skill_root)
        if _documented(rel, sorted(refs), bare_names, skill_root):
            continue
        orphans.append({
            "type": "orphaned_file",
            "file": rel,
        })
    return orphans


HISTORICAL_DIRS = ("audit", "audit-core", "legacy", "evals", "plugin-sdk")


def _own_prefix(skill_root):
    return "skills/%s/" % os.path.basename(os.path.abspath(skill_root))


def _norm_path(p, skill_root=None):
    p = p.strip()
    prefix = _own_prefix(skill_root) if skill_root else "skills/"
    if p.startswith(prefix):
        p = p[len(prefix):]
    return p


def _documented(rel, refs, bare_names, skill_root=None):
    rel = rel.replace(os.sep, "/")
    if rel in refs:
        return True
    base = os.path.basename(rel)
    if base in bare_names:
        return True
    own = _own_prefix(skill_root) if skill_root else "skills/"
    for ref in refs:
        if "*" in ref or "?" in ref:
            pattern = own + ref if not ref.startswith(("core", "references", "plugins", "scripts")) else ref
            if _glob_match(pattern, rel) or _glob_match(ref, rel):
                return True
    return False


def _glob_match(pattern, rel):
    import fnmatch
    return fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel.replace(os.sep, "/"), pattern.replace(os.sep, "/"))


def _unicode_scan_targets(skill_root):
    """(roots, display_base): ecosystem layout scans every sibling skill
    directory under the shared skills/ parent; a standalone FinalCode copy
    (no sibling ``final`` package) scans only its own package."""
    pkg = os.path.abspath(skill_root)
    parent = os.path.dirname(pkg)
    # An ecosystem exists only when the package lives in an actual skills
    # root (a directory named "skills"). Otherwise an unrelated sibling tree
    # elsewhere on the machine (e.g. /tmp) would leak into the scan.
    siblings = [d for d in os.listdir(parent)
                if os.path.isdir(os.path.join(parent, d))
                and os.path.isfile(os.path.join(parent, d, "SKILL.md"))]
    ecosystem = os.path.basename(parent) == "skills" and len(siblings) > 1
    if ecosystem:
        roots = [
            os.path.join(parent, d)
            for d in sorted(os.listdir(parent))
            if os.path.isdir(os.path.join(parent, d))
        ]
        return roots, os.path.dirname(parent)
    return [pkg], parent


def check_unicode_hygiene(skill_root):
    roots, display_base = _unicode_scan_targets(skill_root)
    hits, scanned = [], 0
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git")]
            for fn in sorted(filenames):
                if os.path.splitext(fn)[1].lower() not in _UNICODE_TEXT_EXTS:
                    continue
                path = os.path.join(dirpath, fn)
                try:
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        lines = fh.read().splitlines()
                except OSError:
                    continue
                scanned += 1
                rel = os.path.relpath(path, display_base)
                for lineno, line in enumerate(lines, 1):
                    for ch, name in PROHIBITED_UNICODE.items():
                        n = line.count(ch)
                        if n:
                            hits.append({
                                "file": rel, "line": lineno,
                                "codepoint": "U+%04X" % ord(ch),
                                "name": name, "occurrences": n,
                            })
                    for ch, name in CONTEXTUAL_UNICODE.items():
                        bad = sum(1 for i, c in enumerate(line)
                                  if c == ch and not _joiner_legitimate(line, i, ch))
                        if bad:
                            hits.append({
                                "file": rel, "line": lineno,
                                "codepoint": "U+%04X" % ord(ch),
                                "name": name + " (isolated/contextual)",
                                "occurrences": bad,
                            })
    return hits, scanned


def check_frontmatter(skill_root):
    """SKILL.md frontmatter must be valid simple YAML (the skills CLI parses it).

    Catches the real defect where an unquoted colon-space in a description makes
    the whole skill unparseable and silently uninstallable.
    """
    issues = []
    skill_md = os.path.join(skill_root, "SKILL.md")
    try:
        lines = open(skill_md, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return []
    if not lines or lines[0].strip() != "---":
        return [{"type": "missing_frontmatter", "file": "SKILL.md"}]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return [{"type": "unterminated_frontmatter", "file": "SKILL.md"}]
    own = os.path.basename(os.path.abspath(skill_root))
    for lineno, line in enumerate(lines[1:end], start=2):
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            issues.append({"type": "invalid_frontmatter_line", "line": lineno, "content": line[:90]})
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'"
        if not quoted and ": " in value:
            issues.append({"type": "unquoted_colon", "line": lineno, "key": key, "content": line[:90]})
        if key == "name" and value.strip("\"'") != own:
            issues.append({"type": "name_mismatch", "line": lineno, "expected": own, "actual": value})
    return issues


def validate(skill_root):
    md_files = [p for p in all_md_files(skill_root)
                if not any(part in HISTORICAL_DIRS for part in Path(p).parts)]
    current_ver = current_version(skill_root)
    result = {
        "skill_root": os.path.abspath(skill_root),
        "current_version": current_ver,
        "md_file_count": len(md_files),
    }
    if current_ver is None:
        result["errors"] = ["SKILL.md has no parseable 'Version: X.Y.Z' line"]
        result["ok"] = False
        return result
    broken = check_broken_references(md_files, skill_root)
    outdated = check_outdated_versions(md_files, skill_root, current_ver)
    orphans = check_orphans(md_files, skill_root)
    frontmatter = check_frontmatter(skill_root)
    unicode_hits, unicode_scanned = check_unicode_hygiene(skill_root)
    result["broken_references"] = broken
    result["orphaned_files"] = orphans
    result["frontmatter_issues"] = frontmatter
    # Outdated version strings are warnings, not errors: a version inside a
    # behavioral note ("identical to v1.9.0 behavior") is legitimate, and the
    # script cannot tell that context from a stale declaration. Report every
    # hit; decide per item. They do not affect ok/exit code.
    result["outdated_version_warnings"] = outdated
    result["unicode_hygiene"] = {
        "scanned_files": unicode_scanned,
        "prohibited_characters": unicode_hits,
        "policy_codepoints": sorted(
            "U+%04X" % ord(c) for c in {**PROHIBITED_UNICODE, **CONTEXTUAL_UNICODE}),
        "context_sensitive_codepoints": sorted(
            "U+%04X" % ord(c) for c in CONTEXTUAL_UNICODE),
    }
    result["errors"] = {
        "broken_references": len(broken),
        "orphaned_files": len(orphans),
        "frontmatter": len(frontmatter),
        "unicode_hygiene": len(unicode_hits),
    }
    result["warnings"] = {"outdated_versions": len(outdated)}
    result["total_errors"] = len(broken) + len(orphans) + len(frontmatter) + len(unicode_hits)
    result["total_warnings"] = len(outdated)
    result["ok"] = result["total_errors"] == 0
    return result


def validate_ecosystem(skills_root):
    """Validate every skill package under a skills root; aggregate results."""
    skills_root = Path(skills_root)
    roots = sorted(p for p in skills_root.iterdir()
                   if p.is_dir() and (p / "SKILL.md").is_file())
    results = {}
    for root in roots:
        results[root.name] = validate(str(root))
    return {"skills_root": str(skills_root),
            "skills": results,
            "ok": all(r.get("ok") for r in results.values()),
            "total_errors": sum(r.get("total_errors", 0) for r in results.values()),
            "total_warnings": sum(r.get("total_warnings", 0) for r in results.values())}


def self_test():
    import tempfile, shutil
    tmp = tempfile.mkdtemp(prefix="finalcode_integrity_")
    try:
        os.makedirs(os.path.join(tmp, "core", "archive"))
        os.makedirs(os.path.join(tmp, "references"))
        good = os.path.join(tmp, "SKILL.md")
        # The skills CLI parses this frontmatter as YAML: quote colon-bearing values.
        open(good, "w", encoding="utf-8").write(
            "---\n"
            "name: " + os.path.basename(tmp) + "\n"
            "description: \"Fixture: valid frontmatter\"\n"
            "---\n"
            "# Test\n\nVersion: 5.2.0\n\n"
            "Use `core/decision-engine.md`, `references/*.md`, "
            "and `core/archive/old.md`.\n")
        open(os.path.join(tmp, "core", "decision-engine.md"), "w", encoding="utf-8").write(
            "# d\n\nSee `references/gates.md` and missing `core/ghost.md`.\n"
            "Placeholder `plugins/<name>/x.md` is conceptual.\n"
            "v5.2.0: current release.\n\n## Version History\n\nv1.0.0: first\n")
        open(os.path.join(tmp, "core", "archive", "old.md"), "w", encoding="utf-8").write(
            "archived doc; still v1.2.0 text\n")
        open(os.path.join(tmp, "references", "gates.md"), "w", encoding="utf-8").write(
            "# g\n\nThis is still v2.3.0 text.\n"
            "See the full Security Gate 2.0 checklist; audit against the full v2.0 list.\n"
            "Also see Security Gate v2.0 for details.\n"
            "1. engineering-review (Analysis) v1.0.0\n"
            "FinalCode v2.0 continues to describe current behavior.\n"
            "Default Certification (legacy) v4.3.0\n")
        open(os.path.join(tmp, "orphan.md"), "w", encoding="utf-8").write("orphan\n")
        r = validate(tmp)
        assert r["current_version"] == "5.2.0", r
        assert any(b["reference"] == "core/ghost.md" for b in r["broken_references"]), r["broken_references"]
        assert not any(b["reference"] == "core/decision-engine.md" for b in r["broken_references"])
        assert not any("<" in b["reference"] for b in r["broken_references"]), "placeholder skipped"
        w = r["outdated_version_warnings"]
        assert any(o["version"] == "v2.3.0" for o in w), w
        assert not any(o["version"] == "v1.0.0" for o in w), "history section excluded"
        assert not any("Security Gate 2.0 checklist" in o["snippet"] or "Security Gate v2.0" in o["snippet"]
                       for o in w), "Security Gate 2.0 references are the gate version, not FinalCode"
        assert any("FinalCode v2.0 continues" in o["snippet"] for o in w), \
            "genuine FinalCode v2.0 claim must still warn"
        assert not any("engineering-review" in o["snippet"] for o in w), "capability version tag is not a FinalCode claim"
        assert any("Default Certification (legacy) v4.3.0" in o["snippet"] for o in w), \
            "arbitrary parenthesized legacy declaration must still warn"
        assert not any("old.md" in o["file"] for o in w), "archive dir skipped"
        assert any(o["file"] == "orphan.md" for o in r["orphaned_files"]), r["orphaned_files"]
        assert not any(o["file"] == "core/decision-engine.md" for o in r["orphaned_files"]), "glob-referenced"
        # warnings alone must not fail the run
        assert r["total_errors"] >= 2 and r["total_warnings"] >= 1
        shutil.rmtree(tmp)
        tmp2 = tmp + "_clean"
        os.makedirs(tmp2)
        open(os.path.join(tmp2, "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: " + os.path.basename(tmp2) + "\n"
            "description: \"Clean fixture\"\n---\n"
            "# Test\n\nVersion: 5.2.0\n\nSee `a.md`.\n")
        open(os.path.join(tmp2, "a.md"), "w", encoding="utf-8").write(
            "ok; identical to v1.9.0 behavior — § → ✓ visible unicode\n"
            "persian joining: \u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645 "  # ZWNJ between Arabic letters: legitimate
            "emoji sequence: \U0001F468\u200d\U0001F469\n")  # ZWJ between emoji: legitimate
        r2 = validate(tmp2)
        assert r2["ok"] and r2["total_errors"] == 0, r2
        # Unicode hygiene: visible unicode passes; every prohibited code
        # point is detected, in ecosystem (sibling-scan) and standalone modes.
        assert r2["unicode_hygiene"]["prohibited_characters"] == [], r2["unicode_hygiene"]
        eco = os.path.join(tmp, "eco", "skills")
        for d in ("finalcode", "final"):
            os.makedirs(os.path.join(eco, d))
        open(os.path.join(eco, "finalcode", "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: finalcode\ndescription: \"Eco fixture\"\n---\n"
            "# T\n\nVersion: 5.2.0\n\nSee `b.md`.\n")
        open(os.path.join(eco, "finalcode", "b.md"), "w", encoding="utf-8").write("ok — §\n")
        bad_lines = "".join("bad%sx\n" % c for c in
                            ("\u00ad", "\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u202e"))
        open(os.path.join(eco, "final", "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: final\ndescription: \"Eco sibling\"\n---\n"
            "# F\n\n" + bad_lines)
        r3 = validate(os.path.join(eco, "finalcode"))
        found = {h["codepoint"] for h in r3["unicode_hygiene"]["prohibited_characters"]}
        assert {"U+00AD", "U+200B", "U+200C", "U+200D", "U+2060", "U+FEFF",
                "U+202E"} <= found, found
        assert not r3["ok"] and "final/SKILL.md" in str(r3["unicode_hygiene"]), r3["unicode_hygiene"]
        solo = os.path.join(tmp, "solo")
        os.makedirs(solo)
        open(os.path.join(solo, "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: solo\ndescription: \"Solo fixture\"\n---\n"
            "# T\n\nVersion: 5.2.0\n\nSee `b.md`.\n")
        open(os.path.join(solo, "b.md"), "w", encoding="utf-8").write("bad\u00adx\n")
        r4 = validate(solo)
        assert {h["codepoint"] for h in r4["unicode_hygiene"]["prohibited_characters"]} == {"U+00AD"}, r4["unicode_hygiene"]
        assert len(r2["outdated_version_warnings"]) == 1, r2  # warning, not error
        # Unquoted colon-space in a description makes the skill uninstallable.
        bad_fm = os.path.join(tmp, "badfm")
        os.makedirs(bad_fm)
        open(os.path.join(bad_fm, "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: badfm\ndescription: has a colon: right here\n---\n"
            "# B\n\nVersion: 5.2.0\n\nSee `x.md`.\n")
        open(os.path.join(bad_fm, "x.md"), "w", encoding="utf-8").write("x\n")
        r5 = validate(bad_fm)
        assert any(i["type"] == "unquoted_colon" for i in r5["frontmatter_issues"]), r5["frontmatter_issues"]
        assert not r5["ok"]
        shutil.rmtree(tmp2)
        # A Git worktree marks the repo root with a .git *file*, not a directory.
        wt = os.path.join(tmp2, "worktree")
        os.makedirs(os.path.join(wt, "skills", "final"))
        open(os.path.join(wt, ".git"), "w", encoding="utf-8").write("gitdir: /elsewhere\n")
        assert _repo_root(os.path.join(wt, "skills", "final")) == wt, "worktree .git file not recognized"
        print("validate_skill_integrity self-test OK")
    finally:
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)


def main(argv):
    if "--self-test" in argv:
        return self_test()
    args = [a for a in argv if not a.startswith("--")]
    if args:
        skill_root = args[0]
        if not os.path.isfile(os.path.join(skill_root, "SKILL.md")):
            print(json.dumps({"ok": False, "errors": ["no SKILL.md in " + skill_root]}, indent=2))
            return 2
        result = validate(skill_root)
    else:
        skills_root = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))))
        result = validate_ecosystem(skills_root)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
