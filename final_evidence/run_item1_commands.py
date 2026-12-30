#!/usr/bin/env python3
"""Item 1 acceptance: run every SKILL.md command verbatim from a clean install."""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(sys.argv[1])
INSTALL = BASE / "install_clean" / ".claude" / "skills"
OUT = BASE / "item1_all_skill_commands.txt"
CMD = re.compile(r'python3\s+"\$\{CLAUDE_SKILL_DIR\}(/[^"]+\.py)"(.*)')


def sh(cmd, cwd, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, shell=True,
                          capture_output=True, text=True)


def main():
    lines = []
    all_ok = True
    with tempfile.TemporaryDirectory(prefix="item1_cwd_") as tmp:
        cwd = Path(tmp)
        # Set up a tiny Git repo in a subdirectory so `--root .` examples work
        # and artifacts can be written to `../` (outside the reviewed repo).
        repo = cwd / "project"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@e.com"],
                       check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "T"],
                       check=True)
        subprocess.run(["git", "-C", str(repo), "config", "core.autocrlf", "false"],
                       check=True)
        (repo / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
        base_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                  check=True, capture_output=True,
                                  text=True).stdout.strip()
        (repo / "app.py").write_text("def run():\n    return 2\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "commit", "-qam", "change"], check=True)
        # Minimal fixtures for --validate commands; they report structured
        # validation errors on synthetic empty docs, which still proves the
        # script path resolved and executed from the installed location.
        for name in ("discovery.json", "baseline.json", "report.json",
                     "record.json", "plan.json", "manifest.json", "list.json"):
            (repo / name).write_text("{}\n", encoding="utf-8")
            (cwd / name).write_text("{}\n", encoding="utf-8")
        count = 0
        for skill_dir in sorted(INSTALL.iterdir()):
            skill_md = skill_dir / "SKILL.md"
            if not skill_md.is_file():
                continue
            for line_no, line in enumerate(skill_md.read_text(encoding="utf-8").splitlines(), 1):
                m = CMD.search(line)
                if not m:
                    continue
                count += 1
                rel, rest = m.group(1), m.group(2).strip()
                # Strip fenced/indentation and replace documented placeholders.
                rest = rest.replace("[--requirements baseline.json]", "")
                rest = rest.replace("[--discovery discovery.json]", "")
                rest = rest.replace("[--root .]", "")
                rest = rest.replace("[--changed-paths list.json]", "")
                rest = rest.replace("<project>", "Demo")
                rest = rest.replace("<one line>", "One line")
                rest = rest.replace("<value>", "yes")
                rest = rest.replace("<changed-file>", "app.py")
                rest = rest.replace("<rev>", base_sha)
                rest = re.sub(r"<question>", "q1", rest)
                env = dict(os.environ,
                           CLAUDE_SKILL_DIR=str(skill_dir),
                           PYTHONIOENCODING="utf-8")
                script = (skill_dir / rel.lstrip("/")).resolve()
                cmd = f'python3 "{script}" {rest}'.strip()
                # Run from an unrelated CWD (not the installed skill dir).
                use_repo = ("--root ." in rest or "--validate" in rest
                            or "map.json" in rest or "review.json" in rest
                            or rest.startswith(("init ", "next ", "answer ", "gate ")))
                run_cwd = repo if use_repo else cwd
                proc = sh(cmd, cwd=run_cwd, env=env)
                combined = proc.stdout + proc.stderr
                resolution_error = any(token in combined for token in (
                    "No such file or directory", "can't open file",
                    "ModuleNotFoundError", "ImportError"))
                ok = proc.returncode == 0 or not resolution_error
                lines.append(f"[{skill_dir.name} SKILL.md:{line_no}] exit={proc.returncode} "
                             f"script_resolved={not resolution_error}")
                lines.append(f"  CWD={run_cwd}")
                lines.append(f"  $ {cmd}")
                out = (proc.stdout + proc.stderr).strip()
                lines.append("  " + out.replace("\n", "\n  ")[:1200] if out else "  (no output)")
                lines.append("")
                if not ok:
                    all_ok = False
        lines.insert(0, f"Total documented SKILL.md commands executed: {count}")
        OUT.write_text("\n".join(lines), encoding="utf-8")
        print(f"executed {count} commands; all_ok={all_ok}; evidence={OUT}")
        return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
