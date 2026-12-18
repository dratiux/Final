#!/usr/bin/env python3
"""Delivery stage deterministic helper (final.delivery). Stdlib only.

Validates a final.delivery-manifest/1: release identity, artifact hashes
(verified against the filesystem with --root), version synchronization,
active A7 approval, valid governance verdict, rollback plan, checklist and
blockers. --execute always refuses deployment.

Usage:
    python3 delivery_stage.py --validate manifest.json [--root .]
    python3 delivery_stage.py --execute
    python3 delivery_stage.py --self-test
Exit codes: 0 valid - 2 invalid input/manifest - 3 execution refused.
"""
import argparse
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


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _hash_ok(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value.lower())


def canonical_sha256(root, rel):
    """Published bytes: the Git blob when available, else the checkout file."""
    import subprocess
    try:
        proc = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f":{rel}"],
                              capture_output=True)
        if proc.returncode == 0:
            return hashlib.sha256(proc.stdout).hexdigest()
    except OSError:
        pass
    return sha256_file(Path(root) / rel)


def validate(manifest, root=None):
    errs = []
    if not isinstance(manifest, dict):
        return ["manifest is not an object"]
    if manifest.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not manifest.get("project_id"):
        errs.append("project_id is required")
    release = manifest.get("release") or {}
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
        path = art.get("path")
        if not path or path in seen:
            errs.append(f"missing/duplicate artifact path {path!r}")
            continue
        seen.add(path)
        if art.get("kind") not in ARTIFACT_KINDS:
            errs.append(f"{path}: invalid kind")
        if not _hash_ok(art.get("sha256")):
            errs.append(f"{path}: invalid sha256")
        elif root is not None:
            real = Path(root) / path
            if not real.is_file():
                errs.append(f"{path}: listed artifact is missing")
            elif canonical_sha256(root, path) != art["sha256"]:
                errs.append(f"{path}: hash mismatch")
    sync = manifest.get("version_sync") or {}
    if sync.get("ok") is not True:
        errs.append("version_sync.ok must be true")
    carriers = sync.get("carriers")
    if not isinstance(carriers, list) or not carriers:
        errs.append("version_sync.carriers is required")
    else:
        for carrier in carriers:
            if carrier.get("value") != version or carrier.get("ok") is not True:
                errs.append(f"version carrier {carrier.get('path')!r} is not synchronized")
    approvals = manifest.get("approvals")
    if not isinstance(approvals, list) or not any(
            a.get("action_class") == "A7" and a.get("status") == "active" for a in approvals):
        errs.append("an active A7 final delivery approval is required")
    governance = manifest.get("governance") or {}
    if governance.get("verdict") != "valid":
        errs.append(f"governance verdict is {governance.get('verdict')!r}; delivery is blocked")
    rollback = manifest.get("rollback") or {}
    if not rollback.get("previous_manifest") or not rollback.get("procedure"):
        errs.append("rollback.previous_manifest and rollback.procedure are required")
    checklist = manifest.get("checklist")
    if not isinstance(checklist, list):
        errs.append("checklist must be a list")
        checklist = []
    results = {c.get("id"): c.get("result") for c in checklist}
    for cid in REQUIRED_CHECKS:
        if results.get(cid) != "pass":
            errs.append(f"checklist {cid} is {results.get(cid)!r}; must pass")
    for cid, result in results.items():
        if result not in CHECK_RESULTS:
            errs.append(f"checklist {cid}: invalid result")
    if manifest.get("blockers"):
        errs.append(f"open blockers: {manifest['blockers']}")
    return errs


def _fixture():
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
        "release": {"product": "Final", "version": "7.0.0", "tag": "v7.0.0"},
        "artifacts": [{"path": "skills/final/SKILL.md", "sha256": "a" * 64, "kind": "skill"}],
        "version_sync": {"carriers": [{"path": "version.json", "value": "7.0.0", "ok": True}], "ok": True},
        "approvals": [{"id": "APR-1", "action_class": "A7", "status": "active", "subject_digest": "sha256:x"}],
        "governance": {"controls": ["CTRL-SEC-001"], "verdict": "valid"},
        "rollback": {"previous_manifest": "v6.2.1-manifest.json", "procedure": "restore prior tree"},
        "checklist": [{"id": cid, "item": cid, "result": "pass", "evidence": "EV"} for cid in REQUIRED_CHECKS],
        "blockers": [],
    }


def self_test():
    import copy
    man = _fixture()
    assert validate(man) == []
    bad = copy.deepcopy(man); bad["approvals"] = []
    assert any("A7" in e for e in validate(bad))
    bad = copy.deepcopy(man); bad["governance"]["verdict"] = "missing"
    assert any("blocked" in e for e in validate(bad))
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
    print("delivery_stage self-test OK (release identity, artifacts, version sync, A7, governance, rollback, checklist, blockers)")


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
    errs = validate(manifest, root=args.root)
    print(json.dumps({"artifact": ARTIFACT, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
