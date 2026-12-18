#!/usr/bin/env python3
"""Repository-release governance evaluator (final.release-decision/1).

Represents a Final repository release as a legitimate governed workflow:
Verification evidence -> Verification approval -> Delivery approvals ->
Delivery gate. It never grants an approval; owner approvals are validated
only when they actually exist.

Inputs
------
--manifest      final.delivery-manifest/1 JSON
--evidence      final.release-verification/1 JSON (see collect-release-evidence.py)
--approvals     directory of final.approval/1 JSON files (may be empty)
--controls      controls registry (default: engines/controls.json)
--root          repository root for artifact hash verification
--output        where to write the decision JSON (optional)

Decision vocabulary
-------------------
BLOCKED                    a non-owner prerequisite fails or the gate refuses
READY_FOR_OWNER_APPROVAL    every non-owner prerequisite passes; owner
                           approvals (A1 verification, A1/A2/A7 delivery) are
                           missing but valid
APPROVED                   all approvals are active and the Delivery gate passes
REJECTED                   an approval was explicitly denied or revoked

The release subject an approval binds to is the canonical digest of the
release identity, the sorted artifact paths/digests and the version carriers
(independent of approvals, evidence or checklist, so there is no cycle).

Usage:
    python3 release_evaluator.py --manifest M.json --evidence E.json \
        [--approvals DIR] [--controls controls.json] [--root REPO] [--output D.json]
    python3 release_evaluator.py --self-test
Exit codes: 0 evaluated (any decision) - 2 invalid input. Stdlib only.
"""
import argparse
import hashlib
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from governance import (  # noqa: E402
    POLICY_VERSION, GovernanceError, delivery_gate, validate_approval,
)
from project_state import subject_digest  # noqa: E402

EVIDENCE_ARTIFACT = "final.release-verification/1"
DECISION_ARTIFACT = "final.release-decision/1"
SCHEMA_VERSION = 1
PROJECT_ID = "prj_final_repository_release"
DECISIONS = ("BLOCKED", "READY_FOR_OWNER_APPROVAL", "APPROVED", "REJECTED")
CHECK_RESULTS = ("pass", "fail", "not-evaluated")
OWNER_APPROVALS = (("final.verification", "A1"),
                   ("final.delivery", "A1"),
                   ("final.delivery", "A2"),
                   ("final.delivery", "A7"))
CHECKLIST_IDS = ("DL-C1", "DL-C2", "DL-C3", "DL-C4", "DL-C5", "DL-C6")


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _hash_ok(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value.lower())


def canonical_sha256(root, rel):
    """Published bytes: the Git blob when available, else the checkout file."""
    import subprocess
    try:
        proc = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f":{rel}"],
                              capture_output=True)
        if proc.returncode == 0:
            return hashlib.sha256(proc.stdout).hexdigest()
    except OSError:
        pass
    return sha256_file(Path(root) / rel)


def release_subject(manifest):
    """The exact release subject an approval binds to (no cycles)."""
    return {"release": manifest.get("release"),
            "artifacts": sorted(({"path": a.get("path"), "sha256": a.get("sha256")}
                                 for a in manifest.get("artifacts") or []),
                                key=lambda a: str(a["path"])),
            "version_sync": [{"path": c.get("path"), "value": c.get("value")}
                             for c in (manifest.get("version_sync") or {}).get("carriers") or []]}


def release_subject_sha(manifest):
    return sha256_text(canonical_json(release_subject(manifest)))


def release_subject_digest(manifest):
    return "sha256:" + release_subject_sha(manifest)


def evidence_semantic_digest(evidence):
    """Stable digest of the verification evidence set (re-runs stay equal)."""
    payload = {
        "manifest_digest": evidence.get("manifest_digest"),
        "status": evidence.get("status"),
        "checks": sorted(({"id": c.get("id"), "result": c.get("result")}
                          for c in evidence.get("checks") or []), key=lambda c: str(c["id"])),
        "controls": sorted(({"control_id": c.get("control_id"),
                             "applicability": c.get("applicability"),
                             "result": c.get("result")}
                            for c in evidence.get("controls") or []),
                           key=lambda c: str(c["control_id"])),
    }
    return "sha256:" + sha256_text(canonical_json(payload))


