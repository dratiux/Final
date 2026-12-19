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
requires zero judgment variation. Without ``--gate`` this is a reporting
tool: exit 0 whenever a parseable store is given, exit 1 on unreadable
input, exit 2 on bad usage.

Release-candidate gate (ADR-004, P23)
-------------------------------------
Run records may declare a release candidate with ``release_candidate:
true`` plus ``candidate_id`` (and optional ``created_at``). ``--gate``
activates candidate selection; it takes an optional value
(``candidate``/``release-candidate``, defaulting to ``candidate`` when
bare) and unknown values are a validation error (exit 2), never silently
ignored. Gate outcomes:

  - no candidate marked        -> ``NO CANDIDATE TO CHECK``, exit 0
    (claims nothing; not a passing candidate evaluation);
  - exactly one valid candidate -> PASS (exit 0,
    ``RELEASE CANDIDATE GATE PASS``) unless the candidate comparison has
    deterministic defects > 0, a score delta above the declared
    tolerance (0.0), or ``deterministic`` is False — then FAIL, exit 1.
    ``--baseline-bar`` additionally FAILs on any judgment drift
    (severity/classification/profile) per determinism-contract §6;
  - multiple candidate ids     -> ``AMBIGUOUS CANDIDATE``, exit 2;
  - invalid candidate metadata -> ``INVALID EVIDENCE``, exit 1
    (fail closed: missing/non-string ``candidate_id`` on a marked run,
    non-boolean ``release_candidate``, non-string ``created_at``).

The gate output identifies the selected candidate and the exact
comparison inputs (candidate id, run ids, summary, tolerance). The
default store path resolves relative to this script's skill directory
(``skills/finalcode/evals/runs.json``), not the caller's CWD.

Usage:
    python compare_eval_runs.py [runs.json] [--self-test] [--json]
        [--gate [candidate]] [--baseline-bar]
