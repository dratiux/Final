#!/usr/bin/env python3
"""Final parent workflow orchestration (P27): classification, states, routing.

Final is the single user-facing product. This module is its deterministic
orchestration core: it classifies a natural-language request into a
proportionate route, defines the workflow state machine (valid transitions,
required evidence, approval requirements), plans internal capability
routing without duplicating any capability's authority, and persists state
so interrupted work resumes from an explicit artifact — never from assumed
memory.

States:
    REQUEST_RECEIVED -> PROJECT_CLASSIFICATION -> DISCOVERY_IN_PROGRESS
    -> DISCOVERY_COMPLETE -> SPECIFICATION_READY -> AWAITING_APPROVAL
    -> IMPLEMENTATION_PLANNING -> IMPLEMENTATION_IN_PROGRESS
    -> VERIFICATION_IN_PROGRESS -> REVIEW_IN_PROGRESS
    -> SECURITY_CHECK_IN_PROGRESS -> RELEASE_PREPARATION -> COMPLETED
Any non-terminal state may go to BLOCKED or FAILED. COMPLETED is reachable
only with recorded verification + security evidence artifacts. Entering
IMPLEMENTATION_PLANNING from AWAITING_APPROVAL requires recorded approval.

Capability routing (authority preserved):
    finalcode     discovery/spec (first stage) + internal verification engine
    finalreview   deterministic change-set review
    finalverify   envelope replay verification
    finalsecurity read-only credential-pattern scanning
    finalharness  control evaluation and approval gate
    finaldeploy   release preparation only (execution refused by design)

This module never executes capabilities itself and never claims a stage
completed without recorded evidence artifacts.

Usage:
    python3 workflow.py classify "<request text>" [--existing-repo]
    python3 workflow.py plan "<request text>" [--existing-repo]
    python3 workflow.py --self-test
Exit codes: 0 ok · 2 usage/invalid input. Stdlib only.
"""
import argparse
import copy
import json
import sys

sys.dont_write_bytecode = True

STATES = (
    "REQUEST_RECEIVED", "PROJECT_CLASSIFICATION", "DISCOVERY_IN_PROGRESS",
    "DISCOVERY_COMPLETE", "SPECIFICATION_READY", "AWAITING_APPROVAL",
    "IMPLEMENTATION_PLANNING", "IMPLEMENTATION_IN_PROGRESS",
    "VERIFICATION_IN_PROGRESS", "REVIEW_IN_PROGRESS",
    "SECURITY_CHECK_IN_PROGRESS", "RELEASE_PREPARATION", "COMPLETED",
    "BLOCKED", "FAILED",
)
TERMINAL = ("COMPLETED", "FAILED")
CAPABILITIES = ("finalcode", "finalreview", "finalverify", "finalsecurity",
                "finalharness", "finaldeploy")

# Forward happy-path chain (approval branch handled via AWAITING_APPROVAL).
_CHAIN = STATES[:13]
TRANSITIONS = {}
for i, state in enumerate(_CHAIN[:-1]):
    nxt = {_CHAIN[i + 1]}
    if state not in ("COMPLETED",):
        nxt.add("BLOCKED")
        nxt.add("FAILED")
    TRANSITIONS[state] = nxt
TRANSITIONS["BLOCKED"] = {"DISCOVERY_IN_PROGRESS", "IMPLEMENTATION_IN_PROGRESS",
                          "VERIFICATION_IN_PROGRESS", "FAILED"}
TRANSITIONS["FAILED"] = set()
TRANSITIONS["COMPLETED"] = set()
# Lightweight routes may skip discovery states.
TRANSITIONS["PROJECT_CLASSIFICATION"].add("IMPLEMENTATION_IN_PROGRESS")
TRANSITIONS["PROJECT_CLASSIFICATION"].add("VERIFICATION_IN_PROGRESS")

EVIDENCE_FOR_COMPLETION = ("verification", "security_check")

_EXPLAIN_HINTS = ("explain", "what does", "how does", "what is ", "meaning of",
                  "teach me", "summarize this function", "why does")
_BUG_HINTS = ("bug", "fix the", "broken", "error when", "crashes", "failing test",
              "doesn't work", "not working")
_BUILD_HINTS = ("build", "create", "make me", "develop", "launch", "start a",
                "i want", "idea", "turn this into", "website", "platform", "app for")
_EXISTING_HINTS = ("existing application", "existing app", "improve my",
                   "major improvements", "refactor my", "redesign my")


