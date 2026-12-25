#!/usr/bin/env python3
"""Discovery stage helper (Python, stdlib only): adaptive requirements discovery.

Its first-stage role inside Final: turn an incomplete idea into a
structured, implementation-ready specification (`final.discovery-spec/1`)
through adaptive, project-type-aware questioning — never a generic
questionnaire, never dozens of questions at once.

Deterministic and stdlib-only. The engine:
  - classifies project type from a natural-language request;
  - builds a spec skeleton with the 20 mandatory sections;
  - selects the next small group of questions (applicable, unanswered,
    dependencies satisfied) — previously answered ground is never re-asked;
  - records decisions with explicit statuses (assumptions are recorded as
    `recommended_default`/`delegated`, never silently `confirmed`);
  - detects contradictions between recorded decisions;
  - applies the discovery completion gate (material pending decisions or
    contradictions block approval; optional preferences never block);
  - records the gate decision (approve / reject / changes requested)
    and binds an immutable baseline digest to the spec, so
    post-decision edits fail closed (scope changes re-approve).

This module produces a specification artifact only. It implements no
application code, makes no verification claims, and has no verdict
authority.

Usage:
    python3 discovery.py classify "<request text>"
    python3 discovery.py init --type ecommerce --name "Shop" [--summary TEXT]
    python3 discovery.py next <spec.json> [--group N]
    python3 discovery.py answer <spec.json> <question_id> <value> [--status S] [--delegated]
    python3 discovery.py gate <spec.json>
    python3 discovery.py approve <spec.json> [--by owner] | reject <spec.json> [--by owner]
    python3 discovery.py --self-test
Exit codes: 0 ok (gate: complete) · 1 gate incomplete · 2 usage/invalid input.
"""
import argparse
import copy
import hashlib
import json
import sys

sys.dont_write_bytecode = True

ARTIFACT = "final.discovery-spec/1"
VERSION = "1"

SECTIONS = (
    "product_overview", "project_scope", "functional_requirements",
    "non_functional_requirements", "roles_and_permissions", "user_journeys",
    "ux_visual_requirements", "frontend_architecture", "backend_architecture",
    "database_model", "api_contracts", "auth_model", "integrations",
    "security_requirements", "deployment_architecture", "testing_strategy",
    "acceptance_criteria", "implementation_plan", "risks_and_dependencies",
    "unresolved_decisions",
)

DECISION_STATUSES = ("confirmed", "recommended_default", "pending_user_decision",
                     "deferred", "not_applicable")

# --- Project-type classification (deterministic keyword scoring) -----------
TYPE_KEYWORDS = {
    "ecommerce": ("e-commerce", "ecommerce", "online store", "shopping cart",
                  "checkout", "store selling", "shop selling"),
    "saas": ("saas", "platform for managing", "subscription", "tenant",
             "clinic management", "dashboard platform"),
    "marketplace": ("marketplace", "buyers and sellers", "seller", "listings platform"),
    "content_platform": ("blog", "content platform", "publishing", "editorial",
                         "magazine", "news site"),
    "portfolio": ("portfolio", "personal website", "photographer", "designer website",
                  "showcase my work"),
    "informational": ("informational website", "brochure site", "company website",
                      "landing page"),
    "existing_app": ("existing application", "existing app", "improve my app",
                     "refactor my", "legacy application"),
}
FRONTEND_ONLY_HINTS = ("static", "no backend", "frontend only", "pure html",
                       "single page brochure", "no accounts", "no login")


def classify_project(text, existing_repo=False):
    """Classify a request. Returns {project_type, frontend_only_hint, scores}."""
    lowered = (text or "").lower()
    scores = {t: sum(1 for kw in kws if kw in lowered)
              for t, kws in TYPE_KEYWORDS.items()}
    best = max(scores, key=lambda t: (scores[t], t))
    if scores[best] == 0:
        project_type = "existing_app" if existing_repo else "custom"
    else:
        project_type = best
    return {"project_type": project_type,
            "frontend_only_hint": any(h in lowered for h in FRONTEND_ONLY_HINTS),
            "scores": {k: v for k, v in scores.items() if v}}


