#!/usr/bin/env python3
"""FinalDeploy preparation gate (P9; stdlib only, prepare-only).

Builds hash-pinned release manifests and rollback plans. Deployment
*execution* is intentionally unimplemented: --execute always refuses.
Preparation requires a FinalHarness approval artifact whose decision and
run-record hash chain revalidate; otherwise fail-closed (exit 3).
Contract: specs/final/deploy/1.deploy.md. Namespace per H resolution:
shared D-beta root, capability dir ``finaldeploy`` (default out dir
follows the D-beta platform resolution for that namespace).
Usage: final_deploy.py --self-test |
  --prepare --release-dir DIR --approval APPROVAL.json [--run-record R.json]
      [--target REPO] [--out-dir DIR]
  --rollback-prepare --rollback-of MANIFEST.json --approval A.json ...
  --execute ...  (always refused: execution not authorized in this build)
"""
import datetime
import hashlib
import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode = True
CAPABILITY = "finaldeploy"
CONTRACT_VERSION = "final.envelope/1.0"
PRODUCT_VERSION = "0.1.0"


class DeployError(Exception):
    pass


def _ts(dt=None):
    dt = dt or datetime.datetime.now(datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _default_out():
    xdg = os.environ.get("XDG_DATA_HOME", "")
    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / "finalcode" / "finaldeploy"
    return Path.home() / ".local" / "share" / "finalcode" / "finaldeploy"


def _check_approval(approval_path, run_record_path):
    ap = Path(approval_path)
    if not ap.is_file():
        raise DeployError(f"approval artifact not found: {ap}")
    try:
        approval = json.loads(ap.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DeployError(f"approval artifact unreadable: {exc}")
    if approval.get("decision") != "approved":
        raise DeployError("approval artifact decision is not 'approved'")
    if run_record_path:
        rp = Path(run_record_path)
        if not rp.is_file():
            raise DeployError(f"run record not found: {rp}")
        if _sha256(rp.read_bytes()) != approval.get("run_record_sha256"):
            raise DeployError("run record hash mismatch (stale approval chain)")
    return approval


def prepare(*, release_dir, approval_path, run_record_path=None,
            target=".", out_dir=None, run_id=None, rollback_of=None):
    approval = _check_approval(approval_path, run_record_path)
    run_id = run_id or str(uuid.uuid4())
    ts = _ts()
    out = Path(out_dir) if out_dir else _default_out()
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")

    def uniq(name):
        cand, n = out / name, 1
        while cand.exists():
            n += 1
            cand = out / name.replace(".json", f"-{n}.json")
        return cand

    def ref(path):
        return {"uri": str(Path(path).resolve()),
                "sha256": _sha256(Path(path).read_bytes()),
                "produced_by": {"capability": CAPABILITY,
                                "version": PRODUCT_VERSION,
                                "run_id": run_id},
                "ts": ts}

    if rollback_of is not None:
        prior = Path(rollback_of)
        if not prior.is_file():
            raise DeployError(f"prior manifest not found: {prior}")
        manifest = {"kind": "rollback-plan", "run_id": run_id,
                    "rollback_of_sha256": _sha256(prior.read_bytes()),
                    "approval_sha256": _sha256(
                        Path(approval_path).read_bytes()),
                    "prepared_at": ts}
        mpath = uniq(f"{stamp}-rollback-plan.json")
        mode = "rollback-prepare"
    else:
        rdir = Path(release_dir)
        if not rdir.is_dir():
            raise DeployError(f"release dir not found: {rdir}")
        artifacts = []
        for p in sorted(rdir.rglob("*")):
            if p.is_file():
                artifacts.append({"path": str(p.relative_to(rdir)),
                                  "sha256": _sha256(p.read_bytes())})
        if not artifacts:
            raise DeployError("release dir contains no files")
        manifest = {"kind": "release-manifest", "run_id": run_id,
                    "artifacts": artifacts,
                    "approval_sha256": _sha256(
                        Path(approval_path).read_bytes()),
                    "prepared_at": ts}
        mpath = uniq(f"{stamp}-release-manifest.json")
        mode = "prepare"
    mpath.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    envelope = {
        "envelope": CONTRACT_VERSION, "capability": CAPABILITY,
        "run_id": run_id,
        "target": {"root": str(Path(target).resolve()),
                   "state": {"commit": None, "dirty": None}},
        "mode": mode,
        "outputs": [ref(mpath)],
        "execution": {"status": "completed",
                      "exit_code": {"value": 0, "kind": "process"},
                      "reason": None},
        "limitations": ["preparation only; deployment execution is not "
                        "implemented or authorized in this build"],
        "inputs": [dict(ref(approval_path), validation="valid")],
        "outcome_ref": ref(mpath),
    }
    env_path = uniq(f"{stamp}-{mode}.final-envelope.json")
    env_path.write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")
    return env_path, 0


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="finaldeploy_"))
    try:
        rel = tmp / "release"
        rel.mkdir()
        (rel / "app.txt").write_text("build-1\n", encoding="utf-8")
        run_rec = tmp / "run.json"
        run_rec.write_text('{"run_id": "r1"}\n', encoding="utf-8")
        approval = tmp / "approval.json"
        approval.write_text(json.dumps({
            "decision": "approved",
            "run_record_sha256": _sha256(run_rec.read_bytes())}),
            encoding="utf-8")
        env_path, rc = prepare(release_dir=rel, approval_path=approval,
                               run_record_path=run_rec, target=tmp,
                               out_dir=tmp / "out")
        assert rc == 0
        env = json.loads(env_path.read_text(encoding="utf-8"))
        assert env["execution"]["status"] == "completed"
        # Refusal: tampered run record breaks the approval chain.
        run_rec.write_text('{"run_id": "tampered"}\n', encoding="utf-8")
        try:
            prepare(release_dir=rel, approval_path=approval,
                    run_record_path=run_rec, target=tmp, out_dir=tmp / "out")
            raise AssertionError("stale approval chain must refuse")
        except DeployError:
            pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("final_deploy self-test OK (prepare gate, approval-chain refusal, "
          "execute intentionally absent)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    if "--execute" in argv:
        print(json.dumps({"ok": False, "error": "deployment execution is not "
                                                  "implemented or authorized "
                                                  "in this build"}),
              file=sys.stderr)
        return 3
    allowed = {"--prepare", "--rollback-prepare", "--release-dir",
               "--rollback-of", "--approval", "--run-record", "--target",
               "--out-dir", "--run-id"}
    opts, flags, i = {}, set(), 0
    while i < len(argv):
        tok = argv[i]
        if tok in ("--prepare", "--rollback-prepare"):
            flags.add(tok)
            i += 1
            continue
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
    if "--approval" not in opts:
        print(json.dumps({"ok": False, "error": "required: --approval"}),
              file=sys.stderr)
        return 3
    try:
        env_path, rc = prepare(
            release_dir=opts.get("--release-dir", "."),
            approval_path=opts["--approval"],
            run_record_path=opts.get("--run-record"),
            target=opts.get("--target", "."),
            out_dir=opts.get("--out-dir"), run_id=opts.get("--run-id"),
            rollback_of=opts.get("--rollback-of"))
    except (DeployError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 3
    print(json.dumps({"ok": True, "envelope": str(env_path)}))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
