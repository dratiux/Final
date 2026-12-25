#!/usr/bin/env python3
"""Delivery stage deterministic helper (final.delivery). Stdlib only.

Structurally validates a final.delivery-manifest/1: release identity,
artifact hashes (confined under --root), version-sync fields, rollback fields,
checklist and blockers. It never authenticates anything; the owner's release
decision is the owner's, stated in the conversation. --execute always
refuses deployment.

Usage:
    python3 delivery_stage.py --validate manifest.json [--root .]
    python3 delivery_stage.py --execute
    python3 delivery_stage.py --self-test
Exit codes: 0 valid - 2 invalid input/manifest - 3 execution refused.
"""
import argparse
import importlib.util
import hashlib
import json
import re
import sys

sys.dont_write_bytecode = True

from pathlib import Path

ARTIFACT = "final.delivery-manifest/1"
SCHEMA_VERSION = 1
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
ARTIFACT_KINDS = ("skill", "spec", "doc", "plugin", "host", "script")
CHECK_RESULTS = ("pass", "fail", "not-evaluated")
REQUIRED_CHECKS = ("DL-C1", "DL-C2", "DL-C3", "DL-C4", "DL-C5", "DL-C6")


_ENGINES = Path(__file__).resolve().parents[2] / "final" / "scripts" / "engines"
_IDENTITY_PATH = _ENGINES / "artifact_identity.py"


