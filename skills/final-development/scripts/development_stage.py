#!/usr/bin/env python3
"""Development stage deterministic helper (final.development). Stdlib only.

Validates a final.change-manifest/1 against the working tree, and a
final.development-record/1 for evidence completeness (pre-read gate, test
results, scope-change deviations).

Usage:
    python3 development_stage.py --validate-manifest manifest.json --repo .
    python3 development_stage.py --validate-record record.json
    python3 development_stage.py --self-test
Exit codes: 0 valid - 2 invalid input/mismatch.
"""
import argparse
import hashlib
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

MANIFEST = "final.change-manifest/1"
RECORD = "final.development-record/1"
SCHEMA_VERSION = 1
KINDS = ("added", "modified", "deleted", "renamed")
RECORD_STATUSES = ("completed", "partial", "failed", "blocked")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _hash_ok(value):
    return value is None or (isinstance(value, str) and len(value) == 64
                             and all(c in "0123456789abcdef" for c in value.lower()))


def validate_manifest(manifest, repo=None, changed_paths=None):
    errs = []
    if not isinstance(manifest, dict) or manifest.get("artifact") != MANIFEST:
        return [f"artifact must be {MANIFEST!r}"]
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if not manifest.get("project_id"):
        errs.append("project_id is required")
    base = manifest.get("base") or {}
    if not base.get("head"):
        errs.append("base.head is required")
    changes = manifest.get("changes")
    if not isinstance(changes, list) or not changes:
        errs.append("changes must be a non-empty list")
        changes = []
    seen = set()
    for change in changes:
        path = change.get("path")
        if not path or path in seen:
            errs.append(f"missing/duplicate change path {path!r}")
            continue
        seen.add(path)
        kind = change.get("kind")
        if kind not in KINDS:
            errs.append(f"{path}: invalid kind {kind!r}")
            continue
        before, after = change.get("before_sha256"), change.get("after_sha256")
        if not _hash_ok(before) or not _hash_ok(after):
            errs.append(f"{path}: invalid hash")
        if kind == "added" and (before is not None or after is None):
            errs.append(f"{path}: added requires before=null and after hash")
        if kind == "deleted" and (after is not None or before is None):
            errs.append(f"{path}: deleted requires before hash and after=null")
        if kind in ("modified", "renamed") and (before is None or after is None):
            errs.append(f"{path}: {kind} requires before and after hashes")
        if not change.get("task"):
            errs.append(f"{path}: task reference is required")
    summary = manifest.get("summary") or {}
    if summary.get("files") != len(changes):
        errs.append("summary.files does not match the change list")
    if repo is not None:
        root = Path(repo)
        for change in changes:
            path = root / change["path"]
            kind = change.get("kind")
            if kind == "deleted":
                if path.exists():
                    errs.append(f"{change['path']}: declared deleted but still exists")
            elif not path.is_file():
                errs.append(f"{change['path']}: declared {kind} but missing from the repository")
            elif sha256_file(path) != change.get("after_sha256"):
                errs.append(f"{change['path']}: actual hash differs from the declared after hash")
        if changed_paths is not None:
            extra = sorted(set(changed_paths) - seen)
            if extra:
                errs.append(f"changed paths missing from the manifest: {extra}")
    return errs


def validate_record(record):
    errs = []
    if not isinstance(record, dict) or record.get("artifact") != RECORD:
        return [f"artifact must be {RECORD!r}"]
    if record.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    if record.get("status") not in RECORD_STATUSES:
        errs.append(f"invalid status {record.get('status')!r}")
    gate = record.get("pre_read_gate")
    if not isinstance(gate, dict) or gate.get("executed") is not True:
        errs.append("pre_read_gate.executed must be true")
    elif not isinstance(gate.get("coverage"), dict):
        errs.append("pre_read_gate.coverage is required")
    tests = record.get("tests")
    if not isinstance(tests, list) or not tests:
        errs.append("tests must be recorded (pass or fail), never omitted")
    else:
        for test in tests:
            if not test.get("id") or test.get("result") not in ("pass", "fail", "not-evaluated"):
                errs.append(f"invalid test entry {test!r}")
    for dev in record.get("deviations") or []:
        if not dev.get("scope_change"):
            errs.append(f"deviation {dev.get('summary')!r} must be recorded as a scope change")
    manifest = record.get("change_manifest") or {}
    if not manifest.get("path") or not _hash_ok(manifest.get("sha256")):
        errs.append("change_manifest reference with hash is required")
    return errs


