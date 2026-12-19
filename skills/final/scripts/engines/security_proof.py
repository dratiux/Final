#!/usr/bin/env python3
"""Security proof component (P21; ADR-001/002 as resolved in P20.4.2/P20.5).

Dedicated trusted-verification component between the verdict decision and the
FinalSecurity scanner. It:

- resolves the protected installation (Class 1) or falls back to the sibling
  scanner in the same skills tree (Class 0, diagnostic only);
- invokes the scanner in an isolated interpreter (`-I -B`, scrubbed env,
  fixed argv, neutral cwd) — never trusting caller-supplied attestations;
- emits a `final.security-proof/1` artifact binding run_id, target identity,
  report/envelope digests, manifest digest, scanner + proof-component digests,
  pattern-set digest, scope counts, and trust_class;
- verifies bundles (schema, digest chain, run binding, completeness, and —
  when a target is supplied — T4 current-target reconciliation).

Trust classes: "protected" (different-owner installation, digest-verified)
may authorize trusted Security PASS; anything else is "unprotected"
(diagnostic only) and can never authorize READY via the PASS branch.
Hashes prove integrity, not authenticity (envelope spec §6); the class-1
guarantee rests on installation ownership, not on hash secrecy.

Usage:
    python3 security_proof.py scan --target REPO --out-dir DIR
        [--protected-root DIR]
    python3 security_proof.py verify --proof PROOF.json [--target REPO]
        [--require-trusted]
    python3 security_proof.py --self-test
Exit codes: 0 = operation succeeded (scan ran / bundle verified to requested
level), 3 = invalid/untrusted result or unavailable scanner. Stdlib only.
"""
import datetime
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.dont_write_bytecode = True

PROOF_ARTIFACT = "final.security-proof/1"
PROOF_COMPONENT_VERSION = "1"
DEFAULT_PROTECTED_ROOT = Path("/usr/local/lib/final-trusted")

TCB_FILES = (
    "verdict.py",
    "security_proof.py",
    "final_security.py",
    "validate_findings.py",
    "profile_resolution.py",
    "approval_auth.py",
    "gate_evaluator.py",
)
# Supporting files the TCB reads at runtime (criteria + judgment references).
TCB_EXTRAS = (
    "rules/gate-criteria.json",
    "references/gates.md",
    "references/security-gate.md",
)