# --- Question bank -----------------------------------------------------------
# domain -> sections it informs; applies: project types or "all";
# mandatory questions block the completion gate while pending.
QUESTIONS = [
    {"id": "purpose", "domain": "product", "text": "What is the project for, and who is it for?",
     "applies": "all", "mandatory": True},
    {"id": "success_criteria", "domain": "product", "text": "How will you judge that the finished product succeeded?",
     "applies": "all", "mandatory": True},
    {"id": "scope_boundaries", "domain": "product", "text": "What is explicitly in scope for the first version, and what is out?",
     "applies": "all", "mandatory": True},
    {"id": "core_features", "domain": "functional", "text": "Which core features must the first version include?",
     "applies": "all", "mandatory": True},
    {"id": "user_roles", "domain": "functional", "text": "What user roles exist (visitor, customer, admin, ...)?",
     "applies": "all", "mandatory": True},
    {"id": "backend_needed", "domain": "backend", "text": "Does the project need server-side functionality (accounts, stored data, payments, admin)?",
     "applies": "all", "mandatory": True},
    {"id": "brand_direction", "domain": "ux", "text": "What visual direction/brand should the design follow?",
     "applies": "all", "mandatory": False},
    {"id": "responsive", "domain": "ux", "text": "Must it work well on phones/tablets as well as desktop?",
     "applies": "all", "mandatory": False, "default": "responsive-default"},
    {"id": "products_catalog", "domain": "functional", "text": "What products/variants/categories and inventory rules are needed?",
     "applies": ("ecommerce", "marketplace"), "mandatory": True},
    {"id": "cart_persistence", "domain": "functional", "text": "Must carts persist across visits/devices?",
     "applies": ("ecommerce",), "mandatory": True, "depends_on": "backend_needed"},
    {"id": "checkout_payments", "domain": "integrations", "text": "Which payment provider and checkout lifecycle (incl. refunds/webhooks) are required?",
     "applies": ("ecommerce", "marketplace", "saas"), "mandatory": True, "depends_on": "backend_needed"},
    {"id": "orders_lifecycle", "domain": "functional", "text": "How do orders flow (fulfilment, shipping, taxes, discounts, refunds)?",
     "applies": ("ecommerce",), "mandatory": True},
    {"id": "tenant_model", "domain": "backend", "text": "Is this multi-tenant (organizations with isolated data)?",
     "applies": ("saas",), "mandatory": True},
    {"id": "subscription_entitlements", "domain": "functional", "text": "What plans, billing cycle, entitlements, and usage limits exist?",
     "applies": ("saas",), "mandatory": True, "depends_on": "checkout_payments"},
    {"id": "seller_model", "domain": "functional", "text": "How do sellers list, and what commission/moderation/dispute rules apply?",
     "applies": ("marketplace",), "mandatory": True},
    {"id": "content_workflows", "domain": "functional", "text": "What content types and draft/review/publish workflows are needed?",
     "applies": ("content_platform",), "mandatory": True},
    {"id": "portfolio_needs_backend", "domain": "backend", "text": "Do you need dynamic features (contact-form storage, CMS, analytics) or is a static showcase enough?",
     "applies": ("portfolio", "informational"), "mandatory": True},
    {"id": "existing_codebase_state", "domain": "backend", "text": "What exists today (stack, data model, tests, known defects) and what must be preserved?",
     "applies": ("existing_app",), "mandatory": True},
    {"id": "database_choice", "domain": "database", "text": "Which database fits the persistence needs (or should Final choose)?",
     "applies": ("ecommerce", "saas", "marketplace", "content_platform", "existing_app", "custom"),
     "mandatory": True, "depends_on": "backend_needed"},
    {"id": "auth_model_q", "domain": "auth", "text": "Which accounts/registrations, password recovery, verification, MFA, and social login are required?",
     "applies": ("ecommerce", "saas", "marketplace", "content_platform", "existing_app", "custom"),
     "mandatory": True, "depends_on": "backend_needed"},
    {"id": "rbac_model", "domain": "auth", "text": "What role-based / resource-level permissions and admin privileges are required?",
     "applies": ("ecommerce", "saas", "marketplace", "content_platform", "existing_app", "custom"),
     "mandatory": True, "depends_on": "user_roles"},
    {"id": "external_integrations", "domain": "integrations", "text": "Which external services (email, storage, analytics, maps, third-party APIs) are needed, with what failure behavior?",
     "applies": "all", "mandatory": False, "depends_on": "backend_needed"},
    {"id": "admin_ops", "domain": "functional", "text": "What administration operations (users, content, orders, configuration, audit history) are required?",
     "applies": ("ecommerce", "saas", "marketplace", "content_platform", "existing_app", "custom"),
     "mandatory": False, "depends_on": "backend_needed"},
    {"id": "deployment_target", "domain": "deployment", "text": "Where will it be hosted (or should Final recommend)? Any existing accounts/constraints?",
     "applies": "all", "mandatory": False, "depends_on": "backend_needed"},
    {"id": "compliance_needs", "domain": "nonfunctional", "text": "Any privacy/compliance/localization requirements (GDPR, accessibility level, languages)?",
     "applies": "all", "mandatory": False},
]
QUESTION_BY_ID = {q["id"]: q for q in QUESTIONS}

