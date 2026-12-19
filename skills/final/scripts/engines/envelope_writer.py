#!/usr/bin/env python3
"""FinalCode envelope sidecar writer (B-7, P3a; stdlib only).

Writes the additive ``final.envelope/1.0`` sidecar for one completed
FinalCode execution, downstream of verdict capture. The writer consumes the
exact captured ``verdict.py`` stdout bytes, hashes those exact bytes, and
derives the B-5 lifecycle state without interpreting the domain verdict.
It never re-serializes, modifies, or replaces the verdict artifact: the
verdict JSON/stdout remains the verdict of record, byte-identical whether
or not this writer runs. This module is capability-local FinalCode code;
it is not a shared runtime writer and imposes no dependency on callers.

Canonical contract: specs/final/envelope/1.envelope.md (§§1-9).

Usage:
    python3 envelope_writer.py --self-test
    python3 envelope_writer.py --verdict-file VERDICT.json --exit-code N \\
        [--exit-kind process|reported] [--mode MODE] [--target REPO] \\
        [--profile NAME] [--findings PATH] [--report PATH] \\
        [--out-dir DIR] [--run-id ID] [--reason TEXT]
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode = True  # never leave __pycache__ in the skill source tree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from artifact_policy import (  # noqa: E402
    ArtifactPolicyError,
    artifact_path,
    default_output_dir,
    prepare_output_dir,
)
from profile_resolution import PROFILES, canonical_profile, resolve_profile  # noqa: E402
from validate_findings import validate as _schema_validate  # noqa: E402

CAPABILITY = "final.verification"
CONTRACT_VERSION = "final.envelope/1.0"
PRODUCT_VERSION = "0.1.0"
# Mirror of this capability's B-4 declaration in specs/final/registry.json
# (final.verification -> final.envelope implemented "1"; no supported reader claim).
# produced_by.version selection (envelope spec §9.9): shared-contract
# artifacts use the declared implemented version below; producer-native
# artifacts (no registered shared contract) use PRODUCT_VERSION fallback.
DECLARED_IMPLEMENTED = {"final.envelope": "1"}
LIFECYCLE = ("not_started", "running", "completed", "failed", "aborted", "partial")


class EnvelopeWriterError(Exception):
    """Raised when a truthful envelope cannot be produced."""


def _ts(dt=None):
    dt = dt or datetime.datetime.now(datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _reference(path, run_id, data=None, ts=None, contract_id=None):
    """Build a B-6 reference over the exact bytes of *path* (read if needed).

    ``contract_id`` names the registered shared contract the artifact
    conforms to; when given, ``produced_by.version`` is the declared
    ``implemented`` version for that contract (§9.9 primary rule) and an
    undeclared contract id fails honestly. When omitted, the artifact is
    producer-native and the §9.9 product-version fallback applies.
    """
    p = Path(path)
    raw = p.read_bytes() if data is None else data
    if contract_id is None:
        version = PRODUCT_VERSION
    elif contract_id in DECLARED_IMPLEMENTED:
        version = DECLARED_IMPLEMENTED[contract_id]
    else:
        raise EnvelopeWriterError(
            f"cannot identify contract for reference: {contract_id!r} is "
            "not in this capability's B-4 declaration")
    return {
        "uri": str(p.resolve()),
        "sha256": _sha256(raw),
        "produced_by": {
            "capability": CAPABILITY,
            "version": version,
            "run_id": run_id,
        },
        "ts": ts or _ts(),
    }


def _findings_input(path, run_id, expected_sha256=None):
    """Build the §9.7 inputs[] entry for the findings file (B-2/B-3 rules).

    Returns (entry, limitation_or_None). Order per B-3: reachable → hash →
    parseable. ``valid`` is claimed only after a successful structural parse
    (bare list, or object with a ``findings`` list — the shapes verdict.py
    accepts); hash mismatch against an expected recorded hash short-circuits
    to ``stale-hash`` before parsing.
    """
    p = Path(path)
    if not p.is_file():
        return {"uri": str(p.resolve()), "validation": "missing"}, \
            "findings input missing"
    try:
        raw = p.read_bytes()
    except OSError as exc:
        return {"uri": str(p.resolve()), "validation": "unavailable"}, \
            f"findings input unavailable: {exc}"
    entry = _reference(p, run_id, data=raw)
    if expected_sha256 is not None and entry["sha256"] != expected_sha256:
        entry["validation"] = "stale-hash"
        return entry, "findings input stale-hash (recorded hash mismatch)"
    try:
        data = json.loads(raw.decode("utf-8"))
        container_ok = isinstance(data, list) or (
            isinstance(data, dict) and isinstance(data.get("findings"), list))
    except (UnicodeDecodeError, json.JSONDecodeError):
        container_ok = False
    if not container_ok:
        entry["validation"] = "malformed"
        return entry, "findings input malformed"
    # Full B-2 meaning of ``valid``: schema checks must also pass (the
    # standalone-writer gap recorded as the P3a F-3 reservation is closed
    # here by gating on validate_findings schema validation).
    items = data if isinstance(data, list) else data["findings"]
    try:
        schema_errors = _schema_validate(items)
    except (TypeError, AttributeError, KeyError) as exc:
        entry["validation"] = "malformed"
        return entry, f"findings input malformed: {exc}"
    if schema_errors:
        entry["validation"] = "malformed"
        return entry, f"findings input malformed: {schema_errors[0]}"
    entry["validation"] = "valid"
    return entry, None


def _git_state(target):
    """(commit, dirty) via read-only git queries; (None, None) if unavailable."""
    try:
        rev = subprocess.run(
            ["git", "-C", str(target), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10, check=True)
        commit = rev.stdout.strip() or None
        st = subprocess.run(
            ["git", "-C", str(target), "status", "--porcelain"],
            capture_output=True, text=True, timeout=10, check=True)
        dirty = bool(st.stdout.strip())
        return commit, dirty
    except (OSError, subprocess.SubprocessError):
        return None, None


def _parse_verdict(raw):
    """Return (result_dict_or_none, limitation_if_unparseable)."""
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"verdict capture unparseable: {exc}"
    if not isinstance(data, dict):
        return None, "verdict capture is not a JSON object"
    return data, None


def build_envelope(*, verdict_bytes=None, exit_code=None, exit_kind="process",
                   mode="certify", target=".", profile=None, findings_path=None,
                   findings_expected_sha256=None,
                   extra_outputs=(), reason=None, run_id=None, now=None):
    """Build the envelope dict plus the outcome bytes to reference.

    Returns (envelope_dict, outcome_path_or_none, outcome_bytes).
    When no captured verdict bytes are supplied (not-started/aborted
    pre-execution states), a generated error document artifact is produced
    as the outcome record per envelope spec §9.6; its bytes are returned so
    the caller writes them verbatim before referencing their hash.
    """
    run_id = run_id or str(uuid.uuid4())
    ts = _ts(now)
    result, parse_limitation = (None, None)
    if verdict_bytes is not None:
        result, parse_limitation = _parse_verdict(verdict_bytes)

    resolved_profile = None
    if profile is not None:
        try:
            resolved_profile = canonical_profile(profile)
        except Exception:
            resolved_profile = None
        if resolved_profile is None:
            raise EnvelopeWriterError(
                f"unknown profile {profile!r}: not in the closed catalog")
    elif result is not None and result.get("profile"):
        resolved_profile = str(result["profile"])
        if resolved_profile not in PROFILES:
            raise EnvelopeWriterError(
                f"verdict profile {resolved_profile!r} not in closed catalog")
    else:
        resolved_profile = resolve_profile()["profile"]

    limitations = []
    error_doc = None
    if verdict_bytes is None:
        status = "not_started" if reason is None else "aborted"
        if reason is None:
            reason = "execution not started"
            status = "not_started"
        error_doc = {"error": reason, "status": status}
        outcome_bytes = (json.dumps(error_doc, indent=2) + "\n").encode("utf-8")
        limitations.append(reason)
        exit_value, exit_k = None, None
    else:
        outcome_bytes = verdict_bytes
        if result is not None and result.get("verdict"):
            # Valid outcome artifact exists: B-5 completed (domain verdict,
            # favorable or not, is irrelevant to lifecycle state).
            status = "completed"
            limitations = [str(x) for x in result.get("limitations", [])]
            exit_value, exit_k = exit_code, exit_kind
        else:
            status = "failed"
            reason_text = (result.get("error") if result else None) \
                or parse_limitation or "outcome-invalid"
            limitations = [str(x) for x in result.get("limitations", [])] \
                if result else []
            if reason_text not in limitations:
                limitations.append(str(reason_text))
            reason = str(reason_text)
            exit_value, exit_k = exit_code, exit_kind

    commit, dirty = _git_state(target)
    envelope = {
        "envelope": CONTRACT_VERSION,
        "capability": CAPABILITY,
        "run_id": run_id,
        "target": {
            "root": str(Path(target).resolve()),
            "state": {"commit": commit, "dirty": dirty},
        },
        "mode": str(mode).strip().lower(),
        "outputs": [],
        "execution": {
            "status": status,
            "exit_code": {"value": exit_value, "kind": exit_k},
            "reason": reason if status in ("failed", "aborted",
                                            "not_started") else None,
        },
        "limitations": limitations,
        "policy_ref": resolved_profile,
    }
    if findings_path is not None:
        entry, limitation = _findings_input(
            findings_path, run_id, findings_expected_sha256)
        envelope["inputs"] = [entry]
        if limitation and limitation not in limitations:
            limitations.append(limitation)
    else:
        envelope["inputs"] = []
    return envelope, outcome_bytes, ts


def write_sidecar(*, verdict_path=None, exit_code=None, exit_kind="process",
                  mode="certify", target=".", profile=None,
                  findings_path=None, findings_expected_sha256=None,
                  extra_outputs=(), reason=None,
                  run_id=None, out_dir=None, authorized_target=False,
                  authorized_repo=False):
    """Write the envelope sidecar next to the captured verdict artifact.

    Returns the sidecar Path. The verdict file is only read, never written.
    Raises EnvelopeWriterError (nothing written) or ArtifactPolicyError.
    """
    verdict_bytes = Path(verdict_path).read_bytes() \
        if verdict_path is not None else None
    envelope, outcome_bytes, ts = build_envelope(
        verdict_bytes=verdict_bytes, exit_code=exit_code,
        exit_kind=exit_kind, mode=mode, target=target, profile=profile,
        findings_path=findings_path,
        findings_expected_sha256=findings_expected_sha256,
        extra_outputs=extra_outputs,
        reason=reason, run_id=run_id)

    base = Path(out_dir) if out_dir is not None else default_output_dir()
    base = prepare_output_dir(base, target_repo=target, mode=mode,
                              authorized_target=authorized_target,
                              authorized_repo=authorized_repo)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")

    # Outcome artifact: the captured verdict bytes themselves when present;
    # otherwise the generated error document (§9.6). Written verbatim.
    if verdict_path is not None:
        outcome_path = Path(verdict_path)
    else:
        outcome_path = base / f"{stamp}-{mode}.error.json"
        n = 1
        while outcome_path.exists():  # never overwrite
            n += 1
            outcome_path = base / f"{stamp}-{mode}.error-{n}.json"
        outcome_path.write_bytes(outcome_bytes)

    outcome_ref = _reference(outcome_path, envelope["run_id"],
                             data=outcome_bytes, ts=ts)
    envelope["outcome_ref"] = outcome_ref
    envelope["outputs"] = [outcome_ref]
    for extra in extra_outputs:
        envelope["outputs"].append(
            _reference(extra, envelope["run_id"], ts=ts))

    sidecar = artifact_path(base, "ENVELOPE", target_repo=target, mode=mode,
                            authorized_target=authorized_target,
                            authorized_repo=authorized_repo,
                            substitutions={"timestamp": stamp})
    candidate, n = sidecar, 1
    while candidate.exists():  # never overwrite existing artifacts
        n += 1
        candidate = sidecar.with_name(
            sidecar.name.replace(".envelope.json", f".envelope-{n}.json"))
    candidate.write_text(json.dumps(envelope, indent=2) + "\n",
                         encoding="utf-8")
    return candidate


def self_test():
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="final_envelope_writer_"))
    try:
        repo_dir = tmp / "repo"
        repo_dir.mkdir()
        out = tmp / "out"
        att = tmp / "attestation.json"
        att.write_text(json.dumps(
            {"gates_executed": ["architecture"],
             "security_exception": "self-test fixture: bypass path (P21)"}),
            encoding="utf-8")
        findings = tmp / "findings.json"
        findings.write_text("[]", encoding="utf-8")
        verdict_py = Path(__file__).resolve().parent / "verdict.py"

        def run_verdict(fpath, *extra):
            proc = subprocess.run(
                [sys.executable, str(verdict_py), str(fpath), *extra],
                capture_output=True)
            return proc.returncode, proc.stdout

        # completed (domain READY via authorized BYPASSED branch, P21):
        # lifecycle completed, verdict untouched.
        rc, raw = run_verdict(findings, "--proposed", "READY TO SHIP",
                              "--profile", "library",
                              "--gate-attestation", str(att))
        vfile = tmp / "verdict-ready.json"
        vfile.write_bytes(raw)
        before = vfile.read_bytes()
        side = write_sidecar(verdict_path=vfile, exit_code=rc, mode="certify",
                             target=repo_dir, profile="library",
                             findings_path=findings, out_dir=out)
        env = json.loads(side.read_text(encoding="utf-8"))
        assert vfile.read_bytes() == before, "verdict bytes must be untouched"
        assert env["execution"]["status"] == "completed"
        assert env["execution"]["exit_code"] == {"value": 0, "kind": "process"}
        assert env["outcome_ref"]["sha256"] == _sha256(before)
        assert env["outcome_ref"]["uri"] == str(vfile.resolve())
        assert env["policy_ref"] == "Library", env["policy_ref"]
        assert env["inputs"][0]["validation"] == "valid"
        assert env["capability"] == "final.verification"
        assert env["target"]["state"]["commit"] is None  # tmp is not a repo

        # domain NOT READY is still lifecycle completed (B-5).
        crit = tmp / "findings-critical.json"
        crit.write_text(json.dumps([{
            "id": "FC-SEC-001", "severity": "Critical",
            "status": "Confirmed", "category": "Security",
            "classification": "Security Vulnerability", "evidence": "e",
            "affected_files": ["a"], "impact": "i", "root_cause": "r",
            "preventive_recommendation": "p", "recommended_fix": "x",
            "verification_method": "v", "confidence": "High"}]),
            encoding="utf-8")
        rc2, raw2 = run_verdict(crit, "--proposed", "READY TO SHIP",
                                "--profile", "api",
                                "--gate-attestation", str(att))
        v2 = tmp / "verdict-notready.json"
        v2.write_bytes(raw2)
        side2 = write_sidecar(verdict_path=v2, exit_code=rc2, mode="certify",
                              target=repo_dir, profile="api", out_dir=out)
        env2 = json.loads(side2.read_text(encoding="utf-8"))
        assert env2["execution"]["status"] == "completed"  # NOT READY != failed
        assert env2["execution"]["exit_code"]["value"] == 2

        # failed(outcome-invalid): error JSON captured -> failed, never completed.
        bad = tmp / "findings-bad.json"
        bad.write_text(json.dumps([{"id": "FC-SEC-001"}]), encoding="utf-8")
        rc3, raw3 = run_verdict(bad, "--gate-attestation", str(att))
        v3 = tmp / "verdict-error.json"
        v3.write_bytes(raw3)
        side3 = write_sidecar(verdict_path=v3, exit_code=rc3, mode="certify",
                              target=repo_dir, profile="api", out_dir=out)
        env3 = json.loads(side3.read_text(encoding="utf-8"))
        assert env3["execution"]["status"] == "failed"
        assert env3["execution"]["reason"]
        assert env3["outcome_ref"]["sha256"] == _sha256(raw3)

        # no verdict capture at all: generated error artifact, not_started.
        side4 = write_sidecar(verdict_path=None, mode="inspect", target=repo_dir,
                              profile="api", out_dir=out)
        env4 = json.loads(side4.read_text(encoding="utf-8"))
        assert env4["execution"]["status"] == "not_started"
        assert env4["execution"]["exit_code"] == {"value": None, "kind": None}
        assert env4["outputs"][0]["uri"].endswith(".error.json")
        assert Path(env4["outcome_ref"]["uri"]).is_file()

        # never-overwrite: second sidecar in same second gets a suffix.
        side5 = write_sidecar(verdict_path=vfile, exit_code=0, mode="certify",
                              target=repo_dir, profile="api", out_dir=out)
        assert side5 != side and side5.exists() and side.exists()

        # F-2: produced_by.version selection (§9.9).
        native = _reference(vfile, "run-x")
        assert native["produced_by"]["version"] == PRODUCT_VERSION
        shared = _reference(side, "run-x", contract_id="final.envelope")
        assert shared["produced_by"]["version"] == "1", shared
        try:
            _reference(side, "run-x", contract_id="final.bogus")
            raise AssertionError("undeclared contract id must fail")
        except EnvelopeWriterError:
            pass

        # F-3: findings validation is parse-gated, never existence-only.
        bad_findings = tmp / "findings-malformed.json"
        bad_findings.write_text("not json{{{", encoding="utf-8")
        entry, lim = _findings_input(bad_findings, "run-x")
        assert entry["validation"] == "malformed" and "sha256" in entry
        entry, lim = _findings_input(tmp / "absent.json", "run-x")
        assert entry["validation"] == "missing" and "sha256" not in entry
        assert lim == "findings input missing"
        locked = tmp / "findings-locked.json"
        locked.write_text("[]", encoding="utf-8")
        locked.chmod(0o000)
        try:
            entry, lim = _findings_input(locked, "run-x")
            assert entry["validation"] == "unavailable", entry
        finally:
            locked.chmod(0o644)
        entry, lim = _findings_input(findings, "run-x",
                                     expected_sha256="0" * 64)
        assert entry["validation"] == "stale-hash"
        entry, lim = _findings_input(findings, "run-x",
                                     expected_sha256=_sha256(
                                         findings.read_bytes()))
        assert entry["validation"] == "valid"
        # Schema-invalid (container parses, fields wrong) must not be valid.
        schema_bad = tmp / "findings-schema-bad.json"
        schema_bad.write_text(json.dumps([{"id": 123}]), encoding="utf-8")
        entry, lim = _findings_input(schema_bad, "run-x")
        assert entry["validation"] == "malformed", entry
        assert lim and "malformed" in lim

        # F-1: the canonical workflow actually invokes this writer.
        skill_text = (Path(__file__).resolve().parents[2]
                      / "SKILL.md").read_text(encoding="utf-8")
        assert "envelope_writer.py" in skill_text
        assert "--verdict-file" in skill_text and "--exit-code" in skill_text
        assert "envelope sidecar not produced" in skill_text

        # unknown profile fails honestly, writing nothing new.
        out_before = sorted(p.name for p in out.iterdir())
        try:
            write_sidecar(verdict_path=vfile, exit_code=0, mode="certify",
                          target=repo_dir, profile="no-such-profile", out_dir=out)
            raise AssertionError("unknown profile must fail")
        except EnvelopeWriterError:
            pass
        assert sorted(p.name for p in out.iterdir()) == out_before
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("envelope_writer self-test OK (B-5 lifecycle gating, B-6 hash over "
          "exact bytes, never-overwrite, verdict untouched)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0

    allowed = {"--verdict-file", "--exit-code", "--exit-kind", "--mode",
               "--target", "--profile", "--findings", "--findings-sha256",
               "--reason", "--run-id", "--out-dir"}
    opts = {}
    i = 0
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

    def opt(flag, default=None):
        return opts.get(flag, default)

    try:
        sidecar = write_sidecar(
            verdict_path=opt("--verdict-file"),
            exit_code=int(opt("--exit-code", "0")),
            exit_kind=opt("--exit-kind", "process"),
            mode=opt("--mode", "certify"),
            target=opt("--target", "."),
            profile=opt("--profile"),
            findings_path=opt("--findings"),
            findings_expected_sha256=opt("--findings-sha256"),
            reason=opt("--reason"),
            run_id=opt("--run-id"),
            out_dir=opt("--out-dir"),
        )
    except (EnvelopeWriterError, ArtifactPolicyError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 3
    print(json.dumps({"ok": True, "envelope": str(sidecar)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