def _fixture():
    return {"artifact": MANIFEST, "schema_version": SCHEMA_VERSION, "project_id": "prj_t",
            "base": {"head": "abc", "dirty": False},
            "changes": [{"path": "a.py", "kind": "modified",
                         "before_sha256": "a" * 64, "after_sha256": "b" * 64, "task": "TASK-001"}],
            "summary": {"files": 1, "insertions": 1, "deletions": 0}}


def self_test():
    import copy
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="final_development_"))
    try:
        target = tmp / "a.py"
        target.write_text("print('hello')\n", encoding="utf-8")
        real = sha256_file(target)
        manifest = _fixture()
        manifest["changes"][0]["after_sha256"] = real
        assert validate_manifest(manifest, repo=tmp) == []

        bad = copy.deepcopy(manifest); bad["changes"][0]["after_sha256"] = "c" * 64
        assert any("actual hash differs" in e for e in validate_manifest(bad, repo=tmp))
        bad = copy.deepcopy(manifest); bad["changes"][0]["kind"] = "deleted"
        assert any("still exists" in e or "deleted requires" in e for e in validate_manifest(bad, repo=tmp))
        bad = copy.deepcopy(manifest); bad["changes"][0]["task"] = ""
        assert any("task reference" in e for e in validate_manifest(bad))
        bad = copy.deepcopy(manifest); bad["summary"]["files"] = 2
        assert any("summary.files" in e for e in validate_manifest(bad))
        assert any("missing from the manifest" in e
                   for e in validate_manifest(manifest, repo=tmp, changed_paths=["a.py", "b.py"]))

        record = {"artifact": RECORD, "schema_version": SCHEMA_VERSION, "status": "completed",
                  "pre_read_gate": {"executed": True, "coverage": {"scanned": 3, "excluded": 1}},
                  "tests": [{"id": "TEST-001", "result": "pass"}],
                  "deviations": [{"summary": "extra helper", "scope_change": True}],
                  "change_manifest": {"path": "m.json", "sha256": "d" * 64}}
        assert validate_record(record) == []
        bad = copy.deepcopy(record); bad["pre_read_gate"]["executed"] = False
        assert any("pre_read_gate" in e for e in validate_record(bad))
        bad = copy.deepcopy(record); bad["pre_read_gate"]["coverage"] = None
        assert any("coverage" in e for e in validate_record(bad))
        bad = copy.deepcopy(record); bad["tests"] = []
        assert any("tests must be recorded" in e for e in validate_record(bad))
        bad = copy.deepcopy(record); bad["deviations"][0]["scope_change"] = False
        assert any("scope change" in e for e in validate_record(bad))
        bad = copy.deepcopy(record); bad["status"] = "done"
        assert any("invalid status" in e for e in validate_record(bad))
        print("development_stage self-test OK (manifest hash verification, kind rules, task refs, summary, extras; record gate/tests/deviations)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="development_stage.py")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate-manifest", metavar="MANIFEST")
    g.add_argument("--validate-record", metavar="RECORD")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--repo")
    ap.add_argument("--changed-paths")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        if args.validate_manifest:
            manifest = json.loads(Path(args.validate_manifest).read_text(encoding="utf-8"))
            changed = None
            if args.changed_paths:
                changed = Path(args.changed_paths).read_text(encoding="utf-8").split()
            errs = validate_manifest(manifest, repo=args.repo, changed_paths=changed)
            label = MANIFEST
        else:
            record = json.loads(Path(args.validate_record).read_text(encoding="utf-8"))
            errs = validate_record(record)
            label = RECORD
    except (OSError, json.JSONDecodeError) as exc:
        print(f"development: cannot read input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"artifact": label, "valid": not errs, "errors": errs}, indent=2))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