def controls_digest(evidence):
    payload = sorted(({"control_id": c.get("control_id"),
                       "applicability": c.get("applicability"),
                       "result": c.get("result")}
                      for c in evidence.get("controls") or []),
                     key=lambda c: str(c["control_id"]))
    return "sha256:" + sha256_text(canonical_json(payload))


def checklist_digest(rows, required_owner=OWNER_APPROVALS):
    """Digest of the checklist evaluation: non-owner results + required owner set.

    DL-C6's own result depends on whether approvals exist, so the digest binds
    the *required* owner approval set instead of its current status. Each
    approval's status is bound separately in its own record.
    """
    payload = [{"id": r["id"], "result": r["result"]} for r in rows if r["id"] != "DL-C6"]
    payload.append({"id": "DL-C6", "requires": [f"{s}:{c}" for s, c in required_owner]})
    return "sha256:" + sha256_text(canonical_json(payload))


def is_commit(value):
    return (isinstance(value, str) and len(value) == 40
            and all(c in "0123456789abcdef" for c in value.lower()))


def _is_ancestor(root, ancestor, descendant="HEAD"):
    import subprocess
    try:
        proc = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor",
                               ancestor, descendant], capture_output=True)
        return proc.returncode == 0
    except OSError:
        return False


def approval_subject(manifest):
    version = (manifest.get("release") or {}).get("version")
    return [{"path": f"final.release-subject/{version}", "sha256": release_subject_sha(manifest)}]


def manifest_errors(manifest, root=None):
    errs = []
    if not isinstance(manifest, dict) or manifest.get("artifact") != "final.delivery-manifest/1":
        return ["manifest artifact must be final.delivery-manifest/1"]
    release = manifest.get("release") or {}
    if release.get("product") != "Final":
        errs.append("release.product must be Final")
    version = release.get("version")
    if not version or release.get("tag") != f"v{version}":
        errs.append("release.tag must be v<version>")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        errs.append("artifacts must be a non-empty list")
        artifacts = []
    seen = set()
    for art in artifacts:
        path = art.get("path")
        if not path or path in seen:
            errs.append(f"invalid/duplicate artifact path {path!r}")
            continue
        seen.add(path)
        if not _hash_ok(art.get("sha256")):
            errs.append(f"{path}: invalid sha256")
        elif root is not None:
            real = Path(root) / path
            if not real.is_file():
                errs.append(f"{path}: artifact missing from the tree")
            elif canonical_sha256(root, path) != art["sha256"]:
                errs.append(f"{path}: hash mismatch")
    sync = manifest.get("version_sync") or {}
    if sync.get("ok") is not True:
        errs.append("version_sync.ok must be true")
    if not sync.get("carriers"):
        errs.append("version_sync.carriers is required")
    return errs


def verification_errors(evidence, manifest):
    errs = []
    if not isinstance(evidence, dict) or evidence.get("artifact") != EVIDENCE_ARTIFACT:
        return [f"evidence artifact must be {EVIDENCE_ARTIFACT}"]
    if evidence.get("schema_version") != SCHEMA_VERSION:
        errs.append("unsupported evidence schema_version")
    if evidence.get("project_id") != PROJECT_ID:
        errs.append(f"evidence project_id must be {PROJECT_ID!r}")
    release = evidence.get("release") or {}
    wanted = manifest.get("release") or {}
    for key in ("product", "version", "tag"):
        if release.get(key) != wanted.get(key):
            errs.append(f"evidence release.{key} does not match the manifest")
    if evidence.get("manifest_digest") != release_subject_digest(manifest):
        errs.append("evidence manifest_digest does not match the current release subject")
    if evidence.get("status") != "complete":
        errs.append(f"verification evidence is {evidence.get('status')!r}, not complete")
    checks = evidence.get("checks")
    if not isinstance(checks, list) or not checks:
        errs.append("checks must be a non-empty list")
        checks = []
    seen = set()
    for check in checks:
        cid = check.get("id")
        if not cid or cid in seen:
            errs.append(f"invalid/duplicate check id {cid!r}")
        seen.add(cid)
        if check.get("result") not in CHECK_RESULTS:
            errs.append(f"{cid}: invalid result")
        if check.get("result") == "pass" and check.get("exit_code") != 0:
            errs.append(f"{cid}: a pass requires exit code 0")
        if not _hash_ok(check.get("output_sha256")):
            errs.append(f"{cid}: output_sha256 is required")
        if check.get("mandatory") and check.get("result") != "pass":
            errs.append(f"{cid}: mandatory check is {check.get('result')}")
    env = evidence.get("environment") or {}
    if not env.get("boundary"):
        errs.append("environment.boundary declaration is required")
    return errs