def classify_request(text, existing_repo=False):
    """Proportionate route for a natural-language request.

    Returns {route, reason, states_skipped}: explanation and small fixes
    never trigger a discovery interview; new complex products get full
    discovery; existing applications begin with repository inspection
    (still discovery-led, but grounded in the current codebase first).
    """
    lowered = (text or "").lower()
    if any(h in lowered for h in _EXPLAIN_HINTS):
        return {"route": "explanation",
                "reason": "explanatory request: answer directly, no workflow",
                "states_skipped": list(STATES[2:12])}
    if existing_repo or any(h in lowered for h in _EXPLAIN_HINTS):
        pass  # handled below with repo grounding
    if any(h in lowered for h in _EXISTING_HINTS) or (
            existing_repo and any(h in lowered for h in ("improve", "major", "redesign", "build", "create"))):
        return {"route": "existing_repo_discovery",
                "reason": "existing application: inspect repository first, then discover",
                "states_skipped": []}
    if any(h in lowered for h in _BUG_HINTS) and not any(
            h in lowered for h in ("build me", "create a", "new platform", "new website", "new app")):
        return {"route": "lightweight_fix",
                "reason": "small, bounded fix: skip full discovery interview",
                "states_skipped": ["DISCOVERY_IN_PROGRESS", "DISCOVERY_COMPLETE",
                                   "SPECIFICATION_READY", "AWAITING_APPROVAL",
                                   "IMPLEMENTATION_PLANNING"]}
    if any(h in lowered for h in _BUILD_HINTS):
        return {"route": "full_discovery",
                "reason": "new product/project request: adaptive discovery first",
                "states_skipped": []}
    return {"route": "lightweight_fix" if existing_repo else "full_discovery",
            "reason": "existing repository context: inspect first" if existing_repo
                      else "ambiguous new request: clarify via discovery",
            "states_skipped": [] if not existing_repo else
            ["DISCOVERY_IN_PROGRESS", "DISCOVERY_COMPLETE", "SPECIFICATION_READY"]}


def plan_route(classification):
    """Capability routing plan for a classification. No execution claimed."""
    route = classification["route"]
    if route == "explanation":
        return []
    steps = []
    if route in ("full_discovery", "existing_repo_discovery"):
        steps.append({"capability": "finalcode", "stage": "discovery",
                      "purpose": "adaptive discovery, requirements, architecture, implementation plan",
                      "requires_approval_after": True})
    steps.append({"capability": "finalcode", "stage": "implementation",
                  "purpose": "implement approved specification (full-stack, no fakes)"})
    steps.append({"capability": "finalcode", "stage": "verification",
                  "purpose": "deterministic verdict/health evidence via internal engine",
                  "evidence": "verification"})
    steps.append({"capability": "finalreview", "stage": "review",
                  "purpose": "deterministic change-set review"})
    steps.append({"capability": "finalsecurity", "stage": "security_check",
                  "purpose": "read-only credential-pattern scan",
                  "evidence": "security_check"})
    steps.append({"capability": "finaldeploy", "stage": "release_preparation",
                  "purpose": "release preparation only; deployment execution refused"})
    return steps


class WorkflowError(ValueError):
    pass


class Workflow:
    def __init__(self, route="full_discovery"):
        self.state = "REQUEST_RECEIVED"
        self.route = route
        self.history = [{"state": "REQUEST_RECEIVED"}]
        self.evidence = {}
        self.approval = None

    def record_evidence(self, kind, reference):
        if kind not in EVIDENCE_FOR_COMPLETION + ("review", "release_preparation", "discovery_spec"):
            raise WorkflowError(f"unknown evidence kind {kind!r}")
        if not isinstance(reference, str) or not reference.strip():
            raise WorkflowError("evidence reference must be a non-empty string")
        self.evidence[kind] = reference
        return self

    def record_approval(self, decision, by="owner"):
        if decision not in ("approved", "rejected", "changes_requested"):
            raise WorkflowError(f"invalid approval decision {decision!r}")
        self.approval = {"status": decision, "by": by}
        return self

    def transition(self, target):
        if target not in STATES:
            raise WorkflowError(f"unknown state {target!r}")
        if target not in TRANSITIONS[self.state]:
            raise WorkflowError(f"invalid transition {self.state} -> {target}")
        if target == "IMPLEMENTATION_PLANNING" and (
                self.approval or {}).get("status") != "approved":
            raise WorkflowError("IMPLEMENTATION_PLANNING requires recorded approval "
                                "(AWAITING_APPROVAL gate)")
        if self.state == "AWAITING_APPROVAL" and target == "IMPLEMENTATION_PLANNING" \
                and (self.approval or {}).get("status") != "approved":
            raise WorkflowError("approval required before implementation planning")
        if target == "COMPLETED":
            missing = [k for k in EVIDENCE_FOR_COMPLETION if k not in self.evidence]
            if missing:
                raise WorkflowError(f"COMPLETED requires evidence artifacts: {missing}")
        self.state = target
        self.history.append({"state": target})
        return self

    def progress(self):
        """Milestone-level progress (meaningful stages only, evidence-based)."""
        done = []
        seen = {h["state"] for h in self.history}
        milestones = [
            ("REQUEST_RECEIVED", "Request understood"),
            ("DISCOVERY_COMPLETE", "Requirements and architecture prepared"),
            ("SPECIFICATION_READY", "Specification prepared"),
            ("AWAITING_APPROVAL", "Awaiting your approval"),
            ("IMPLEMENTATION_IN_PROGRESS", "Implementation under way"),
            ("VERIFICATION_IN_PROGRESS", "Verification/passed" if "verification" in self.evidence else "Verification under way"),
            ("SECURITY_CHECK_IN_PROGRESS", "Security check completed" if "security_check" in self.evidence else "Security review completed"),
            ("RELEASE_PREPARATION", "Release preparation complete"),
            ("COMPLETED", "Completed (verified)"),
        ]
        return [{"state": s, "label": label, "reached": s in seen}
                for s, label in milestones]

    def to_dict(self):
        return {"state": self.state, "route": self.route,
                "history": copy.deepcopy(self.history),
                "evidence": dict(self.evidence), "approval": self.approval}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or data.get("state") not in STATES:
            raise WorkflowError("invalid workflow state artifact")
        wf = cls(route=data.get("route", "full_discovery"))
        wf.state = data["state"]
        wf.history = list(data.get("history") or [{"state": wf.state}])
        wf.evidence = dict(data.get("evidence") or {})
        wf.approval = data.get("approval")
        return wf


