#!/usr/bin/env python3
"""Final governance and approval engine (final.approval/1). Stdlib only.

Authorizes owner decisions; it never executes stage work and never writes
stage artifacts. Approvals are artifact-bound records validated against the
canonical Project State.

Rules enforced here
-------------------
* A0 needs no approval. A1-A5 and A7 are owner-only. A6 requires separation
  of duties: the approver must differ from the run that produced the subject.
* No self-approval for any class: approver != requested_by/producer.
* Subject binding: an approval names artifact paths + SHA-256 digests; the
  subject digest is recomputed on every consumption, so a revised artifact
  invalidates the approval.
* Policy binding: approvals record the governance policy version; another
  version is refused.
* Replay resistance: an approval is bound to project, stage and subject, and
  a consumed approval cannot be used for a second transition.
* Evidence validation: referenced evidence IDs must exist in the state.
* Delivery fails closed: final Delivery requires A1, A2 and A7 active plus a
  passing Verification stage and passing control evidence. Missing, stale,
  revoked, expired or unavailable governance evidence blocks Delivery. No
  stage command, plugin, host adapter or direct engine invocation bypasses
  this gate.

Usage:
    python3 governance.py --self-test
    python3 governance.py --state-dir DIR grant --approval FILE
    python3 governance.py --state-dir DIR check --action A7 --stage final.delivery --subject FILE
    python3 governance.py --state-dir DIR gate-delivery [--control CTRL-SEC-001 ...]

Exit codes: 0 ok - 2 invalid input/approval - 3 refused/blocked. Stdlib only.
"""
import argparse
import copy
import datetime
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "engines"))
from project_state import (  # noqa: E402
    StateError, load_state, save_state, next_revision, subject_digest, _is_sha,
)
from approval_auth import (  # noqa: E402
    OwnerAuthError, load_policy as load_owner_policy,
    validate_authentication,
)

ARTIFACT = "final.approval/1"
SCHEMA_VERSION = 1
POLICY_VERSION = "final.governance/1"
OWNER_IDENTITY = "owner"
OWNER_ONLY = frozenset({"A1", "A2", "A3", "A4", "A5", "A7"})
ACTION_CLASSES = ("A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7")
STATUSES = ("active", "invalidated", "revoked", "expired", "denied", "superseded")


class GovernanceError(Exception):
    """Approval invalid, missing or unauthorized."""


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(value):
    if not value:
        return None
    try:
        return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        raise GovernanceError(f"invalid timestamp {value!r}") from None


def _is_expired(approval, now=None):
    exp = _parse_ts(approval.get("expires_at"))
    return exp is not None and exp <= (now or datetime.datetime.now(datetime.timezone.utc))


def build_approval(approval_id, action_class, stage, subject, approver_identity,
                   requested_by, scope="", evidence_refs=(), expires_at=None,
                   conditions=(), project_id=None, policy_version=POLICY_VERSION,
                   role="project-owner"):
    """Construct a well-formed approval record (not yet granted)."""
    return {
        "artifact": ARTIFACT,
        "schema_version": SCHEMA_VERSION,
        "approval_id": approval_id,
        "action_class": action_class,
        "stage": stage,
        "scope": scope,
        "subject": [{"path": str(s["path"]), "sha256": str(s["sha256"])} for s in subject],
        "subject_digest": subject_digest(subject),
        "decision": "granted",
        "status": "active",
        "approver": {"identity": approver_identity, "role": role},
        "requested_by": requested_by,
        "producer_identity": requested_by,
        "granted_at": _now(),
        "expires_at": expires_at,
        "conditions": list(conditions),
        "evidence_refs": list(evidence_refs),
        "policy_version": policy_version,
        "project_id": project_id,
        "invalidated": None,
        "used_for": [],
    }