def control_errors(evidence, controls):
    errs = []
    entries = {e.get("control_id"): e for e in evidence.get("controls") or []}
    registered = {c.get("id"): c for c in (controls or {}).get("controls") or []}
    for cid, ctl in registered.items():
        entry = entries.pop(cid, None)
        if entry is None:
            errs.append(f"{cid}: no control evidence")
            continue
        if ctl.get("state") == "retired":
            if entry.get("applicability") != "retired" or not entry.get("justification"):
                errs.append(f"{cid}: retired control needs applicability 'retired' and a justification")
            continue
        if entry.get("applicability") == "inapplicable":
            if not entry.get("justification"):
                errs.append(f"{cid}: inapplicable control needs a documented justification")
            continue
        if entry.get("applicability") != "applicable":
            errs.append(f"{cid}: invalid applicability {entry.get('applicability')!r}")
        if entry.get("result") != "pass":
            errs.append(f"{cid}: control evidence is {entry.get('result')!r}, not pass")
    for extra in entries:
        errs.append(f"{extra}: control is not registered")
    return errs


def _check_result(evidence, check_id):
    for check in evidence.get("checks") or []:
        if check.get("id") == check_id:
            return check.get("result")
    return "not-evaluated"


def evaluate(manifest, evidence, approvals=(), controls=None, root=None, expected_commit=None):
    """Return the final.release-decision/1 dict. Never mutates approvals."""
    conditions = []

    def add(cid, severity, status, detail):
        conditions.append({"id": cid, "severity": severity, "status": status, "detail": detail})

    m_errs = manifest_errors(manifest, root=root)
    add("manifest", "blocking", "pass" if not m_errs else "fail",
        "manifest artifacts verified" if not m_errs else "; ".join(m_errs))

    v_errs = verification_errors(evidence, manifest)
    add("verification-evidence", "blocking", "pass" if not v_errs else "fail",
        "repository-release verification evidence complete" if not v_errs else "; ".join(v_errs))

    c_errs = control_errors(evidence, controls)
    add("control-evidence", "blocking", "pass" if not c_errs else "fail",
        "all applicable controls evaluated" if not c_errs else "; ".join(c_errs))

    sync_ok = (manifest.get("version_sync") or {}).get("ok") is True
    add("version-sync", "blocking", "pass" if sync_ok else "fail",
        "version carriers synchronized" if sync_ok else "version carriers are not synchronized")

    identity = all(_check_result(evidence, cid) == "pass"
                   for cid in ("T-IDENTITY", "T-LINKS", "T-SECRETS"))
    add("public-consistency", "blocking", "pass" if identity else "fail",
        "identity, link and secret checks passed" if identity
        else "identity/link/secret evidence missing or failing")

    # --- Exact release context every owner approval must cover. ---
    commit = evidence.get("commit")
    commit_ok = is_commit(commit)
    if not commit_ok:
        commit_detail = "a valid 40-hex release commit is required in the evidence"
    elif expected_commit and commit != expected_commit:
        commit_ok = False
        commit_detail = f"evidence commit {commit} is not the requested {expected_commit}"
    elif root is not None and not _is_ancestor(root, commit):
        commit_ok = False
        commit_detail = f"release commit {commit} is not an ancestor of HEAD"
    else:
        commit_detail = f"release commit {commit}"
    add("commit-binding", "blocking", "pass" if commit_ok else "fail", commit_detail)

    ev_digest = evidence_semantic_digest(evidence)
    ctrl_digest = controls_digest(evidence)
    checklist_base = [
        {"id": "DL-C1", "item": "verification checks complete", "result": "pass" if not v_errs else "fail", "evidence": None},
        {"id": "DL-C2", "item": "manifest artifacts hash-verified", "result": "pass" if not m_errs else "fail", "evidence": None},
        {"id": "DL-C3", "item": "version carriers synchronized", "result": "pass" if sync_ok else "fail", "evidence": None},
        {"id": "DL-C4", "item": "identity, links and secrets clean", "result": "pass" if identity else "fail", "evidence": None},
        {"id": "DL-C5", "item": "control evidence complete", "result": "pass" if not c_errs else "fail", "evidence": None},
    ]
    cl_digest = checklist_digest(checklist_base)
    binding = {"release_commit": commit,
               "release_subject_digest": release_subject_digest(manifest),
               "evidence_digest": ev_digest,
               "controls_digest": ctrl_digest,
               "checklist_digest": cl_digest,
               "policy_version": POLICY_VERSION}

    # Owner approvals (validated only if present; never invented).
    expected_subject = approval_subject(manifest)
    expected_digest = subject_digest(expected_subject)
    approval_states = {}
    for stage, cls in OWNER_APPROVALS:
        key = f"{stage}:{cls}"
        matches = [a for a in approvals if a.get("stage") == stage
                   and a.get("action_class") == cls]
        state = "pending"
        detail = "no approval record"
        if matches:
            record = matches[-1]
            errs = validate_approval(record)
            if record.get("status") in ("denied", "revoked"):
                state, detail = "invalid", f"{record.get('status')} approval {record.get('approval_id') or record.get('id')}"
            elif errs:
                state, detail = "invalid", "; ".join(errs)
            elif record.get("subject_digest") != expected_digest:
                state, detail = "invalid", "approval is not bound to the current release subject (stale)"
            elif record.get("project_id") not in (None, PROJECT_ID):
                state, detail = "invalid", "approval belongs to another project"
            elif record.get("release_commit") != commit:
                state, detail = "invalid", "approval is not bound to the release commit"
            elif record.get("evidence_digest") != ev_digest:
                state, detail = "invalid", "approval is not bound to the current verification evidence"
            elif record.get("controls_digest") != ctrl_digest:
                state, detail = "invalid", "approval is not bound to the current control evaluation"
            elif record.get("checklist_digest") != cl_digest:
                state, detail = "invalid", "approval is not bound to the current checklist evaluation"
            else:
                state, detail = "pass", f"active approval {record.get('approval_id') or record.get('id')}"
        approval_states[key] = state
        add(f"approval:{key}", "owner", state, detail)

    checklist_rows = checklist_base + [{
        "id": "DL-C6", "item": "owner approvals active and bound", "evidence": None,
        "result": "pass" if all(s == "pass" for s in approval_states.values()) else "fail"}]
    incomplete = [r["id"] for r in checklist_rows if r["result"] != "pass"]
    non_owner_incomplete = [cid for cid in incomplete if cid != "DL-C6"]
    if not incomplete:
        add("checklist", "blocking", "pass", "checklist complete")
    elif non_owner_incomplete:
        add("checklist", "blocking", "fail", f"checklist incomplete: {non_owner_incomplete}")
    else:
        add("checklist", "owner", "pending", "checklist awaits owner approvals (DL-C6)")

    # External (administrative/owner-environment) items are reported, not faked.
    external = [
        {"id": "tcb-live-validation", "status": "blocked",
         "detail": "protected TCB install/verify requires administrator access"},
        {"id": "host-live-validation", "status": "blocked",
         "detail": "nine-command TUI listing and non-OpenCode hosts require their runtimes"},
    ]

    # Delivery gate: always attempt it and record the actual outcome.
    gate = {"status": "refused", "reason": None}
    if not m_errs and not v_errs and not c_errs:
        state = {"project": {"project_id": PROJECT_ID},
                 "stages": {"final.verification": {"status": "approved" if approval_states["final.verification:A1"] == "pass" else "awaiting_approval"},
                            "final.delivery": {"status": "awaiting_approval"}},
                 "approvals": [dict(a, id=a.get("approval_id") or a.get("id")) for a in approvals
                               if a.get("status") == "active"],
                 "evidence": ([{"id": "EV-TEST", "kind": "test", "result": "pass"}] +
                              [{"id": c.get("control_id"), "kind": "control",
                                "control_id": c.get("control_id"), "result": c.get("result")}
                               for c in evidence.get("controls") or [] if c.get("result") == "pass"]),
                 "blockers": []}
        active_controls = [ctl.get("id") for ctl in (controls or {}).get("controls") or []
                           if ctl.get("state") == "active"]
        try:
            delivery_gate(state, expected_subject, required_controls=active_controls)
            gate = {"status": "passed", "reason": "all Delivery approvals active"}
        except GovernanceError as exc:
            gate = {"status": "refused", "reason": str(exc)}
    else:
        gate = {"status": "refused", "reason": "non-owner prerequisites are not satisfied"}

    blocking = [c for c in conditions if c["severity"] == "blocking" and c["status"] != "pass"]
    rejected = [c for c in conditions if c["severity"] == "owner" and c["status"] == "invalid"
                and any(w in c["detail"] for w in ("denied", "revoked"))]
    invalid_owner = [c for c in conditions if c["severity"] == "owner" and c["status"] == "invalid"]
    pending_owner = [c for c in conditions if c["severity"] == "owner" and c["status"] == "pending"]
    if blocking:
        decision = "BLOCKED"
    elif rejected:
        decision = "REJECTED"
    elif invalid_owner:
        decision = "BLOCKED"
    elif pending_owner:
        decision = "READY_FOR_OWNER_APPROVAL"
    elif gate["status"] == "passed":
        decision = "APPROVED"
    else:
        decision = "BLOCKED"

    return {
        "artifact": DECISION_ARTIFACT, "schema_version": SCHEMA_VERSION,
        "project_id": PROJECT_ID,
        "release": manifest.get("release"),
        "manifest_digest": release_subject_digest(manifest),
        "binding": binding,
        "decision": decision,
        "conditions": conditions,
        "checklist": checklist_rows,
        "approvals": {k: v for k, v in approval_states.items()},
        "gate": gate,
        "external_blockers": external,
        "notes": ["A7 is owner-only and is never generated by this evaluator.",
                  "Approval records are integrity-bound, not cryptographically signed."],
    }


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def _manifest():
    return {"artifact": "final.delivery-manifest/1", "schema_version": 1,
            "project_id": PROJECT_ID,
            "release": {"product": "Final", "version": "7.0.0", "tag": "v7.0.0"},
            "artifacts": [{"path": "skills/final/SKILL.md", "sha256": "a" * 64, "kind": "skill"},
                          {"path": "specs/final/registry.json", "sha256": "b" * 64, "kind": "spec"}],
            "version_sync": {"carriers": [{"path": "version.json", "value": "7.0.0", "ok": True},
                                          {"path": "CHANGELOG.md", "value": "7.0.0", "ok": True}],
                             "ok": True}}


