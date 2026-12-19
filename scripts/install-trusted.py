#!/usr/bin/env python3
"""Linux protected-install provisioner for the Final trusted verifier stack (P21).

Installs the READY-authorizing TCB (verdict stack + security_proof + scanner)
into a root-owned, agent-read/execute-only directory and writes protected
install metadata (component/interpreter digests). This is an ADMIN operation:
it refuses to run unprivileged (except --dry-run / explicit
--allow-unprivileged-test, which can never yield Class 1 trust).

Layout (flat protected root):
    <root>/verdict.py            (imports siblings from its own directory)
    <root>/validate_findings.py
    <root>/profile_resolution.py
    <root>/security_proof.py
    <root>/final_security.py
    <root>/install-metadata.json

Usage:
    sudo python3 scripts/install-trusted.py install [--dest DIR] [--upgrade]
    sudo python3 scripts/install-trusted.py verify [--dest DIR]
    sudo python3 scripts/install-trusted.py rollback [--dest DIR]
    python3 scripts/install-trusted.py install --dry-run [--dest DIR]
Exit codes: 0 ok, 3 refusal/failure (fail closed). Stdlib only.
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True

TCB_SOURCES = {
    "verdict.py": "skills/final/scripts/engines/verdict.py",
    "security_proof.py": "skills/final/scripts/engines/security_proof.py",
    "validate_findings.py": "skills/final/scripts/engines/validate_findings.py",
    "profile_resolution.py": "skills/final/scripts/engines/profile_resolution.py",
    "final_security.py": "skills/final/scripts/engines/final_security.py",
    "approval_auth.py": "skills/final/scripts/engines/approval_auth.py",
    "gate_evaluator.py": "skills/final/scripts/engines/gate_evaluator.py",
}
# Runtime support files (relative destination -> repository source).
TCB_EXTRAS = {
    "rules/gate-criteria.json": "skills/final/scripts/engines/rules/gate-criteria.json",
    "references/gates.md": "skills/final/references/gates.md",
    "references/security-gate.md": "skills/final/references/security-gate.md",
}
DEFAULT_DEST = Path("/usr/local/lib/final-trusted")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_metadata(src_root, interpreter):
    src_root = Path(src_root)
    files = {}
    for name, rel in list(TCB_SOURCES.items()) + list(TCB_EXTRAS.items()):
        p = src_root / rel
        if not p.is_file():
            raise ValueError(f"TCB source missing: {rel}")
        files[name] = _sha256(p.read_bytes())
    ipath = Path(interpreter)
    return {
        "version": 1,
        "trust_class": "protected",
        "interpreter": {"path": str(ipath), "sha256": _sha256(ipath.read_bytes())},
        "files": files,
        "policy": "root-owned; agent read/execute only; admin upgrade only",
    }


def plan_install(src_root, dest):
    """Deterministic action list (used by --dry-run and tests)."""
    dest = Path(dest)
    actions = [f"create-staging:{dest}.tmp-install",
               f"copy:{', '.join(sorted(TCB_SOURCES))} -> {dest}"]
    if dest.exists():
        actions.append(f"backup-existing:{dest} -> {dest}.prev")
        actions.append(f"swap:{dest}.tmp-install -> {dest}")
    else:
        actions.append(f"rename:{dest}.tmp-install -> {dest}")
    actions.append(f"write-metadata:{dest}/install-metadata.json")
    return actions


def execute_install(src_root, dest, interpreter=None, upgrade=False,
                    euid=None, chown_fn=None, allow_unprivileged_test=False):
    """Provision (or upgrade) the protected root. Returns result dict.

    Refuses without root euid unless allow_unprivileged_test (test mode:
    ownership is NOT changed and classification stays Class 0 — honest).
    Atomic-ish swap via staging dir + .prev backup for rollback.
    """
    src_root = Path(src_root); dest = Path(dest)
    euid = os.geteuid() if euid is None else euid
    if euid != 0 and not allow_unprivileged_test:
        return {"ok": False, "error": "protected installation requires root (sudo); "
                                      "refusing unprivileged install"}
    if dest.exists() and not upgrade:
        return {"ok": False, "error": f"destination exists ({dest}); "
                                      "pass --upgrade for verified replacement"}
    interpreter = interpreter or sys.executable
    try:
        metadata = build_metadata(src_root, interpreter)
    except (OSError, ValueError) as exc:
        return {"ok": False, "error": str(exc)}
    staging = dest.with_name(dest.name + ".tmp-install")
    prev = dest.with_name(dest.name + ".prev")
    try:
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True)
        for name, rel in list(TCB_SOURCES.items()) + list(TCB_EXTRAS.items()):
            target = staging / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_root / rel, target)
            os.chmod(target, 0o644)
        (staging / "install-metadata.json").write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.chmod(staging / "install-metadata.json", 0o644)
        if euid == 0:
            chown = chown_fn or (lambda p: os.chown(p, 0, 0))
            chown(staging)
            for child in sorted(staging.rglob("*")):
                chown(child)
                if child.is_dir():
                    os.chmod(child, 0o755)
            os.chmod(staging, 0o755)
        if dest.exists():
            if prev.exists():
                shutil.rmtree(prev)
            os.rename(dest, prev)
            try:
                os.rename(staging, dest)
            except OSError:
                os.rename(prev, dest)  # restore on swap failure
                raise
        else:
            os.rename(staging, dest)
    except OSError as exc:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        return {"ok": False, "error": f"install failed (rolled back staging): {exc}"}
    return {"ok": True, "dest": str(dest), "metadata": metadata,
            "test_mode": euid != 0}


def rollback(dest, euid=None):
    """Restore <dest>.prev as the protected root (admin only)."""
    dest = Path(dest); prev = dest.with_name(dest.name + ".prev")
    euid = os.geteuid() if euid is None else euid
    if euid != 0:
        return {"ok": False, "error": "rollback requires root (sudo)"}
    if not prev.exists():
        return {"ok": False, "error": f"no previous installation at {prev}"}
    broken = dest.with_name(dest.name + ".broken")
    if dest.exists():
        os.rename(dest, broken)
    os.rename(prev, dest)
    return {"ok": True, "restored": str(dest)}


def verify_install(dest):
    """Classify via the protected stack's own classifier (installed copy)."""
    dest = Path(dest)
    proof_mod = dest / "security_proof.py"
    if not proof_mod.is_file():
        return {"ok": False, "trust_class": "unprotected",
                "reasons": ["protected proof component missing"]}
    import importlib.util
    spec = importlib.util.spec_from_file_location("installed_security_proof", str(proof_mod))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    trust, reasons, _md = mod.classify_installation(dest)
    return {"ok": trust == "protected", "trust_class": trust, "reasons": reasons}