def self_test():
    # Proportionate routing: no interview for explanations or small fixes.
    assert classify_request("explain this function to me")["route"] == "explanation"
    assert plan_route(classify_request("explain this function")) == []
    assert classify_request("fix the bug where login crashes")["route"] == "lightweight_fix"
    assert classify_request("/final Build me a professional e-commerce website")["route"] == "full_discovery"
    assert classify_request("I want to build a SaaS platform for managing clinics")["route"] == "full_discovery"
    assert classify_request("I have an existing application that needs major improvements")["route"] == "existing_repo_discovery"
    assert classify_request("Create a portfolio website for my design work")["route"] == "full_discovery"
    assert classify_request("turn this idea into a working product")["route"] == "full_discovery"

    # Routing plans preserve authority boundaries.
    plan = plan_route(classify_request("Build me a SaaS platform"))
    caps = [s["capability"] for s in plan]
    assert caps[0] == "finalcode" and "finalreview" in caps and "finalsecurity" in caps
    assert caps[-1] == "finaldeploy"
    assert all(c in CAPABILITIES for c in caps)

    # Happy path with evidence-gated completion; no false completion.
    wf = Workflow(route="full_discovery")
    for target in ("PROJECT_CLASSIFICATION", "DISCOVERY_IN_PROGRESS",
                   "DISCOVERY_COMPLETE", "SPECIFICATION_READY", "AWAITING_APPROVAL"):
        wf.transition(target)
    try:
        wf.transition("IMPLEMENTATION_PLANNING")
        raise AssertionError("planning without approval must raise")
    except WorkflowError:
        pass
    wf.record_approval("rejected")
    try:
        wf.transition("IMPLEMENTATION_PLANNING")
        raise AssertionError("rejected approval must not authorize planning")
    except WorkflowError:
        pass
    wf.record_approval("approved")
    for target in ("IMPLEMENTATION_PLANNING", "IMPLEMENTATION_IN_PROGRESS",
                   "VERIFICATION_IN_PROGRESS", "REVIEW_IN_PROGRESS",
                   "SECURITY_CHECK_IN_PROGRESS", "RELEASE_PREPARATION"):
        wf.transition(target)
    try:
        wf.transition("COMPLETED")
        raise AssertionError("COMPLETED without evidence must raise")
    except WorkflowError:
        pass
    wf.record_evidence("verification", "verdict.json")
    wf.record_evidence("security_check", "security-report.json")
    wf.transition("COMPLETED")
    assert wf.state == "COMPLETED"
    assert any(p["label"] == "Completed (verified)" and p["reached"] for p in wf.progress())

    # Invalid transitions and unknown states fail closed.
    wf2 = Workflow()
    for bad in ("COMPLETED", "NOPE", "RELEASE_PREPARATION"):
        try:
            wf2.transition(bad)
            raise AssertionError(f"{bad} must be rejected from REQUEST_RECEIVED")
        except WorkflowError:
            pass
    # BLOCKED recovery path exists; FAILED is terminal.
    wf2.transition("BLOCKED")
    wf2.transition("DISCOVERY_IN_PROGRESS")
    assert wf2.state == "DISCOVERY_IN_PROGRESS"

    # Resume: persisted state restores exactly (explicit artifact, no memory assumed).
    wf3 = Workflow.from_dict(wf.to_dict())
    assert wf3.state == "COMPLETED" and wf3.evidence == wf.evidence
    assert wf3.approval == wf.approval
    try:
        Workflow.from_dict({"state": "BOGUS"})
        raise AssertionError("bogus state artifact must raise")
    except WorkflowError:
        pass
    print("workflow self-test OK (proportionate routing, approval gate, "
          "evidence-gated completion, transitions, resume)")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd")
    for name in ("classify", "plan"):
        p = sub.add_parser(name)
        p.add_argument("text")
        p.add_argument("--existing-repo", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if args.cmd in ("classify", "plan"):
        result = classify_request(args.text, existing_repo=args.existing_repo)
        if args.cmd == "plan":
            result = {"classification": result, "route_plan": plan_route(result)}
        print(json.dumps(result, indent=2))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
