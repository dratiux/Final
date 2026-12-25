#!/usr/bin/env python3
"""Canonical release artifact identity (final.release-identity/1). Stdlib only.

SINGLE AUTHORITATIVE IMPLEMENTATION. Every tool that hashes release artifacts
or computes the release subject imports this module. Never reimplement the
algorithm elsewhere.

Identity rules
--------------
* Artifacts: tracked files selected by the release manifest policy.
* Bytes: the Git blob content of the path --- the committed, published bytes
  --- never the checkout file. Line-ending conversion (``core.autocrlf``,
  ``.gitattributes`` smudge), operating system, filesystem and locale cannot
  change the identity.
* Paths: repository-relative POSIX form, sorted by Unicode code point.
* Text and binary files: raw bytes, identical treatment.
* Symlinks (Git mode 120000): the blob content is the link target, which is
  hashed like any other bytes. This is identity semantics for trusted paths;
  delivery artifact access (``confined_artifact_path``) refuses symlinks.
* Untrusted manifest paths are never used with ``blob_bytes``/``artifact_sha256``
  directly: use ``confined_artifact_bytes``/``confined_artifact_sha256``, which
  confine the path under the root and bound the read.
* File modes: NOT part of identity version 1 (documented limitation). Every
  shipped artifact is a regular file; a committed mode-only change does not
  change the subject, while an uncommitted one makes the tree dirty and is
  refused by the manifest builder.
* Release subject: canonical JSON ``{release, artifacts, version_sync}``
  (sorted keys, compact separators, UTF-8). Digest: SHA-256, displayed with
  the ``sha256:`` prefix.

Usage:
    python3 artifact_identity.py --self-test
"""
import hashlib
import json
import os
import stat as statmod
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT_IDENTITY_VERSION = "final.release-identity/1"

# Artifact paths in manifests are untrusted input. The cap bounds confined
# reads: the Git object size is checked before materializing the blob and
# filesystem reads are capped. Trusted-path identity (blob_bytes) is uncapped.
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024


class ArtifactPathError(ValueError):
    """An artifact path is not a confined, bounded regular file."""


class ArtifactMissing(ArtifactPathError):
    """The artifact does not exist under the declared root."""


class ArtifactTooLarge(ArtifactPathError):
    """The artifact exceeds the configured byte limit."""


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text):
    # Lone surrogates can survive json.loads; encode them deterministically
    # instead of raising. Valid Unicode is unchanged.
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def _display(rel):
    """Quote an untrusted path for an error message, bounded and escaped."""
    text = repr(rel) if isinstance(rel, str) else "<non-string>"
    return text if len(text) <= 200 else text[:197] + "..."


def confined_artifact_path(root, rel, *, max_bytes=MAX_ARTIFACT_BYTES):
    """Resolve ``rel`` under ``root`` as a bounded regular file.

    Artifact paths are untrusted manifest data. Policy:

    * absolute paths, drive/UNC anchors and any ``..`` segment are refused;
    * every path component is checked with ``lstat``: symlinks are refused
      entirely --- a Git symlink artifact has identity semantics (its target
      string is the blob), but it is not a valid delivery artifact;
    * the resolved target must remain inside the resolved root;
    * only regular files are accepted, capped at ``max_bytes``.

    Returns the resolved ``Path``. Raises ``ArtifactPathError`` subclasses with
    a message that never contains file contents or the absolute target.
    """
    return _confined_target(root, rel, max_bytes)[0]


def _confined_target(root, rel, max_bytes):
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        raise ArtifactPathError(f"artifact root is unavailable: {_display(str(root))}")
    return _resolved_regular_file(root_path, rel, _relative_parts(rel), max_bytes)


