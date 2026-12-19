#!/usr/bin/env python3
"""Fail-closed release-gate enforcement for Final.

Consumes a release decision artifact plus the underlying manifest, evidence
and owner approvals, recomputes the decision independently, and refuses
publication unless every mandatory condition matches exactly.

Enforced conditions
--------------------
* The recomputed decision is APPROVED with gate passed.
* The supplied final.release-decision/1 is APPROVED, gate passed, and its
  binding equals the recomputed binding (release commit, release subject,
  evidence, controls, checklist, policy version).
* Every condition in the supplied decision is `pass`.
* The requested release commit equals the evidence commit, the bound commit,
  and (when a repository root is given) is an ancestor of HEAD.
* The manifest version equals the requested version.
* All four owner approvals validate for this exact subject.

It never grants an approval and never mutates the decision.

Usage:
    python3 release_gate.py --manifest M.json --evidence E.json \
        --approvals DIR --decision D.json --commit SHA --version 7.0.1 \
        [--root REPO] [--controls controls.json] [--output OUT.json]
    python3 release_gate.py --self-test
Exit codes: 0 gate PASS - 2 gate REFUSED/invalid input. Stdlib only.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "engines"))
from release_evaluator import (  # noqa: E402
    DECISION_ARTIFACT, OWNER_APPROVALS, _is_ancestor, evaluate, is_commit,
)

DEFAULT_CONTROLS = Path(__file__).resolve().parent / "engines" / "controls.json"


def check(manifest, evidence, approvals, decision, commit=None, version=None,
          controls=None, root=None):
    """Return (errors, computed decision). Empty errors means the gate passes."""
    errors = []
    computed = evaluate(manifest, evidence, approvals=approvals,
                        controls=controls, root=root, expected_commit=commit)
    if computed["decision"] != "APPROVED":
        errors.append(f"recomputed decision is {computed['decision']}, not APPROVED")
    if computed["gate"]["status"] != "passed":
        errors.append(f"recomputed gate is {computed['gate']['status']!r}: {computed['gate'].get('reason')}")

    if not isinstance(decision, dict):
        errors.append("no release decision artifact supplied")
    else:
        if decision.get("artifact") != DECISION_ARTIFACT:
            errors.append(f"decision artifact must be {DECISION_ARTIFACT}")
        if decision.get("decision") != "APPROVED":
            errors.append(f"supplied decision is {decision.get('decision')!r}, not APPROVED")
        if (decision.get("gate") or {}).get("status") != "passed":
            errors.append("supplied decision gate is not passed")
        if decision.get("manifest_digest") != computed["manifest_digest"]:
            errors.append("supplied decision manifest digest does not match the recomputed subject")
        supplied_binding = decision.get("binding") or {}
        for key in ("release_commit", "release_subject_digest", "evidence_digest",
                    "controls_digest", "checklist_digest", "policy_version"):
            if supplied_binding.get(key) != computed["binding"].get(key):
                errors.append(f"decision binding mismatch: {key}")
        bad = [c.get("id") for c in decision.get("conditions") or [] if c.get("status") != "pass"]
        if bad:
            errors.append(f"supplied decision has non-passing conditions: {bad}")

    if not commit:
        errors.append("the release commit is required")
    else:
        if not is_commit(commit):
            errors.append("release commit is not a 40-hex Git commit")
        if commit != evidence.get("commit"):
            errors.append(f"release commit {commit} differs from the evidence commit {evidence.get('commit')}")
        if commit != computed["binding"].get("release_commit"):
            errors.append("release commit differs from the approval-bound commit")
        if root is not None and not _is_ancestor(root, commit):
            errors.append(f"release commit {commit} is not an ancestor of HEAD")

    if not version:
        errors.append("the release version is required")
    elif (manifest.get("release") or {}).get("version") != version:
        errors.append(f"manifest version {(manifest.get('release') or {}).get('version')!r} != requested {version!r}")

    for stage, cls in OWNER_APPROVALS:
        key = f"{stage}:{cls}"
        if computed["approvals"].get(key) != "pass":
            errors.append(f"required owner approval is not valid: {key}")
    return errors, computed


def self_test():
    import copy
    from release_evaluator import _approval, _controls, _evidence, _manifest

    manifest = _manifest()
    evidence = _evidence(manifest)
    controls = _controls()
    approvals = [_approval(manifest, evidence, "final.verification", "A1", "APR-TEST-V1"),
                 _approval(manifest, evidence, "final.delivery", "A1", "APR-TEST-1"),
                 _approval(manifest, evidence, "final.delivery", "A2", "APR-TEST-2"),
                 _approval(manifest, evidence, "final.delivery", "A7", "APR-TEST-3")]
    commit = evidence["commit"]
    version = manifest["release"]["version"]
    decision = evaluate(manifest, evidence, approvals=approvals, controls=controls)
    assert decision["decision"] == "APPROVED"

    # Happy path.
    errors, _ = check(manifest, evidence, approvals, decision, commit=commit,
                      version=version, controls=controls)
    assert errors == [], errors

    def expect_refused(label, **overrides):
        kwargs = dict(manifest=manifest, evidence=evidence, approvals=approvals,
                      decision=decision, commit=commit, version=version, controls=controls)
        kwargs.update(overrides)
        errs, _ = check(**kwargs)
        assert errs, f"{label} must be refused"
        return errs

    # Evaluator REFUSED/BLOCKED: no approvals at all.
    expect_refused("missing approvals", approvals=[])

    # Missing one approval (A7).
    expect_refused("missing A7", approvals=[a for a in approvals if a["action_class"] != "A7"])

    # Stale approval after the manifest changed.
    changed = copy.deepcopy(manifest)
    changed["artifacts"][0]["sha256"] = "9" * 64
    expect_refused("stale approval after manifest change", manifest=changed)

    # Mandatory test failed.
    ev = copy.deepcopy(evidence)
    ev["checks"][0]["result"] = "fail"; ev["checks"][0]["exit_code"] = 1
    expect_refused("mandatory test failed", evidence=ev)

    # Mandatory test skipped / not evaluated.
    ev = copy.deepcopy(evidence)
    ev["checks"][0]["result"] = "not-evaluated"
    expect_refused("mandatory test skipped", evidence=ev)

    # Evidence incomplete.
    ev = copy.deepcopy(evidence)
    ev["status"] = "incomplete"
    expect_refused("evidence incomplete", evidence=ev)

    # Manifest digest mismatch.
    ev = copy.deepcopy(evidence)
    ev["manifest_digest"] = "sha256:" + "0" * 64
    expect_refused("manifest digest mismatch", evidence=ev)

    # Candidate commit differs from the approved commit.
    expect_refused("candidate commit differs", commit="c" * 40)

    # Unauthorized publication path: a forged APPROVED decision while the
    # recomputed decision is blocked.
    ev = copy.deepcopy(evidence)
    ev["checks"][0]["result"] = "fail"; ev["checks"][0]["exit_code"] = 1
    expect_refused("forged APPROVED decision over blocked evidence", evidence=ev, decision=decision)

    # Decision binding tampered.
    forged = copy.deepcopy(decision)
    forged["binding"]["evidence_digest"] = "sha256:" + "1" * 64
    expect_refused("decision binding mismatch", decision=forged)

    # Decision claims APPROVED while its own conditions are not all pass.
    forged = copy.deepcopy(decision)
    forged["conditions"][0]["status"] = "fail"
    expect_refused("decision with failing condition", decision=forged)

    # Version mismatch.
    expect_refused("version mismatch", version="9.9.9")

    # Non-commit value.
    expect_refused("invalid commit value", commit="not-a-commit")

    print("release_gate self-test OK (approvals missing/stale, mandatory fail/skip, incomplete evidence, "
          "manifest mismatch, commit mismatch, forged decision, binding tamper, version mismatch, invalid commit)")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    ap = argparse.ArgumentParser(prog="release_gate.py")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--approvals", required=True)
    ap.add_argument("--decision", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--controls", default=str(DEFAULT_CONTROLS))
    ap.add_argument("--root")
    ap.add_argument("--output")
    args = ap.parse_args(argv)
    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8"))
        decision = json.loads(Path(args.decision).read_text(encoding="utf-8"))
        controls = json.loads(Path(args.controls).read_text(encoding="utf-8"))
        approvals = [json.loads(p.read_text(encoding="utf-8"))
                     for p in sorted(Path(args.approvals).glob("*.json"))]
    except (OSError, json.JSONDecodeError) as exc:
        print(f"release-gate input error: {exc}", file=sys.stderr)
        return 2
    errors, computed = check(manifest, evidence, approvals, decision, commit=args.commit,
                             version=args.version, controls=controls, root=args.root)
    result = {"gate": "PASS" if not errors else "REFUSED", "errors": errors,
              "decision": computed["decision"], "manifest_digest": computed["manifest_digest"],
              "binding": computed["binding"]}
    text = json.dumps(result, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
