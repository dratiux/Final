"""End-to-end read-only artifact-safety tests (stdlib only).

Exercises the real report_scaffold.py / artifact_policy.py CLIs against
temporary Git repositories and proves, by file inventory plus SHA-256, that
Inspect and Certify leave every repository byte-identical. Also verifies
second-repository boundaries, canonical artifact paths, bytecode hygiene,
rejection-before-write, and limitation reporting.

Usage:
    python test_artifact_policy.py --self-test
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAFFOLD = HERE.parent / "report_scaffold.py"
POLICY = HERE.parent / "artifact_policy.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def inventory(root):
    """Relative path -> sha256 for every regular file under root."""
    root = Path(root)
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            out[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def cache_inventory():
    cache = HERE.parent / "__pycache__"
    if not cache.exists():
        return {}
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(cache.glob("*.pyc"))}


def run_scaffold(*args):
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), *map(str, args)],
        capture_output=True, text=True, env=ENV,
    )


def self_test():
    cache_before = cache_inventory()
    with tempfile.TemporaryDirectory(prefix="finalcode_ro_test_") as tmp:
        base = Path(tmp)
        target = base / "audited-repo"
        target.mkdir()
        (target / ".git").mkdir()
        (target / "app.py").write_text("SECRET = 'dummy'\nprint('x')\n", encoding="utf-8")
        (target / "README.md").write_text("# demo\n", encoding="utf-8")
        (target / ".finalcode").mkdir()
        (target / ".finalcode" / "config.json").write_text('{"profile":"api"}\n', encoding="utf-8")
        second = base / "second-repo"
        second.mkdir()
        (second / ".git").mkdir()
        (second / "lib.py").write_text("y = 2\n", encoding="utf-8")

        before = inventory(target)
        second_before = inventory(second)
        external = base / "external-out" / "reports"

        for mode in ("inspect", "certify"):
            proc = run_scaffold("--repo", "demo", "--mode", mode,
                                "--out-dir", external, "--target-repo", target)
            assert proc.returncode == 0, (mode, proc.stdout, proc.stderr)
            assert inventory(target) == before, f"{mode} modified the audited repository"
            assert inventory(second) == second_before
        reports = sorted(external.glob("*.md"))
        assert len(reports) >= 2, "external reports were not created"
        assert any("FINALCODE CERTIFICATION REPORT" in p.read_text(encoding="utf-8")
                   for p in reports)

        # Repository-contained output is rejected before any write, in both modes.
        for dest in (target / ".finalcode" / "reports", second / "reports"):
            for mode in ("inspect", "certify"):
                proc = run_scaffold("--repo", "demo", "--mode", mode,
                                    "--out-dir", dest, "--target-repo", target)
                assert proc.returncode == 3, (mode, dest, proc.returncode, proc.stderr)
                assert "read-only" in proc.stderr.lower(), proc.stderr
        assert inventory(target) == before and inventory(second) == second_before

        # Write modes: external default permitted; any in-repo path needs authorization.
        for mode in ("repair", "refactor"):
            proc = run_scaffold("--repo", "demo", "--mode", mode,
                                "--out-dir", external, "--target-repo", target)
            assert proc.returncode == 0, (mode, proc.stderr)
            for dest in (target / ".finalcode" / "reports", second / "reports"):
                proc = run_scaffold("--repo", "demo", "--mode", mode,
                                    "--out-dir", dest, "--target-repo", target)
                assert proc.returncode == 3 and "authorization" in proc.stderr.lower(), proc.stderr
        assert inventory(target) == before and inventory(second) == second_before

        # Scoped authorization: each flag covers only its own repository class.
        proc = run_scaffold("--repo", "demo", "--mode", "repair",
                            "--out-dir", second / "reports",
                            "--target-repo", target, "--allow-in-target")
        assert proc.returncode == 3 and "authorization" in proc.stderr.lower(), proc.stderr
        proc = run_scaffold("--repo", "demo", "--mode", "repair",
                            "--out-dir", target / ".finalcode" / "reports",
                            "--target-repo", target, "--allow-in-repo")
        assert proc.returncode == 3 and "authorization" in proc.stderr.lower(), proc.stderr
        assert inventory(target) == before and inventory(second) == second_before

        # Library callers with an unknown target: repo paths still require
        # authorization; external paths remain permitted.
        def library_probe(out_path):
            return "\n".join([
                "import sys",
                "sys.path.insert(0, %r)" % str(HERE.parent),
                "import artifact_policy as a",
                "try:",
                "    a.resolve_output_dir(%r, None, 'repair')" % str(out_path),
                "    print('ALLOWED')",
                "except a.ArtifactPolicyError as e:",
                "    print('REJECTED', e)",
            ])

        proc = subprocess.run([sys.executable, "-c", library_probe(second / "reports")],
                              capture_output=True, text=True, env=ENV)
        assert proc.returncode == 0 and proc.stdout.startswith("REJECTED"), proc.stdout + proc.stderr
        proc = subprocess.run([sys.executable, "-c", library_probe(external)],
                              capture_output=True, text=True, env=ENV)
        assert proc.stdout.strip() == "ALLOWED", proc.stdout + proc.stderr

        # The read-only guard cannot be bypassed by --allow-in-target/--allow-in-repo.
        for mode in ("inspect", "certify"):
            for flag in ("--allow-in-target", "--allow-in-repo"):
                proc = run_scaffold("--repo", "demo", "--mode", mode,
                                    "--out-dir", target / ".finalcode" / "reports",
                                    "--target-repo", target, flag)
                assert proc.returncode == 3, (mode, flag, proc.returncode, proc.stderr)
        assert inventory(target) == before

        # Explicit authorization permits the named in-repo location in write modes only.
        proc = run_scaffold("--repo", "demo", "--mode", "repair",
                            "--out-dir", target / ".finalcode" / "reports",
                            "--target-repo", target, "--allow-in-target")
        assert proc.returncode == 0, proc.stderr
        proc = run_scaffold("--repo", "demo", "--mode", "repair",
                            "--out-dir", second / "reports",
                            "--target-repo", target, "--allow-in-repo")
        assert proc.returncode == 0, proc.stderr
        assert inventory(second) != second_before  # authorized second-repo write
        before = inventory(target)  # authorized in-repo write is now part of baseline

        # Unusable external location: limitation reported, no in-repo fallback.
        blocker = base / "blocker"
        blocker.write_text("not a directory", encoding="utf-8")
        proc = run_scaffold("--repo", "demo", "--mode", "inspect",
                            "--out-dir", blocker / "reports", "--target-repo", target)
        assert proc.returncode == 3, (proc.returncode, proc.stderr)
        assert "limitation" in proc.stderr.lower() and "unavailable" in proc.stderr.lower(), proc.stderr
        assert inventory(target) == before

        # Canonical artifact paths resolve via the policy CLI, under the output root.
        for name, filename in (("TREND", "TREND.md"), ("BASELINE", "BASELINE.md"),
                               ("CONTEXT_MEMORY", "CONTEXT_MEMORY.md"),
                               ("DECISION_TIMELINE", "DECISION_TIMELINE.md"),
                               ("PULL_REQUEST", "PULL_REQUEST.md"),
                               ("REPORT_JSON", "TIMESTAMP-inspect.json"),
                               ("REPORT_SARIF", "TIMESTAMP-inspect.sarif")):
            proc = subprocess.run([sys.executable, str(POLICY), "--artifact", name,
                                   "--out-dir", str(external), "--target-repo", str(target),
                                   "--mode", "inspect"],
                                  capture_output=True, text=True, env=ENV)
            assert proc.returncode == 0, (name, proc.stderr)
            assert proc.stdout.strip() == str(external.resolve() / filename), proc.stdout
        proc = subprocess.run([sys.executable, str(POLICY), "--artifact", "TREND",
                               "--out-dir", str(second / "reports"),
                               "--target-repo", str(target), "--mode", "inspect"],
                              capture_output=True, text=True, env=ENV)
        assert proc.returncode == 3 and "read-only" in proc.stderr.lower(), proc.stderr

        # The external default is never the CWD-relative .finalcode/reports,
        # and importing artifact_policy writes no bytecode into the skill tree.
        proc = subprocess.run(
            [sys.executable, "-c",
             "import sys, json; sys.path.insert(0, %r); "
             "import artifact_policy as a; print(json.dumps({'default': str(a.default_output_dir())}))" % str(HERE.parent)],
            capture_output=True, text=True, cwd=str(target), env=ENV,
        )
        assert proc.returncode == 0, proc.stderr
        default_path = json.loads(proc.stdout)["default"]
        assert not default_path.startswith(str(target)), default_path

    assert cache_inventory() == cache_before, "test execution created __pycache__ in the skill tree"
    print("test_artifact_policy self-test OK (read-only inventories, second-repo boundaries, canonical paths, authorization, limitation, bytecode)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_artifact_policy.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