def _relative_parts(rel):
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        raise ArtifactPathError(f"invalid artifact path {_display(rel)}")
    rel_path = Path(rel)
    if rel_path.is_absolute() or rel_path.anchor or rel_path.drive:
        raise ArtifactPathError(
            f"artifact path must be repository-relative: {_display(rel)}")
    if any(part == ".." for part in rel_path.parts):
        raise ArtifactPathError(
            f"artifact path must not contain '..': {_display(rel)}")
    parts = tuple(part for part in rel_path.parts if part not in ("", "."))
    if not parts:
        raise ArtifactPathError(f"invalid artifact path {_display(rel)}")
    return parts


def confined_directory(root, rel):
    """Resolve ``rel`` under ``root`` as a real directory.

    Same policy as confined artifact paths: repository-relative only, no ``..``,
    no symlink component, resolved inside the root. Returns the resolved Path.
    """
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        raise ArtifactPathError(f"artifact root is unavailable: {_display(str(root))}")
    if rel == ".":
        return root_path
    current = root_path
    for part in _relative_parts(rel):
        current = current / part
        try:
            mode = os.lstat(current).st_mode
        except FileNotFoundError:
            raise ArtifactMissing(f"directory is missing: {_display(rel)}") from None
        except (OSError, ValueError):
            raise ArtifactPathError(
                f"directory path is unavailable: {_display(rel)}") from None
        if statmod.S_ISLNK(mode):
            raise ArtifactPathError(
                f"directory path must not traverse a symlink: {_display(rel)}")
    try:
        resolved = current.resolve(strict=True)
    except (OSError, ValueError):
        raise ArtifactPathError(
            f"directory path is unavailable: {_display(rel)}") from None
    try:
        resolved.relative_to(root_path)
    except ValueError:
        raise ArtifactPathError(
            f"directory path escapes the root: {_display(rel)}") from None
    if not resolved.is_dir():
        raise ArtifactPathError(f"not a directory: {_display(rel)}")
    return resolved


def _resolved_regular_file(root_path, rel, parts, max_bytes):
    current = root_path
    for part in parts:
        current = current / part
        try:
            mode = os.lstat(current).st_mode
        except FileNotFoundError:
            raise ArtifactMissing(f"artifact is missing: {_display(rel)}") from None
        except (OSError, ValueError):
            raise ArtifactPathError(
                f"artifact path is unavailable: {_display(rel)}") from None
        if statmod.S_ISLNK(mode):
            raise ArtifactPathError(
                f"artifact path must not traverse a symlink: {_display(rel)}")
    try:
        resolved = current.resolve(strict=True)
    except (OSError, ValueError):
        raise ArtifactPathError(
            f"artifact path is unavailable: {_display(rel)}") from None
    try:
        resolved.relative_to(root_path)
    except ValueError:
        raise ArtifactPathError(
            f"artifact path escapes the root: {_display(rel)}") from None
    try:
        info = resolved.stat()
    except (OSError, ValueError):
        raise ArtifactPathError(
            f"artifact path is unavailable: {_display(rel)}") from None
    if not statmod.S_ISREG(info.st_mode):
        raise ArtifactPathError(
            f"artifact is not a regular file: {_display(rel)}")
    if info.st_size > max_bytes:
        raise ArtifactTooLarge(
            f"artifact exceeds the {max_bytes}-byte limit: {_display(rel)}")
    return resolved, info


def _read_capped(path, rel, max_bytes, expected=None):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise ArtifactPathError(f"artifact is unreadable: {_display(rel)}") from None
    try:
        try:
            info = os.fstat(fd)
            if not statmod.S_ISREG(info.st_mode):
                raise ArtifactPathError(
                    f"artifact is not a regular file: {_display(rel)}")
            if expected is not None and (info.st_dev, info.st_ino) != (expected.st_dev,
                                                                      expected.st_ino):
                raise ArtifactPathError(
                    f"artifact changed while being read: {_display(rel)}")
            if info.st_size > max_bytes:
                raise ArtifactTooLarge(
                    f"artifact exceeds the {max_bytes}-byte limit: {_display(rel)}")
            with os.fdopen(fd, "rb") as handle:
                fd = -1
                data = handle.read(max_bytes + 1)
        except OSError:
            raise ArtifactPathError(f"artifact is unreadable: {_display(rel)}") from None
    finally:
        if fd >= 0:
            os.close(fd)
    if len(data) > max_bytes:
        raise ArtifactTooLarge(
            f"artifact exceeds the {max_bytes}-byte limit: {_display(rel)}")
    return data


