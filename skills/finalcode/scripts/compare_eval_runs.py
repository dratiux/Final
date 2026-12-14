"""Multi-model comparator for FinalCode eval run logs.

Reads the canonical run store (evals/runs.json by default; schema:
evals/evals.json "run_log_schema") and reports, per eval group
(eval_name + fixture):

Deterministic defects (tooling/contract failures — release-relevant):
  - ID Schema Drift:    same finding under different raw ID forms
                        (e.g. FC-SEC-1 vs FC-SEC-001). IDs are normalized
                        (numeric part unpadded) for joining; differing raw
                        forms are reported here.
  - Duplicate IDs:      the same finding ID twice within one run.
  - Schema Incompatible: run records missing required run-log fields.

AI judgment variation (expected across models; NOT a determinism failure):
  - Severity Drift, Classification Drift (Phase 0.5), Score Variance,
    Profile Drift (when recorded), Coverage Gaps.

Findings are joined on normalized IDs so historical padded/unpadded runs
remain comparable. Summary semantics: ``deterministic`` is True when no
deterministic defects exist; ``cross_model_identical`` additionally
requires zero judgment variation. Exit 0 with a JSON summary whenever a
parseable store is given; exit 1 on unreadable input, exit 2 on bad usage.

Usage:
    python compare_eval_runs.py [runs.json] [--self-test] [--json]
"""
import json
import re
import sys

sys.dont_write_bytecode = True

# Phase 0.5 categories (core/decision-engine.md, Phase 0.5).
PHASE_05 = {"Confirmed Defect", "Engineering Recommendation",
            "Architecture Decision", "Accepted Trade-off",
            "Contextual Constraint"}
DEFECT = "Confirmed Defect"
TRADEOFF = "Accepted Trade-off"
SCORE_TOLERANCE = 0.0
REQUIRED_FIELDS = ("run_id", "eval_name", "fixture", "detected_findings",
                   "assigned_severities", "phase_05_classifications",
                   "final_health_score")
ID_RE = re.compile(r"^FC-([A-Z]+)-(\d+)$")


def normalize_id(raw):
    """Canonical join key: FC-<CAT>-<int>. Non-matching IDs return unchanged."""
    m = ID_RE.match(str(raw or ""))
    if not m:
        return str(raw or "")
    return f"FC-{m.group(1)}-{int(m.group(2))}"


def canonical_id(raw):
    """Display form with zero-padded 3-digit numeric part when possible."""
    m = ID_RE.match(str(raw or ""))
    if not m:
        return str(raw or "")
    return f"FC-{m.group(1)}-{int(m.group(2)):03d}"


def _by_id(entries):
    out = {}
    for e in entries or []:
        if isinstance(e, dict) and e.get("id"):
            out[normalize_id(e["id"])] = canonical_id(e["id"])
    return out


def _profile_of(run):
    return run.get("selected_profile") or run.get("profile")


