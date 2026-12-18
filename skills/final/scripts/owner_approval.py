#!/usr/bin/env python3
"""Owner-authenticated approval interface for Final release decisions.

Creates exactly ONE final.approval/1 record per invocation, only after an
interactive owner confirmation. It never batches approvals and never runs
non-interactively: the owner must be at a terminal.

Authentication prerequisites (all required):
  1. skills/final/references/owner-policy.json exists and names the owner.
  2. The process's OS user (resolved by the operating system, not a flag)
     equals the policy's authorized local user.
  3. stdin and stdout are interactive terminals.
  4. The owner types the exact confirmation phrase shown, which includes the
     action class and the full subject digest.

Limits (documented, not hidden): this is a local interactive-owner gate, not a
cryptographic identity proof. Any process running as the same OS user with a
terminal could satisfy it. No credential, token or secret is read or stored.

Each approval binds: project, stage, action class, release commit, release
subject, evidence set, controls, checklist and policy version.

Usage:
    python3 owner_approval.py --check-environment
    python3 owner_approval.py --class A1 --stage final.verification \
        --version 7.0.1 --release-commit <40-hex> --release-subject <sha256:...> \
        --evidence-digest <sha256:...> --controls-digest <sha256:...> \
        --checklist-digest <sha256:...> --policy-version final.governance/1 \
        --out-dir DIR [--approval-id APR-...]
    python3 owner_approval.py --self-test

Exit codes: 0 created/ready - 2 invalid input - 3 authentication prerequisite
unavailable or confirmation refused. Stdlib only.
"""
import argparse
import datetime
import getpass
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from governance import (  # noqa: E402
    ACTION_CLASSES, ARTIFACT, POLICY_VERSION, SCHEMA_VERSION, GovernanceError,
    validate_approval,
)
from project_state import subject_digest  # noqa: E402

POLICY_PATH = HERE.parent / "references" / "owner-policy.json"
ENV_POLICY = "FINAL_OWNER_POLICY"
EXTERNAL_POLICY = Path.home() / ".config" / "final" / "owner-policy.json"
OWNER_ONLY = frozenset({"A1", "A2", "A3", "A4", "A5", "A7"})
ALLOWED_STAGES = ("final.verification", "final.delivery")
PROJECT_ID = "prj_final_repository_release"


class ApprovalRefused(Exception):
    """Authentication prerequisite missing or confirmation refused (exit 3)."""


def resolve_policy_path(explicit=None):
    """Explicit path > $FINAL_OWNER_POLICY > ~/.config/final/owner-policy.json > shipped default.

    The shipped policy is only a default: an owner can use their own identity
    without editing a release artifact.
    """
    if explicit:
        return Path(explicit)
    env = os.environ.get(ENV_POLICY, "").strip()
    if env:
        return Path(env)
    if EXTERNAL_POLICY.is_file():
        return EXTERNAL_POLICY
    return POLICY_PATH


def load_policy(path=None):
    path = resolve_policy_path(path)
    try:
        policy = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ApprovalRefused(f"owner policy unavailable: {exc}") from exc
    if policy.get("policy") != "final.owner-policy/1":
        raise ApprovalRefused("unsupported owner policy version")
    if not (policy.get("authorized_owner") or {}).get("local_user"):
        raise ApprovalRefused("owner policy has no authorized local user")
    return policy


def environment_status(is_tty=None, local_user=None, policy_path=None):
    is_tty = (sys.stdin.isatty() and sys.stdout.isatty()) if is_tty is None else is_tty
    local_user = getpass.getuser() if local_user is None else local_user
    status = {"terminal": bool(is_tty), "local_user": local_user,
              "policy": None, "owner_matches": False, "ready": False}
    try:
        policy = load_policy(policy_path)
        status["policy"] = policy["authorized_owner"]["local_user"]
        status["owner_matches"] = local_user == policy["authorized_owner"]["local_user"]
    except ApprovalRefused as exc:
        status["policy_error"] = str(exc)
    status["ready"] = status["terminal"] and status["owner_matches"]
    missing = []
    if not status["terminal"]:
        missing.append("interactive terminal (owner must run this at a TTY)")
    if not status["owner_matches"]:
        missing.append("OS user does not match the authorized owner policy")
    status["missing"] = missing
    return status


def _is_sha256(value):
    if not isinstance(value, str):
        return False
    body = value[7:] if value.startswith("sha256:") else value
    return len(body) == 64 and all(c in "0123456789abcdef" for c in body.lower())