def validate_approval(approval, state=None, stage_ids=None, now=None,
                      owner_policy=None):
    """Return a list of errors (empty when the approval is valid for use).

    Owner-only approvals must carry authentication evidence that validates
    against the owner policy: a bare ``authenticated: true`` claim or a
    self-declared OS user is rejected. This is still an operational gate,
    not a cryptographic identity proof (see approval_auth).
    """
    errs = []
    if not isinstance(approval, dict):
        return ["approval is not an object"]
    if approval.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if approval.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported schema_version")
    aid = approval.get("approval_id") or approval.get("id")
    if not aid or not str(aid).startswith("APR-"):
        errs.append("approval_id must start with 'APR-'")
    cls = approval.get("action_class")
    if cls not in ACTION_CLASSES:
        errs.append(f"invalid action_class {cls!r}")
    elif cls == "A0":
        errs.append("A0 is routine work and needs no approval record")
    stage = approval.get("stage")
    if stage_ids is not None and stage not in stage_ids:
        errs.append(f"unknown stage {stage!r}")
    subject = approval.get("subject")
    if not isinstance(subject, list) or not subject:
        errs.append("subject must be a non-empty list")
    else:
        for entry in subject:
            if not isinstance(entry, dict) or not entry.get("path") or not _is_sha(entry.get("sha256")):
                errs.append("each subject entry needs path and a sha256 digest")
        if approval.get("subject_digest") != subject_digest(subject):
            errs.append("subject_digest does not match the subject (artifact changed?)")
    if approval.get("decision") not in ("granted", "denied"):
        errs.append("decision must be granted or denied")
    if approval.get("status") not in STATUSES:
        errs.append("invalid status")
    elif approval.get("status") != "active":
        errs.append(f"approval is not active ({approval.get('status')})")
    if _is_expired(approval, now):
        errs.append("approval is expired")
    approver = (approval.get("approver") or {}).get("identity")
    if not approver:
        errs.append("approver.identity is required")
    if approver and approver in (approval.get("requested_by"), approval.get("producer_identity")):
        errs.append("self-approval refused: approver is the requesting/producing identity")
    if cls in OWNER_ONLY and approver and approver != OWNER_IDENTITY:
        errs.append(f"{cls} is owner-only; approver {approver!r} is not the owner")
    if cls in OWNER_ONLY:
        try:
            policy = (owner_policy if isinstance(owner_policy, dict)
                      else load_owner_policy(owner_policy, allow_env=False))
        except OwnerAuthError:
            policy = None  # reported by validate_authentication
        errs.extend(validate_authentication(approval, policy=policy, now=now))
    if cls == "A6" and approver == approval.get("producer_identity"):
        errs.append("A6 requires separation of duties: the producing run cannot approve")
    if approval.get("policy_version") != POLICY_VERSION:
        errs.append(f"policy_version must be {POLICY_VERSION!r}")
    release_commit = approval.get("release_commit")
    if release_commit is not None and not (
            isinstance(release_commit, str) and len(release_commit) == 40
            and all(c in "0123456789abcdef" for c in release_commit.lower())):
        errs.append("release_commit must be a 40-hex Git commit")
    for field in ("evidence_digest", "checklist_digest", "controls_digest"):
        value = approval.get(field)
        if value is not None and not _is_sha(value):
            errs.append(f"{field} must be a sha256 digest")
    if state is not None:
        if approval.get("project_id") not in (None, state["project"]["project_id"]):
            errs.append("approval belongs to a different project")
        known = {e["id"] for e in state.get("evidence") or []}
        for ref in approval.get("evidence_refs") or []:
            if ref not in known:
                errs.append(f"evidence {ref!r} does not exist in the project state")
        if cls in ("A6", "A7") and not (approval.get("evidence_refs") or []):
            errs.append(f"{cls} requires at least one evidence reference")
    return errs


def grant_approval(state, approval):
    """Validate and register an approval in the state (structural registration)."""
    errs = validate_approval(approval, state)
    if errs:
        raise GovernanceError("approval refused: " + "; ".join(errs))
    record = copy.deepcopy(approval)
    record["id"] = record.pop("approval_id")
    state["approvals"].append(record)
    return record


