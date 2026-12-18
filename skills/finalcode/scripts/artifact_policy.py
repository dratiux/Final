"""Canonical artifact-output policy for FinalCode (stdlib only).

Single source of truth for where FinalCode writes persistent artifacts
(reports, TREND.md, BASELINE.md, memory files). The audited repository is
*never* an implicit output location, and neither is any other Git repository.

Contract
--------
* READ-ONLY modes (inspect, certify): the output directory must resolve
  OUTSIDE every Git repository (including the audited target). A repo-contained
  path is rejected before any directory is created or file is written. If no
  external output location is usable, the caller must report the limitation;
  there is no silent fallback into any repository.
* WRITE modes (repair, refactor): source-file writes require explicit
  authorization for the operation. Artifact output defaults to the external
  output root. Repository-contained output requires scoped authorization:
  --allow-in-target covers only the declared target repository and
  --allow-in-repo covers only a different Git repository; neither implies
  the other, and an unknown target is never presumed safe.
* ``artifact_path()`` resolves the deterministic relative path for every
  documented artifact from the same validated output root. Whether a given
  artifact is actually written by bundled tooling or by the agent is declared
  in references/artifact-policy.md; no technical enforcement is claimed for
  agent-generated artifacts.

Usage:
    python artifact_policy.py --self-test
    python artifact_policy.py --artifact TREND --out-dir DIR \
        [--target-repo DIR] [--mode inspect] [--allow-in-target] [--allow-in-repo]
"""
import sys

sys.dont_write_bytecode = True  # never leave __pycache__ in the skill source tree

import os
from pathlib import Path

READ_ONLY_MODES = frozenset({"inspect", "certify"})
WRITE_MODES = frozenset({"repair", "refactor"})
# v7 canonical runtime namespace. The legacy variable is read only as a
# one-major compatibility fallback so existing environments do not silently
# write to a different root; the canonical variable always wins.
ENV_OUTPUT_DIR = "FINAL_OUTPUT_DIR"
LEGACY_ENV_OUTPUT_DIR = "FINALCODE_OUTPUT_DIR"

# Canonical relative path for each documented artifact. Keys are also accepted
# as --artifact values. Placeholders are filled from mode/substitutions.
ARTIFACTS = {
    "REPORT": "{timestamp}-{mode}-certification.md",
    "REPORT_JSON": "{timestamp}-{mode}.json",
    "REPORT_SARIF": "{timestamp}-{mode}.sarif",
    "ENVELOPE": "{timestamp}-{mode}.envelope.json",
    "TREND": "TREND.md",
    "BASELINE": "BASELINE.md",
    "CONTEXT_MEMORY": "CONTEXT_MEMORY.md",
    "DECISION_TIMELINE": "DECISION_TIMELINE.md",
    "PULL_REQUEST": "PULL_REQUEST.md",
}
# Only the Markdown report scaffold is emitted by bundled tooling. All other
# entries are workflow instructions for agent-generated artifacts.
SCRIPT_ENFORCED = frozenset({"REPORT", "ENVELOPE"})


class ArtifactPolicyError(Exception):
    """Raised when a requested artifact path violates the canonical policy."""