def analyze(runs):
    """Group runs by (eval_name, fixture) and separate defects from variation."""
    groups = {}
    schema_issues = []
    for r in runs:
        if r.get("is_template"):
            continue
        missing = [f for f in REQUIRED_FIELDS if f not in r]
        if missing:
            schema_issues.append({"run_id": r.get("run_id", "?"), "missing_fields": missing})
        key = (r.get("eval_name", "?"), r.get("fixture", "?"))
        groups.setdefault(key, []).append(r)

    report = {"groups": [], "severity_drift": [], "classification_drift": [],
              "score_variance": [], "coverage_gaps": [],
              "id_schema_drift": [], "duplicate_ids": [],
              "profile_drift": [], "schema_incompatible": schema_issues}
    for (eval_name, fixture), group in sorted(groups.items()):
        ids_seen = {fr["run_id"]: set() for fr in group}
        raw_forms = {}
        profiles = {}
        sev, cls, scores = [], [], {}
        for run in group:
            fid = run.get("run_id", "?")
            if _profile_of(run):
                profiles[fid] = _profile_of(run)
            seen_once = {}
            for f in run.get("detected_findings", []) or []:
                raw = f.get("id")
                nid = normalize_id(raw)
                raw_forms.setdefault(nid, set()).add(raw)
                ids_seen[fid].add(nid)
                if nid in seen_once:
                    report["duplicate_ids"].append(
                        {"run_id": fid, "finding": canonical_id(raw),
                         "eval": eval_name, "fixture": fixture})
                seen_once[nid] = raw
            for e in (run.get("assigned_severities") or []):
                if isinstance(e, dict) and e.get("id"):
                    raw_forms.setdefault(normalize_id(e["id"]), set()).add(e["id"])
                    sev.append({"run_id": fid, "id": normalize_id(e["id"]),
                                "severity": e.get("severity")})
            for e in (run.get("phase_05_classifications") or []):
                if isinstance(e, dict) and e.get("id"):
                    raw_forms.setdefault(normalize_id(e["id"]), set()).add(e["id"])
                    cls.append({"run_id": fid, "id": normalize_id(e["id"]),
                                "classification": e.get("classification")})
            if run.get("final_health_score") is not None:
                scores[fid] = float(run["final_health_score"])

        for nid, forms in sorted(raw_forms.items()):
            if len(forms) > 1:
                report["id_schema_drift"].append(
                    {"finding": canonical_id(nid), "eval": eval_name,
                     "fixture": fixture, "forms": sorted(forms)})

        if len(set(profiles.values())) > 1:
            report["profile_drift"].append(
                {"eval": eval_name, "fixture": fixture, "selections": profiles})
        elif not profiles:
            report["profile_drift"].append(
                {"eval": eval_name, "fixture": fixture, "selections": {},
                 "note": "profile not recorded in run logs; drift cannot be assessed"})

        sev_by_run = {}
        for e in sev:
            sev_by_run.setdefault(e["id"], {})[e["run_id"]] = e["severity"]
        for nid, per_run in sorted(sev_by_run.items()):
            if len(per_run) >= 2 and len(set(per_run.values())) > 1:
                report["severity_drift"].append(
                    {"finding": canonical_id(nid), "eval": eval_name, "fixture": fixture,
                     "assignments": per_run})

        cls_by_run = {}
        for e in cls:
            cls_by_run.setdefault(e["id"], {})[e["run_id"]] = e["classification"]
        for nid, per_run in sorted(cls_by_run.items()):
            if len(per_run) >= 2 and len(set(per_run.values())) > 1:
                cats = set(per_run.values())
                report["classification_drift"].append(
                    {"finding": canonical_id(nid), "eval": eval_name, "fixture": fixture,
                     "assignments": per_run,
                     "defect_vs_tradeoff": DEFECT in cats and TRADEOFF in cats})

        delta = max(scores.values()) - min(scores.values()) if scores else 0.0
        report["score_variance"].append(
            {"eval": eval_name, "fixture": fixture, "scores": scores,
             "max_delta": round(delta, 2),
             "within_tolerance": delta <= SCORE_TOLERANCE})

        all_ids = set().union(*ids_seen.values()) if ids_seen else set()
        for nid in sorted(all_ids):
            where = sorted(r["run_id"] for r in group if nid in ids_seen[r["run_id"]])
            if len(where) < len(group):
                report["coverage_gaps"].append(
                    {"finding": canonical_id(nid), "eval": eval_name, "fixture": fixture,
                     "seen_in": where,
                     "missing_from": sorted(r["run_id"] for r in group if nid not in ids_seen[r["run_id"]])})

        report["groups"].append({"eval": eval_name, "fixture": fixture,
                                 "runs": [r.get("run_id") for r in group],
                                 "models": sorted({(r.get("model_id") or "unknown") for r in group})})

    defects = (len(report["id_schema_drift"]) + len(report["duplicate_ids"])
               + len(schema_issues))
    judgment = (len(report["severity_drift"]) + len(report["classification_drift"])
                + sum(1 for s in report["score_variance"] if not s["within_tolerance"])
                + sum(1 for p in report["profile_drift"] if p["selections"]))
    report["summary"] = {
        "runs_compared": sum(len(g) for g in groups.values()),
        "findings_with_severity_drift": len(report["severity_drift"]),
        "findings_with_classification_drift": len(report["classification_drift"]),
        "defect_vs_tradeoff_conflicts": sum(1 for d in report["classification_drift"] if d["defect_vs_tradeoff"]),
        "score_variances_over_tolerance": sum(1 for s in report["score_variance"] if not s["within_tolerance"]),
        "findings_with_id_schema_drift": len(report["id_schema_drift"]),
        "duplicate_id_occurrences": len(report["duplicate_ids"]),
        "schema_incompatible_records": len(schema_issues),
        "profile_drift_groups": sum(1 for p in report["profile_drift"] if p["selections"]),
        "deterministic_defects": defects,
        "judgment_variation_signals": judgment,
        # Deterministic contract: same validated inputs -> same outputs.
        # Judgment drift across models does not by itself break determinism.
        "deterministic": defects == 0,
        "cross_model_identical": defects == 0 and judgment == 0
        and not report["coverage_gaps"],
    }
    return report


