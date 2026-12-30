#!/usr/bin/env python3
"""Post-install smoke test for skill-relative documented commands (stdlib only).

Skills installed via ``npx skills add dratiux/Final --agent claude-code -y``
land in a flat layout: ``<skills-root>/<skill-name>/scripts/...``. Documented
helper commands must resolve from ``${CLAUDE_SKILL_DIR}`` (the directory
containing that skill's ``SKILL.md``), never from the current working
directory.

This test:
  1. audits every ``SKILL.md`` and the skill-helper sections of ``docs/*.md``
     for CWD-relative script commands (fails on any ``python3 scripts/...``
     or ``python3 skills/...`` in a skill document);
  2. resolves every ``${CLAUDE_SKILL_DIR}/...py`` command against a flat
     installed skills root and asserts the script exists;
  3. optionally executes each documented ``--self-test`` command from an
     unrelated working directory with ``CLAUDE_SKILL_DIR`` set, proving the
     command works verbatim regardless of CWD.

Usage:
    python3 tests/install_smoke.py --skills-dir ~/.claude/skills [--execute]
    python3 tests/install_smoke.py --self-test
Exit codes: 0 ok, 1 missing/invalid documented command, 2 usage error.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

BASE = Path(__file__).resolve().parent.parent
SKILL_NAMES = (
    "final", "final-discovery", "final-requirements", "final-design",
    "final-architecture", "final-planning", "final-development",
    "final-verification", "final-delivery",
)
# Documents whose script commands must resolve from the installed skill dir.
SKILL_DOCS = tuple(BASE / "skills" / name / "SKILL.md" for name in SKILL_NAMES)
DOC_FILES = (
    "docs/code-review.md", "docs/semantic-map.md", "docs/verification.md",
    "docs/host-examples.md", "docs/installation/AI-INSTALLATION.md",
)
STAGE_HELPERS = ("discovery", "requirements_stage", "design_stage",
                 "architecture_stage", "planning_stage", "development_stage",
                 "verification_stage", "delivery_stage")
RELATIVE_CMD = re.compile(
    r"""python3\s+["']?(?:scripts/(?:%s)\.py|skills/final(?:-[a-z]+)?/scripts/[^"'\s]*\.py)"""
    % "|".join(STAGE_HELPERS))
SKILL_REF = re.compile(r"""python3\s+"\$\{CLAUDE_SKILL_DIR\}(/[^"]+\.py)" """.strip())
# Documentation files that describe a specific installed skill's helpers.
DOC_SKILLS = {
    "docs/code-review.md": "final",
    "docs/semantic-map.md": "final",
    "docs/host-examples.md": "final",
    "docs/verification.md": "final-verification",
    "docs/installation/AI-INSTALLATION.md": "final",
}


def documented_commands(docs):
    """Return (doc, line_no, skill, rel_path) for each skill-relative command.

    ``skill`` is the folder owning the document (or the skill the document
    describes), so a cross-skill reference like
    ``${CLAUDE_SKILL_DIR}/../final/scripts/engines/...`` in
    ``final-verification/SKILL.md`` resolves against ``final-verification``.
    """
    found = []
    for path, skill in docs:
        path = Path(path)
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for line_no, line in enumerate(text.splitlines(), 1):
            for match in SKILL_REF.finditer(line + " "):
                found.append((str(path), line_no, skill, match.group(1)))
    return found


def cwd_relative_violations(docs):
    """Skill-helper commands still anchored to the current working directory.

    Repository-maintenance commands (``scripts/install-hosts.py``,
    ``scripts/check-*.py``, ...) are excluded: they ship in the source
    checkout, not in an installed skill folder.
    """
    bad = []
    for path, _skill in docs:
        path = Path(path)
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for line_no, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            if RELATIVE_CMD.search(line):
                bad.append(f"{path}:{line_no}: {line.strip()}")
    return bad


def _default_docs():
    docs = [(path, path.parent.name) for path in SKILL_DOCS]
    docs.extend((BASE / rel, skill) for rel, skill in DOC_SKILLS.items())
    return docs