def _load_artifact_identity():
    """Load the sibling final skill's identity engine from its exact file.

    A fixed file location avoids ``sys.path`` search-order ambiguity (an
    injected PYTHONPATH entry or a same-named module cannot win) and makes the
    cross-skill dependency explicit instead of implicit.
    """
    if not _IDENTITY_PATH.is_file():
        raise SystemExit("final-delivery requires the sibling 'final' skill: "
                         f"missing {_IDENTITY_PATH}")
    spec = importlib.util.spec_from_file_location(
        "final_artifact_identity", _IDENTITY_PATH)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {_IDENTITY_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    required = ("MAX_ARTIFACT_BYTES", "ArtifactMissing", "ArtifactPathError",
                "ArtifactTooLarge", "confined_artifact_bytes",
                "confined_artifact_sha256")
    absent = [name for name in required if not hasattr(module, name)]
    if absent:
        raise SystemExit("incompatible sibling artifact_identity: missing "
                         + ", ".join(absent))
    return module


_identity = None


def _identity_api():
    """Lazy access to the sibling engine (keeps --help/--execute independent)."""
    global _identity
    if _identity is None:
        _identity = _load_artifact_identity()
    return _identity


def _hash_ok(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value.lower())


def _object_field(manifest, key, errs):
    value = manifest.get(key)
    if not isinstance(value, dict):
        errs.append(f"{key} must be an object")
        return {}
    return value


def _validate_stats(manifest, root=None):
    errs = []
    hashed = 0
    if not isinstance(manifest, dict):
        return ["manifest is not an object"], hashed
    if manifest.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not manifest.get("project_id"):
        errs.append("project_id is required")
    release = _object_field(manifest, "release", errs)
    if release.get("product") != "Final":
        errs.append("release.product must be 'Final'")
    version = release.get("version")
    if not isinstance(version, str) or not SEMVER.match(version or ""):
        errs.append(f"invalid release version {version!r}")
    if release.get("tag") != f"v{version}":
        errs.append("release.tag must be v<version>")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        errs.append("artifacts must be a non-empty list")
        artifacts = []
    seen = set()
    for art in artifacts:
        if not isinstance(art, dict):
            errs.append("artifact entry must be an object")
            continue
        path = art.get("path")
        if not isinstance(path, str) or not path or path in seen:
            errs.append("artifact path must be a unique non-empty string")
            continue
        seen.add(path)
        if art.get("kind") not in ARTIFACT_KINDS:
            errs.append(f"{path}: invalid kind")
        if not _hash_ok(art.get("sha256")):
            errs.append(f"{path!r}: invalid sha256")
        elif root is not None:
            identity = _identity_api()
            try:
                actual = identity.confined_artifact_sha256(root, path)
            except identity.ArtifactMissing:
                errs.append(f"{path!r}: listed artifact is missing")
            except identity.ArtifactPathError as exc:
                errs.append(str(exc))
            else:
                hashed += 1
                if actual != art["sha256"]:
                    errs.append(f"{path!r}: hash mismatch")
    sync = _object_field(manifest, "version_sync", errs)
    if sync.get("ok") is not True:
        errs.append("version_sync.ok must be true")
    carriers = sync.get("carriers")
    if not isinstance(carriers, list) or not carriers:
        errs.append("version_sync.carriers is required")
    else:
        for carrier in carriers:
            if not isinstance(carrier, dict):
                errs.append("version carrier entry must be an object")
                continue
            if carrier.get("value") != version or carrier.get("ok") is not True:
                errs.append(f"version carrier {carrier.get('path')!r} is not synchronized")
    rollback = _object_field(manifest, "rollback", errs)
    if not rollback.get("previous_manifest") or not rollback.get("procedure"):
        errs.append("rollback.previous_manifest and rollback.procedure are required")
    checklist = manifest.get("checklist")
    if not isinstance(checklist, list):
        errs.append("checklist must be a list")
        checklist = []
    results = {}
    for entry in checklist:
        if not isinstance(entry, dict):
            errs.append("checklist entry must be an object")
            continue
        cid = entry.get("id")
        if not isinstance(cid, str) or not cid:
            errs.append("checklist entry id must be a non-empty string")
            continue
        results[cid] = entry.get("result")
    for cid in REQUIRED_CHECKS:
        if results.get(cid) != "pass":
            errs.append(f"checklist {cid} is {results.get(cid)!r}; must pass")
    for cid, result in results.items():
        if result not in CHECK_RESULTS:
            errs.append(f"checklist {cid}: invalid result")
    if manifest.get("blockers"):
        errs.append(f"open blockers: {manifest['blockers']}")
    return errs, hashed


def validate(manifest, root=None):
    """Structural errors only; see ``validation_report`` for scope labels."""
    return _validate_stats(manifest, root)[0]


def validation_report(manifest, root=None):
    """Structural validation result. This is never an authorization decision."""
    errs, hashed = _validate_stats(manifest, root=root)
    return {
        "artifact": ARTIFACT,
        "structurally_valid": not errs,
        "hash_verification": "performed" if hashed else "not-performed",
        "validation_scope": "structural-only",
        "errors": errs,
    }


def _fixture():
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "release": {"product": "Final", "version": "7.0.0", "tag": "v7.0.0"},
        "artifacts": [{"path": "skills/final/SKILL.md", "sha256": "a" * 64, "kind": "skill"}],
        "version_sync": {"carriers": [{"path": "version.json", "value": "7.0.0", "ok": True}], "ok": True},
        "rollback": {"previous_manifest": "v6.2.1-manifest.json", "procedure": "restore prior tree"},
        "checklist": [{"id": cid, "item": cid, "result": "pass", "evidence": "EV"} for cid in REQUIRED_CHECKS],
        "blockers": [],
    }