def default_output_dir():
    """External default: $FINAL_OUTPUT_DIR, else ~/.final/reports.

    The legacy $FINALCODE_OUTPUT_DIR is honored only when the canonical
    variable is unset, and never changes the default root.
    """
    configured = os.environ.get(ENV_OUTPUT_DIR, "").strip()
    if not configured:
        configured = os.environ.get(LEGACY_ENV_OUTPUT_DIR, "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".final" / "reports"


def is_within(path, directory):
    """True when *path* is *directory* or a descendant of it (symlink-aware)."""
    try:
        Path(path).expanduser().resolve().relative_to(Path(directory).expanduser().resolve())
        return True
    except (ValueError, OSError):
        return False


def containing_repo(path):
    """Nearest ancestor of *path* containing a .git marker, or None."""
    current = Path(path).expanduser().resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():  # directory or worktree file
            return candidate
    return None


def artifact_filename(name):
    """Return the canonical relative template for an artifact key or filename."""
    for key, rel in ARTIFACTS.items():
        if name == key or name == rel:
            return rel
    raise ArtifactPolicyError(
        f"unknown artifact {name!r}; expected one of: {', '.join(sorted(ARTIFACTS))}"
    )


def resolve_output_dir(out_dir, target_repo=None, mode="inspect",
                       authorized_target=False, authorized_repo=False):
    """Resolve and validate an output directory. No filesystem writes.

    Authorization is scoped, never generic:

    * ``authorized_target`` permits writes only inside the declared target
      repository (canonical path equality with the containing repo, or a
      non-Git target directory). It never permits a different repository.
    * ``authorized_repo`` permits writes only inside a Git repository other
      than the declared target. It never implies target authorization.
    * Read-only modes reject every repository-contained path regardless.
    * When ``target_repo`` is unknown (``None``), the target cannot be
      presumed safe: repository-contained output still requires
      ``authorized_repo``; external output is permitted.
    """
    candidate = Path(out_dir).expanduser().resolve()
    normalized_mode = str(mode or "inspect").strip().lower()
    if normalized_mode not in READ_ONLY_MODES | WRITE_MODES:
        raise ArtifactPolicyError(f"unknown FinalCode mode: {mode!r}")
    repo = containing_repo(candidate)
    if target_repo is None:
        if repo is not None:
            if normalized_mode in READ_ONLY_MODES:
                raise ArtifactPolicyError(
                    f"read-only mode '{normalized_mode}' refuses to write artifacts inside "
                    f"the Git repository ({repo}); choose an external output directory "
                    f"(--out-dir / ${ENV_OUTPUT_DIR})"
                )
            if not authorized_repo:
                raise ArtifactPolicyError(
                    f"write mode '{normalized_mode}' requires explicit authorization "
                    f"(--allow-in-repo) to place artifacts inside the Git repository "
                    f"({repo}); an unknown target is never presumed safe"
                )
        return candidate
    target = Path(target_repo).expanduser().resolve()
    in_target = is_within(candidate, target)
    if normalized_mode in READ_ONLY_MODES:
        if in_target or repo is not None:
            where = "the audited repository" if in_target else f"the Git repository ({repo})"
            raise ArtifactPolicyError(
                f"read-only mode '{normalized_mode}' refuses to write artifacts inside "
                f"{where}; choose an external output directory (--out-dir / ${ENV_OUTPUT_DIR})"
            )
        return candidate
    if in_target and (repo is None or repo == target):
        if not authorized_target:
            raise ArtifactPolicyError(
                f"write mode '{normalized_mode}' requires explicit authorization "
                f"(--allow-in-target) to place artifacts inside the audited "
                f"repository ({target})"
            )
    elif repo is not None:
        # A repository other than the declared target (including a nested
        # repository inside it): target authorization never extends here.
        if not authorized_repo:
            raise ArtifactPolicyError(
                f"write mode '{normalized_mode}' requires explicit authorization "
                f"(--allow-in-repo) to place artifacts inside the Git repository "
                f"({repo}); --allow-in-target does not extend to other repositories"
            )
    return candidate


def prepare_output_dir(out_dir, target_repo=None, mode="inspect",
                       authorized_target=False, authorized_repo=False):
    """Validate, then create the output directory. Never falls back in-repo."""
    candidate = resolve_output_dir(out_dir, target_repo, mode,
                                   authorized_target=authorized_target,
                                   authorized_repo=authorized_repo)
    try:
        candidate.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ArtifactPolicyError(
            f"external artifact location is unavailable ({candidate}): {exc}. "
            "Read-only execution does not fall back to writing inside a repository; "
            "report this limitation to the caller instead."
        ) from exc
    return candidate


def artifact_path(output_root, artifact, target_repo=None, mode="inspect",
                  authorized_target=False, authorized_repo=False, substitutions=None):
    """Resolve a deterministic artifact path under the validated output root."""
    template = artifact_filename(artifact)
    root = prepare_output_dir(output_root, target_repo, mode,
                              authorized_target=authorized_target,
                              authorized_repo=authorized_repo)
    values = {"mode": str(mode).strip().lower(), "timestamp": "TIMESTAMP"}
    values.update(substitutions or {})
    return root / template.format(**values)


def self_test():
    import tempfile
    import shutil

    tmp = tempfile.mkdtemp(prefix="finalcode_artifact_policy_")
    try:
        target = Path(tmp) / "target-repo"
        target.mkdir()
        (target / ".git").mkdir()
        (target / "app.py").write_text("x = 1\n", encoding="utf-8")
        second = Path(tmp) / "second-repo"
        second.mkdir()
        (second / ".git").mkdir()
        (second / "b.py").write_text("b\n", encoding="utf-8")

        assert is_within(str(target) + "-other", target) is False
        assert is_within(target / "sub" / "deep", target) is True
        assert containing_repo(second / "sub" / "x.md") == second
        assert containing_repo(Path(tmp) / "plain" / "x.md") is None

        # Nested repository inside the target, and a .git *file* (worktree).
        nested = target / "nested"
        nested.mkdir()
        (nested / ".git").mkdir()
        wt = Path(tmp) / "worktree"
        wt.mkdir()
        (wt / ".git").write_text("gitdir: /elsewhere\n", encoding="utf-8")
        assert containing_repo(nested / "x.md") == nested
        assert containing_repo(wt / "src" / "x.md") == wt

        # Symlinks resolve canonically before the authorization decision.
        alias = Path(tmp) / "ext-alias"
        alias.symlink_to(target / ".finalcode" / "reports", target_is_directory=True)
        assert containing_repo(alias) == target
        try:
            resolve_output_dir(alias, target, "repair")
            raise AssertionError("symlinked in-target path must require authorization")
        except ArtifactPolicyError as exc:
            assert "authorization" in str(exc)
        assert resolve_output_dir(alias, target, "repair",
                                  authorized_target=True) == (target / ".finalcode" / "reports").resolve()
        try:
            resolve_output_dir(alias, target, "repair", authorized_repo=True)
            raise AssertionError("repo authorization must not cover the target via symlink")
        except ArtifactPolicyError:
            pass

        external = Path(tmp) / "external" / "reports"
        for mode in ("inspect", "certify"):
            assert resolve_output_dir(external, target, mode) == external.resolve()
            for bad in (target / ".finalcode" / "reports", second / "reports",
                        nested / "reports", wt / "reports"):
                for kwargs in ({}, {"authorized_target": True}, {"authorized_repo": True}):
                    try:
                        prepare_output_dir(bad, target, mode, **kwargs)
                        raise AssertionError(f"{mode} must reject {bad} {kwargs}")
                    except ArtifactPolicyError as exc:
                        assert "read-only" in str(exc)
            try:
                resolve_output_dir(second, None, mode)  # no target declared
                raise AssertionError("read-only import must still detect a repo")
            except ArtifactPolicyError:
                pass

        for mode in ("repair", "refactor"):
            for bad in (target / ".finalcode", second / "reports",
                        nested / "reports", wt / "reports"):
                try:
                    resolve_output_dir(bad, target, mode)
                    raise AssertionError(f"{mode} must reject {bad} without authorization")
                except ArtifactPolicyError as exc:
                    assert "authorization" in str(exc)
            assert resolve_output_dir(external, target, mode) == external.resolve()
            # Scoped authorization: each flag covers only its own repository class.
            assert resolve_output_dir(target / ".finalcode", target, mode,
                                      authorized_target=True) == (target / ".finalcode").resolve()
            assert resolve_output_dir(second, target, mode,
                                      authorized_repo=True) == second.resolve()
            assert resolve_output_dir(nested, target, mode,
                                      authorized_repo=True) == nested.resolve()
            assert resolve_output_dir(wt, target, mode,
                                      authorized_repo=True) == wt.resolve()
            for bad, kwargs in (
                    (second / "reports", {"authorized_target": True}),   # no cross-repo extension
                    (nested / "reports", {"authorized_target": True}),   # nested != target
                    (target / ".finalcode", {"authorized_repo": True})):  # repo auth != target auth
                try:
                    resolve_output_dir(bad, target, mode, **kwargs)
                    raise AssertionError(f"{mode} must reject {bad} with {kwargs}")
                except ArtifactPolicyError as exc:
                    assert "authorization" in str(exc)
            # Unknown target: repository-contained output is never presumed safe.
            try:
                resolve_output_dir(second / "reports", None, mode)
                raise AssertionError(f"{mode} unknown-target must reject a repo path")
            except ArtifactPolicyError as exc:
                assert "authorization" in str(exc)
            assert resolve_output_dir(second, None, mode,
                                      authorized_repo=True) == second.resolve()
            assert resolve_output_dir(external, None, mode) == external.resolve()

        blocker = Path(tmp) / "not-a-dir"
        blocker.write_text("x", encoding="utf-8")
        try:
            prepare_output_dir(blocker / "reports", target, "inspect")
            raise AssertionError("unavailable output location must be rejected")
        except ArtifactPolicyError as exc:
            assert "unavailable" in str(exc)
        assert not (target / ".finalcode").exists() and not (second / ".finalcode").exists()

        # Canonical artifact registry: deterministic names, under the output root.
        assert artifact_path(external, "TREND", target, "inspect") == external / "TREND.md"
        assert artifact_path(external, "BASELINE.md", target, "inspect") == external / "BASELINE.md"
        assert artifact_path(external, "PULL_REQUEST", target, "repair") == external / "PULL_REQUEST.md"
        rp = artifact_path(external, "REPORT", target, "inspect",
                           substitutions={"timestamp": "T1"})
        assert rp == external / "T1-inspect-certification.md"
        try:
            artifact_path(target / "reports", "TREND", target, "inspect")
            raise AssertionError("artifact must not be placed inside a repo")
        except ArtifactPolicyError:
            pass

        original = os.environ.get(ENV_OUTPUT_DIR)
        legacy = os.environ.get(LEGACY_ENV_OUTPUT_DIR)
        os.environ[ENV_OUTPUT_DIR] = str(external)
        try:
            assert default_output_dir() == external
            # Canonical wins over the legacy alias; legacy still works alone.
            os.environ[LEGACY_ENV_OUTPUT_DIR] = str(Path(tmp) / "legacy")
            assert default_output_dir() == external
            os.environ.pop(ENV_OUTPUT_DIR)
            assert default_output_dir() == Path(tmp) / "legacy"
            os.environ.pop(LEGACY_ENV_OUTPUT_DIR)
            assert default_output_dir() == Path.home() / ".final" / "reports"
        finally:
            if original is None:
                os.environ.pop(ENV_OUTPUT_DIR, None)
            else:
                os.environ[ENV_OUTPUT_DIR] = original
            if legacy is None:
                os.environ.pop(LEGACY_ENV_OUTPUT_DIR, None)
            else:
                os.environ[LEGACY_ENV_OUTPUT_DIR] = legacy
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("artifact_policy self-test OK (canonical paths, repo boundaries, containment, authorization, unavailable-output)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    if "--artifact" not in argv:
        print("usage: artifact_policy.py --self-test | --artifact NAME --out-dir DIR "
              "[--target-repo DIR] [--mode MODE] [--allow-in-target] [--allow-in-repo]")
        return 2
    try:
        name = argv[argv.index("--artifact") + 1]
        out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else default_output_dir()
        target = argv[argv.index("--target-repo") + 1] if "--target-repo" in argv else Path.cwd()
        mode = argv[argv.index("--mode") + 1] if "--mode" in argv else "inspect"
        print(artifact_path(out, name, target, mode,
                            authorized_target="--allow-in-target" in argv,
                            authorized_repo="--allow-in-repo" in argv))
    except (ArtifactPolicyError, IndexError, KeyError) as exc:
        print(f"limitation: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
