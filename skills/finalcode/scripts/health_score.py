"""Health Score calculator — pure function of (findings, weights).

Implements `references/health-score.md` deterministically so audits of the
same repository state always produce the same score and grade.

Usage:
    python health_score.py findings.json [--weights weights.json] [--explain]

Input shapes (both equivalent):
  - wrapped: {"findings": [{"id": "FC-SEC-1", "category": "Security",
                "severity": "High", "status": "Confirmed"}],
              "policy_target": 90}
  - bare:    [{"id": "FC-SEC-1", "category": "Security",
               "severity": "High", "status": "Confirmed"}]

Any other top-level shape (including an object without a ``findings``
list) is rejected deterministically — never silently reinterpreted as
empty findings. Malformed finding entries (non-objects, missing/unknown
severity, missing/unknown category) never crash the calculator: they are
skipped or folded per the documented fallback with a warning that
preserves the original source value.

Only `Confirmed` findings deduct points: Needs Verification / Not Verified
are unverified by definition and must not move the score.

Category normalization (deterministic, policy-preserving):
  1. exact canonical category name (against the active weights);
  2. case-insensitive canonical match (``security``/``SECURITY`` ==
     ``Security``) — canonical names always win over aliases;
  3. documented lowercase aliases only (``ALIASES``);
  4. explicit fallback: unmapped/missing/non-string categories count
     under Maintainability with a warning preserving the source value
     (under custom weights without Maintainability, such findings are
     skipped with a warning). No fuzzy matching.

Exit codes: 0 = score produced; 2 = usage or malformed input (unreadable
file, invalid JSON, wrong top-level shape, invalid weights/policy_target).
"""
import json
import sys

DEDUCTIONS = {"Critical": 25, "High": 15, "Medium": 8, "Low": 3, "Informational": 1}

DEFAULT_WEIGHTS = {
    "Security": 20, "Architecture": 15, "Maintainability": 15,
    "Performance": 10, "Documentation": 10, "Accessibility": 10,
    "Testing": 10, "Type Safety": 5, "GitHub Readiness": 5, "Dead Code": 0,
}

# ponytail: unknown gate/category names fold into Maintainability with a
# warning; add explicit aliases here instead of a fuzzy matcher.
ALIASES = {
    "code quality": "Maintainability", "error handling": "Maintainability",
    "dependencies": "Maintainability", "deps": "Maintainability",
    "typesafety": "Type Safety", "type-safety": "Type Safety",
    "github": "GitHub Readiness", "github readiness": "GitHub Readiness",
    "a11y": "Accessibility", "docs": "Documentation", "tests": "Testing",
    "perf": "Performance", "arch": "Architecture", "sec": "Security",
    "deadcode": "Dead Code", "dead code": "Dead Code",
}

GRADES = [(95, "A+"), (90, "A"), (85, "A-"), (80, "B+"), (75, "B"),
          (70, "B-"), (60, "C"), (50, "D"), (0, "F")]


def _canonical_lookup(names):
    lookup = {}
    for name in names:
        lookup.setdefault(name.strip().lower(), name)
    return lookup


def _map_category(category, names):
    """Return (mapped_name, is_mapped) for *category* against *names*.

    Precedence: exact canonical, then case-insensitive canonical (which
    therefore always shadows any alias), then documented aliases.
    Unmapped values return the explicit Maintainability fallback when
    available, else None (caller skips with a warning).
    """
    fallback = "Maintainability" if "Maintainability" in names else None
    if not isinstance(category, str):
        return fallback, False
    stripped = category.strip()
    if stripped in names:
        return stripped, True
    lowered = stripped.lower()
    canonical = _canonical_lookup(names).get(lowered)
    if canonical is not None:
        return canonical, True
    target = ALIASES.get(lowered)
    if target is not None and target in names:
        return target, True
    return fallback, False


