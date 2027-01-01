#!/usr/bin/env python3
"""Canonical product-version carriers for Final. Stdlib only.

Single source shared by the validator (``validate-version-sync.py``) and the
synchronizer (``sync_version.py``). ``version.json`` is the product-version
authority. Independent versions (plugin package, spec registry, contract and
schema versions) are intentionally not carriers.

Usage (library):
    from version_carriers import load_version, carriers, plan_sync, apply_sync
Exit codes are defined by the CLI entry points. Stdlib only.
"""
import json
import os
import re
import stat
import tempfile
from pathlib import Path

SEMVER = re.compile(r"\d+\.\d+\.\d+")
CHANGELOG_HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\]", re.MULTILINE)
SKILL_VERSION = re.compile(r"(?im)^(\s*Version:\s*)(\d+\.\d+\.\d+)(\s*)$")
PYPROJECT_VERSION = re.compile(
    r"(?ms)(^\[project\][^\[]*?^\s*version\s*=\s*\")(\d+\.\d+\.\d+)(\")"
)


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


def supported_tag(version):
    major, minor = version.split(".")[:2]
    return f"{major}.{minor}.x"


def carriers(root):
    """Return (version, [(label, value or None, ok)]) for every carrier."""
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
        match = SKILL_VERSION.search(skill.read_text(encoding="utf-8", errors="replace"))
        rows.append((f"{skill.relative_to(root)}", match.group(2) if match else None,
                     bool(match) and match.group(2) == version))

    release = root / "docs" / "releases" / f"v{version}.md"
    rows.append((f"docs/releases/v{version}.md", "present" if release.is_file() else None,
                 release.is_file()))

    security = root / "SECURITY.md"
    sec_text = security.read_text(encoding="utf-8", errors="replace") if security.is_file() else ""
    tag = supported_tag(version)
    sec_ok = re.search(rf"\|\s*{re.escape(tag)}\s*\|\s*Yes\s*\|", sec_text) is not None
    rows.append(("SECURITY.md supported line", tag if sec_ok else None, sec_ok))

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        py_match = PYPROJECT_VERSION.search(
            pyproject.read_text(encoding="utf-8", errors="replace"))
        rows.append(("pyproject.toml project.version",
                     py_match.group(2) if py_match else None,
                     bool(py_match) and py_match.group(2) == version))
    else:
        rows.append(("pyproject.toml project.version", None, False))
    return version, rows


def _atomic_write(path, text):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        if path.exists():
            os.fchmod(fd, stat.S_IMODE(path.stat().st_mode))
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _rotate_security(text, old_tag, new_tag):
    """Insert the new supported row and demote the previous one.

    A patch release keeps the same major.minor tag and changes nothing. The
    old row is never deleted: it becomes "Security fixes only".
    """
    if old_tag == new_tag:
        return text
    lines = text.splitlines(keepends=True)
    pattern = lambda tag: re.compile(rf"\|\s*{re.escape(tag)}\s*\|")
    old_rows = [index for index, line in enumerate(lines)
                if pattern(old_tag).match(line.strip())]
    if len(old_rows) > 1:
        raise ValueError(f"ambiguous SECURITY.md rows for {old_tag}")
    if any(pattern(new_tag).match(line.strip()) for line in lines):
        if old_rows and "Yes" in lines[old_rows[0]]:
            lines[old_rows[0]] = lines[old_rows[0]].replace("Yes", "Security fixes only", 1)
        return "".join(lines)
    if old_rows:
        index = old_rows[0]
        if "Yes" in lines[index]:
            lines[index] = lines[index].replace("Yes", "Security fixes only", 1)
    else:
        separator = next((index for index, line in enumerate(lines)
                          if re.match(r"\|\s*---", line.strip())), None)
        if separator is None:
            raise ValueError("SECURITY.md has no supported-version table")
        index = separator + 1
    lines.insert(index, f"| {new_tag} | Yes |\n")
    return "".join(lines)