def check(skills_dir, docs=None, execute=False):
    docs = _default_docs() if docs is None else docs
    skills_dir = Path(skills_dir).resolve()
    errors = []
    violations = cwd_relative_violations(docs)
    for violation in violations:
        errors.append("CWD-relative command: " + violation)
    commands = documented_commands(docs)
    if not commands:
        errors.append("no ${CLAUDE_SKILL_DIR} commands found in the audited docs")
    seen = set()
    for origin, line_no, skill, rel in commands:
        candidate = (skills_dir / skill / rel.lstrip("/")).resolve()
        if skills_dir not in candidate.parents and candidate != skills_dir:
            errors.append(f"{origin}:{line_no}: path escapes skills dir: {rel}")
            continue
        if not candidate.is_file():
            errors.append(f"{origin}:{line_no}: missing installed script: "
                          f"{candidate}")
            continue
        key = (skill, str(candidate))
        if key in seen:
            continue
        seen.add(key)
        if execute and rel.endswith("--self-test"):
            pass  # handled on the exact command lines below
    if execute:
        cwd = Path(tempfile.mkdtemp(prefix="final_smoke_cwd_"))
        try:
            self_docs = [(p, p.parent.name) for p in SKILL_DOCS]
            for origin, line_no, skill, rel in documented_commands(self_docs):
                env = dict(os.environ, CLAUDE_SKILL_DIR=str(skills_dir / skill))
                script = (skills_dir / skill / rel.lstrip("/")).resolve()
                if not script.is_file():
                    continue
                candidate = f'python3 "${{CLAUDE_SKILL_DIR}}{rel}" --self-test'
                if candidate not in Path(origin).read_text(encoding="utf-8"):
                    continue
                # Resolve ${CLAUDE_SKILL_DIR} exactly as the host does, then
                # run the command verbatim from an unrelated CWD.
                cmd = ["python3", str(script), "--self-test"]
                proc = subprocess.run(cmd, cwd=cwd, env=env,
                                      capture_output=True, text=True)
                if proc.returncode != 0:
                    errors.append(f"{origin}:{line_no}: --self-test failed "
                                  f"from {cwd}: {proc.stdout.strip()} "
                                  f"{proc.stderr.strip()}")
        finally:
            shutil.rmtree(cwd, ignore_errors=True)
    return {"commands_checked": len(commands),
            "unique_scripts": len({(s, r) for _, _, s, r in commands}),
            "cwd_relative_violations": violations,
            "errors": errors}


def run_self_test():
    """Build a flat installed layout from the source tree and verify it."""
    with tempfile.TemporaryDirectory(prefix="final_install_smoke_") as tmp:
        root = Path(tmp)
        skills_dir = root / "skills"
        skills_dir.mkdir()
        for src in sorted((BASE / "skills").iterdir()):
            if src.is_dir() and (src / "SKILL.md").is_file():
                shutil.copytree(src, skills_dir / src.name)
        assert not (skills_dir / "final" / "skills").exists()
        result = check(skills_dir, execute=False)
        assert result["errors"] == [], result["errors"]
        assert result["cwd_relative_violations"] == []
        assert result["unique_scripts"] >= 9, result
        # Failing before: a CWD-relative command must be caught.
        fake = root / "SKILL.md"
        fake.write_text('python3 scripts/discovery.py --self-test\n',
                        encoding="utf-8")
        bad = check(skills_dir, docs=[(fake, "final")])
        assert bad["cwd_relative_violations"], "CWD-relative command slipped through"
        # Failing before: a missing installed script must be caught.
        fake.write_text('python3 "${CLAUDE_SKILL_DIR}/scripts/missing.py"\n',
                        encoding="utf-8")
        bad = check(skills_dir, docs=[(fake, "final")])
        assert any("missing installed script" in e for e in bad["errors"]), bad
    print("install_smoke self-test OK (flat install layout, skill-relative "
          "commands, CWD-relative and missing-script rejection)")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        run_self_test()
        return 0
    parser = argparse.ArgumentParser(prog="install_smoke.py")
    parser.add_argument("--skills-dir", required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    result = check(args.skills_dir, execute=args.execute)
    for error in result["errors"]:
        print("FAIL:", error)
    if result["errors"]:
        return 1
    print(f"install_smoke OK ({result['commands_checked']} documented commands, "
          f"{result['unique_scripts']} unique scripts, 0 CWD-relative)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