def _evidence(manifest):
    return {"artifact": EVIDENCE_ARTIFACT, "schema_version": 1, "project_id": PROJECT_ID,
            "release": dict(manifest["release"]),
            "commit": "a" * 40,
            "manifest_digest": release_subject_digest(manifest),
            "status": "complete",
            "environment": {"boundary": "local workstation, no admin, no host runtimes"},
            "checks": [{"id": cid, "command": f"run {cid}", "exit_code": 0,
                        "output_sha256": "c" * 64, "result": "pass", "mandatory": True}
                       for cid in ("T-INTEGRITY", "T-SELFTESTS", "T-VERSION",
                                   "T-IDENTITY", "T-LINKS", "T-SECRETS", "T-MANIFEST")],
            "controls": [{"control_id": "CTRL-SEC-001", "applicability": "applicable", "result": "pass",
                          "justification": None},
                         {"control_id": "CTRL-REL-001", "applicability": "applicable", "result": "pass",
                          "justification": None},
                         {"control_id": "CTRL-ENV-001", "applicability": "applicable", "result": "pass",
                          "justification": None},
                         {"control_id": "CTRL-LEG-001", "applicability": "retired",
                          "justification": "control state is retired in the canonical registry",
                          "result": "not-evaluated"}],
            "limitations": []}