def main(argv):
    if not argv:
        print("usage: install-trusted.py install|verify|rollback "
              "[--dest DIR] [--src REPO] [--upgrade] [--dry-run] "
              "[--allow-unprivileged-test]", file=sys.stderr)
        return 3
    cmd = argv[0]
    opts, flags, i = {}, set(), 1
    while i < len(argv):
        tok = argv[i]
        if tok in ("--upgrade", "--dry-run", "--allow-unprivileged-test"):
            flags.add(tok); i += 1; continue
        if tok not in ("--dest", "--src"):
            print(json.dumps({"ok": False, "error": f"unrecognized argument: {tok}"}), file=sys.stderr)
            return 3
        opts[tok] = argv[i + 1]; i += 2
    dest = Path(opts.get("--dest", DEFAULT_DEST))
    src = Path(opts.get("--src", Path(__file__).resolve().parent.parent))
    if cmd == "install":
        if "--dry-run" in flags:
            print(json.dumps({"ok": True, "dry_run": True,
                              "actions": plan_install(src, dest)}))
            return 0
        result = execute_install(
            src, dest, upgrade="--upgrade" in flags,
            allow_unprivileged_test="--allow-unprivileged-test" in flags)
        print(json.dumps(result))
        return 0 if result["ok"] else 3
    if cmd == "verify":
        result = verify_install(dest)
        print(json.dumps(result))
        return 0 if result["ok"] else 3
    if cmd == "rollback":
        result = rollback(dest)
        print(json.dumps(result))
        return 0 if result["ok"] else 3
    print(json.dumps({"ok": False, "error": f"unknown command: {cmd}"}), file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