def plan_sync(root, version):
    """Return [{'path','old','new','content'}] or [] when already synchronized.

    Refuses conflicting carrier values, malformed metadata and missing
    carriers rather than guessing.
    """
    root = Path(root)
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        raise ValueError(f"invalid target version {version!r}")
    old = load_version(root)
    current_version, rows = carriers(root)
    assert current_version == old
    if old == version:
        bad = [row for row in rows if not row[2]]
        if bad:
            raise ValueError("already at target but carriers disagree: "
                             + ", ".join(row[0] for row in bad))
        return []
    conflicts = []
    for label, value, _ in rows:
        if label.startswith(("version.json", "docs/releases/")):
            continue
        if label == "SECURITY.md supported line":
            if value not in (None, supported_tag(old), supported_tag(version)):
                conflicts.append((label, value))
        elif value not in (None, old, version):
            conflicts.append((label, value))
    if conflicts:
        raise ValueError(f"conflicting carrier values: {conflicts}")
    changes = []

    version_path = root / "version.json"
    data = json.loads(version_path.read_text(encoding="utf-8"))
    if data.get("version") != version:
        data["version"] = version
        changes.append({"path": str(version_path), "old": old, "new": version,
                        "content": json.dumps(data, indent=2) + "\n"})

    changelog = root / "CHANGELOG.md"
    if not changelog.is_file():
        raise ValueError("CHANGELOG.md is missing")
    text = changelog.read_text(encoding="utf-8")
    match = CHANGELOG_HEADING.search(text)
    if match is None:
        raise ValueError("CHANGELOG.md has no release heading")
    if match.group(1) != version:
        updated = text[:match.start()] + f"## [{version}]" + text[match.end():]
        changes.append({"path": str(changelog), "old": match.group(1), "new": version,
                        "content": updated})

    skills = sorted(root.glob("skills/*/SKILL.md"))
    if not skills:
        raise ValueError("no skills/*/SKILL.md carriers found")
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        match = SKILL_VERSION.search(text)
        if match is None:
            raise ValueError(f"{skill}: no Version line")
        if match.group(2) != version:
            updated = text[:match.start(2)] + version + text[match.end(2):]
            changes.append({"path": str(skill), "old": match.group(2), "new": version,
                            "content": updated})

    security = root / "SECURITY.md"
    if not security.is_file():
        raise ValueError("SECURITY.md is missing")
    text = security.read_text(encoding="utf-8")
    old_tag, new_tag = supported_tag(old), supported_tag(version)
    updated = _rotate_security(text, old_tag, new_tag)
    if updated != text:
        changes.append({"path": str(security), "old": old_tag, "new": new_tag,
                        "content": updated})

    pyproject = root / "pyproject.toml"
    if not pyproject.is_file():
        raise ValueError("pyproject.toml is missing")
    py_text = pyproject.read_text(encoding="utf-8")
    py_match = PYPROJECT_VERSION.search(py_text)
    if py_match is None:
        raise ValueError("pyproject.toml has no [project] version")
    if py_match.group(2) != version:
        updated = py_text[:py_match.start(2)] + version + py_text[py_match.end(2):]
        changes.append({"path": str(pyproject), "old": py_match.group(2), "new": version,
                        "content": updated})

    notes = root / "docs" / "releases" / f"v{version}.md"
    if not notes.is_file():
        raise ValueError(f"release notes for {version} are missing: {notes}")
    return changes


def _stage_write(path, text):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        if path.exists():
            os.fchmod(fd, stat.S_IMODE(path.stat().st_mode))
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return Path(tmp)


def apply_sync(root, version):
    """Stage every carrier, rename them together, and roll back on failure."""
    changes = plan_sync(root, version)
    if not changes:
        return []
    originals = {change["path"]: Path(change["path"]).read_text(encoding="utf-8")
                 for change in changes}
    staged = []
    try:
        for change in changes:
            staged.append((_stage_write(change["path"], change["content"]),
                           Path(change["path"])))
        for temporary, target in staged:
            os.replace(temporary, target)
    except BaseException:
        for temporary, _ in staged:
            try:
                temporary.unlink()
            except OSError:
                pass
        for path, text in originals.items():
            try:
                _atomic_write(path, text)
            except OSError:
                pass
        raise
    _, rows = carriers(root)
    bad = [row for row in rows if not row[2]]
    if bad:
        for path, text in originals.items():
            _atomic_write(path, text)
        raise ValueError("synchronization did not converge: "
                         + ", ".join(row[0] for row in bad))
    return changes