def normalize(category, weights=None):
    """Canonical category for *category* under *weights* (default weights).

    Case-insensitive for canonical names; aliases cannot shadow canonical
    names; unknown/non-string values fall back to Maintainability.
    """
    names = weights if isinstance(weights, dict) and weights else DEFAULT_WEIGHTS
    mapped, _ = _map_category(category, names)
    return mapped if mapped is not None else "Maintainability"


def calculate(findings, weights=None):
    if not isinstance(findings, list):
        raise ValueError("findings must be a list of finding records")
    weights = weights or DEFAULT_WEIGHTS
    if not isinstance(weights, dict):
        raise ValueError("weights must be an object mapping category to number")
    for name, weight in weights.items():
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise ValueError(f"weights[{name!r}] must be a number")
    cats = {c: {"deduction": 0, "count": 0} for c in weights}
    deductions, warnings = [], []
    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            warnings.append(f"index {i}: malformed finding entry "
                            f"({type(f).__name__}) skipped")
            continue
        if f.get("status") != "Confirmed":
            continue
        sev = f.get("severity")
        if sev not in DEDUCTIONS:
            warnings.append(f"{f.get('id', '?')}: unknown severity {sev!r}, skipped")
            continue
        cat, mapped = _map_category(f.get("category"), weights)
        if cat is None:
            warnings.append(f"{f.get('id', '?')}: unmapped category "
                            f"{f.get('category')!r}, skipped "
                            "(no Maintainability fallback in custom weights)")
            continue
        if not mapped:
            warnings.append(f"{f.get('id', '?')}: unmapped category "
                            f"{f.get('category')!r}, counted under Maintainability")
        pts = DEDUCTIONS[sev]
        cats[cat]["deduction"] += pts
        cats[cat]["count"] += 1
        if cat == "Dead Code" and "Maintainability" in cats:
            # health-score.md footnote: dead code carries 0% weight of its own
            # and contributes via Maintainability instead.
            cats["Maintainability"]["deduction"] += pts
        deductions.append({"finding": f.get("id"), "category": cat,
                           "source_category": f.get("category"),
                           "severity": sev, "points": pts})
    breakdown, total = {}, 0.0
    for cat, w in weights.items():
        score = max(0, 100 - cats[cat]["deduction"])
        contrib = round(score * w / 100, 1)
        total += score * w / 100
        breakdown[cat] = {"score": score, "weight": w,
                          "contribution": contrib, "findings": cats[cat]["count"]}
    score = round(total, 1)
    grade = next(g for threshold, g in GRADES if score >= threshold)
    classification = ("Excellent" if score >= 90 else "Good" if score >= 75
                      else "Fair" if score >= 50 else "Poor")
    return {"score": score, "grade": grade, "classification": classification,
            "categories": breakdown, "deductions": deductions, "warnings": warnings}


def explain(result):
    lines = ["REPOSITORY HEALTH SCORE", "-" * 49,
             f"Health Score: {result['score']} / 100 ({result['classification']})",
             f"Grade: {result['grade']}", "",
             "  Category        Weight  Score  Contribution"]
    for cat, d in result["categories"].items():
        lines.append(f"  {cat:<15} {d['weight']:>3}%    {d['score']:>3}    {d['contribution']:.1f}")
    return "\n".join(lines)