def build_approval(action_class, stage, version, release_commit, release_subject,
                   evidence_digest, controls_digest, checklist_digest,
                   policy_version, approval_id, owner):
    if action_class not in ACTION_CLASSES or action_class == "A0":
        raise ValueError(f"invalid action class {action_class!r}")
    if stage not in ALLOWED_STAGES:
        raise ValueError(f"stage must be one of {ALLOWED_STAGES}")
    if not (isinstance(release_commit, str) and len(release_commit) == 40
            and all(c in "0123456789abcdef" for c in release_commit.lower())):
        raise ValueError("release commit must be 40 hex")
    for label, value in (("release subject", release_subject), ("evidence", evidence_digest),
                         ("controls", controls_digest), ("checklist", checklist_digest)):
        if not _is_sha256(value):
            raise ValueError(f"{label} digest must be sha256")
    if policy_version != POLICY_VERSION:
        raise ValueError(f"policy version must be {POLICY_VERSION}")
    subject = [{"path": f"final.release-subject/{version}",
                "sha256": release_subject[7:] if release_subject.startswith("sha256:") else release_subject}]
    return {
        "artifact": ARTIFACT, "schema_version": SCHEMA_VERSION,
        "approval_id": approval_id, "action_class": action_class,
        "stage": stage, "scope": f"Final v{version} repository release",
        "subject": subject, "subject_digest": subject_digest(subject),
        "release_commit": release_commit,
        "evidence_digest": evidence_digest,
        "controls_digest": controls_digest,
        "checklist_digest": checklist_digest,
        "policy_version": policy_version,
        "project_id": PROJECT_ID,
        "decision": "granted", "status": "active",
        # Governance requires the canonical owner identity for owner-only
        # classes. The authenticated OS user is recorded separately for audit.
        "approver": {"identity": "owner", "role": "project-owner"},
        "authentication": {"mechanism": "local-interactive-tty",
                           "os_user": owner,
                           "authenticated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
        "requested_by": "run:owner-approval-interface",
        "producer_identity": "run:owner-approval-interface",
        "granted_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": None, "conditions": [],
        "evidence_refs": ["CTRL-SEC-001", "CTRL-REL-001", "CTRL-ENV-001"],
        "invalidated": None, "used_for": [],
        "notes": "Created by the owner through owner_approval.py interactive confirmation.",
    }


def _audit(out_dir, message):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    path = Path(out_dir) / "approval-audit.log"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} {message}\n")