def _controls():
    return {"controls": [{"id": "CTRL-SEC-001", "state": "active"},
                         {"id": "CTRL-REL-001", "state": "active"},
                         {"id": "CTRL-ENV-001", "state": "active"},
                         {"id": "CTRL-LEG-001", "state": "retired"}]}


def _approval(manifest, evidence, stage, cls, approval_id, status="active", decision="granted"):
    base_rows = [{"id": cid, "result": "pass"}
                 for cid in ("DL-C1", "DL-C2", "DL-C3", "DL-C4", "DL-C5")]
    return {"artifact": "final.approval/1", "schema_version": 1,
            "approval_id": approval_id, "action_class": cls, "stage": stage,
            "scope": f"test-only fixture: {stage} {cls}",
            "subject": approval_subject(manifest),
            "subject_digest": subject_digest(approval_subject(manifest)),
            "release_commit": evidence.get("commit"),
            "evidence_digest": evidence_semantic_digest(evidence),
            "controls_digest": controls_digest(evidence),
            "checklist_digest": checklist_digest(base_rows),
            "decision": decision, "status": status,
            "approver": {"identity": "owner", "role": "project-owner"},
            "requested_by": "run:test-fixture",
            "producer_identity": "run:verify-fixture",
            "granted_at": "2026-12-18T00:00:00Z", "expires_at": None,
            "conditions": [], "evidence_refs": ["EV-TEST"],
            "policy_version": "final.governance/1", "project_id": PROJECT_ID,
            "invalidated": None, "used_for": [],
            "notes": "TEST-ONLY FIXTURE - never written to disk"}