def self_test():
    findings = [
        {"id": "FC-SEC-1", "category": "Security", "severity": "High", "status": "Confirmed"},
        {"id": "FC-TEST-1", "category": "Testing", "severity": "Medium", "status": "Confirmed"},
        {"id": "FC-DOC-1", "category": "Documentation", "severity": "Low", "status": "Confirmed"},
        {"id": "FC-SEC-9", "category": "Security", "severity": "Critical", "status": "Needs Verification"},
    ]
    r = calculate(findings)
    assert r["score"] == 95.9, r["score"]
    assert r["grade"] == "A+" and r["classification"] == "Excellent"
    assert r["categories"]["Dead Code"] == {"score": 100, "weight": 0,
                                            "contribution": 0.0, "findings": 0}
    r2 = calculate(findings + [{"id": "FC-DEAD-1", "category": "Dead Code",
                                "severity": "Medium", "status": "Confirmed"}])
    assert r2["categories"]["Dead Code"]["score"] == 92
    assert r2["categories"]["Maintainability"]["score"] == 92  # shared deduction
    assert r2["score"] == 94.7, r2["score"]

    def one(category, severity="High"):
        return {"id": "FC-1", "category": category, "severity": severity,
                "status": "Confirmed"}

    # P20 regression: canonical vs case-variant categories score identically
    # (97.0 for a High Security finding; lowercase previously folded to
    # Maintainability and scored 97.8).
    canonical = calculate([one("Security")])
    assert canonical["score"] == 97.0 and canonical["warnings"] == [], canonical
    for variant in ("security", "SECURITY", " Security ", "Sec", "sec"):
        r = calculate([one(variant)])
        assert r["score"] == 97.0 and r["warnings"] == [], (variant, r)
        assert r["deductions"][0]["category"] == "Security"
        assert r["deductions"][0]["source_category"] == variant
    for cat, score in (("Testing", 98.5), ("testing", 98.5),
                       ("Type Safety", 99.2), ("type safety", 99.2),
                       ("type-safety", 99.2), ("typesafety", 99.2),
                       ("a11y", 98.5), ("Accessibility", 98.5),
                       ("docs", 98.5), ("Documentation", 98.5),
                       ("deadcode", None), ("Dead Code", None)):
        r = calculate([one(cat)])
        if score is not None:
            assert r["score"] == score, (cat, r["score"])
    assert normalize("SECURITY") == "Security"
    assert normalize("type safety") == "Type Safety"

    # Aliases cannot shadow canonical names (canonical checked first).
    saved = ALIASES.get("security")
    ALIASES["security"] = "Maintainability"
    try:
        assert normalize("security") == "Security"
        assert calculate([one("security")])["score"] == 97.0
    finally:
        if saved is None:
            del ALIASES["security"]
        else:
            ALIASES["security"] = saved

    # Unknown/missing/malformed categories: explicit Maintainability
    # fallback with the source value preserved; never a crash.
    for bad_cat in ("Nonsense", "", None, 42):
        r = calculate([one(bad_cat)])
        assert r["deductions"][0]["category"] == "Maintainability", (bad_cat, r)
        assert r["deductions"][0]["source_category"] == bad_cat
        assert any("unmapped category" in w for w in r["warnings"]), (bad_cat, r["warnings"])
    # Malformed entries never crash: non-objects skipped with warning,
    # unknown severities skipped (existing policy), missing fields safe.
    r = calculate(["nope", 7, None, {"id": "FC-2"},
                   {"id": "FC-3", "severity": "Urgent", "status": "Confirmed"}])
    assert r["score"] == 100.0 and r["deductions"] == [], r
    assert sum("malformed finding entry" in w for w in r["warnings"]) == 3, r["warnings"]

    # calculate() shape errors are explicit ValueErrors (CLI maps to exit 2).
    for bad in (None, "nope", {"findings": []}):
        try:
            calculate(bad)
            raise AssertionError(f"calculate({bad!r}) must raise ValueError")
        except ValueError:
            pass
    try:
        calculate([], weights={"Security": "heavy"})
        raise AssertionError("non-numeric weights must raise ValueError")
    except ValueError:
        pass

    # Custom weights without Maintainability: no KeyError, skip + warn.
    r = calculate([one("Nonsense")], weights={"Security": 100})
    assert r["deductions"] == [] and any("skipped" in w for w in r["warnings"]), r
    r = calculate([one("security")], weights={"Security": 100})
    assert r["score"] == 85.0, r  # High (15) under Security 100% weight

    # Input shapes: bare list and wrapped object are equivalent; anything
    # else is rejected and never reinterpreted as empty findings.
    assert extract_findings(findings) == findings
    assert extract_findings({"findings": findings}) == findings
    assert calculate(extract_findings(findings)) == calculate(
        extract_findings({"findings": findings, "policy_target": 90}))
    for bad in ({}, {"findings": "nope"}, {"other": []}, "nope", 42, None):
        try:
            extract_findings(bad)
            raise AssertionError(f"extract_findings({bad!r}) must raise ValueError")
        except ValueError:
            pass
    assert calculate(extract_findings([]))["score"] == 100.0
    assert calculate(extract_findings({"findings": []}))["score"] == 100.0

    # Stable repeated output (deduction order = input order, preserved).
    assert calculate(findings) == calculate(list(findings))

    # CLI: bare/wrapped parity, empty handling, deterministic exit 2s.
    import subprocess, sys, tempfile, os
    script = os.path.abspath(__file__)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryDirectory() as td:
        def cli(payload, name):
            p = os.path.join(td, name)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(payload if isinstance(payload, str) else json.dumps(payload))
            proc = subprocess.run([sys.executable, script, p],
                                  capture_output=True, text=True, env=env)
            return proc.returncode, proc.stdout, proc.stderr
        code_bare, out_bare, _ = cli(findings, "bare.json")
        code_wrap, out_wrap, _ = cli({"findings": findings}, "wrapped.json")
        assert code_bare == code_wrap == 0, (code_bare, code_wrap, out_bare)
        assert json.loads(out_bare) == json.loads(out_wrap)
        assert json.loads(out_bare)["score"] == 95.9
        for payload, label in (([], "bare empty"), ({"findings": []}, "wrapped empty")):
            code, out, _ = cli(payload, f"empty-{label}.json")
            assert code == 0 and json.loads(out)["score"] == 100.0, (label, code, out)
        for payload, label in (({}, "object without findings"),
                               ({"findings": "nope"}, "findings not a list"),
                               ("{not json", "malformed JSON"),
                               ('"just a string"', "top-level string")):
            code, out, err = cli(payload, f"bad-{label}.json")
            assert code == 2 and '"ok": false' in out, (label, code, out, err)
            assert "Traceback" not in err and "Traceback" not in out, (label, err)
        code, out, err = cli([one("security")], "lower.json")
        assert code == 0 and json.loads(out)["score"] == 97.0, (code, out)
        # Missing file is a deterministic input error, not a traceback.
        proc = subprocess.run([sys.executable, script,
                               os.path.join(td, "absent.json")],
                              capture_output=True, text=True, env=env)
        assert proc.returncode == 2 and "Traceback" not in proc.stderr, proc
    print("health_score self-test OK (95.9 / A+; bare/wrapped parity, category "
          "case normalization, malformed-input hardening)")