def self_test():
    import tempfile

    def run(rid, model, sevs, cls, score, profile=None, raw_ids=None):
        ids = raw_ids or list(sevs or cls or {})
        r = {"run_id": rid, "eval_name": "inspect-tiny-app", "fixture": "tiny-app",
             "model_id": model, "provider": "synthetic", "run_index": 1,
             "detected_findings": [{"id": k, "locations": ["a.py:1"]} for k in ids],
             "assigned_severities": [{"id": k, "severity": v} for k, v in (sevs or {}).items()],
             "phase_05_classifications": [{"id": k, "classification": v} for k, v in (cls or {}).items()],
             "final_health_score": score}
        if profile:
            r["selected_profile"] = profile
        return r

    a = run("m1-1", "model-a",
            {"FC-SEC-001": "High", "FC-ERR-001": "Medium"},
            {"FC-SEC-001": DEFECT, "FC-ERR-001": DEFECT}, 93.4)
    b = run("m2-1", "model-b",
            {"FC-SEC-001": "Critical", "FC-ERR-001": "Medium", "FC-DEAD-001": "Low"},
            {"FC-SEC-001": DEFECT, "FC-ERR-001": TRADEOFF}, 91.4)
    rep = analyze([a, b])
    assert rep["summary"]["findings_with_severity_drift"] == 1, rep
    assert rep["summary"]["defect_vs_tradeoff_conflicts"] == 1, rep
    assert rep["score_variance"][0]["max_delta"] == 2.0
    # Judgment variation is not a deterministic defect.
    assert rep["summary"]["deterministic"] is True, rep["summary"]
    assert rep["summary"]["cross_model_identical"] is False, rep["summary"]
    assert rep["coverage_gaps"][0]["finding"] == "FC-DEAD-001"

    # Clean case: identical everything -> deterministic and identical.
    c = run("m1-2", "model-a", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT}, 93.4)
    d = run("m2-2", "model-b", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT}, 93.4)
    rep2 = analyze([c, d])
    assert rep2["summary"]["deterministic"] is True and rep2["summary"]["cross_model_identical"] is True, rep2["summary"]

    # ID schema drift is a deterministic defect, and IDs still join across forms.
    e = run("m3-1", "model-c", {"FC-SEC-1": "Critical"}, {"FC-SEC-1": DEFECT}, 91.4,
            raw_ids=["FC-SEC-1"])
    rep3 = analyze([c, e])
    assert rep3["summary"]["findings_with_id_schema_drift"] == 1, rep3
    assert rep3["summary"]["deterministic"] is False, rep3["summary"]
    assert rep3["severity_drift"][0]["finding"] == "FC-SEC-001", rep3["severity_drift"]

    # Duplicate IDs within a run are a deterministic defect.
    dup = run("m4-1", "model-d", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT}, 93.4,
              raw_ids=["FC-SEC-001", "FC-SEC-001"])
    rep4 = analyze([dup])
    assert rep4["summary"]["duplicate_id_occurrences"] == 1 and rep4["summary"]["deterministic"] is False, rep4["summary"]

    # Profile drift is tracked when recorded.
    p1 = run("m5-1", "model-a", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT}, 93.4, profile="API")
    p2 = run("m5-2", "model-b", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT}, 93.4, profile="Default Certification")
    rep5 = analyze([p1, p2])
    assert rep5["summary"]["profile_drift_groups"] == 1, rep5["summary"]
    assert rep5["summary"]["deterministic"] is True  # profile choice is judgment-side

    # Schema-incompatible records are deterministic defects.
    broken = {"run_id": "m6-1", "eval_name": "x", "fixture": "tiny-app"}
    rep6 = analyze([broken])
    assert rep6["summary"]["schema_incompatible_records"] == 1 and rep6["summary"]["deterministic"] is False, rep6["summary"]

    # Template rows are skipped
    t = dict(c, run_id="TPL", is_template=True, model_id="x")
    assert analyze([t])["summary"]["runs_compared"] == 0

    with tempfile.TemporaryDirectory() as td:
        import os
        p = os.path.join(td, "runs.json")
        json.dump({"runs": [a, b]}, open(p, "w"))
        rep7 = load_and_analyze(p)
        assert rep7["summary"]["findings_with_classification_drift"] == 1
    print("compare_eval_runs self-test OK (defects vs judgment, ID normalization, duplicates, profiles, schema)")