# Domains that require a backend when their decisions say so.
BACKEND_DOMAINS = ("database", "auth", "integrations", "deployment")


def canonical_project_type(project_type):
    """Normalize a recorded project type to a known pack, else `custom`."""
    text = str(project_type or "").strip().lower()
    return text if text in TYPE_KEYWORDS else "custom"


def applicable(q, project_type):
    ptype = canonical_project_type(project_type)
    return q["applies"] == "all" or ptype in q["applies"]


def new_spec(project_type="custom", name="", summary=""):
    return {
        "artifact": ARTIFACT,
        "version": VERSION,
        "project": {"name": name, "type": project_type, "summary": summary},
        "sections": {s: {"status": "pending"} for s in SECTIONS},
        "decisions": {},
        "approval": {"status": "not_requested", "by": None, "note": ""},
    }


def baseline_digest(spec):
    """Stable digest of the decisions the approval is bound to."""
    decisions = spec.get("decisions") or {}
    project = spec.get("project") or {}
    payload = {"decisions": decisions,
               "type": project.get("type"),
               "name": project.get("name"),
               "summary": project.get("summary")}
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


_TRUE_VALUES = frozenset({"true", "yes", "1", "needed"})
_FALSE_VALUES = frozenset({"false", "no", "none", "0", "not needed", "n/a"})


def decision_flag(value):
    """Interpret a yes/no decision consistently across CLI strings and booleans."""
    if value is True:
        return True
    if value is False:
        return False
    if isinstance(value, str):
        text = value.strip().lower()
        if text in _TRUE_VALUES:
            return True
        if text in _FALSE_VALUES:
            return False
    return None


def _answered(spec, qid):
    decision = spec.get("decisions", {}).get(qid)
    if not decision:
        return False
    status = decision.get("status")
    if status == "pending_user_decision":
        return False
    if status in ("not_applicable", "deferred"):
        return True
    return decision.get("value") not in (None, "")


def _backend_question_applicable(spec, q):
    """One rule for selecting and gating backend-domain questions."""
    return q["domain"] not in BACKEND_DOMAINS or _backend_required(spec)


def _backend_required(spec):
    d = spec.get("decisions", {}).get("backend_needed")
    flag = decision_flag(d.get("value")) if d else None
    if flag is True or (d and flag is None):
        # Ambiguous answers are treated conservatively; validation rejects them.
        return True
    # Server-side needs can also be implied by answered backend-domain
    # decisions (which contradiction detection then reports if backend was
    # explicitly marked not needed).
    return any(_answered(spec, q["id"]) and q["domain"] in BACKEND_DOMAINS
               and spec["decisions"][q["id"]].get("value") not in (None, "", False, "none")
               for q in QUESTIONS)