def self_test():
    import copy
    manifest = _manifest()
    evidence = _evidence(manifest)
    controls = _controls()

    # 1. Complete evidence, no approvals -> ready for owner approval, gate refused.
    d = evaluate(manifest, evidence, approvals=[], controls=controls)
    assert d["decision"] == "READY_FOR_OWNER_APPROVAL", d["decision"]
    assert d["gate"]["status"] == "refused"
    assert all(c["status"] == "pending" for c in d["conditions"] if c["severity"] == "owner")

    # 2. Missing verification evidence -> blocked.
    d = evaluate(manifest, {}, approvals=[], controls=controls)
    assert d["decision"] == "BLOCKED"

    # 3. Verification completed but not approved -> never APPROVED.
    approvals = [_approval(manifest, evidence, "final.delivery", "A1", "APR-TEST-1"),
                 _approval(manifest, evidence, "final.delivery", "A2", "APR-TEST-2"),
                 _approval(manifest, evidence, "final.delivery", "A7", "APR-TEST-3")]
    d = evaluate(manifest, evidence, approvals=approvals, controls=controls)
    assert d["decision"] == "READY_FOR_OWNER_APPROVAL", d["decision"]
    assert d["approvals"]["final.verification:A1"] == "pending"

    # 4. Missing control evidence -> blocked.
    ev = copy.deepcopy(evidence); ev["controls"] = [c for c in ev["controls"] if c["control_id"] != "CTRL-SEC-001"]
    assert evaluate(manifest, ev, controls=controls)["decision"] == "BLOCKED"

    # 5. Failed control evidence -> blocked.
    ev = copy.deepcopy(evidence); ev["controls"][0]["result"] = "fail"
    assert evaluate(manifest, ev, controls=controls)["decision"] == "BLOCKED"

    # 6. Inapplicable control with documented justification -> allowed.
    ev = copy.deepcopy(evidence); ev["controls"][0] = {"control_id": "CTRL-SEC-001",
        "applicability": "inapplicable", "justification": "no security surface in this fixture",
        "result": "not-evaluated"}
    assert evaluate(manifest, ev, controls=controls)["decision"] == "READY_FOR_OWNER_APPROVAL"
    # ...but without a justification it is blocked.
    ev["controls"][0]["justification"] = None
    assert evaluate(manifest, ev, controls=controls)["decision"] == "BLOCKED"

    # 7/8. Missing A1/A2/A7 -> ready but gate refused (each missing keeps it blocked from Delivery).
    for missing in ("final.delivery:A1", "final.delivery:A2", "final.delivery:A7"):
        subset = [a for a in approvals if f"{a['stage']}:{a['action_class']}" != missing]
        d = evaluate(manifest, evidence, approvals=subset, controls=controls)
        assert d["decision"] == "READY_FOR_OWNER_APPROVAL", (missing, d["decision"])
        assert d["gate"]["status"] == "refused"

    # 9. Stale approval after artifact modification -> invalid, never APPROVED.
    modified = copy.deepcopy(manifest)
    modified["artifacts"][0]["sha256"] = "d" * 64
    d = evaluate(modified, evidence, approvals=approvals, controls=controls)
    assert d["decision"] != "APPROVED", d["decision"]
    assert any(c["status"] == "invalid" for c in d["conditions"] if c["severity"] == "owner")

    # 10. Manifest digest mismatch between evidence and manifest -> blocked.
    ev = copy.deepcopy(evidence); ev["manifest_digest"] = "sha256:" + "0" * 64
    assert evaluate(manifest, ev, controls=controls)["decision"] == "BLOCKED"

    # 11. Attempted bypass: a "complete" claim with a failing mandatory check is refused.
    ev = copy.deepcopy(evidence); ev["checks"][0]["result"] = "fail"; ev["checks"][0]["exit_code"] = 1
    assert evaluate(manifest, ev, controls=controls)["decision"] == "BLOCKED"

    # 12. Invalid/incomplete checklist: retired control silently omitted -> blocked.
    ev = copy.deepcopy(evidence); ev["controls"] = ev["controls"][:-1]
    assert evaluate(manifest, ev, controls=controls)["decision"] == "BLOCKED"

    # Full fixture with all four owner approvals -> APPROVED (test-only, in memory).
    full = [_approval(manifest, evidence, "final.verification", "A1", "APR-TEST-V1"),
            _approval(manifest, evidence, "final.delivery", "A1", "APR-TEST-1"),
            _approval(manifest, evidence, "final.delivery", "A2", "APR-TEST-2"),
            _approval(manifest, evidence, "final.delivery", "A7", "APR-TEST-3")]
    d = evaluate(manifest, evidence, approvals=full, controls=controls)
    assert d["decision"] == "APPROVED", (d["decision"], d["gate"], [c for c in d["conditions"] if c["status"] != "pass"])

    # Revoked approval -> REJECTED.
    revoked = [dict(a, status="revoked") if a["action_class"] == "A7" else a for a in full]
    assert evaluate(manifest, evidence, approvals=revoked, controls=controls)["decision"] == "REJECTED"

    # Exact-context binding: any mismatch makes the approval invalid (BLOCKED).
    for field, bad_value in (("release_commit", "b" * 40),
                             ("evidence_digest", "sha256:" + "0" * 64),
                             ("controls_digest", "sha256:" + "1" * 64),
                             ("checklist_digest", "sha256:" + "2" * 64)):
        mismatched = [dict(a) for a in full]
        mismatched[-1][field] = bad_value
        d = evaluate(manifest, evidence, approvals=mismatched, controls=controls)
        assert d["decision"] == "BLOCKED", (field, d["decision"])
        assert any(c["id"] == "approval:final.delivery:A7" and c["status"] == "invalid"
                   for c in d["conditions"]), field
    # A missing binding field is equally invalid.
    unbound = [dict(a) for a in full]
    unbound[-1].pop("evidence_digest")
    assert evaluate(manifest, evidence, approvals=unbound, controls=controls)["decision"] == "BLOCKED"
    # A commit that is not the evidence commit is refused.
    assert evaluate(manifest, evidence, approvals=full, controls=controls,
                    expected_commit="c" * 40)["decision"] == "BLOCKED"

    # External blockers are reported, never marked passed.
    d = evaluate(manifest, evidence, approvals=full, controls=controls)
    assert all(item["status"] == "blocked" for item in d["external_blockers"])
    print("release_evaluator self-test OK (complete evidence, missing evidence, completed-not-approved, "
          "missing/failed/inapplicable controls, missing A1/A2/A7, stale approval, digest mismatch, "
          "bypass attempt, incomplete checklist, approved fixture, revoked, external blockers)")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="release_evaluator.py")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--approvals")
    ap.add_argument("--controls", default=str(Path(__file__).resolve().parent / "engines" / "controls.json"))
    ap.add_argument("--root")
    ap.add_argument("--commit", help="exact release commit the evidence must target")
    ap.add_argument("--output")
    args = ap.parse_args(argv)
    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8"))
        controls = json.loads(Path(args.controls).read_text(encoding="utf-8"))
        approvals = []
        if args.approvals:
            for path in sorted(Path(args.approvals).glob("*.json")):
                approvals.append(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"release-evaluator input error: {exc}", file=sys.stderr)
        return 2
    decision = evaluate(manifest, evidence, approvals=approvals, controls=controls,
                        root=args.root, expected_commit=args.commit)
    text = json.dumps(decision, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(json.dumps({"decision": decision["decision"], "gate": decision["gate"]["status"],
                      "manifest_digest": decision["manifest_digest"],
                      "failed": [c["id"] for c in decision["conditions"] if c["status"] not in ("pass",)]},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
