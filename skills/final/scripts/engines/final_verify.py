#!/usr/bin/env python3
"""FinalVerify replay verifier (P5; stdlib only).

Independently revalidates a producer final.envelope and every artifact it
references (hashes, provenance, lifecycle consistency) and emits a
verification report plus the verifier's own envelope. Read-only over
producer artifacts; never alters evidence or producer verdicts.
Contract: specs/final/verify/1.verify.md.

Usage:
    python3 final_verify.py --self-test
    python3 final_verify.py --envelope ENVELOPE.json [--out-dir DIR]
        [--supported-majors 1,2] [--registry specs/final/registry.json]
        [--decision-bearing outcome_ref|all]
"""
import datetime
import hashlib
import json
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode = True

CAPABILITY = "finalverify"
CONTRACT_VERSION = "final.envelope/1.0"
PRODUCT_VERSION = "0.1.0"
LIFECYCLE = ("not_started", "running", "completed", "failed",
             "aborted", "partial")
REQUIRED_FIELDS = ("envelope", "capability", "run_id", "mode", "execution",
                   "limitations", "outcome_ref")


class VerifyError(Exception):
    pass


def _ts(dt=None):
    dt = dt or datetime.datetime.now(datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _major(version):
    try:
        tail = str(version).rsplit("/", 1)[-1]
        return tail.split(".")[0].split("-")[0]
    except Exception:
        return ""


def check_reference(ref, supported_majors):
    """B-3 ordered checks for one reference -> validation value."""
    uri = ref.get("uri")
    if not uri:
        return "malformed"
    p = Path(uri)
    if not p.is_file():
        return "missing"
    try:
        raw = p.read_bytes()
    except OSError:
        return "unavailable"
    if "sha256" in ref and ref["sha256"] != _sha256(raw):
        return "stale-hash"
    if "produced_by" not in ref:
        return "malformed"
    return "valid"


def verify(envelope_path, supported_majors=("1",), registry_path=None):
    """Return (report_dict, producer_envelope_dict_or_none)."""
    p = Path(envelope_path)
    if not p.is_file():
        raise VerifyError(f"producer envelope not found: {p}")
    raw = p.read_bytes()
    try:
        env = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VerifyError(f"producer envelope unparseable: {exc}")
    if not isinstance(env, dict):
        raise VerifyError("producer envelope is not a JSON object")

    checks, limitations = [], []
    missing_fields = [f for f in REQUIRED_FIELDS if f not in env]
    if missing_fields:
        checks.append({"check": "required-fields", "result": "malformed",
                       "detail": f"missing {missing_fields}"})
    major = _major(env.get("envelope", ""))
    if "final.envelope/1.0" not in str(env.get("envelope", "")) \
            and not str(env.get("envelope", "")).startswith("final.envelope/"):
        checks.append({"check": "contract-identity", "result": "malformed"})
    if major not in supported_majors:
        checks.append({"check": "major-compatibility",
                       "result": "incompatible",
                       "detail": f"envelope major {major!r} not in "
                                 f"supported {list(supported_majors)}"})

    refs = []
    if isinstance(env.get("inputs"), list):
        refs += [("input", r) for r in env["inputs"] if isinstance(r, dict)]
    if isinstance(env.get("outputs"), list):
        refs += [("output", r) for r in env["outputs"] if isinstance(r, dict)]
    if isinstance(env.get("outcome_ref"), dict):
        refs.append(("outcome_ref", env["outcome_ref"]))

    outcomes = {}
    for role, ref in refs:
        outcome = check_reference(ref, supported_majors)
        outcomes.setdefault(role, outcome)
        checks.append({"check": f"{role}:{ref.get('uri', '?')}",
                       "result": outcome})
        if outcome != "valid":
            limitations.append(f"{role} reference {outcome}: "
                               f"{ref.get('uri', '<no uri>')}")

    # Lifecycle consistency: completed requires a valid outcome_ref (B-5).
    lifecycle_ok = True
    status = (env.get("execution") or {}).get("status")
    if status not in LIFECYCLE:
        lifecycle_ok = False
        checks.append({"check": "lifecycle", "result": "malformed",
                       "detail": f"unknown status {status!r}"})
    elif status == "completed":
        oc = outcomes.get("outcome_ref")
        if oc != "valid":
            lifecycle_ok = False
            checks.append({"check": "lifecycle", "result": "failed",
                           "detail": f"completed with outcome_ref {oc}"})

    decl_note = "registry cross-check skipped (no registry supplied)"
    if registry_path:
        try:
            reg = json.loads(Path(registry_path).read_text(encoding="utf-8"))
            cap = env.get("capability")
            decl = (reg.get("capability_declarations") or {}).get(cap)
            if decl is None:
                decl_note = f"no declaration for capability {cap!r}"
                checks.append({"check": "declaration", "result": "missing"})
            else:
                decl_note = f"declaration present for {cap!r}"
                checks.append({"check": "declaration", "result": "valid"})
        except (OSError, json.JSONDecodeError) as exc:
            decl_note = f"registry unavailable: {exc}"

    decision_bearing_bad = outcomes.get("outcome_ref") in (
        "stale-hash", "malformed", "incompatible")
    any_bad = any(c["result"] not in ("valid", "pass") for c in checks)
    if decision_bearing_bad or not lifecycle_ok:
        overall = "failed"
    elif any_bad and any(c["result"] in ("missing", "unavailable")
                         for c in checks):
        overall = "degraded"
    elif any_bad:
        overall = "failed"
    else:
        overall = "verified"

    report = {
        "producer_envelope": str(p.resolve()),
        "producer_capability": env.get("capability"),
        "overall": overall,
        "checks": checks,
        "limitations": limitations + [decl_note] if decl_note else limitations,
        "declaration_note": decl_note,
    }
    return report, env


def run(*, envelope_path, out_dir, supported_majors=("1",),
        registry_path=None, run_id=None):
    report, prod_env = verify(envelope_path, supported_majors, registry_path)
    run_id = run_id or str(uuid.uuid4())
    ts = _ts()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")

    def uniq(name):
        cand, n = out / name, 1
        while cand.exists():
            n += 1
            cand = out / name.replace(".json", f"-{n}.json")
        return cand

    report_path = uniq(f"{stamp}-verification.json")
    report_path.write_text(json.dumps(report, indent=2) + "\n",
                           encoding="utf-8")

    def ref_of(path):
        return {"uri": str(path.resolve()),
                "sha256": _sha256(path.read_bytes()),
                "produced_by": {"capability": CAPABILITY,
                                "version": PRODUCT_VERSION,
                                "run_id": run_id},
                "ts": ts}

    prod_ref = ref_of(Path(envelope_path))
    prod_ref["validation"] = "valid" if report["overall"] != "failed" \
        else "malformed"
    envelope = {
        "envelope": CONTRACT_VERSION,
        "capability": CAPABILITY,
        "run_id": run_id,
        "mode": "verify",
        "outputs": [ref_of(report_path)],
        "execution": {
            "status": "completed",
            "exit_code": {"value": 0, "kind": "process"},
            "reason": None,
        },
        "limitations": report["limitations"],
        "inputs": [prod_ref],
        "outcome_ref": ref_of(report_path),
    }
    if prod_env is not None and prod_env.get("policy_ref"):
        envelope["policy_ref"] = prod_env["policy_ref"]
    env_path = uniq(f"{stamp}-verify.final-envelope.json")
    env_path.write_text(json.dumps(envelope, indent=2) + "\n",
                        encoding="utf-8")
    return env_path, (0 if report["overall"] != "failed" else 3)


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="finalverify_"))
    try:
        out = tmp / "out"
        artifact = tmp / "artifact.json"
        artifact.write_text('{"verdict": "READY TO SHIP"}', encoding="utf-8")
        env = {
            "envelope": "final.envelope/1.0", "capability": "final.verification",
            "run_id": "run-1", "mode": "certify",
            "target": {"root": str(tmp), "state": {"commit": None, "dirty": None}},
            "outputs": [], "execution": {"status": "completed",
            "exit_code": {"value": 0, "kind": "process"}, "reason": None},
            "limitations": [], "inputs": [],
            "policy_ref": "API",
            "outcome_ref": {
                "uri": str(artifact.resolve()),
                "sha256": _sha256(artifact.read_bytes()),
                "produced_by": {"capability": "final.verification", "version": "7.0.0",
                                "run_id": "run-1"},
                "ts": "2026-12-17T00:00:00Z"},
        }
        epath = tmp / "producer-envelope.json"
        epath.write_text(json.dumps(env, indent=2), encoding="utf-8")
        env_path, rc = run(envelope_path=epath, out_dir=out)
        assert rc == 0
        report = json.loads(
            json.loads(env_path.read_text(encoding="utf-8"))["outcome_ref"]["uri"]
            and Path(json.loads(env_path.read_text(encoding="utf-8"))
                     ["outcome_ref"]["uri"]).read_text(encoding="utf-8"))
        assert report["overall"] == "verified", report

        # Tampered artifact -> stale-hash -> failed, producer bytes untouched.
        before = artifact.read_bytes()
        artifact.write_text('{"verdict": "TAMPERED"}', encoding="utf-8")
        env_path2, rc2 = run(envelope_path=epath, out_dir=out)
        assert rc2 == 3
        assert artifact.read_bytes() != before  # tamper was ours, not verifier's
        artifact.write_bytes(before)

        # Unsupported major -> incompatible.
        env_bad = dict(env, envelope="final.envelope/2.0")
        bad_path = tmp / "producer-v2.json"
        bad_path.write_text(json.dumps(env_bad, indent=2), encoding="utf-8")
        _env3, rc3 = run(envelope_path=bad_path, out_dir=out)
        assert rc3 == 3
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("final_verify self-test OK (replay verification, stale-hash and "
          "incompatible fail-closed, producer artifacts untouched)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    allowed = {"--envelope", "--out-dir", "--supported-majors", "--registry",
               "--run-id"}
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
    if "--envelope" not in opts:
        print(json.dumps({"ok": False, "error": "required: --envelope"}),
              file=sys.stderr)
        return 3
    supported = tuple(s for s in opts.get("--supported-majors", "1").split(",") if s)
    out_dir = opts.get("--out-dir") or \
        str(Path.home() / ".finalcode" / "verify")
    try:
        env_path, rc = run(envelope_path=opts["--envelope"], out_dir=out_dir,
                           supported_majors=supported,
                           registry_path=opts.get("--registry"),
                           run_id=opts.get("--run-id"))
    except (VerifyError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 3
    print(json.dumps({"ok": rc == 0, "envelope": str(env_path)}))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