_GIT_ENV_DENY = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_COMMON_DIR", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
    "GIT_PREFIX",
})
_GIT_TOPLEVEL = {}


def _git_env():
    """Environment without Git redirections: the declared root decides."""
    return {key: value for key, value in os.environ.items()
            if key not in _GIT_ENV_DENY and not key.startswith("GIT_CONFIG_")}


def _git_toplevel(root):
    """Resolved worktree top for ``root``, or None when Git does not answer."""
    key = str(Path(root).resolve())
    cached = _GIT_TOPLEVEL.get(key)
    if cached is not None:
        return cached
    try:
        proc = subprocess.run(["git", "-C", key, "rev-parse", "--show-toplevel"],
                              capture_output=True, env=_git_env())
        top = os.fsdecode(proc.stdout).strip()
        resolved = Path(top).resolve() if proc.returncode == 0 and top else None
    except (OSError, UnicodeError):
        resolved = None
    if resolved is not None:
        if len(_GIT_TOPLEVEL) > 32:
            _GIT_TOPLEVEL.clear()
        _GIT_TOPLEVEL[key] = resolved
    return resolved


def _git_blob(root, rel, max_bytes=None):
    """Committed/index bytes for ``rel``, or None when Git cannot provide them.

    ``:rel`` is Git revision syntax, so the Git path is used only when ``root``
    is the worktree top and ``rel`` contains no ``:``. A colon-containing name
    is therefore hashed from the confined checkout bytes rather than the Git
    blob; such names are rare and this avoids every revision-syntax ambiguity.
    With ``max_bytes``, the object size is queried and refused before the blob
    is materialized.
    """
    if ":" in rel or _git_toplevel(root) != Path(root).resolve():
        return None
    if max_bytes is not None:
        try:
            size_proc = subprocess.run(
                ["git", "-C", str(root), "cat-file", "-s", f":{rel}"],
                capture_output=True, env=_git_env())
        except OSError:
            return None
        if size_proc.returncode != 0:
            return None
        try:
            size = int(size_proc.stdout.strip())
        except ValueError:
            return None
        if size > max_bytes:
            raise ArtifactTooLarge(
                f"artifact exceeds the {max_bytes}-byte limit: {_display(rel)}")
    try:
        proc = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f":{rel}"],
                              capture_output=True, env=_git_env())
    except OSError:
        return None
    return proc.stdout if proc.returncode == 0 else None


def blob_bytes(root, rel):
    """Published bytes of a tracked artifact. Falls back to the file only when
    Git is unavailable (non-release tooling).

    Trusted paths only: ``rel`` is not confined here. Untrusted manifest paths
    must use ``confined_artifact_bytes``/``confined_artifact_sha256``.
    """
    data = _git_blob(root, rel)
    if data is not None:
        return data
    return (Path(root) / rel).read_bytes()


def confined_artifact_bytes(root, rel, *, max_bytes=MAX_ARTIFACT_BYTES):
    """Bytes of an artifact whose path is untrusted, confined under ``root``."""
    target, info = _confined_target(root, rel, max_bytes)
    data = _git_blob(root, rel, max_bytes)
    if data is None:
        return _read_capped(target, rel, max_bytes, expected=info)
    if len(data) > max_bytes:
        raise ArtifactTooLarge(
            f"artifact exceeds the {max_bytes}-byte limit: {_display(rel)}")
    return data


def artifact_sha256(root, rel):
    return hashlib.sha256(blob_bytes(root, rel)).hexdigest()


def confined_artifact_sha256(root, rel, *, max_bytes=MAX_ARTIFACT_BYTES):
    """SHA-256 of an artifact after confining its untrusted path under ``root``."""
    return hashlib.sha256(
        confined_artifact_bytes(root, rel, max_bytes=max_bytes)).hexdigest()