def next_questions(spec, group_size=3):
    """Next small adaptive group: applicable + unanswered + deps satisfied."""
    ptype = spec.get("project", {}).get("type", "custom")
    out = []
    for q in QUESTIONS:
        if not applicable(q, ptype) or _answered(spec, q["id"]):
            continue
        dep = q.get("depends_on")
        if dep and not _answered(spec, dep):
            continue
        if not _backend_question_applicable(spec, q):
            # Backend-domain questions wait until backend need is established.
            continue
        out.append(q)
        if len(out) >= group_size:
            break
    return out


def record_answer(spec, qid, value, status="confirmed", delegated=False):
    if qid not in QUESTION_BY_ID:
        raise ValueError(f"unknown question id {qid!r}")
    if status not in DECISION_STATUSES:
        raise ValueError(f"invalid decision status {status!r}")
    if qid == "backend_needed" and decision_flag(value) is None:
        raise ValueError("backend_needed requires yes/no/true/false (a closed choice)")
    if delegated and status == "confirmed":
        raise ValueError("delegated decisions cannot be recorded as user-confirmed; "
                         "use recommended_default")
    if status in ("confirmed", "recommended_default") and value in (None, ""):
        raise ValueError(f"status {status!r} requires a value")
    # Post-approval scope-change guard (1.discovery.md section 2): the
    # approved baseline is immutable. A requirement change after approval
    # is a recorded scope change (changes_requested / reject, then edit,
    # then re-approve) — never a silent in-place edit of an approved
    # decision. Fail closed: refuse it.
    if (spec.get("approval") or {}).get("status") == "approved":
        prev = (spec.get("decisions") or {}).get(qid)
        if prev is not None:
            raise ValueError(f"post-approval change to approved decision {qid!r} "
                             "is a scope change: record 'changes_requested' (or "
                             "reject), make the change, and re-approve — the "
                             "approved baseline is never silently edited")
    spec = copy.deepcopy(spec)
    spec.setdefault("decisions", {})[qid] = {
        "value": value, "status": status, "delegated": bool(delegated)}
    return spec


def detect_contradictions(spec):
    """Deterministic contradiction rules over recorded decisions."""
    out = []
    d = spec.get("decisions", {})
    def val(qid):
        return (d.get(qid) or {}).get("value")
    backend = decision_flag(val("backend_needed"))
    if backend is False:
        for qid in ("database_choice", "auth_model_q", "checkout_payments"):
            if _answered(spec, qid) and val(qid) not in (None, "", "none", False):
                out.append(f"backend marked not-needed but {qid} has a substantive answer")
        if _answered(spec, "cart_persistence") and val("cart_persistence") not in (None, "", False):
            out.append("persistent cart requires a backend but backend marked not-needed")
    auth = val("auth_model_q")
    if isinstance(auth, str) and auth.strip().lower() in ("none", "no auth", "no accounts"):
        if _answered(spec, "user_roles") and val("user_roles") not in (None, ""):
            out.append("auth marked none but user roles were defined")
        if _answered(spec, "rbac_model") and val("rbac_model") not in (None, "", "none"):
            out.append("auth marked none but RBAC model was defined")
    return sorted(set(out))


