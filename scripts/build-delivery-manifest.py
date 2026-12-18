#!/usr/bin/env python3
"""Build a final.delivery-manifest/1 candidate for Final.

Hashes every shipped artifact and records version carriers. It deliberately
does NOT fabricate approvals or governance results: the produced manifest has
no A7 approval, unevaluated checklist items and open blockers, so
`skills/final-delivery/scripts/delivery_stage.py --validate` refuses it until
the owner approves delivery through governance. That refusal is the point.

Usage:
    python3 scripts/build-delivery-manifest.py --output /tmp/manifest.json [--root DIR]
Exit codes: 0 written - 2 input error. Stdlib only (uses git when available).
"""
import argparse
import hashlib
import json
import subprocess
import sys

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SHIPPED_PREFIXES = ("skills/", "specs/", "hosts/", "plugin/", "scripts/",
                    "assets/", "docs/", ".opencode/")
SHIPPED_ROOT_FILES = ("README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md",
                      "SUPPORT.md", "SUPPORTED.md", "CODE_OF_CONDUCT.md", "LICENSE",
                      "version.json")
EXCLUDED = ("archive/", "benchmarks/", "docs/internal/",
            "docs/p20-architecture-security-proof/",
            "docs/p32-v7-architecture-blueprint/", "docs/v7-implementation/")
KIND_BY_PREFIX = (("skills/", "skill"), ("specs/", "spec"), ("hosts/", "host"),
                  ("plugin/", "plugin"), ("scripts/", "script"), ("docs/", "doc"),
                  (".opencode/", "host"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def shipped_paths(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                             capture_output=True, text=True, check=True).stdout
        candidates = [p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        candidates = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    result = []
    for rel in candidates:
        if rel in SHIPPED_ROOT_FILES or rel.startswith(SHIPPED_PREFIXES):
            if any(rel.startswith(prefix) for prefix in EXCLUDED):
                continue
            if (root / rel).is_file():
                result.append(rel)
    return sorted(set(result))


def kind_for(rel):
    for prefix, kind in KIND_BY_PREFIX:
        if rel.startswith(prefix):
            return kind
    return "doc"


def build(root):
    root = Path(root)
    version = json.loads((root / "version.json").read_text(encoding="utf-8"))["version"]
    artifacts = [{"path": rel, "sha256": sha256_file(root / rel), "kind": kind_for(rel)}
                 for rel in shipped_paths(root)]
    carriers = [{"path": "version.json", "value": version, "ok": True}]
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    heading = next((line for line in changelog.splitlines() if line.startswith("## [")), "")
    changelog_version = heading.strip("[]# ").split("]")[0].strip()
    carriers.append({"path": "CHANGELOG.md", "value": changelog_version,
                     "ok": changelog_version == version})
    for skill in sorted(root.glob("skills/*/SKILL.md")):
        value = None
        for line in skill.read_text(encoding="utf-8").splitlines():
            if line.strip().lower().startswith("version:"):
                value = line.split(":", 1)[1].strip()
                break
        carriers.append({"path": skill.relative_to(root).as_posix(), "value": value,
                         "ok": value == version})
    checklist_ids = ("DL-C1", "DL-C2", "DL-C3", "DL-C4", "DL-C5", "DL-C6")
    return {
        "artifact": "final.delivery-manifest/1",
        "schema_version": 1,
        "project_id": "prj_final",
        "release": {"product": "Final", "version": version, "tag": f"v{version}"},
        "artifacts": artifacts,
        "version_sync": {"carriers": carriers, "ok": all(c["ok"] for c in carriers)},
        "approvals": [],
        "governance": {"controls": [], "verdict": "missing"},
        "rollback": {"previous_manifest": "git tag v6.2.1 (published release)",
                     "procedure": "restore the previous skills tree; artifacts already written remain valid hash-pinned records"},
        "checklist": [{"id": cid, "item": cid, "result": "not-evaluated", "evidence": None}
                      for cid in checklist_ids],
        "blockers": ["A7 final delivery approval not granted",
                     "governance evidence not evaluated",
                     "protected TCB live validation pending owner"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="build-delivery-manifest.py")
    ap.add_argument("--output", required=True)
    ap.add_argument("--root", default=str(REPO_ROOT))
    args = ap.parse_args(argv)
    root = Path(args.root)
    if not (root / "version.json").is_file():
        print(f"version.json missing under {root}", file=sys.stderr)
        return 2
    manifest = build(root)
    Path(args.output).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: {len(manifest['artifacts'])} artifacts, "
          f"{sum(1 for c in manifest['version_sync']['carriers'] if c['ok'])}/"
          f"{len(manifest['version_sync']['carriers'])} version carriers ok, "
          f"{len(manifest['blockers'])} blockers (approval deliberately absent)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