def load_and_analyze(path):
    data = json.load(open(path, encoding="utf-8"))
    runs = data if isinstance(data, list) else data.get("runs", [])
    return analyze(runs)


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    path = argv[0] if argv and not argv[0].startswith("--") else "evals/runs.json"
    try:
        rep = load_and_analyze(path)
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: cannot read run log store {path!r}: {e}", file=sys.stderr)
        return 1
    if "--json" in argv:
        print(json.dumps(rep, indent=2))
    else:
        print(f"Run log store: {path} ({rep['summary']['runs_compared']} runs)")
        for g in rep["groups"]:
            print(f"\n[{g['eval']} @ {g['fixture']}] runs={g['runs']} models={g['models']}")
        print("\nDeterministic Defects (ID schema / duplicates / incompatible records):")
        print(f"  ID schema drift: {rep['summary']['findings_with_id_schema_drift']}; "
              f"duplicates: {rep['summary']['duplicate_id_occurrences']}; "
              f"incompatible records: {rep['summary']['schema_incompatible_records']}")
        print("\nSeverity Drift (judgment):")
        print("  (none)" if not rep["severity_drift"] else
              "\n".join(f"  - {d['finding']}: {d['assignments']}" for d in rep["severity_drift"]))
        print("\nClassification Drift (judgment):")
        print("  (none)" if not rep["classification_drift"] else
              "\n".join(f"  - {d['finding']}: {d['assignments']}" +
                        ("  [DEFECT vs TRADE-OFF]" if d["defect_vs_tradeoff"] else "")
                        for d in rep["classification_drift"]))
        print("\nScore Variance (judgment, tolerance 0.0):")
        for s in rep["score_variance"]:
            flag = "OK" if s["within_tolerance"] else "OVER TOLERANCE"
            print(f"  - {s['eval']}: max delta {s['max_delta']} ({flag}) {s['scores']}")
        print("\nProfile Drift (judgment, when recorded):")
        for p in rep["profile_drift"]:
            print(f"  - {p['eval']}: {p['selections'] or p.get('note', '')}")
        if rep["coverage_gaps"]:
            print("\nCoverage Gaps (finding seen by some runs only):")
            print("\n".join(f"  - {g['finding']} missing from {g['missing_from']}" for g in rep["coverage_gaps"]))
        print(f"\nDeterministic (no deterministic defects): {rep['summary']['deterministic']}")
        print(f"Cross-model identical: {rep['summary']['cross_model_identical']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