def completion_gate(spec):
    """Authoritative deterministic Discovery completion gate.

    Pure: reads the spec, writes nothing. It verifies structural validity, that
    applicable mandatory questions are answered, that backend-domain questions
    are not asked before the backend need is established, and that recorded
    decisions do not contradict each other. Optional preferences never block.
    It does not judge the semantic quality of answers and creates no approval.
    """
    validation = validate_spec(spec)
    recorded = spec.get("approval") if isinstance(spec, dict) else None
    recorded_status = recorded.get("status") if isinstance(recorded, dict) else None
    if validation:
        return {
            "complete": False, "gate": "incomplete",
            "validation_errors": validation,
            "missing_material": [], "missing_optional": [], "unanswered": [],
            "contradictions": [], "approval_status": recorded_status,
            "material_pending_blocks_approval": True,
            "errors": list(validation),
        }
    ptype = spec.get("project", {}).get("type", "custom")
    missing_material, missing_optional, unanswered = [], [], []
    for q in QUESTIONS:
        if not applicable(q, ptype):
            continue
        if not _backend_question_applicable(spec, q):
            continue
        dep = q.get("depends_on")
        if dep and not _answered(spec, dep):
            continue
        if _answered(spec, q["id"]):
            continue
        unanswered.append(q["id"])
        (missing_material if q["mandatory"] else missing_optional).append(q["id"])
    contradictions = detect_contradictions(spec)
    complete = not missing_material and not contradictions
    errors = ([f"missing material decision: {qid}" for qid in missing_material]
              + [f"contradiction: {item}" for item in contradictions])
    return {
        "complete": complete,
        "gate": "complete" if complete else "incomplete",
        "validation_errors": [],
        "missing_material": missing_material,
        "missing_optional": missing_optional,
        "unanswered": unanswered,
        "contradictions": contradictions,
        "approval_status": (spec.get("approval") or {}).get("status"),
        "material_pending_blocks_approval": bool(missing_material or contradictions),
        "errors": errors,
    }


def validate_spec(spec):
    """Authoritative structural validation. Returns errors (empty = valid)."""
    errs = []
    if not isinstance(spec, dict):
        return ["spec must be an object"]
    if spec.get("artifact") != ARTIFACT:
        errs.append(f"artifact must be {ARTIFACT!r}")
    if spec.get("version") != VERSION:
        errs.append(f"version must be {VERSION!r}")
    project = spec.get("project")
    if (not isinstance(project, dict)
            or not all(isinstance(project.get(key), str)
                       for key in ("name", "type", "summary"))
            or not project.get("name") or not project.get("type")):
        errs.append("project requires name, type and summary (name/type non-empty)")
    sections = spec.get("sections")
    if not isinstance(sections, dict):
        errs.append("sections must be an object")
    elif set(sections) != set(SECTIONS):
        errs.append(f"sections must be exactly the {len(SECTIONS)} spec sections "
                    f"(missing={sorted(set(SECTIONS) - set(sections))} "
                    f"extra={sorted(set(sections) - set(SECTIONS))})")
    decisions = spec.get("decisions")
    if not isinstance(decisions, dict):
        errs.append("decisions must be an object")
        decisions = {}
    for qid, dec in decisions.items():
        if qid not in QUESTION_BY_ID:
            errs.append(f"unknown decision question {qid!r}")
        elif not isinstance(dec, dict) or dec.get("status") not in DECISION_STATUSES:
            errs.append(f"decision {qid!r} has invalid status")
        elif "value" not in dec:
            errs.append(f"decision {qid!r}: missing value")
        elif qid == "backend_needed" and decision_flag(dec.get("value")) is None:
            errs.append("decision 'backend_needed' must be yes/no/true/false")
        elif dec.get("status") == "confirmed" and dec.get("delegated"):
            errs.append(f"decision {qid!r}: delegated decisions cannot be user-confirmed")
    approval = spec.get("approval")
    if not isinstance(approval, dict):
        errs.append("approval must be an object")
        approval = {}
    if approval.get("status") not in ("not_requested", "awaiting_approval",
                                      "approved", "rejected", "changes_requested"):
        errs.append(f"invalid approval status {approval.get('status')!r}")
    # An approved baseline is content-bound: decisions may not drift from
    # the digest recorded at approval time (silent post-approval edits).
    if approval.get("status") == "approved":
        if not approval.get("baseline"):
            errs.append("approved spec must record its baseline digest")
        elif baseline_digest(spec) != approval["baseline"]:
            errs.append("approved spec baseline changed after approval "
                        "(post-approval scope change - re-approval required)")
    return errs