"""
import json
import re
import sys
from pathlib import Path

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


def candidate_groups(runs):
    """Split marked release-candidate runs by candidate_id.

    Returns (groups, invalid): groups maps candidate_id -> [runs];
    invalid lists {"run_id", "issues"} for marked runs whose candidate
    metadata is malformed. Unmarked runs (including all historical runs)
    are not candidates and are ignored here.
    """
    groups, invalid = {}, []
    for r in runs:
        if not isinstance(r, dict) or r.get("is_template"):
            continue
        marked = r.get("release_candidate", False)
        issues = []
        if "release_candidate" in r and not isinstance(marked, bool):
            issues.append("release_candidate must be a boolean")
            marked = "invalid"
        cid = r.get("candidate_id")
        if "created_at" in r and not isinstance(r.get("created_at"), str):
            issues.append("candidate created_at must be a string")
        if marked is True:
            if not isinstance(cid, str) or not cid.strip():
                issues.append("marked candidate requires a non-empty string candidate_id")
        if issues:
            invalid.append({"run_id": r.get("run_id", "?"), "issues": issues})
            continue
        if marked is True:
            groups.setdefault(cid, []).append(r)
    return groups, invalid


def gate_evaluate(runs, baseline_bar=False):
    """ADR-004 candidate gate over a run store. Returns result + exit code."""
    groups, invalid = candidate_groups(runs)
    base = {"tolerance": SCORE_TOLERANCE, "baseline_bar": bool(baseline_bar)}
    if invalid:
        return {**base, "status": "INVALID EVIDENCE",
                "candidate_id": None, "run_ids": [],
                "invalid": invalid}, 1
    if not groups:
        return {**base, "status": "NO CANDIDATE TO CHECK",
                "candidate_id": None, "run_ids": []}, 0
    if len(groups) > 1:
        return {**base, "status": "AMBIGUOUS CANDIDATE",
                "candidate_id": None,
                "candidate_ids": sorted(groups),
                "run_ids": []}, 2
    cid = next(iter(groups))
    group = groups[cid]
    rep = analyze(group)
    summary = rep["summary"]
    failures = []
    if summary["deterministic_defects"] > 0:
        failures.append("deterministic_defects")
    if not summary["deterministic"]:
        failures.append("deterministic_false")
    over = [s for s in rep["score_variance"] if not s["within_tolerance"]]
    if over:
        failures.append("score_delta_above_tolerance")
    if baseline_bar:
        judgment = (summary["findings_with_severity_drift"]
                    + summary["findings_with_classification_drift"]
                    + summary["profile_drift_groups"])
        if judgment > 0 or over:
            failures.append("baseline_bar_judgment_drift")
    result = {**base,
              "status": "FAIL" if failures else "PASS",
              "candidate_id": cid,
              "run_ids": sorted(r.get("run_id", "?") for r in group),
              "groups": [{"eval": g["eval"], "fixture": g["fixture"],
                          "runs": g["runs"]} for g in rep["groups"]],
              "summary": summary,
              "failures": sorted(set(failures)),
              "report": rep}
    return result, (1 if failures else 0)


def self_test():
    import tempfile

    def run(rid, model, sevs, cls, score, profile=None, raw_ids=None,
            candidate_id=None, release_candidate=None, created_at=None):
        ids = raw_ids or list(sevs or cls or {})
        r = {"run_id": rid, "eval_name": "inspect-tiny-app", "fixture": "tiny-app",
             "model_id": model, "provider": "synthetic", "run_index": 1,
             "detected_findings": [{"id": k, "locations": ["a.py:1"]} for k in ids],
             "assigned_severities": [{"id": k, "severity": v} for k, v in (sevs or {}).items()],
             "phase_05_classifications": [{"id": k, "classification": v} for k, v in (cls or {}).items()],
             "final_health_score": score}
        if profile:
            r["selected_profile"] = profile
        if release_candidate is not None:
            r["release_candidate"] = release_candidate
        if candidate_id is not None:
            r["candidate_id"] = candidate_id
        if created_at is not None:
            r["created_at"] = created_at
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

    # --- ADR-004 release-candidate gate ---
    # No candidate marked -> NO CANDIDATE TO CHECK, exit 0 (claims nothing).
    res, code = gate_evaluate([a, b])
    assert (res["status"], code) == ("NO CANDIDATE TO CHECK", 0), (res, code)
    # Exactly one valid passing candidate -> PASS, exit 0.
    g1 = run("g-1", "model-a", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT},
             93.4, profile="API", candidate_id="v-test", release_candidate=True,
             created_at="2026-12-18")
    g2 = run("g-2", "model-b", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT},
             93.4, profile="API", candidate_id="v-test", release_candidate=True)
    res, code = gate_evaluate([g1, g2, a])
    assert (res["status"], code) == ("PASS", 0), (res, code)
    assert res["candidate_id"] == "v-test" and res["run_ids"] == ["g-1", "g-2"]
    # Deterministic defect (ID schema drift) in the candidate -> FAIL, exit 1.
    gbad = run("g-3", "model-c", {"FC-SEC-1": "High"}, {"FC-SEC-1": DEFECT},
               93.4, profile="API", candidate_id="v-test", release_candidate=True,
               raw_ids=["FC-SEC-1"])
    res, code = gate_evaluate([g1, gbad])
    assert (res["status"], code) == ("FAIL", 1) and "deterministic_defects" in res["failures"], (res, code)
    # Score delta above declared tolerance (0.0) -> FAIL, exit 1.
    gscore = run("g-4", "model-b", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT},
                 90.0, profile="API", candidate_id="v-test", release_candidate=True)
    res, code = gate_evaluate([g1, gscore])
    assert (res["status"], code) == ("FAIL", 1) and "score_delta_above_tolerance" in res["failures"], (res, code)
    # Judgment-only drift: default gate PASSes; --baseline-bar FAILs.
    gjudge = run("g-5", "model-b", {"FC-SEC-001": "Critical"}, {"FC-SEC-001": DEFECT},
                 93.4, profile="API", candidate_id="v-test", release_candidate=True)
    res, code = gate_evaluate([g1, gjudge])
    assert (res["status"], code) == ("PASS", 0), (res, code)
    res, code = gate_evaluate([g1, gjudge], baseline_bar=True)
    assert (res["status"], code) == ("FAIL", 1) and "baseline_bar_judgment_drift" in res["failures"], (res, code)
    # Multiple candidate ids -> AMBIGUOUS CANDIDATE, exit 2.
    gother = run("g-6", "model-a", {"FC-SEC-001": "High"}, {"FC-SEC-001": DEFECT},
                 93.4, profile="API", candidate_id="v-other", release_candidate=True)
    res, code = gate_evaluate([g1, gother])
    assert (res["status"], code) == ("AMBIGUOUS CANDIDATE", 2), (res, code)
    # Invalid candidate metadata -> INVALID EVIDENCE, fail closed (exit 1).
    for bad_run, label in (
            (run("g-7", "m", {}, {}, 90.0, release_candidate=True), "missing candidate_id"),
            (run("g-8", "m", {}, {}, 90.0, release_candidate=True, candidate_id=" "),
             "blank candidate_id"),
            (run("g-9", "m", {}, {}, 90.0, release_candidate="yes", candidate_id="v-x"),
             "non-boolean release_candidate")):
        res, code = gate_evaluate([bad_run])
        assert (res["status"], code) == ("INVALID EVIDENCE", 1), (label, res, code)
    # CLI: --gate unknown value is exit 2; --gate on historical store exits 0
    # with the NO CANDIDATE marker; default path resolves beside the script.
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    repo = Path(__file__).resolve().parents[4]
    store = str(repo / "skills" / "final-verification" / "evals" / "runs.json")
    proc = subprocess.run([sys.executable, os.path.join(here, "compare_eval_runs.py"),
                           store, "--gate", "banana"],
                          capture_output=True, text=True)
    assert proc.returncode == 2 and "invalid choice" in proc.stderr, (proc.returncode, proc.stderr)
    proc = subprocess.run([sys.executable, os.path.join(here, "compare_eval_runs.py"),
                           store, "--gate"],
                          capture_output=True, text=True)
    assert proc.returncode == 0 and "NO CANDIDATE TO CHECK" in proc.stdout, (proc.returncode, proc.stdout)
    print("compare_eval_runs self-test OK (defects vs judgment, ID normalization, duplicates, profiles, schema, ADR-004 candidate gate)")


def load_and_analyze(path):
    data = json.load(open(path, encoding="utf-8"))
    runs = data if isinstance(data, list) else data.get("runs", [])
    return analyze(runs)


def _default_store():
    return str(Path(__file__).resolve().parent.parent / "evals" / "runs.json")


def main(argv):
    import argparse
    parser = argparse.ArgumentParser(
        description="Multi-model eval comparator with ADR-004 candidate gate")
    parser.add_argument("path", nargs="?", default=None,
                        help="run log store (default: evals/runs.json beside this skill)")
    parser.add_argument("--json", action="store_true", help="emit JSON report")
    parser.add_argument("--gate", nargs="?", const="candidate", default=None,
                        choices=["candidate", "release-candidate"],
                        help="activate the release-candidate gate "
                             "(optional value; unknown values are an error)")
    parser.add_argument("--baseline-bar", action="store_true",
                        help="with --gate: also fail on any judgment drift (implies --gate)")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    path = args.path or _default_store()
    gate_mode = args.gate is not None or args.baseline_bar
    try:
        rep = load_and_analyze(path)
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: cannot read run log store {path!r}: {e}", file=sys.stderr)
        return 1
    if gate_mode:
        # Re-derive from the candidate group only; selection is explicit.
        data = json.load(open(path, encoding="utf-8"))
        runs = data if isinstance(data, list) else data.get("runs", [])
        result, code = gate_evaluate(runs, baseline_bar=args.baseline_bar)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result["status"] == "NO CANDIDATE TO CHECK":
                print("NO CANDIDATE TO CHECK")
            elif result["status"] == "PASS":
                print(f"RELEASE CANDIDATE GATE PASS candidate={result['candidate_id']} "
                      f"runs={result['run_ids']} tolerance={result['tolerance']}")
            elif result["status"] == "FAIL":
                print(f"RELEASE CANDIDATE GATE FAIL candidate={result['candidate_id']} "
                      f"runs={result['run_ids']} failures={result['failures']} "
                      f"tolerance={result['tolerance']}")
            elif result["status"] == "AMBIGUOUS CANDIDATE":
                print(f"AMBIGUOUS CANDIDATE candidates={result['candidate_ids']}")
            else:
                print(f"INVALID EVIDENCE {result['invalid']}")
        return code
    if args.json:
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