def find_approval(state, approval_id):
    for ap in state.get("approvals") or []:
        if ap.get("id") == approval_id:
            return ap
    return None


def require_approval(state, action_class, stage, subject, now=None, consume_for=None):
    """Return an active, matching approval or raise GovernanceError."""
    digest = subject_digest(subject)
    matches = []
    for ap in state.get("approvals") or []:
        if ap.get("action_class") != action_class or ap.get("stage") != stage:
            continue
        if ap.get("subject_digest") != digest:
            continue
        errs = validate_approval(ap, state, now=now)
        if errs:
            continue
        matches.append(ap)
    if not matches:
        raise GovernanceError(
            f"no active {action_class} approval for {stage} subject {digest}")
    chosen = matches[-1]
    if consume_for:
        if chosen.setdefault("used_for", []) and consume_for in chosen["used_for"]:
            raise GovernanceError(f"approval {chosen['id']} already used for {consume_for} (replay)")
        chosen["used_for"].append(consume_for)
    return chosen


def invalidate_for_change(state, approval_id, reason="subject changed"):
    ap = find_approval(state, approval_id)
    if not ap:
        raise GovernanceError(f"unknown approval {approval_id}")
    if ap.get("status") == "active":
        ap["status"] = "invalidated"
        ap["invalidated"] = {"at": _now(), "by": "governance", "reason": reason}
    return ap


def revoke_approval(state, approval_id, reason):
    ap = find_approval(state, approval_id)
    if not ap:
        raise GovernanceError(f"unknown approval {approval_id}")
    ap["status"] = "revoked"
    ap["invalidated"] = {"at": _now(), "by": "owner", "reason": reason}
    return ap


def delivery_gate(state, subject, required_controls=(), now=None, consume_for=None):
    """Fail-closed gate for final Delivery. Returns the bound approvals.

    Required: Verification stage approved, no blocking blockers, A1 on the
    delivery subject, A2 for the delivery completion decision, A7 final
    delivery approval, and passing control evidence for every required
    control. Any missing/invalid/stale/unavailable evidence blocks.

    When consume_for is given, all approvals are marked used only AFTER every
    check passed, so a blocked delivery consumes nothing and a repeated
    delivery with the same marker is refused as a replay.
    """
    problems = []
    verification = (state.get("stages") or {}).get("final.verification") or {}
    if verification.get("status") != "approved":
        problems.append("Verification stage is not approved")
    if any(b.get("severity") == "blocking" and not b.get("resolved_at")
           for b in state.get("blockers") or []):
        problems.append("blocking blocker is open")
    approvals = {}
    for cls in ("A1", "A2", "A7"):
        try:
            approvals[cls] = require_approval(state, cls, "final.delivery", subject, now=now)
        except GovernanceError as exc:
            problems.append(str(exc))
    evidence = {(e.get("control_id"), e.get("result"))
                for e in state.get("evidence") or [] if e.get("kind") == "control"}
    for control in required_controls:
        if (control, "pass") not in evidence:
            problems.append(f"control {control} has no passing evidence")
    if problems:
        raise GovernanceError("delivery blocked: " + "; ".join(problems))
    if consume_for:
        for ap in approvals.values():
            if consume_for in (ap.get("used_for") or []):
                raise GovernanceError(f"approval {ap['id']} already used for {consume_for} (replay)")
        for ap in approvals.values():
            ap.setdefault("used_for", []).append(consume_for)
    return approvals