def confined_filesystem_bytes(root, rel, *, max_bytes=MAX_ARTIFACT_BYTES):
    """Confined working-tree bytes for ``rel``; never Git index substitution."""
    target, info = _confined_target(root, rel, max_bytes)
    return _read_capped(target, rel, max_bytes, expected=info)


def confined_filesystem_sha256(root, rel, *, max_bytes=MAX_ARTIFACT_BYTES):
    """SHA-256 of confined working-tree bytes for ``rel``."""
    return hashlib.sha256(
        confined_filesystem_bytes(root, rel, max_bytes=max_bytes)).hexdigest()


def release_subject(manifest):
    manifest = manifest if isinstance(manifest, dict) else {}
    sync = manifest.get("version_sync")
    carriers = sync.get("carriers") if isinstance(sync, dict) else None
    carriers = carriers if isinstance(carriers, list) else []
    artifacts = manifest.get("artifacts")
    artifacts = artifacts if isinstance(artifacts, list) else []
    return {"release": manifest.get("release"),
            "artifacts": sorted(({"path": a.get("path"), "sha256": a.get("sha256")}
                                 for a in artifacts
                                 if isinstance(a, dict)),
                                key=lambda a: str(a["path"])),
            "version_sync": [{"path": c.get("path"), "value": c.get("value")}
                             for c in carriers if isinstance(c, dict)]}


def release_subject_sha(manifest):
    return sha256_text(canonical_json(release_subject(manifest)))


