#!/usr/bin/env python3
"""Owner-authentication evidence validation for final.approval/1 records.

This module is the executable half of the owner-approval contract. It never
creates approvals and never claims a cryptographic identity proof: the
existing mechanism is a local interactive TTY confirmation by the OS user
named in the owner policy. What it can verify is that the record's
authentication evidence is well-formed, names the authorized OS user,
carries consistent timestamps, and is bound to the operation it authorizes.
What it cannot verify is that the human at the terminal was the owner; that
limit is reported, never hidden.

Security exception records additionally bind repository identity, exception
scope, reason, policy version and candidate inputs. That binding is an audit
aid: because the interactive owner event cannot be verified from the record,
the verdict does not accept such a record as authorization. There is no
cryptographic owner identity in this architecture.

Usage (library; also runnable for policy inspection):
    python3 approval_auth.py --check-environment [--policy PATH]
    python3 approval_auth.py --self-test
Exit codes: 0 ok, 3 no usable owner policy. Stdlib only.
"""
import datetime
import getpass
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True

from pathlib import Path

POLICY_ARTIFACT = "final.owner-policy/1"
ENV_POLICY = "FINAL_OWNER_POLICY"
AUTH_MECHANISM = "local-interactive-tty"
CLOCK_SKEW_SECONDS = 300
AUTH_MAX_AGE_SECONDS = 3600
APPROVAL_ARTIFACT = "final.approval/1"
SECURITY_EXCEPTION_ACTION = "A5"
SECURITY_EXCEPTION_STAGE = "final.verification"


class OwnerAuthError(Exception):
    """Owner policy unavailable or unusable (fail closed)."""


def resolve_policy_path(explicit=None, allow_env=True):
    """Explicit > $FINAL_OWNER_POLICY > ~/.config/final/owner-policy.json > shipped.

    ``allow_env=False`` is used by security-critical consumers: an environment
    variable is caller-controlled and must not define the owner identity.
    """
    if explicit:
        return Path(explicit)
    if allow_env:
        env = os.environ.get(ENV_POLICY, "").strip()
        if env:
            return Path(env)
    external = Path.home() / ".config" / "final" / "owner-policy.json"
    if external.is_file():
        return external
    return Path(__file__).resolve().parents[2] / "references" / "owner-policy.json"


