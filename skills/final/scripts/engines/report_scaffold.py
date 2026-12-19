"""Report scaffolder — creates a timestamped certification report skeleton.

Section list is parsed from `references/report-format.md` (single source of
truth); the embedded list below is only a fallback when that file is missing.
Never overwrites an existing report — a counter suffix is added on collision.

Output location follows the canonical artifact policy in `artifact_policy.py`:
the audited repository is never an implicit output location, and read-only
modes (inspect/certify) reject any path contained in it. If the external
location is unusable, the failure is reported instead of falling back into
the audited repository.

Usage:
    python report_scaffold.py --repo my-app --mode inspect \
        [--out-dir DIR] [--target-repo DIR] [--allow-in-target] [--allow-in-repo] \
        [--verdict "READY TO SHIP"]

Compatibility: --out-dir still selects the output directory, but its default
changed from the CWD-relative `.finalcode/reports` to the external canonical
default ($FINAL_OUTPUT_DIR or ~/.final/reports; the legacy
$FINALCODE_OUTPUT_DIR is honored only as a one-major fallback). Callers that
relied on the old default must pass --out-dir explicitly.
"""
import argparse
import datetime
import re
import sys

sys.dont_write_bytecode = True  # keep imports from leaving __pycache__ in the skill tree

from pathlib import Path

from artifact_policy import (
    ArtifactPolicyError,
    default_output_dir,
    prepare_output_dir,
)

HERE = Path(__file__).resolve().parent
FORMAT_DOC = HERE.parents[1] / "references" / "report-format.md"
MODE_SPECIFIC = {"Fixes Applied": "Repair", "Refactors Applied": "Refactor",
                 "Intelligent Repair Stop": "Repair"}

# Fallback only — canonical list lives in references/report-format.md.
FALLBACK_SECTIONS = ["Executive Dashboard", "Audit Metadata",
                     "Repository Metadata", "Findings", "Repository Health Score",
                     "Certification"]


def load_sections(path=FORMAT_DOC):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return list(FALLBACK_SECTIONS)
    registry = text.split("Report Engine Section Registry", 1)[-1]
    sections = [re.sub(r"\s*\(.*\)$", "", m.group(1).strip())
                 for m in re.finditer(r"(?m)^\d+\.\s+(.+)$", registry)]
    return sections or list(FALLBACK_SECTIONS)


def scaffold(repo, mode, verdict="", out_dir=None, sections=None,
             target_repo=None, authorized_target=False, authorized_repo=False):
    """Write a report skeleton under the policy-validated output directory.

    ``target_repo`` enables containment enforcement; pass the audited
    repository root. ``authorized_target`` permits artifact writes only inside
    that repository; ``authorized_repo`` permits writes only inside a
    different Git repository. Neither flag is needed for external output, and
    neither affects read-only modes.
    """
    sections = sections or load_sections()
    base = Path(out_dir) if out_dir is not None else default_output_dir()
    base = prepare_output_dir(base, target_repo=target_repo, mode=mode,
                              authorized_target=authorized_target,
                              authorized_repo=authorized_repo)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = base / f"{stamp}-certification.md"
    n = 1
    while path.exists():  # never overwrite existing reports
        n += 1
        path = base / f"{stamp}-certification-{n}.md"
    lines = ["FINALCODE CERTIFICATION REPORT", "",
             f"Repository: {repo} | Mode: {mode} | Date: {stamp}"]
    if verdict:
        lines.append(f"Verdict: {verdict}")
    lines.append("")
    for s in sections:
        tag = f" ({MODE_SPECIFIC[s]} Mode only — omit if N/A)" if s in MODE_SPECIFIC else ""
        lines += [f"## {s}{tag}", "", "<!-- TODO -->", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / ".finalcode" / "reports"
        target = Path(tmp) / "target-repo"
        target.mkdir()
        p1 = scaffold("demo", "inspect", out_dir=out, sections=["A", "B"],
                      target_repo=target)
        p2 = scaffold("demo", "inspect", out_dir=out, sections=["A", "B"],
                      target_repo=target)
        text = p1.read_text(encoding="utf-8")
        assert "FINALCODE CERTIFICATION REPORT" in text and p1 != p2
        assert (p1.exists() and p2.exists())
        assert not (target / ".finalcode").exists()
        try:
            scaffold("demo", "inspect", out_dir=target / ".finalcode",
                     sections=["A"], target_repo=target)
            raise AssertionError("inspect must reject an in-repo output directory")
        except ArtifactPolicyError:
            pass
    assert "Fixes Applied" in load_sections()  # parses the real registry
    print("report_scaffold self-test OK")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=False, default="")
    ap.add_argument("--mode", default="inspect")
    ap.add_argument("--verdict", default="")
    ap.add_argument("--out-dir", default=None,
                    help="external artifact directory (default: $FINAL_OUTPUT_DIR or ~/.final/reports)")
    ap.add_argument("--target-repo", default=None,
                    help="audited repository root, used for read-only containment enforcement (default: CWD)")
    ap.add_argument("--allow-in-target", action="store_true",
                    help="authorize artifact writes inside the declared target repository only (write modes only; never authorizes a different repository)")
    ap.add_argument("--allow-in-repo", action="store_true",
                    help="authorize artifact writes inside a Git repository other than the target (write modes only; never authorizes the target)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.repo:
        ap.error("--repo is required")
    try:
        print(scaffold(args.repo, args.mode, args.verdict,
                       Path(args.out_dir) if args.out_dir else default_output_dir(),
                       target_repo=args.target_repo or Path.cwd(),
                       authorized_target=args.allow_in_target,
                       authorized_repo=args.allow_in_repo))
    except ArtifactPolicyError as exc:
        print(f"limitation: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
