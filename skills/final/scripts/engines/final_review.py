#!/usr/bin/env python3
"""FinalReview change-set reviewer (P6; stdlib only).

Classifies every manifest file deterministically (reviewed / needs-attention /
not-evaluated), emits a review report and a final.envelope record (Assessing
column). Read-only over the target; mints no shared findings.
Usage: final_review.py --self-test |
  --target REPO --manifest CHANGES.json [--out-dir DIR] [--run-id ID]
"""
import datetime
import hashlib
import json
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode = True
CAPABILITY = "finalreview"
CONTRACT_VERSION = "final.envelope/1.0"
PRODUCT_VERSION = "0.1.0"


class ReviewError(Exception):
    pass


def _ts(dt=None):
    dt = dt or datetime.datetime.now(datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def review(manifest_path, target, out_dir, run_id=None):
    mp = Path(manifest_path)
    if not mp.is_file():
        raise ReviewError(f"manifest not found: {mp}")
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReviewError(f"manifest unreadable: {exc}")
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files, list):
        raise ReviewError("manifest must be an object with a 'files' list")

    run_id = run_id or str(uuid.uuid4())
    ts = _ts()
    root = Path(target).resolve()
    results, limitations = [], []
    for entry in files:
        rel = entry.get("path", "") if isinstance(entry, dict) else ""
        p = root / rel
        if not p.is_file():
            results.append({"path": rel, "disposition": "not-evaluated",
                            "sha256": None})
            limitations.append(f"{rel}: missing at review")
            continue
        try:
            raw = p.read_bytes()
        except OSError as exc:
            results.append({"path": rel, "disposition": "not-evaluated",
                            "sha256": None})
            limitations.append(f"{rel}: unavailable: {exc}")
            continue
        digest = _sha256(raw)
        expected = entry.get("sha256") if isinstance(entry, dict) else None
        disp = "reviewed" if (expected is None or expected == digest) \
            else "needs-attention"
        if disp == "needs-attention":
            limitations.append(f"{rel}: hash differs from manifest declaration")
        results.append({"path": rel, "disposition": disp, "sha256": digest})

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")

    def uniq(name):
        cand, n = out / name, 1
        while cand.exists():
            n += 1
            cand = out / name.replace(".json", f"-{n}.json")
        return cand

    report = {"target": str(root), "files": results, "limitations": limitations,
              "manifest_sha256": _sha256(mp.read_bytes())}
    report_path = uniq(f"{stamp}-review.json")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    def ref(path):
        return {"uri": str(Path(path).resolve()),
                "sha256": _sha256(Path(path).read_bytes()),
                "produced_by": {"capability": CAPABILITY,
                                "version": PRODUCT_VERSION,
                                "run_id": run_id},
                "ts": ts}

    envelope = {
        "envelope": CONTRACT_VERSION, "capability": CAPABILITY,
        "run_id": run_id,
        "target": {"root": str(root),
                   "state": {"commit": None, "dirty": None}},
        "mode": "review",
        "outputs": [ref(report_path)],
        "execution": {"status": "completed",
                      "exit_code": {"value": 0, "kind": "process"},
                      "reason": None},
        "limitations": limitations,
        "inputs": [dict(ref(mp), validation="valid")],
        "outcome_ref": ref(report_path),
    }
    env_path = uniq(f"{stamp}-review.final-envelope.json")
    env_path.write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")
    return env_path, 0


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="finalreview_"))
    try:
        repo = tmp / "repo"
        repo.mkdir()
        (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
        (repo / "b.py").write_text("y = 2\n", encoding="utf-8")
        manifest = tmp / "changes.json"
        manifest.write_text(json.dumps({"files": [
            {"path": "a.py", "sha256": _sha256((repo / "a.py").read_bytes())},
            {"path": "b.py", "sha256": "0" * 64},
            {"path": "gone.py"},
        ]}), encoding="utf-8")
        env_path, rc = review(manifest, repo, tmp / "out")
        env = json.loads(env_path.read_text(encoding="utf-8"))
        report = json.loads(
            Path(env["outcome_ref"]["uri"]).read_text(encoding="utf-8"))
        disp = {r["path"]: r["disposition"] for r in report["files"]}
        assert rc == 0 and env["execution"]["status"] == "completed"
        assert disp == {"a.py": "reviewed", "b.py": "needs-attention",
                        "gone.py": "not-evaluated"}, disp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("final_review self-test OK (deterministic dispositions, read-only)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    allowed = {"--target", "--manifest", "--out-dir", "--run-id"}
    opts, i = {}, 0
    while i < len(argv):
        tok = argv[i]
        if tok not in allowed:
            print(json.dumps({"ok": False,
                              "error": f"unrecognized argument: {tok}"}),
                  file=sys.stderr)
            return 3
        if i + 1 >= len(argv):
            print(json.dumps({"ok": False,
                              "error": f"missing value for {tok}"}),
                  file=sys.stderr)
            return 3
        opts[tok] = argv[i + 1]
        i += 2
    if "--target" not in opts or "--manifest" not in opts:
        print(json.dumps({"ok": False,
                          "error": "required: --target --manifest"}),
              file=sys.stderr)
        return 3
    try:
        env_path, rc = review(
            opts["--manifest"], opts["--target"],
            opts.get("--out-dir") or str(Path.home() / ".finalcode" / "review"),
            opts.get("--run-id"))
    except (ReviewError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 3
    print(json.dumps({"ok": True, "envelope": str(env_path)}))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