def _ts():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _load_scanner_module(scanner_path):
    spec = importlib.util.spec_from_file_location(
        "final_security_scanner", str(scanner_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pattern_digest_for(scanner_path):
    mod = _load_scanner_module(scanner_path)
    return _sha256(json.dumps([[n, p.pattern] for n, p in mod.PATTERNS],
                              separators=(",", ":"), ensure_ascii=True).encode("utf-8"))


def classify_installation(root, euid=None):
    """Classify a protected root. Returns (trust_class, reasons, metadata).

    Class 1 requires ALL of: root exists and is a real directory owned by a
    different uid than euid with no group/other write; install-metadata.json
    present and parseable; every TCB file present, regular (not symlink),
    different-owner, not group/world-writable, digest-matching metadata;
    interpreter present, different-owner, digest-matching. Anything else is
    Class 0 ("unprotected") with reasons — never an exception.
    """
    reasons = []
    if root is None:
        return "unprotected", ["no protected root configured"], None
    root = Path(root)
    euid = os.geteuid() if euid is None else euid
    try:
        root_st = os.lstat(root)
    except OSError:
        return "unprotected", [f"protected root missing: {root}"], None
    import stat as _stat
    if root.is_symlink() or not _stat.S_ISDIR(root_st.st_mode):
        return "unprotected", ["protected root is not a real directory"], None
    if root_st.st_uid == euid:
        reasons.append("protected root owned by caller uid (same-uid writable)")
    if root_st.st_mode & 0o022:
        reasons.append("protected root is group/world writable")
    meta_path = root / "install-metadata.json"
    try:
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return "unprotected", reasons + [f"install metadata unreadable: {exc}"], None
    files = metadata.get("files") or {}
    for rel in TCB_FILES + TCB_EXTRAS:
        if rel not in files:
            reasons.append(f"metadata missing TCB component: {rel}")
            continue
        p = root / rel
        try:
            st = os.lstat(p)
        except OSError:
            reasons.append(f"TCB component missing: {rel}")
            continue
        if p.is_symlink() or not _stat.S_ISREG(st.st_mode):
            reasons.append(f"TCB component not a regular file: {rel}")
            continue
        if st.st_uid == euid:
            reasons.append(f"TCB component owned by caller uid: {rel}")
        if st.st_mode & 0o022:
            reasons.append(f"TCB component group/world writable: {rel}")
        try:
            digest = _sha256(p.read_bytes())
        except OSError as exc:
            reasons.append(f"TCB component unreadable: {rel} ({exc})")
            continue
        if digest != files[rel]:
            reasons.append(f"TCB component digest mismatch: {rel}")
    interp = metadata.get("interpreter") or {}
    ipath = interp.get("path")
    if not ipath:
        reasons.append("metadata missing interpreter path")
    else:
        try:
            st = os.lstat(ipath)
            if st.st_uid == euid:
                reasons.append("interpreter owned by caller uid")
            if _sha256(Path(ipath).read_bytes()) != interp.get("sha256"):
                reasons.append("interpreter digest mismatch")
        except OSError as exc:
            reasons.append(f"interpreter unavailable: {exc}")
    if reasons:
        return "unprotected", reasons, metadata
    return "protected", [], metadata


def _sibling_scanner():
    # The scanner is a sibling engine in this skill's engines/ directory.
    return Path(__file__).resolve().parent / "final_security.py"


def resolve_scanner(protected_root=None):
    """(scanner_path, trust_class, reasons, metadata).

    Class 1 only when classify_installation passes on the protected root.
    Otherwise the sibling scanner in this skills tree (Class 0 diagnostic).
    """
    root = Path(protected_root) if protected_root else DEFAULT_PROTECTED_ROOT
    trust, reasons, metadata = classify_installation(root)
    if trust == "protected":
        return root / "final_security.py", trust, reasons, metadata
    sibling = _sibling_scanner()
    if sibling.is_file():
        return sibling, "unprotected", reasons + ["using sibling scanner (diagnostic)"], metadata
    return sibling, "unprotected", reasons + ["scanner unavailable"], metadata


def _scrubbed_env():
    return {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"),
            "LC_ALL": "C"}


def interpreter_for(metadata):
    if metadata and (metadata.get("interpreter") or {}).get("path"):
        return metadata["interpreter"]["path"]
    return sys.executable


def run_scan(target, out_dir, protected_root=None):
    """Invoke the scanner in isolation and emit a security-proof artifact.

    Returns a result dict (never raises for ordinary failures):
    {valid, trusted, trust_class, reasons, proof_path, envelope_path,
     report_path, run_id, manifest_digest}. `valid` means the produced
    bundle verifies (integrity); `trusted` additionally requires Class 1.
    """
    target = Path(target).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    scanner, trust_class, reasons, metadata = resolve_scanner(protected_root)
    base = {"valid": False, "trusted": False, "trust_class": trust_class,
            "reasons": list(reasons), "proof_path": None,
            "envelope_path": None, "report_path": None, "run_id": None,
            "manifest_digest": None}
    if not Path(scanner).is_file():
        base["reasons"].append("scanner unavailable: fail closed")
        return base
    interp = interpreter_for(metadata)
    started = _ts()
    proc = subprocess.run(
        [interp, "-I", "-B", str(scanner), "--target", str(target),
         "--out-dir", str(out_dir)],
        capture_output=True, text=True, env=_scrubbed_env(), cwd=str(out_dir))
    if proc.returncode != 0:
        base["reasons"].append(f"scanner invocation failed rc={proc.returncode}: "
                                f"{proc.stderr.strip()[:200]}")
        return base
    try:
        env_path = Path(json.loads(proc.stdout)["envelope"])
        envelope = json.loads(env_path.read_text(encoding="utf-8"))
        report_path = Path(envelope["outcome_ref"]["uri"])
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        base["reasons"].append(f"scanner output unparseable: {exc}")
        return base
    run_id = envelope.get("run_id")
    try:
        pat_digest = pattern_digest_for(scanner)
    except Exception as exc:  # scanner import failure = untrusted
        base["reasons"].append(f"pattern digest unavailable: {exc}")
        return base
    proof = {
        "artifact": PROOF_ARTIFACT,
        "version": "1",
        "proof_component_version": PROOF_COMPONENT_VERSION,
        "run_id": run_id,
        "trust_class": trust_class,
        "protected_root": str(protected_root or DEFAULT_PROTECTED_ROOT),
        "target": {
            "root": str(target),
            "root_label": target.name,
            "git": (report.get("manifest") or {}).get("target", {}).get("git"),
        },
        "envelope": {"path": str(env_path),
                     "sha256": _sha256(env_path.read_bytes())},
        "report": {"path": str(report_path),
                   "sha256": _sha256(report_path.read_bytes())},
        "manifest_digest": report.get("manifest_digest"),
        "pattern_set_digest": pat_digest,
        "scanner": {"path": str(scanner),
                    "sha256": _sha256(Path(scanner).read_bytes()),
                    "version": getattr(_load_scanner_module(scanner),
                                       "PRODUCT_VERSION", None)},
        "proof_component_sha256": _sha256(Path(__file__).read_bytes()),
        "counts": (report.get("manifest") or {}).get("counts"),
        "reconciled": (report.get("manifest") or {}).get("reconciled"),
        "started_at": started,
        "generated_at": _ts(),
    }
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    proof_path = out_dir / f"{stamp}-security.proof.json"
    n = 1
    while proof_path.exists():
        n += 1
        proof_path = out_dir / f"{stamp}-security.proof-{n}.json"
    proof_path.write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    result = verify_bundle(proof_path, target=target)
    result["proof_path"] = str(proof_path)
    result["envelope_path"] = str(env_path)
    result["report_path"] = str(report_path)
    result["run_id"] = run_id
    result["manifest_digest"] = proof["manifest_digest"]
    # In-memory evidence from the execution just performed: consumers of an
    # authenticated scan must not re-read caller-writable files (TOCTOU).
    result["scan_evidence"] = ({
        "observations": report.get("observations") or [],
        "manifest_digest": report.get("manifest_digest"),
        "run_id": run_id,
        "report_path": str(report_path.resolve()),
        "report_sha256": _sha256(report_path.read_bytes()),
    } if result["valid"] else None)
    return result


def _current_tree_digest(target, scanner_mod):
    """Recompute manifest-equivalent digest for the current target (T4 check).

    Re-enumerates with the scanner's own rules and re-reads eligible files;
    returns (digest, counts, ok). The digest covers the same sorted
    (path, sha256, size, disposition) records the scan manifest used, minus
    scan-time-only fields, via the shared canonicalization below.
    """
    root = Path(target).resolve()
    candidates, git_count = scanner_mod.enumerate_candidates(root)
    files, scanned, unavailable, changed = [], 0, 0, 0
    for cand in candidates:
        rel = cand["rel"]
        if cand["disposition"] != "eligible":
            files.append({"path": rel, "sha256": None, "size": None,
                          "disposition": cand["disposition"],
                          "reason": cand.get("reason")})
            continue
        p = Path(cand["abs"])
        try:
            data = p.read_bytes()
        except OSError:
            unavailable += 1
            files.append({"path": rel, "sha256": None, "size": None,
                          "disposition": "unavailable", "reason": "read-failed"})
            continue
        scanned += 1
        files.append({"path": rel, "sha256": _sha256(data), "size": len(data),
                      "disposition": "scanned", "reason": None})
    files.sort(key=lambda f: f["path"])
    commit, dirty = scanner_mod._git_state(root)
    manifest = {
        "manifest_version": scanner_mod.MANIFEST_VERSION,
        "target": {"root_label": root.name,
                   "git": {"commit": commit, "dirty": dirty}},
        "scope": {"extensions": sorted(scanner_mod.EXTS),
                  "policy_version": scanner_mod.SCOPE_POLICY_VERSION,
                  "git_internal_files": git_count},
        "files": files,
        "counts": {"discovered": len(files) + git_count,
                   "eligible": sum(1 for f in files if f["disposition"] in ("scanned", "unavailable", "changed")),
                   "scanned": scanned, "unavailable": unavailable,
                   "excluded": sum(1 for f in files if f["disposition"] == "excluded"),
                   "changed": changed},
        "pattern_set_digest": scanner_mod.pattern_set_digest(),
        "reconciled": True,
    }
    digest = _sha256(json.dumps(manifest, sort_keys=True,
                                 separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    return digest, manifest


def verify_bundle(proof_path, target=None, require_trusted=False):
    """Verify a proof bundle. Returns result dict; never trusts caller JSON.

    integrity_valid: schema + digest chain + run binding + completeness.
    trusted: integrity_valid AND trust_class eligible (protected reclassified
    live when a protected root is recorded).
    When target is supplied, T4 reconciliation recomputes the current
    manifest digest and compares it to the proof's recorded digest.
    """
    reasons = []
    def fail(reason):
        reasons.append(reason)
        return {"valid": False, "trusted": False,
                "trust_class": "unprotected", "reasons": reasons,
                "run_id": None, "manifest_digest": None}
    try:
        proof = json.loads(Path(proof_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return fail(f"proof unreadable: {exc}")
    if not isinstance(proof, dict):
        return fail("proof is not a JSON object")
    if proof.get("artifact") != PROOF_ARTIFACT or proof.get("version") != "1":
        return fail(f"unsupported proof version: {proof.get('artifact')!r} "
                    f"v{proof.get('version')!r}")
    for field in ("run_id", "trust_class", "target", "envelope", "report",
                  "manifest_digest", "pattern_set_digest", "scanner",
                  "counts"):
        if field not in proof:
            return fail(f"proof missing field: {field}")
    if not isinstance(proof["run_id"], str) or not proof["run_id"]:
        return fail("proof run_id invalid")
    trust_class = proof.get("trust_class")
    if trust_class not in ("protected", "unprotected"):
        return fail(f"unknown trust class: {trust_class!r}")
    # bundle artifacts
    try:
        env_path = Path(proof["envelope"]["path"])
        rep_path = Path(proof["report"]["path"])
        envelope = json.loads(env_path.read_text(encoding="utf-8"))
        report = json.loads(rep_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return fail(f"bundle artifacts unreadable: {exc}")
    if _sha256(env_path.read_bytes()) != proof["envelope"].get("sha256"):
        return fail("envelope digest mismatch")
    if _sha256(rep_path.read_bytes()) != proof["report"].get("sha256"):
        return fail("report digest mismatch")
    if envelope.get("run_id") != proof["run_id"] or report.get("run_id") != proof["run_id"]:
        return fail("run_id binding mismatch (envelope/report/proof)")
    produced = ((envelope.get("outcome_ref") or {}).get("produced_by") or {})
    if produced.get("run_id") != proof["run_id"]:
        return fail("outcome_ref produced_by run_id mismatch")
    if envelope.get("capability") != "finalsecurity":
        return fail("envelope capability is not finalsecurity")
    manifest = report.get("manifest") or {}
    canon = json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False).encode("utf-8")
    if _sha256(canon) != report.get("manifest_digest"):
        return fail("manifest digest mismatch (report-internal)")
    if proof.get("manifest_digest") != report.get("manifest_digest"):
        return fail("manifest digest mismatch (proof vs report)")
    counts = manifest.get("counts") or {}
    if proof.get("counts") != counts:
        return fail("scope counts mismatch (proof vs manifest)")
    if not counts.get("eligible") or counts.get("eligible", 0) < 1:
        return fail("incomplete scan: no eligible files")
    if counts.get("scanned") != counts.get("eligible"):
        return fail("incomplete scan: scanned != eligible")
    if counts.get("unavailable", 1) != 0 or counts.get("changed", 1) != 0:
        return fail("incomplete scan: unavailable/changed entries present")
    if manifest.get("reconciled") is not True:
        return fail("scan-time reconciliation failed")
    # scanner identity: file must exist now and digest-match the proof claim
    scanner_path = (proof.get("scanner") or {}).get("path")
    try:
        scanner_bytes = Path(scanner_path).read_bytes()
    except (OSError, TypeError):
        return fail("scanner file unavailable for digest verification")
    if _sha256(scanner_bytes) != (proof.get("scanner") or {}).get("sha256"):
        return fail("scanner digest mismatch (modified scanner)")
    try:
        pat = pattern_digest_for(scanner_path)
    except Exception as exc:
        return fail(f"pattern digest unavailable: {exc}")
    if pat != proof.get("pattern_set_digest"):
        return fail("pattern-set digest mismatch")
    if manifest.get("pattern_set_digest") != pat:
        return fail("manifest pattern-set digest mismatch")
    # target binding (recorded) + optional T4 current-target reconciliation
    recorded_root = (proof.get("target") or {}).get("root")
    if target is not None:
        try:
            scanner_mod = _load_scanner_module(scanner_path)
            cur_digest, _cur_manifest = _current_tree_digest(target, scanner_mod)
        except Exception as exc:
            return fail(f"T4 reconciliation unavailable: {exc}")
        if cur_digest != proof.get("manifest_digest"):
            return fail("T4 snapshot mismatch: target changed since scan")
        if str(Path(target).resolve()) != recorded_root:
            return fail("target root mismatch (proof bound to another target)")
    integrity_valid = not reasons
    trusted = False
    if trust_class == "protected":
        root = proof.get("protected_root") or DEFAULT_PROTECTED_ROOT
        live_class, live_reasons, _md = classify_installation(root)
        # The calling verifier component itself must live inside the
        # protected root; an unprotected copy delegating to the protected
        # scanner does not inherit Class 1 (its decision code is writable).
        try:
            caller_inside = Path(__file__).resolve().is_relative_to(Path(root).resolve())
        except AttributeError:
            caller_inside = str(Path(__file__).resolve()).startswith(
                str(Path(root).resolve()) + "/")
        if live_class == "protected" and caller_inside:
            trusted = integrity_valid
        elif live_class == "protected":
            reasons.append("verifier component outside protected root: "
                           "trusted PASS requires invocation from the protected installation")
        else:
            reasons.append(f"protected classification no longer holds: {live_reasons}")
    if require_trusted and not trusted:
        return {"valid": False, "trusted": False, "trust_class": trust_class,
                "reasons": reasons + ["trusted proof required but unavailable"],
                "run_id": proof["run_id"],
                "manifest_digest": proof.get("manifest_digest")}
    return {"valid": integrity_valid, "trusted": trusted,
            "trust_class": trust_class, "reasons": reasons,
            "run_id": proof["run_id"],
            "manifest_digest": proof.get("manifest_digest")}


def self_test():
    """Deterministic unit test. Never requires a privileged host installation.

    The real protected installation is exercised only by the qualified
    integration test (integration/security_proof_live.py).
    """
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="security_proof_"))
    # Hard proof that this unit test never consults the host's protected root.
    host_root = DEFAULT_PROTECTED_ROOT
    original_classify = globals()["classify_installation"]

    def _guarded_classify(root, euid=None):
        assert Path(root) != host_root, \
            "deterministic self-test consulted the host protected installation"
        return original_classify(root, euid)

    globals()["classify_installation"] = _guarded_classify
    try:
        # Injected, non-existent protected root => deterministic Class 0.
        fixture_root = tmp / "protected-root"
        repo = tmp / "repo"
        repo.mkdir()
        (repo / "app.py").write_text('KEY = "AKIA' + "Z" * 16 + '\n', encoding="utf-8")
        out = tmp / "out"
        result = run_scan(repo, out, protected_root=fixture_root)
        assert result["proof_path"] and result["valid"], result
        # Caller (this repo copy) is outside any protected root -> never trusted.
        assert result["trusted"] is False, result
        assert result["trust_class"] == "unprotected", result
        proof = json.loads(Path(result["proof_path"]).read_text(encoding="utf-8"))
        assert proof["artifact"] == PROOF_ARTIFACT and proof["version"] == "1"
        assert proof["protected_root"] == str(fixture_root)
        # T4: unchanged target verifies; modified target does not.
        v = verify_bundle(result["proof_path"], target=repo)
        assert v["valid"], v
        (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
        v2 = verify_bundle(result["proof_path"], target=repo)
        assert not v2["valid"] and any("T4" in r for r in v2["reasons"]), v2
        # Forged trust escalation: flip trust_class to protected -> invalid.
        forged = dict(proof, trust_class="protected")
        fp = tmp / "forged.proof.json"
        fp.write_text(json.dumps(forged), encoding="utf-8")
        v3 = verify_bundle(fp)
        assert not v3["trusted"], v3
        # Tampered report digest -> invalid.
        rep = Path(proof["report"]["path"])
        rep.write_text(rep.read_text(encoding="utf-8") + " ", encoding="utf-8")
        v4 = verify_bundle(result["proof_path"])
        assert not v4["valid"], v4
        # Missing proof metadata -> rejected.
        incomplete = {k: val for k, val in proof.items() if k != "manifest_digest"}
        ip = tmp / "incomplete.proof.json"
        ip.write_text(json.dumps(incomplete), encoding="utf-8")
        vi = verify_bundle(ip)
        assert not vi["valid"] and any("missing field" in r for r in vi["reasons"]), vi
        # Empty target: scan runs (diagnostic) but proof is incomplete.
        empty = tmp / "empty"; empty.mkdir()
        r_empty = run_scan(empty, tmp / "out-empty", protected_root=fixture_root)
        assert r_empty["proof_path"] is not None
        ve = verify_bundle(r_empty["proof_path"])
        assert not ve["valid"] and any("incomplete" in r for r in ve["reasons"]), ve

        # Scanner unavailability / execution failure / malformed output all
        # fail closed (never a trusted result).
        def fake_scanner(name, body):
            path = tmp / name
            path.write_text(
                "import re, sys\n"
                "PATTERNS = [('fake', re.compile('x'))]\n"
                "PRODUCT_VERSION = 'fake'\n" + body, encoding="utf-8")
            return path

        f_fail = fake_scanner("fake_fail.py", "sys.exit(1)\n")
        f_garbage = fake_scanner("fake_garbage.py", "print('not json')\n")
        f_no_env = fake_scanner("fake_no_env.py", "print('{}')\n")
        original = globals()["_sibling_scanner"]
        try:
            globals()["_sibling_scanner"] = lambda: tmp / "missing-scanner.py"
            r = run_scan(repo, tmp / "neg-missing", protected_root=fixture_root)
            assert not r["valid"] and any("scanner unavailable" in x for x in r["reasons"]), r
            for fake, needle in ((f_fail, "invocation failed"), (f_garbage, "unparseable"),
                                 (f_no_env, "unparseable")):
                globals()["_sibling_scanner"] = lambda f=fake: f
                r = run_scan(repo, tmp / ("neg-" + fake.stem), protected_root=fixture_root)
                assert not r["valid"] and r["trusted"] is False, (fake, r)
                assert any(needle in x for x in r["reasons"]), (fake, r)
        finally:
            globals()["_sibling_scanner"] = original

        # Relative out-dir resolves before the isolated scanner invocation.
        cwd = os.getcwd()
        try:
            os.chdir(tmp)
            rel = run_scan(repo, "relative-out", protected_root=fixture_root)
            assert rel["proof_path"], rel
            assert Path(rel["proof_path"]).is_absolute(), rel
        finally:
            os.chdir(cwd)

        print("security_proof self-test OK (deterministic class0 bundle, T4 binding, "
              "forgery/tamper/missing-metadata rejection, empty-scan incompleteness, "
              "scanner unavailable/failure/malformed fail-closed)")
    finally:
        globals()["classify_installation"] = original_classify
        try:
            shutil.rmtree(tmp)
        except OSError as exc:  # never hides the original test error
            print(f"warning: cleanup failed: {exc}", file=sys.stderr)


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    cmd = argv[0] if argv else ""
    opts, i = {}, 1
    allowed = {"--target", "--out-dir", "--protected-root", "--proof", "--require-trusted"}
    flags = set()
    while i < len(argv):
        tok = argv[i]
        if tok == "--require-trusted":
            flags.add(tok); i += 1; continue
        if tok not in allowed:
            print(json.dumps({"ok": False, "error": f"unrecognized argument: {tok}"}), file=sys.stderr)
            return 3
        if i + 1 >= len(argv):
            print(json.dumps({"ok": False, "error": f"missing value for {tok}"}), file=sys.stderr)
            return 3
        opts[tok] = argv[i + 1]; i += 2
    if cmd == "scan":
        if "--target" not in opts or "--out-dir" not in opts:
            print(json.dumps({"ok": False, "error": "scan requires --target and --out-dir"}), file=sys.stderr)
            return 3
        result = run_scan(opts["--target"], opts["--out-dir"],
                          protected_root=opts.get("--protected-root"))
        print(json.dumps({"ok": result["valid"], "trust_class": result["trust_class"],
                          "trusted": result["trusted"], "proof": result["proof_path"],
                          "reasons": result["reasons"]}))
        return 0 if result["proof_path"] else 3
    if cmd == "verify":
        if "--proof" not in opts:
            print(json.dumps({"ok": False, "error": "verify requires --proof"}), file=sys.stderr)
            return 3
        result = verify_bundle(opts["--proof"], target=opts.get("--target"),
                               require_trusted="--require-trusted" in flags)
        print(json.dumps({"ok": result["valid"], "trusted": result["trusted"],
                          "trust_class": result["trust_class"],
                          "reasons": result["reasons"]}))
        return 0 if result["valid"] else 3
    print(json.dumps({"ok": False, "error": "usage: security_proof.py scan|verify … | --self-test"}), file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