def verification_gate(state, subject, now=None):
    """Verification decisions need A6 by someone other than the verifying run."""
    return require_approval(state, "A6", "final.verification", subject, now=now)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="governance.py")
    ap.add_argument("--state-dir")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_grant = sub.add_parser("grant")
    p_grant.add_argument("--approval", required=True)
    p_check = sub.add_parser("check")
    p_check.add_argument("--action", required=True)
    p_check.add_argument("--stage", required=True)
    p_check.add_argument("--subject", required=True)
    p_gate = sub.add_parser("gate-delivery")
    p_gate.add_argument("--subject", required=True)
    p_gate.add_argument("--control", action="append", default=[])
    args = ap.parse_args(argv)
    try:
        if not args.state_dir:
            raise GovernanceError("--state-dir is required")
        state = load_state(args.state_dir)
        if args.cmd == "grant":
            approval = json.loads(Path(args.approval).read_text(encoding="utf-8"))
            record = grant_approval(state, approval)
            nxt = next_revision(state)
            nxt["change_history"].append({"revision": nxt["revision"], "at": _now(),
                                          "actor": "governance",
                                          "summary": f"granted {record['id']} ({record['action_class']})",
                                          "digest": None})
            save_state(args.state_dir, nxt, expected_revision=state["revision"])
            print(f"granted {record['id']}")
        elif args.cmd == "check":
            subject = [{"path": args.subject, "sha256": __import__("project_state").file_sha256(args.subject)}]
            ap_rec = require_approval(state, args.action, args.stage, subject)
            print(f"valid: {ap_rec['id']}")
        elif args.cmd == "gate-delivery":
            subject = [{"path": args.subject, "sha256": __import__("project_state").file_sha256(args.subject)}]
            approvals = delivery_gate(state, subject, required_controls=args.control)
            print("delivery authorized by " + ", ".join(a["id"] for a in approvals.values()))
        return 0
    except GovernanceError as exc:
        print(f"governance refused: {exc}", file=sys.stderr)
        return 3
    except (StateError, OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"governance error: {exc}", file=sys.stderr)
        return 2


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def self_test():
    from project_state import new_state, seal

    STAGES = ["final.discovery", "final.requirements", "final.architecture",
              "final.design", "final.planning", "final.development",
              "final.verification", "final.delivery"]
    state = new_state("prj_gov", name="Gov", stage_ids=STAGES)
    state["evidence"] = [
        {"id": "EV-TEST", "kind": "test", "ref": "tests.log", "result": "pass"},
        {"id": "EV-CTRL", "kind": "control", "control_id": "CTRL-SEC-001", "result": "pass"},
    ]
    subject = [{"path": "artifact.json", "sha256": "a" * 64}]

    owner_user = load_owner_policy()["authorized_owner"]["local_user"]

    def approval(**over):
        base = build_approval("APR-001", "A7", "final.delivery", subject, "owner",
                              requested_by="run:abc", evidence_refs=["EV-TEST"])
        base["authentication"] = {"mechanism": "local-interactive-tty",
                                  "os_user": owner_user,
                                  "authenticated_at": base["granted_at"]}
        base.update(over)
        return base

    # Valid owner approval.
    good = approval()
    assert validate_approval(good, state, stage_ids=STAGES) == []
    grant_approval(state, good)

    # Non-owner for owner-only classes.
    bad = approval(approval_id="APR-002", approver={"identity": "agent", "role": "agent"})
    assert any("owner-only" in e for e in validate_approval(bad, state, stage_ids=STAGES))

    # Self-approval.
    bad = approval(approval_id="APR-003", approver={"identity": "run:abc", "role": "agent"})
    assert any("self-approval" in e for e in validate_approval(bad, state, stage_ids=STAGES))

    # A6 separation of duties.
    a6 = approval(approval_id="APR-004", action_class="A6", stage="final.verification",
                  producer_identity="run:verify")
    a6_bad = copy.deepcopy(a6)
    a6_bad["approver"] = {"identity": "run:verify", "role": "agent"}
    assert any("separation" in e for e in validate_approval(a6_bad, state, stage_ids=STAGES))

    # Artifact binding: revised artifact no longer matches.
    revised = [{"path": "artifact.json", "sha256": "b" * 64}]
    try:
        require_approval(state, "A7", "final.delivery", revised)
        raise AssertionError("approval must not transfer to a revised artifact")
    except GovernanceError:
        pass

    # Replay: same approval cannot be consumed twice for the same purpose.
    require_approval(state, "A7", "final.delivery", subject, consume_for="deliver:1")
    try:
        require_approval(state, "A7", "final.delivery", subject, consume_for="deliver:1")
        raise AssertionError("replay must be refused")
    except GovernanceError as exc:
        assert "replay" in str(exc)

    # Expired / revoked / different project / invalid policy.
    expired = approval(approval_id="APR-005", expires_at="2000-01-01T00:00:00Z")
    assert any("expired" in e for e in validate_approval(expired, state, stage_ids=STAGES))
    revoked = approval(approval_id="APR-006", status="revoked")
    assert any("not active" in e for e in validate_approval(revoked, state, stage_ids=STAGES))
    other = approval(approval_id="APR-007", project_id="prj_other")
    assert any("different project" in e for e in validate_approval(other, state, stage_ids=STAGES))
    bad_policy = approval(approval_id="APR-008", policy_version="final.governance/0")
    assert any("policy_version" in e for e in validate_approval(bad_policy, state, stage_ids=STAGES))
    bad_commit = approval(approval_id="APR-010", release_commit="not-a-commit")
    assert any("release_commit" in e for e in validate_approval(bad_commit, state, stage_ids=STAGES))
    bad_evidence = approval(approval_id="APR-011", evidence_digest="zz")
    assert any("evidence_digest" in e for e in validate_approval(bad_evidence, state, stage_ids=STAGES))

    # Missing evidence reference.
    missing_ev = approval(approval_id="APR-009", evidence_refs=["EV-MISSING"])
    assert any("does not exist" in e for e in validate_approval(missing_ev, state, stage_ids=STAGES))

    # Approval invalidation after change.
    ap = find_approval(state, "APR-001")
    invalidate_for_change(state, "APR-001", "artifact revised")
    assert ap["status"] == "invalidated"
    try:
        require_approval(state, "A7", "final.delivery", subject)
        raise AssertionError("invalidated approval must not be usable")
    except GovernanceError:
        pass

    # Delivery gate fails closed, then passes only with complete governance.
    delivery_subject = [{"path": "release.json", "sha256": "c" * 64}]
    try:
        delivery_gate(state, delivery_subject)
        raise AssertionError("delivery must be blocked without governance")
    except GovernanceError as exc:
        assert "Verification stage is not approved" in str(exc)

    state["stages"]["final.verification"]["status"] = "approved"
    state["stages"]["final.verification"]["approved_baseline"] = {"path": "v.json", "sha256": None, "approval_id": "APR-V"}
    for i, cls in enumerate(("A1", "A2", "A7"), start=20):
        ap = build_approval(f"APR-{i:03d}", cls, "final.delivery", delivery_subject,
                            "owner", requested_by=f"run:deliver-{i}", evidence_refs=["EV-TEST"])
        ap["authentication"] = {"mechanism": "local-interactive-tty",
                                "os_user": owner_user,
                                "authenticated_at": ap["granted_at"]}
        grant_approval(state, ap)
    # A control without passing evidence still blocks.
    try:
        delivery_gate(state, delivery_subject, required_controls=["CTRL-SEC-001", "CTRL-MISSING"])
        raise AssertionError("missing control evidence must block")
    except GovernanceError as exc:
        assert "CTRL-MISSING" in str(exc)
    approvals = delivery_gate(state, delivery_subject, required_controls=["CTRL-SEC-001"],
                              consume_for="delivery:7.0.0")
    assert set(approvals) == {"A1", "A2", "A7"}
    try:
        delivery_gate(state, delivery_subject, required_controls=["CTRL-SEC-001"],
                      consume_for="delivery:7.0.0")
        raise AssertionError("repeated delivery transition must be refused as replay")
    except GovernanceError as exc:
        assert "replay" in str(exc)
    seal(state)
    print("governance self-test OK (owner-only, no self-approval, A6 separation, artifact binding, "
          "replay, expiry/revocation/project/policy/evidence, invalidation, fail-closed delivery gate, controls)")


if __name__ == "__main__":
    sys.exit(main())
