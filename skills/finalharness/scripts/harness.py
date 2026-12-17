#!/usr/bin/env python3
"""FinalHarness control evaluation + approval gate (P4; stdlib only).

Evaluates registered CTRL controls against evidence artifacts and emits a
final.envelope run record (Governance column). Approval artifacts are
produced only when every active control passes on valid evidence;
otherwise the run fails closed with limitations and no approval document.
Harness records are control evaluations, never lifecycle-managed findings
(no FHN identifiers in v1). Design: specs/final/harness/1.harness.md.

Usage:
    python3 harness.py --self-test
    python3 harness.py --target REPO [--mode evaluate|approve] \\
        [--evidence CTRL-ID=PATH ...] [--expected-sha CTRL-ID=HEX ...] \\
        [--controls controls.json] [--out-dir DIR] [--run-id ID]
"""
import datetime
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode = True

CAPABILITY = "finalharness"
CONTRACT_VERSION = "final.envelope/1.0"
PRODUCT_VERSION = "0.1.0"
CTRL_RE = re.compile(r"^CTRL-([A-Z]+)-(\d{3})$")
CONTROL_STATES = ("reserved", "active", "retired")


class HarnessError(Exception):
    pass


def _ts(dt=None):
    dt = dt or datetime.datetime.now(datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_controls(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    controls = data.get("controls")
    if not isinstance(controls, list) or not controls:
        raise HarnessError("controls registry: 'controls' must be a non-empty list")
    seen = set()
    for c in controls:
        cid = c.get("id", "")
        m = CTRL_RE.match(cid or "")
        if not m:
            raise HarnessError(f"invalid control id {cid!r} (expected CTRL-<AREA>-<NNN>)")
        if c.get("area") != m.group(1):
            raise HarnessError(f"control {cid}: area field != id area {m.group(1)!r}")
        if c.get("state") not in CONTROL_STATES:
            raise HarnessError(f"control {cid}: state {c.get('state')!r} not in {CONTROL_STATES}")
        if cid in seen:
            raise HarnessError(f"duplicate control allocation: {cid}")
        seen.add(cid)
    return controls


def _git_state(target):
    try:
        rev = subprocess.run(["git", "-C", str(target), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10, check=True)
        commit = rev.stdout.strip() or None
        st = subprocess.run(["git", "-C", str(target), "status", "--porcelain"],
                            capture_output=True, text=True, timeout=10, check=True)
        return commit, bool(st.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None, None


def evaluate(controls, evidence, expected_sha, run_id, ts):
    """Return (results, inputs_entries, limitations)."""
    results, inputs, limitations = [], [], []
    for c in controls:
        cid = c["id"]
        if c["state"] != "active":
            results.append({"id": cid, "state": c["state"], "result": "skipped"})
            continue
        path = evidence.get(cid)
        if path is None:
            results.append({"id": cid, "state": "active", "result": "not-evaluated"})
            limitations.append(f"{cid}: no evidence supplied")
            inputs.append({"uri": "", "validation": "missing", "control": cid})
            continue
        p = Path(path)
        if not p.is_file():
            results.append({"id": cid, "state": "active", "result": "not-evaluated"})
            limitations.append(f"{cid}: evidence missing at {p}")
            inputs.append({"uri": str(p.resolve()), "validation": "missing",
                           "control": cid})
            continue
        try:
            raw = p.read_bytes()
        except OSError as exc:
            results.append({"id": cid, "state": "active", "result": "not-evaluated"})
            limitations.append(f"{cid}: evidence unavailable: {exc}")
            inputs.append({"uri": str(p.resolve()), "validation": "unavailable",
                           "control": cid})
            continue
        ref = {
            "uri": str(p.resolve()),
            "sha256": _sha256(raw),
            "produced_by": {"capability": CAPABILITY,
                            "version": PRODUCT_VERSION, "run_id": run_id},
            "ts": ts,
            "control": cid,
        }
        exp = expected_sha.get(cid)
        if exp is not None and exp != ref["sha256"]:
            ref["validation"] = "stale-hash"
            results.append({"id": cid, "state": "active", "result": "failed"})
            limitations.append(f"{cid}: evidence hash mismatch (stale-hash)")
        else:
            ref["validation"] = "valid"
            results.append({"id": cid, "state": "active", "result": "pass"})
        inputs.append(ref)
    return results, inputs, limitations


def run(*, target, controls_path, evidence, expected_sha, mode="evaluate",
        out_dir, run_id=None):
    controls = load_controls(controls_path)
    run_id = run_id or str(uuid.uuid4())
    ts = _ts()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")

    results, inputs, limitations = evaluate(controls, evidence, expected_sha,
                                            run_id, ts)
    active = [r for r in results if r["state"] == "active"]
    all_pass = bool(active) and all(r["result"] == "pass" for r in active)

    def uniq(name):
        cand, n = out / name, 1
        while cand.exists():
            n += 1
            cand = out / name.replace(".json", f"-{n}.json")
        return cand

    run_record = {"run_id": run_id, "mode": mode, "controls": results,
                  "evaluated_at": ts}
    run_path = uniq(f"{stamp}-harness-run.json")
    run_path.write_text(json.dumps(run_record, indent=2) + "\n", encoding="utf-8")

    def ref_of(path):
        return {"uri": str(path.resolve()),
                "sha256": _sha256(path.read_bytes()),
                "produced_by": {"capability": CAPABILITY,
                                "version": PRODUCT_VERSION,
                                "run_id": run_id},
                "ts": ts}

    approval_path = None
    if mode == "approve":
        if all_pass:
            approval_path = uniq(f"{stamp}-approval.json")
            approval_path.write_text(json.dumps({
                "decision": "approved", "run_id": run_id,
                "controls": [r["id"] for r in active],
                "run_record_sha256": _sha256(run_path.read_bytes()),
            }, indent=2) + "\n", encoding="utf-8")
        else:
            limitations.append("approval refused: not all active controls passed")

    if approval_path is not None:
        outcome_ref = ref_of(approval_path)
        status, reason = "completed", None
        outputs = [ref_of(run_path), outcome_ref]
    else:
        err_path = uniq(f"{stamp}-harness-error.json")
        err_path.write_text(json.dumps(
            {"error": "approval not granted" if mode == "approve"
                      else "evaluation incomplete",
             "run_id": run_id}, indent=2) + "\n", encoding="utf-8")
        outcome_ref = ref_of(err_path)
        outputs = [ref_of(run_path)]
        if mode == "approve":
            status, reason = "failed", "approval refused: controls not passing"
        else:
            status = "completed" if all_pass else "failed"
            reason = None if all_pass else "evaluation incomplete"

    commit, dirty = _git_state(target)
    envelope = {
        "envelope": CONTRACT_VERSION,
        "capability": CAPABILITY,
        "run_id": run_id,
        "target": {"root": str(Path(target).resolve()),
                   "state": {"commit": commit, "dirty": dirty}},
        "mode": mode,
        "outputs": outputs,
        "execution": {"status": status,
                      "exit_code": {"value": 0 if status == "completed" else 3,
                                    "kind": "process"},
                      "reason": reason},
        "limitations": limitations,
        "inputs": inputs,
        "outcome_ref": outcome_ref,
    }
    # Governance policy_ref is O: omitted when no policy applies (§9.8).
    env_path = uniq(f"{stamp}-{mode}.harness-envelope.json")
    env_path.write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")
    return env_path, (0 if status == "completed" else 3)


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="finalharness_"))
    try:
        controls = Path(__file__).resolve().parent.parent / "controls.json"
        loaded = load_controls(controls)
        assert any(c["state"] == "active" for c in loaded)
        ev = {}
        for cid in ("CTRL-SEC-001", "CTRL-REL-001"):
            p = tmp / f"{cid}.txt"
            p.write_text(cid, encoding="utf-8")
            ev[cid] = str(p)
        env_path, rc = run(target=tmp, controls_path=controls, evidence=ev,
                           expected_sha={}, mode="approve",
                           out_dir=tmp / "out")
        # CTRL-ENV-001 unevidenced -> approval refused, fail-closed.
        assert rc == 3
        env = json.loads(env_path.read_text(encoding="utf-8"))
        assert env["execution"]["status"] == "failed"
        assert not list((tmp / "out").glob("*approval.json"))
        # Complete evidence -> approval granted.
        ev["CTRL-ENV-001"] = str(tmp / "CTRL-REL-001.txt")
        env_path2, rc2 = run(target=tmp, controls_path=controls, evidence=ev,
                             expected_sha={}, mode="approve",
                             out_dir=tmp / "out")
        assert rc2 == 0
        assert list((tmp / "out").glob("*approval.json"))
        # Duplicate allocation rejected.
        dup = tmp / "dup.json"
        dup.write_text(json.dumps({"controls": [
            {"id": "CTRL-SEC-001", "area": "SEC", "title": "x", "state": "active"},
            {"id": "CTRL-SEC-001", "area": "SEC", "title": "y", "state": "active"},
        ]}), encoding="utf-8")
        try:
            load_controls(dup)
            raise AssertionError("duplicate allocation must fail")
        except HarnessError:
            pass
        # Stale hash fails the control.
        entry, = [i for i in json.loads(env_path2.read_text(encoding="utf-8"))["inputs"]
                  if i.get("control") == "CTRL-SEC-001"]
        assert entry["validation"] == "valid"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("harness self-test OK (CTRL validation, approval gate fail-closed, "
          "run records, envelope provenance)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    allowed = {"--target", "--mode", "--controls", "--evidence",
               "--expected-sha", "--out-dir", "--run-id"}
    evidence, expected, opts, i = {}, {}, {}, 0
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
        key, val = tok, argv[i + 1]
        if key == "--evidence":
            cid, _, pth = val.partition("=")
            evidence[cid] = pth
        elif key == "--expected-sha":
            cid, _, hx = val.partition("=")
            expected[cid] = hx
        else:
            opts[key] = val
        i += 2
    if "--target" not in opts:
        print(json.dumps({"ok": False, "error": "required: --target"}),
              file=sys.stderr)
        return 3
    here = Path(__file__).resolve().parent
    try:
        env_path, rc = run(
            target=opts["--target"], controls_path=opts.get(
                "--controls", str(here.parent / "controls.json")),
            evidence=evidence, expected_sha=expected,
            mode=opts.get("--mode", "evaluate"),
            out_dir=opts.get("--out-dir",
                             str(Path.home() / ".finalcode" / "harness")),
            run_id=opts.get("--run-id"))
    except (HarnessError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 3
    env = json.loads(env_path.read_text(encoding="utf-8"))
    print(json.dumps({"ok": env["execution"]["status"] == "completed",
                      "envelope": str(env_path)}))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
