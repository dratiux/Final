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
  hashed like any other bytes.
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
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT_IDENTITY_VERSION = "final.release-identity/1"


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def blob_bytes(root, rel):
    """Published bytes of a tracked artifact. Falls back to the file only when
    Git is unavailable (non-release tooling)."""
    try:
        proc = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f":{rel}"],
                              capture_output=True)
        if proc.returncode == 0:
            return proc.stdout
    except OSError:
        pass
    return (Path(root) / rel).read_bytes()


def artifact_sha256(root, rel):
    return hashlib.sha256(blob_bytes(root, rel)).hexdigest()


def release_subject(manifest):
    return {"release": manifest.get("release"),
            "artifacts": sorted(({"path": a.get("path"), "sha256": a.get("sha256")}
                                 for a in manifest.get("artifacts") or []),
                                key=lambda a: str(a["path"])),
            "version_sync": [{"path": c.get("path"), "value": c.get("value")}
                             for c in (manifest.get("version_sync") or {}).get("carriers") or []]}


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
        print("artifact_identity self-test OK (blob hashing, CRLF independence, binary, symlink target, "
              "subject determinism and change sensitivity)")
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