def self_test():
    import copy
    identity = _identity_api()
    man = _fixture()
    assert validate(man) == []
    for malformed in ([], {"artifact": ARTIFACT, "artifacts": [["not-an-object"]]},
                      {"artifact": ARTIFACT, "artifacts": [{"path": ["not-a-string"]}]},
                      {"artifact": ARTIFACT, "checklist": ["not-an-object"]},
                      {"artifact": ARTIFACT, "checklist": [{"id": ["not-a-string"]}]},
                      {"artifact": ARTIFACT, "release": []}):
        assert isinstance(validate(malformed), list), malformed
    # A manifest can assert its own self-description fields; the helper must never
    # present that as authorization.
    out = validation_report(man)
    assert out["structurally_valid"] is True
    assert out["hash_verification"] == "not-performed"
    assert out["validation_scope"] == "structural-only"
    import contextlib
    import io
    with contextlib.redirect_stderr(io.StringIO()):
        assert main(["--execute"]) == 3
    bad = copy.deepcopy(man); bad["version_sync"]["ok"] = False
    assert any("version_sync.ok" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["version_sync"]["carriers"][0]["value"] = "6.2.1"
    assert any("not synchronized" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["rollback"].pop("procedure")
    assert any("rollback" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["checklist"][2]["result"] = "not-evaluated"
    assert any("DL-C3" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["blockers"] = ["TCB migration unverified"]
    assert any("open blockers" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["release"]["tag"] = "v6.2.1"
    assert any("release.tag" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["artifacts"][0]["sha256"] = "zz"
    assert any("invalid sha256" in e for e in validate(bad))
    repo = Path(__file__).resolve().parents[3]
    real = copy.deepcopy(man)
    real["artifacts"] = [{"path": "skills/final/SKILL.md", "kind": "skill",
                          "sha256": identity.confined_artifact_sha256(repo, "skills/final/SKILL.md")}]
    assert validate(real, root=repo) == []
    assert validation_report(real, root=repo)["hash_verification"] == "performed"
    bad = copy.deepcopy(real); bad["artifacts"][0]["sha256"] = "0" * 64
    assert any("hash mismatch" in e for e in validate(bad, root=repo))
    bad = copy.deepcopy(real); bad["artifacts"][0]["path"] = "skills/final/absent.md"
    assert any("missing" in e for e in validate(bad, root=repo))

    # Untrusted artifact paths are confined under --root (absolute, '..',
    # nested traversal, symlink escape, oversize) and valid in-root paths work.
    import os
    import tempfile
    with tempfile.TemporaryDirectory(prefix="delivery_selftest_") as td:
        root = Path(td) / "root"
        root.mkdir()
        (root / "inside.txt").write_text("inside", encoding="utf-8")
        outside = Path(td) / "outside.txt"
        sentinel = "SENTINEL-OUTSIDE-CONTENT"
        outside.write_text(sentinel, encoding="utf-8")
        inside_hash = identity.confined_artifact_sha256(root, "inside.txt")
        outside_hash = hashlib.sha256(outside.read_bytes()).hexdigest()
        for path, digest, accepted in (
                ("inside.txt", inside_hash, True),
                (str(outside), outside_hash, False),
                ("../outside.txt", outside_hash, False),
                ("nested/../../outside.txt", outside_hash, False)):
            probe = copy.deepcopy(man)
            probe["artifacts"] = [{"path": path, "kind": "doc", "sha256": digest}]
            errs = validate(probe, root=root)
            if accepted:
                assert errs == [], errs
            else:
                assert errs, f"escaped artifact path accepted: {path}"
                assert not any(sentinel in e for e in errs), "error disclosed file contents"
        try:
            os.symlink(outside, root / "link-out")
            probe = copy.deepcopy(man)
            probe["artifacts"] = [{"path": "link-out", "kind": "doc", "sha256": outside_hash}]
            assert validate(probe, root=root), "out-of-root symlink accepted"
        except OSError:
            pass  # platform without symlink support
        big = root / "big.bin"
        with open(big, "wb") as handle:
            handle.truncate(identity.MAX_ARTIFACT_BYTES + 1)
        probe = copy.deepcopy(man)
        probe["artifacts"] = [{"path": "big.bin", "kind": "doc", "sha256": "a" * 64}]
        assert any("exceeds" in e for e in validate(probe, root=root)), "oversized artifact accepted"
        probe = copy.deepcopy(man)
        probe["artifacts"] = [{"path": "\ud800", "kind": "doc", "sha256": "a" * 64}]
        assert validate(probe, root=root), "surrogate path was accepted"
        probe = copy.deepcopy(man)
        probe["artifacts"] = [{"path": "../outside.txt", "kind": "doc", "sha256": "a" * 64}]
        assert validation_report(probe, root=root)["hash_verification"] == "not-performed", \
            "no artifact was hashed, so verification must not be reported as performed"

    print("delivery_stage self-test OK (release identity, artifacts, confined paths, version sync, "
          "rollback, checklist, blockers)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="delivery_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", metavar="MANIFEST")
    g.add_argument("--execute", action="store_true")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--root")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if args.execute:
        print("delivery refused: deployment execution is not implemented and is never authorized by this skill",
              file=sys.stderr)
        return 3
    try:
        manifest = json.loads(Path(args.validate).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"delivery: cannot read manifest: {exc}", file=sys.stderr)
        return 2
    result = validation_report(manifest, root=args.root)
    print(json.dumps(result, indent=2))
    return 0 if result["structurally_valid"] else 2


if __name__ == "__main__":
    sys.exit(main())