def set_approval(spec, decision, by=None, note=""):
    """approve | reject | changes_requested. Only approval requires the gate."""
    if decision not in ("approved", "rejected", "changes_requested"):
        raise ValueError(f"invalid approval decision {decision!r}")
    if not isinstance(spec, dict):
        raise ValueError("spec must be an object")
    spec = copy.deepcopy(spec)
    if decision == "approved":
        errs = validate_spec(spec)
        if errs:
            raise ValueError("; ".join(errs))
        gate = completion_gate(spec)
        if not gate["complete"]:
            raise ValueError("discovery gate incomplete: material decisions pending "
                             f"{gate['missing_material']} contradictions {gate['contradictions']}")
    approval = spec.get("approval")
    approval = approval if isinstance(approval, dict) else {}
    spec["approval"] = {"status": decision,
                        "by": by or approval.get("by"),
                        "note": note}
    if decision == "approved":
        # Bind the approval to the current decisions: any later drift
        # (silent edit) fails validation until the scope is re-approved.
        spec["approval"]["baseline"] = baseline_digest(spec)
    return spec


def _load_spec(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _save_spec(spec, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, indent=2)
        fh.write("\n")


def self_test():
    # Classification: project-type aware, deterministic.
    assert classify_project("Build me a professional e-commerce website")["project_type"] == "ecommerce"
    assert classify_project("I want to build a SaaS platform for managing clinics")["project_type"] == "saas"
    assert classify_project("A marketplace for buyers and sellers")["project_type"] == "marketplace"
    assert classify_project("My portfolio website to showcase my work")["project_type"] == "portfolio"
    assert classify_project("Improve my existing application", existing_repo=True)["project_type"] == "existing_app"
    assert classify_project("explain this function")["project_type"] == "custom"
    assert classify_project("static single page brochure, no backend")["frontend_only_hint"] is True

    # Adaptive questioning: small groups, answered ground never re-asked.
    spec = new_spec("portfolio", "Demo Portfolio")
    assert validate_spec(spec) == []
    group = next_questions(spec, group_size=3)
    assert [q["id"] for q in group] == ["purpose", "success_criteria", "scope_boundaries"], group
    spec = record_answer(spec, "purpose", "Show design work", delegated=False)
    group = next_questions(spec, group_size=3)
    assert "purpose" not in [q["id"] for q in group]
    assert len(group) <= 3

    # Backend-domain questions stay gated until backend need established.
    spec2 = new_spec("ecommerce", "Shop")
    ids = [q["id"] for q in next_questions(spec2, group_size=50)]
    assert "database_choice" not in ids and "auth_model_q" not in ids, ids
    spec2 = record_answer(spec2, "backend_needed", True)
    ids = [q["id"] for q in next_questions(spec2, group_size=50)]
    assert "database_choice" in ids and "checkout_payments" in ids, ids

    # Delegated decisions cannot masquerade as user-confirmed.
    try:
        record_answer(spec2, "database_choice", "PostgreSQL", status="confirmed", delegated=True)
        raise AssertionError("delegated+confirmed must raise")
    except ValueError:
        pass
    spec2 = record_answer(spec2, "database_choice", "PostgreSQL",
                          status="recommended_default", delegated=True)

    # Contradictions are detected, not silently accepted.
    bad = new_spec("saas", "X")
    bad = record_answer(bad, "backend_needed", False)
    bad = record_answer(bad, "auth_model_q", "email+password")
    assert detect_contradictions(bad), detect_contradictions(bad)
    assert completion_gate(bad)["complete"] is False

    # Completion gate: material pending blocks; optional pending never does.
    spec3 = new_spec("portfolio", "P")
    for qid, val in (("purpose", "Show work"), ("success_criteria", "Inquiries"),
                     ("scope_boundaries", "Static showcase"),
                     ("core_features", "Gallery + contact form"),
                     ("user_roles", "visitor"), ("backend_needed", False),
                     ("portfolio_needs_backend", "static only")):
        spec3 = record_answer(spec3, qid, val)
    gate = completion_gate(spec3)
    assert gate["complete"] is True, gate
    assert gate["missing_optional"], gate  # brand/responsive may stay open

    # Approval requires a complete gate; rejection/changes are first-class.
    spec4 = new_spec("custom", "Y")
    try:
        set_approval(spec4, "approved", by="owner")
        raise AssertionError("approval with incomplete gate must raise")
    except ValueError:
        pass
    approved = set_approval(spec3, "approved", by="owner", note="go")
    assert approved["approval"]["status"] == "approved"
    assert approved["approval"]["baseline"], "approval must record its bound baseline"
    assert set_approval(spec3, "changes_requested")["approval"]["status"] == "changes_requested"

    # Post-approval scope changes never edit an approved baseline silently.
    try:
        record_answer(approved, "purpose", "changed after approval")
        raise AssertionError("silent post-approval edit must raise")
    except ValueError:
        pass
    scope_changed = set_approval(approved, "changes_requested", note="purpose changed")
    scope_changed = record_answer(scope_changed, "purpose", "New agreed scope")
    reapproved = set_approval(scope_changed, "approved", by="owner", note="re-approved")
    assert reapproved["approval"]["status"] == "approved"
    assert reapproved["approval"]["baseline"] != approved["approval"]["baseline"]
    # A baseline that drifted below an approval fails validation (tamper/silent edit).
    drifted = copy.deepcopy(approved)
    drifted["decisions"]["purpose"] = {"value": "drifted", "status": "confirmed",
                                       "delegated": False}
    assert any("baseline changed" in e for e in validate_spec(drifted))

    # Structural validation catches tampering.
    tampered = copy.deepcopy(spec3)
    del tampered["sections"]["database_model"]
    assert validate_spec(tampered)
    tampered2 = copy.deepcopy(spec3)
    tampered2["decisions"]["purpose"]["status"] = "guessed"
    assert validate_spec(tampered2)
    tampered3 = copy.deepcopy(spec3)
    tampered3["decisions"]["purpose"] = {"value": "x", "status": "confirmed",
                                         "delegated": True}
    assert validate_spec(tampered3)
    print("discovery self-test OK (classification, adaptive groups, backend gating, "
          "contradictions, completion gate, approval, tamper validation)")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd")
    p = sub.add_parser("classify"); p.add_argument("text")
    p = sub.add_parser("init"); p.add_argument("--type", default="custom")
    p.add_argument("--name", required=True); p.add_argument("--summary", default="")
    p.add_argument("--out", default=None)
    p = sub.add_parser("next"); p.add_argument("spec"); p.add_argument("--group", type=int, default=3)
    p = sub.add_parser("answer"); p.add_argument("spec"); p.add_argument("question")
    p.add_argument("value"); p.add_argument("--status", default="confirmed")
    p.add_argument("--delegated", action="store_true"); p.add_argument("--out", default=None)
    p = sub.add_parser("gate"); p.add_argument("spec")
    for name in ("approve", "reject"):
        p = sub.add_parser(name); p.add_argument("spec")
        p.add_argument("--by", default="owner"); p.add_argument("--note", default="")
        p.add_argument("--out", default=None)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        if args.cmd == "classify":
            print(json.dumps(classify_project(args.text), indent=2))
            return 0
        if args.cmd == "init":
            spec = new_spec(args.type, args.name, args.summary)
            if args.out:
                _save_spec(spec, args.out)
            print(json.dumps(spec, indent=2))
            return 0
        spec = _load_spec(args.spec)
        if args.cmd == "next":
            print(json.dumps(next_questions(spec, args.group), indent=2))
            return 0
        if args.cmd == "answer":
            spec = record_answer(spec, args.question, args.value,
                                 status=args.status, delegated=args.delegated)
            if args.out:
                _save_spec(spec, args.out)
            print(json.dumps(spec, indent=2))
            return 0
        if args.cmd == "gate":
            gate = completion_gate(spec)
            print(json.dumps(gate, indent=2))
            return 0 if gate["complete"] else 1
        if args.cmd in ("approve", "reject"):
            decision = "approved" if args.cmd == "approve" else "rejected"
            spec = set_approval(spec, decision, by=args.by, note=args.note)
            if args.out:
                _save_spec(spec, args.out)
            print(json.dumps(spec, indent=2))
            return 0
        parser.print_help()
        return 2
    except (OSError, ValueError, KeyError, RecursionError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