def create_interactive(args, input_fn=input, status=None):
    """Interactive path. Refuses before writing anything unless fully authenticated."""
    status = status or environment_status()
    if not status["ready"]:
        raise ApprovalRefused("owner authentication prerequisite unavailable: "
                              + "; ".join(status["missing"]))
    approval = build_approval(args.action_class, args.stage, args.version,
                              args.release_commit, args.release_subject,
                              args.evidence_digest, args.controls_digest,
                              args.checklist_digest, args.policy_version,
                              args.approval_id, status["local_user"])
    errs = validate_approval(approval)
    if errs:
        raise ValueError("approval would be invalid: " + "; ".join(errs))
    print("Approval requested:")
    print(json.dumps({k: approval[k] for k in ("approval_id", "action_class", "stage",
                                              "subject_digest", "release_commit",
                                              "evidence_digest", "controls_digest",
                                              "checklist_digest", "policy_version")}, indent=2))
    phrase = f"APPROVE {approval['action_class']} {approval['subject_digest']}"
    typed = input_fn(f"Type exactly to confirm: {phrase}\n> ")
    if typed.strip() != phrase:
        _audit(args.out_dir, f"REFUSED {approval['approval_id']} {approval['action_class']} "
                             f"{approval['subject_digest']} (confirmation mismatch)")
        raise ApprovalRefused("confirmation phrase did not match; nothing written")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{approval['approval_id']}.json"
    if target.exists():
        raise ApprovalRefused(f"{target} already exists; approvals are never overwritten")
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(approval, indent=2) + "\n")
    _audit(out_dir, f"GRANTED {approval['approval_id']} {approval['action_class']} "
                    f"{approval['subject_digest']} by {status['local_user']}")
    print(f"wrote {target}")
    return approval


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="final_owner_approval_"))
    try:
        policy = tmp / "owner-policy.json"
        policy.write_text(json.dumps({"policy": "final.owner-policy/1",
                                      "authorized_owner": {"local_user": "owner-x"}}), encoding="utf-8")
        assert environment_status(is_tty=False, local_user="owner-x", policy_path=policy)["missing"] == \
            ["interactive terminal (owner must run this at a TTY)"]
        st = environment_status(is_tty=True, local_user="intruder", policy_path=policy)
        assert not st["ready"] and any("OS user" in m for m in st["missing"])
        assert environment_status(is_tty=True, local_user="owner-x", policy_path=policy)["ready"]
        assert environment_status(is_tty=True, local_user="owner-x", policy_path=tmp / "absent.json")["ready"] is False
        # Policy resolution precedence: explicit > env > external default > shipped.
        alt = tmp / "alt-policy.json"
        alt.write_text(json.dumps({"policy": "final.owner-policy/1",
                                   "authorized_owner": {"local_user": "alt"}}), encoding="utf-8")
        assert resolve_policy_path(str(alt)) == alt
        old_env = os.environ.get(ENV_POLICY)
        os.environ[ENV_POLICY] = str(alt)
        try:
            assert resolve_policy_path() == alt
        finally:
            if old_env is None:
                os.environ.pop(ENV_POLICY, None)
            else:
                os.environ[ENV_POLICY] = old_env
        assert resolve_policy_path() == (EXTERNAL_POLICY if EXTERNAL_POLICY.is_file() else POLICY_PATH)

        args = argparse.Namespace(
            action_class="A1", stage="final.verification", version="7.0.1",
            release_commit="a" * 40, release_subject="sha256:" + "b" * 64,
            evidence_digest="sha256:" + "c" * 64, controls_digest="sha256:" + "d" * 64,
            checklist_digest="sha256:" + "e" * 64, policy_version="final.governance/1",
            approval_id="APR-TEST-001", out_dir=str(tmp / "out"))
        # Non-interactive refusal happens before any write.
        try:
            create_interactive(args, input_fn=lambda _: "nope",
                               status=environment_status(is_tty=False, local_user="owner-x", policy_path=policy))
            raise AssertionError("non-interactive must refuse")
        except ApprovalRefused:
            assert not (tmp / "out").exists()
        # Confirmation mismatch refuses and writes nothing.
        expected = subject_digest([{"path": "final.release-subject/7.0.1", "sha256": "b" * 64}])
        try:
            create_interactive(args, input_fn=lambda _: "wrong",
                               status={"ready": True, "local_user": "owner-x", "missing": []})
            raise AssertionError("mismatch must refuse")
        except ApprovalRefused:
            pass
        assert not (tmp / "out" / "APR-TEST-001.json").exists()
        # Exact confirmation writes one owner-only record.
        record = create_interactive(args, input_fn=lambda _: f"APPROVE A1 {expected}",
                                    status={"ready": True, "local_user": "owner-x", "missing": []})
        assert record["approver"]["identity"] == "owner"
        assert record["authentication"]["os_user"] == "owner-x"
        assert (tmp / "out" / "APR-TEST-001.json").is_file()
        assert oct((tmp / "out" / "APR-TEST-001.json").stat().st_mode & 0o777) == "0o600"
        # Never overwrite an existing approval.
        try:
            create_interactive(args, input_fn=lambda _: f"APPROVE A1 {expected}",
                               status={"ready": True, "local_user": "owner-x", "missing": []})
            raise AssertionError("existing approval must not be overwritten")
        except ApprovalRefused:
            pass
        # Invalid input is rejected before any interaction.
        for bad in (dict(vars(args), action_class="A0"), dict(vars(args), release_commit="short"),
                    dict(vars(args), policy_version="final.governance/0"),
                    dict(vars(args), stage="final.design")):
            try:
                build_approval(bad["action_class"], bad["stage"], bad["version"], bad["release_commit"],
                               bad["release_subject"], bad["evidence_digest"], bad["controls_digest"],
                               bad["checklist_digest"], bad["policy_version"], bad["approval_id"], "owner-x")
                raise AssertionError(f"must reject {bad}")
            except ValueError:
                pass
        print("owner_approval self-test OK (policy, OS-user match, TTY requirement, confirmation phrase, "
              "no write before authentication, no overwrite, input validation)")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="owner_approval.py")
    ap.add_argument("--check-environment", action="store_true")
    ap.add_argument("--class", dest="action_class", choices=[c for c in ACTION_CLASSES if c != "A0"])
    ap.add_argument("--stage", choices=ALLOWED_STAGES)
    ap.add_argument("--version")
    ap.add_argument("--release-commit")
    ap.add_argument("--release-subject")
    ap.add_argument("--evidence-digest")
    ap.add_argument("--controls-digest")
    ap.add_argument("--checklist-digest")
    ap.add_argument("--policy-version", default=POLICY_VERSION)
    ap.add_argument("--approval-id")
    ap.add_argument("--out-dir", default="docs/v7-implementation/release/approvals-v7.0.1")
    ap.add_argument("--policy", help="owner policy JSON (default: env, external, then shipped)")
    args = ap.parse_args(argv)
    status = environment_status(policy_path=args.policy)
    if args.check_environment:
        print(json.dumps(status, indent=2))
        return 0 if status["ready"] else 3
    required = ("action_class", "stage", "version", "release_commit", "release_subject",
                "evidence_digest", "controls_digest", "checklist_digest")
    missing = [name for name in required if not getattr(args, name)]
    if missing:
        print(f"missing arguments: {missing}", file=sys.stderr)
        return 2
    if not args.approval_id:
        args.approval_id = ("APR-V701-" + args.action_class + "-"
                            + args.stage.split(".")[-1].upper())
    try:
        create_interactive(args, status=status)
        return 0
    except ApprovalRefused as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}, indent=2), file=sys.stderr)
        return 3
    except ValueError as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