def release_subject_digest(manifest):
    return "sha256:" + release_subject_sha(manifest)


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="final_identity_"))
    try:
        def git(*args):
            subprocess.run(["git", "-C", str(tmp)] + list(args), check=True, capture_output=True)

        git("init", "-q")
        git("config", "user.email", "t@example.com")
        git("config", "user.name", "T")
        (tmp / ".gitattributes").write_text("* text=auto\n", encoding="utf-8")
        (tmp / "docs").mkdir()
        (tmp / "docs" / "a.md").write_bytes(b"line one\nline two\n")
        (tmp / "bin.py").write_bytes(b"print(1)\n")
        (tmp / "blob.bin").write_bytes(bytes(range(256)))
        git("add", ".")
        git("commit", "-q", "-m", "base")

        expected = hashlib.sha256(b"line one\nline two\n").hexdigest()
        assert artifact_sha256(tmp, "docs/a.md") == expected
        # CRLF checkout cannot change the identity.
        (tmp / "docs" / "a.md").write_bytes(b"line one\r\nline two\r\n")
        assert artifact_sha256(tmp, "docs/a.md") == expected
        # Binary content is hashed byte-for-byte.
        assert artifact_sha256(tmp, "blob.bin") == hashlib.sha256(bytes(range(256))).hexdigest()

        # Symlink: identity is the target bytes (Git mode 120000).
        try:
            (tmp / "link").symlink_to("bin.py")
            git("add", "link")
            git("commit", "-q", "-m", "link")
            assert artifact_sha256(tmp, "link") == hashlib.sha256(b"bin.py").hexdigest()
            (tmp / "link").unlink()
            (tmp / "link").symlink_to("docs/a.md")
            # Identity is the published (index) content: retargeting must be staged.
            assert artifact_sha256(tmp, "link") == hashlib.sha256(b"bin.py").hexdigest()
            git("add", "link")
            assert artifact_sha256(tmp, "link") == hashlib.sha256(b"docs/a.md").hexdigest()
        except (OSError, subprocess.CalledProcessError):
            pass  # platform without symlink support: documented "if supported"

        # Path confinement for untrusted manifest paths (delivery/release).
        outside = Path(tempfile.mkdtemp(prefix="final_outside_"))
        try:
            sentinel = "SENTINEL-OUTSIDE-CONTENT"
            (outside / "sentinel.txt").write_text(sentinel, encoding="utf-8")
            assert confined_artifact_sha256(tmp, "docs/a.md") == expected
            for bad in (str(outside / "sentinel.txt"),
                        f"../{outside.name}/sentinel.txt",
                        f"docs/../../{outside.name}/sentinel.txt"):
                try:
                    confined_artifact_path(tmp, bad)
                    raise AssertionError(f"escaped path accepted: {bad}")
                except ArtifactPathError as exc:
                    assert sentinel not in str(exc), "error disclosed file contents"
            try:
                (tmp / "conf-link-out").symlink_to(outside / "sentinel.txt")
                (tmp / "conf-link-in").symlink_to(tmp / "docs" / "a.md")
                for bad in ("conf-link-out", "conf-link-in"):
                    try:
                        confined_artifact_path(tmp, bad)
                        raise AssertionError(f"symlink accepted: {bad}")
                    except ArtifactPathError:
                        pass
            except OSError:
                pass  # platform without symlink support
            try:
                confined_artifact_path(tmp, "absent.txt")
                raise AssertionError("missing path accepted")
            except ArtifactMissing:
                pass
            try:
                confined_artifact_path(tmp, "docs")
                raise AssertionError("directory accepted")
            except ArtifactPathError:
                pass
            assert confined_directory(tmp, "docs") == (tmp / "docs").resolve()
            try:
                confined_directory(tmp, "docs/a.md")
                raise AssertionError("regular file accepted as a directory")
            except ArtifactPathError:
                pass
            try:
                (outside / "dir").mkdir()
                (tmp / "link-dir").symlink_to(outside / "dir")
                confined_directory(tmp, "link-dir")
                raise AssertionError("symlinked directory accepted")
            except (ArtifactPathError, OSError):
                pass
            (tmp / "big.bin").write_bytes(b"x" * 64)
            try:
                confined_artifact_path(tmp, "big.bin", max_bytes=16)
                raise AssertionError("oversized artifact accepted")
            except ArtifactTooLarge:
                pass
            # The Git object size is refused before materializing the blob: the
            # working file is small but the index blob is not.
            (tmp / "blob.bin").write_bytes(b"small")
            try:
                confined_artifact_sha256(tmp, "blob.bin", max_bytes=16)
                raise AssertionError("oversized Git blob accepted")
            except ArtifactTooLarge:
                pass
            (tmp / "post.bin").write_bytes(b"y" * 64)
            try:
                _read_capped(tmp / "post.bin", "post.bin", 16)
                raise AssertionError("post-read cap not enforced")
            except ArtifactTooLarge:
                pass
            # Force the post-read branch: fstat reports a small file, the read
            # returns more than the cap.
            import types
            real_fstat = os.fstat
            os.fstat = lambda _fd: types.SimpleNamespace(
                st_mode=statmod.S_IFREG, st_size=1, st_dev=0, st_ino=0)
            try:
                try:
                    _read_capped(tmp / "post.bin", "post.bin", 16)
                    raise AssertionError("post-read cap not enforced")
                except ArtifactTooLarge:
                    pass
            finally:
                os.fstat = real_fstat
            # A subdirectory root is not the worktree top: read the confined
            # file, never the top-level index under the same relative name.
            sub = tmp / "docs"
            sub_expected = hashlib.sha256((sub / "a.md").read_bytes()).hexdigest()
            assert confined_artifact_sha256(sub, "a.md") == sub_expected
            # A colon-containing filename is never parsed as :<n>:<path>.
            try:
                (tmp / "0:a.md").write_text("colon file", encoding="utf-8")
                colon_expected = hashlib.sha256(b"colon file").hexdigest()
                assert confined_artifact_sha256(tmp, "0:a.md") == colon_expected
            except OSError:
                pass  # platform where ':' is not a valid filename character
            try:
                confined_artifact_path(tmp, "\ud800")
                raise AssertionError("surrogate path accepted")
            except ArtifactPathError:
                pass
            try:
                confined_artifact_path(tmp / "absent-root", "x")
                raise AssertionError("missing root accepted")
            except ArtifactPathError as exc:
                assert "root is unavailable" in str(exc)
            try:
                _read_capped(tmp / "post.bin", "post.bin", 1 << 20,
                             expected=(tmp / "big.bin").stat())
                raise AssertionError("changed artifact accepted")
            except ArtifactPathError:
                pass
            # Git redirections in the environment cannot change the root.
            other = Path(tempfile.mkdtemp(prefix="final_other_git_"))
            try:
                subprocess.run(["git", "-C", str(other), "init", "-q"], check=True)
                (other / "docs").mkdir()
                (other / "docs" / "a.md").write_text("other repo\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(other), "add", "."], check=True)
                subprocess.run(["git", "-C", str(other), "-c", "user.email=t@example.com",
                                "-c", "user.name=T", "commit", "-qm", "other"], check=True)
                saved = dict(os.environ)
                _GIT_TOPLEVEL.clear()
                os.environ["GIT_DIR"] = str(other / ".git")
                try:
                    assert confined_artifact_sha256(tmp, "docs/a.md") == expected
                finally:
                    os.environ.clear()
                    os.environ.update(saved)
            finally:
                shutil.rmtree(other, ignore_errors=True)
            if getattr(os, "geteuid", lambda: -1)() != 0:
                locked = tmp / "locked.txt"
                locked.write_text("locked", encoding="utf-8")
                os.chmod(locked, 0)
                try:
                    try:
                        confined_artifact_bytes(tmp, "locked.txt")
                        raise AssertionError("unreadable artifact accepted")
                    except ArtifactPathError:
                        pass
                finally:
                    os.chmod(locked, 0o600)
        finally:
            shutil.rmtree(outside, ignore_errors=True)

        # Subject determinism: order-independent, independent of extra fields.
        m1 = {"release": {"product": "Final", "version": "7.0.1", "tag": "v7.0.1"},
              "artifacts": [{"path": "b", "sha256": "2" * 64}, {"path": "a", "sha256": "1" * 64}],
              "version_sync": {"carriers": [{"path": "version.json", "value": "7.0.1"}]}}
        m2 = {"release": {"version": "7.0.1", "tag": "v7.0.1", "product": "Final"},
              "artifacts": [{"path": "a", "sha256": "1" * 64}, {"path": "b", "sha256": "2" * 64}],
              "version_sync": {"carriers": [{"path": "version.json", "value": "7.0.1"}]},
              "checklist": ["ignored"]}
        assert release_subject_digest(m1) == release_subject_digest(m2)
        # A content change changes the subject.
        m3 = json.loads(json.dumps(m1))
        m3["artifacts"][0]["sha256"] = "3" * 64
        assert release_subject_digest(m1) != release_subject_digest(m3)
        # Malformed entries are dropped deterministically; manifest_errors
        # still rejects the malformed manifest itself.
        malformed = {"release": [],
                     "artifacts": ["x", {"path": "a", "sha256": "1" * 64}],
                     "version_sync": {"carriers": ["y", {"path": "v", "value": "1"}]}}
        subject = release_subject(malformed)
        assert subject["release"] == []
        assert subject["artifacts"] == [{"path": "a", "sha256": "1" * 64}]
        assert subject["version_sync"] == [{"path": "v", "value": "1"}]
        non_iterable = release_subject({"artifacts": 5, "version_sync": {"carriers": 5}})
        assert non_iterable["artifacts"] == [] and non_iterable["version_sync"] == []
        assert release_subject("not-a-dict") == {"release": None, "artifacts": [],
                                                 "version_sync": []}
        # Lone surrogates from JSON are encoded deterministically, never raised.
        assert isinstance(release_subject_digest({"release": {"version": "\ud800"}}), str)
        assert sha256_text("\ud800") == sha256_text("\ud800")
        print("artifact_identity self-test OK (blob hashing, CRLF independence, binary, symlink target, "
              "path confinement, subject determinism, malformed-entry tolerance and change sensitivity)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