def load_policy(path=None, allow_env=True):
    policy_path = resolve_policy_path(path, allow_env=allow_env)
    try:
        policy = json.loads(Path(policy_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise OwnerAuthError(f"owner policy unavailable: {exc}") from exc
    if policy.get("policy") != POLICY_ARTIFACT:
        raise OwnerAuthError("unsupported owner policy artifact")
    owner = (policy.get("authorized_owner") or {}).get("local_user")
    if not isinstance(owner, str) or not owner.strip():
        raise OwnerAuthError("owner policy names no authorized local user")
    return policy


def parse_ts(value):
    """Parse the canonical UTC timestamp; None when absent, ValueError if bad."""
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise ValueError(f"timestamp must be a string: {value!r}")
    try:
        return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        raise ValueError(f"timestamp is not ISO-8601 UTC: {value!r}") from None


def _now(now=None):
    return now or datetime.datetime.now(datetime.timezone.utc)


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sha256_json(obj):
    return hashlib.sha256(_canon(obj)).hexdigest()


def subject_digest(subject):
    """Same canonical digest as project_state.subject_digest (kept local:
    project_state is not part of the protected TCB)."""
    entries = sorted(({"path": s.get("path"), "sha256": s.get("sha256")}
                      for s in subject),
                     key=lambda s: (str(s.get("path")), str(s.get("sha256"))))
    return "sha256:" + sha256_json(entries)


def repository_identity(target):
    """Recorded repository identity: resolved root plus git commit when present."""
    root = Path(target).resolve()
    commit = dirty = None
    try:
        import subprocess
        rev = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        if rev.returncode == 0:
            commit = rev.stdout.strip() or None
        st = subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                            capture_output=True, text=True, timeout=10)
        if st.returncode == 0:
            dirty = bool(st.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return {"root": str(root), "commit": commit, "dirty": dirty}


def candidate_digest(findings, manifest_digest, profile):
    """Digest of the evaluated candidate inputs (never of the verdict).

    ``findings`` is the effective findings list (already normalized from a
    file or scanner evidence), so semantically identical inputs bind equally.
    """
    return sha256_json({
        "findings": findings,
        "manifest_digest": manifest_digest,
        "profile": profile,
    })


def exception_binding(*, repository, scope, reason, policy_version,
                      candidate):
    """Canonical exception binding stored in the approval.

    ``repository`` is the identity mapping, ``scope`` the finding/observation
    identifier or ``profile-mismatch:<selected>:<detected>``, ``candidate``
    the digest from candidate_digest().
    """
    return {
        "kind": "security-exception",
        "repository": {"root": repository.get("root"),
                       "commit": repository.get("commit")},
        "scope": str(scope),
        "reason": str(reason),
        "policy_version": policy_version,
        "candidate_digest": candidate,
    }


def exception_subject(binding):
    """final.approval/1 subject entry for an exception binding."""
    scope_slug = "".join(c if c.isalnum() or c in "-_." else "-"
                        for c in binding["scope"])[:120] or "scope"
    return [{"path": f"security-exception/{scope_slug}",
             "sha256": sha256_json(binding)}]


def validate_authentication(approval, policy=None, now=None):
    """Return a list of authentication-evidence errors (empty when valid).

    A JSON claim such as ``authenticated: true`` is never evidence: only the
    mechanism, the OS user against the owner policy, and the timestamp
    relationships are checked.
    """
    errs = []
    if not isinstance(approval, dict):
        return ["approval is not an object"]
    auth = approval.get("authentication")
    if not isinstance(auth, dict):
        return ["authentication evidence is required"]
    if auth.get("mechanism") != AUTH_MECHANISM:
        errs.append(f"authentication mechanism must be {AUTH_MECHANISM!r}")
    os_user = auth.get("os_user")
    if not isinstance(os_user, str) or not os_user.strip():
        errs.append("authentication os_user is required")
    try:
        if policy is None or not isinstance(policy, dict):
            policy = load_policy(policy)
    except OwnerAuthError as exc:
        errs.append(str(exc))
        policy = None
    if policy is not None and isinstance(os_user, str):
        expected = policy["authorized_owner"]["local_user"]
        if os_user != expected:
            errs.append(f"authentication os_user {os_user!r} is not the "
                        f"authorized owner {expected!r}")
    try:
        auth_at = parse_ts(auth.get("authenticated_at"))
    except ValueError as exc:
        errs.append(str(exc))
        auth_at = None
    if auth_at is None:
        errs.append("authentication authenticated_at is required")
    try:
        granted_at = parse_ts(approval.get("granted_at"))
    except ValueError as exc:
        errs.append(str(exc))
        granted_at = None
    if granted_at is None:
        errs.append("approval granted_at is required")
    current = _now(now)
    skew = datetime.timedelta(seconds=CLOCK_SKEW_SECONDS)
    if auth_at is not None and granted_at is not None:
        if auth_at > granted_at + skew:
            errs.append("authentication occurred after the approval was granted")
        if granted_at - auth_at > datetime.timedelta(seconds=AUTH_MAX_AGE_SECONDS):
            errs.append("authentication evidence is older than the approval")
    if auth_at is not None and auth_at > current + skew:
        errs.append("authentication timestamp is in the future")
    return errs


def validate_security_exception(approval, *, repository, scope, reason,
                                policy_version, candidate, policy=None,
                                now=None):
    """Validate an owner approval authorizing a security exception.

    Returns a list of errors. The approval must be an active, unexpired,
    unconsumed A5 owner record whose authentication evidence validates and
    whose subject digest equals the canonical exception binding.
    """
    errs = []
    if not isinstance(approval, dict):
        return ["security exception approval is not an object"]
    if approval.get("artifact") != APPROVAL_ARTIFACT:
        errs.append(f"approval artifact must be {APPROVAL_ARTIFACT!r}")
    if approval.get("action_class") != SECURITY_EXCEPTION_ACTION:
        errs.append(f"security exception requires action class {SECURITY_EXCEPTION_ACTION}")
    if approval.get("stage") != SECURITY_EXCEPTION_STAGE:
        errs.append(f"security exception requires stage {SECURITY_EXCEPTION_STAGE}")
    if approval.get("decision") != "granted":
        errs.append("security exception approval must be granted")
    if approval.get("status") != "active":
        errs.append(f"security exception approval is not active "
                    f"({approval.get('status')!r})")
    if (approval.get("approver") or {}).get("identity") != "owner":
        errs.append("security exception must be approved by the owner identity")
    if approval.get("policy_version") != policy_version:
        errs.append(f"approval policy_version must be {policy_version!r}")
    if approval.get("used_for"):
        errs.append("security exception approval was already consumed (replay)")
    try:
        expires = parse_ts(approval.get("expires_at"))
    except ValueError as exc:
        errs.append(str(exc))
        expires = None
    if expires is None:
        errs.append("security exception approval must be time-bound (expires_at)")
    elif expires <= _now(now):
        errs.append("security exception approval is expired")
    errs.extend(validate_authentication(approval, policy=policy, now=now))

    binding = exception_binding(repository=repository, scope=scope,
                                reason=reason, policy_version=policy_version,
                                candidate=candidate)
    recorded = approval.get("security_exception")
    if not isinstance(recorded, dict):
        errs.append("approval lacks the security_exception binding")
    elif recorded != binding:
        errs.append("security_exception binding does not match the evaluated "
                    "repository/scope/reason/policy/candidate")
    expected_subject = exception_subject(binding)
    if approval.get("subject") != expected_subject:
        errs.append("approval subject does not match the exception binding")
    if approval.get("subject_digest") != subject_digest(expected_subject):
        errs.append("approval subject_digest is invalid")
    return errs


def self_test():
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="approval_auth_"))
    try:
        policy = tmp / "owner-policy.json"
        policy.write_text(json.dumps(
            {"policy": POLICY_ARTIFACT,
             "authorized_owner": {"local_user": "owner-x"}}), encoding="utf-8")
        now = datetime.datetime(2026, 12, 19, 12, 0, 0, tzinfo=datetime.timezone.utc)
        grant = "2026-12-19T11:59:00Z"
        good = {"granted_at": grant,
                "authentication": {"mechanism": AUTH_MECHANISM,
                                   "os_user": "owner-x",
                                   "authenticated_at": "2026-12-19T11:58:00Z"}}
        assert validate_authentication(good, policy=policy, now=now) == []
        # A bare boolean is not evidence and cannot rescue a bad mechanism.
        forged = {"granted_at": grant,
                  "authentication": {"authenticated": True,
                                     "mechanism": "made-up",
                                     "os_user": "intruder",
                                     "authenticated_at": "not-a-timestamp"}}
        errs = validate_authentication(forged, policy=policy, now=now)
        assert len(errs) >= 3, errs
        wrong_user = json.loads(json.dumps(good))
        wrong_user["authentication"]["os_user"] = "intruder"
        assert any("authorized owner" in e for e in
                   validate_authentication(wrong_user, policy=policy, now=now))
        after = json.loads(json.dumps(good))
        after["authentication"]["authenticated_at"] = "2026-12-19T12:30:00Z"
        assert any("after the approval" in e for e in
                   validate_authentication(after, policy=policy, now=now))
        future = json.loads(json.dumps(good))
        future["authentication"]["authenticated_at"] = "2026-12-20T00:00:00Z"
        future["granted_at"] = "2026-12-20T00:01:00Z"
        assert any("future" in e for e in
                   validate_authentication(future, policy=policy, now=now))

        repo = {"root": "/tmp/repo", "commit": "a" * 40, "dirty": False}
        candidate = candidate_digest([], "b" * 64, "API")
        binding = exception_binding(repository=repo, scope="FC-SEC-001",
                                    reason="fixture credential",
                                    policy_version="final.governance/1",
                                    candidate=candidate)
        subject = exception_subject(binding)
        approval = {
            "artifact": APPROVAL_ARTIFACT, "action_class": "A5",
            "stage": "final.verification", "decision": "granted",
            "status": "active", "approver": {"identity": "owner"},
            "policy_version": "final.governance/1",
            "expires_at": "2026-12-19T13:00:00Z", "used_for": [],
            "granted_at": grant, "authentication": good["authentication"],
            "security_exception": binding, "subject": subject,
            "subject_digest": subject_digest(subject),
        }
        kw = dict(repository=repo, scope="FC-SEC-001",
                  reason="fixture credential",
                  policy_version="final.governance/1", candidate=candidate)
        assert validate_security_exception(approval, policy=policy, now=now, **kw) == []
        # Scope, candidate or reason drift invalidates the approval.
        for changed in (dict(kw, scope="FC-SEC-002"),
                        dict(kw, candidate="c" * 64),
                        dict(kw, reason="another reason")):
            assert validate_security_exception(approval, policy=policy,
                                               now=now, **changed), changed
        consumed = json.loads(json.dumps(approval))
        consumed["used_for"] = ["verdict:1"]
        assert any("replay" in e for e in validate_security_exception(
            consumed, policy=policy, now=now, **kw))
        expired = json.loads(json.dumps(approval))
        expired["expires_at"] = "2020-01-01T00:00:00Z"
        assert any("expired" in e for e in validate_security_exception(
            expired, policy=policy, now=now, **kw))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print("approval_auth self-test OK (mechanism, policy user, timestamps, "
          "binding drift, replay, expiry)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    if "--check-environment" in argv:
        path = None
        if "--policy" in argv:
            path = argv[argv.index("--policy") + 1]
        try:
            policy = load_policy(path)
        except OwnerAuthError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            return 3
        print(json.dumps({"ok": True,
                          "policy": str(resolve_policy_path(path)),
                          "authorized_owner": policy["authorized_owner"],
                          "local_user": getpass.getuser(),
                          "interactive_terminal": bool(
                              sys.stdin.isatty() and sys.stdout.isatty())}, indent=2))
        return 0
    print("usage: approval_auth.py --check-environment [--policy PATH] | --self-test",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