def extract_findings(data):
    """Extract the findings list from bare or wrapped input.

    Bare list and ``{"findings": [...]}`` are equivalent. Any other shape
    raises ValueError — objects are never silently treated as empty.
    """
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("findings"), list):
        return data["findings"]
    raise ValueError("findings input must be a bare list or an object "
                     "with a 'findings' list")


def _input_error(message):
    print(json.dumps({"ok": False, "error": message}, indent=2))
    return 2


def main(argv):
    if "--self-test" in argv:
        return self_test()
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print("usage: health_score.py findings.json [--weights w.json] [--explain] [--self-test]")
        return 2
    try:
        with open(args[0], encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        return _input_error(f"cannot read findings input {args[0]!r}: {exc}")
    weights = None
    if "--weights" in argv:
        try:
            with open(argv[argv.index("--weights") + 1], encoding="utf-8") as fh:
                weights = json.load(fh)
        except (OSError, ValueError, IndexError) as exc:
            return _input_error(f"cannot read weights: {exc}")
    try:
        findings = extract_findings(data)
        result = calculate(findings, weights)
    except ValueError as exc:
        return _input_error(str(exc))
    target = data.get("policy_target") if isinstance(data, dict) else None
    if target is not None:
        if isinstance(target, bool) or not isinstance(target, (int, float)):
            return _input_error("policy_target must be a number")
        result["policy_target"] = target
        result["meets_target"] = result["score"] >= target
    print(explain(result) if "--explain" in argv else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
