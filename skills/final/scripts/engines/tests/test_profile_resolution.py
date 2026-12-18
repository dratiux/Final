"""Checkpoint D tests: profile precedence, structured records, registry, README.

Covers profile_resolution (precedence conflicts), comparator handling of new
structured records vs legacy unassessable records, report-registry counts,
and README script-inventory consistency. Stdlib only; temp files only.

Usage:
    python3 test_profile_resolution.py --self-test
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import profile_resolution as pr  # noqa: E402
import compare_eval_runs as cmp  # noqa: E402
import report_scaffold as rs  # noqa: E402

PROFILE_DOC = REPO / "skills/final-verification/references/audit-core/certification-profiles.md"
REPORT_FORMAT = REPO / "skills/final/references/report-format.md"
INVENTORY = REPO / "skills/final/references/engines.md"


def self_test():
    # --- Precedence conflicts (canonical: config > cli > detected > default) ---
    cases = [
        (("API", "SaaS", "Enterprise"), "API", "config"),
        ((None, "SaaS", "Enterprise"), "SaaS", "cli"),
        ((None, None, "Enterprise"), "Enterprise", "detected"),
        ((None, None, None), pr.DEFAULT_PROFILE, "default"),
        (("api", None, None), "API", "config"),          # canonicalization
        ((None, None, "mvp"), pr.DEFAULT_PROFILE, "default"),  # unknown detection
        ((None, None, ["API", "SaaS"]), pr.DEFAULT_PROFILE, "default"),  # ambiguous
    ]
    for (cfg, cli, det), want_profile, want_source in cases:
        r = pr.resolve_profile(config=cfg, cli=cli, detected=det)
        assert (r["profile"], r["source"]) == (want_profile, want_source), (cfg, cli, det, r)
    for bad in ({"config": "mvp"}, {"cli": "nope"}, {"config": 7}):
        try:
            pr.resolve_profile(**bad)
            raise AssertionError(f"{bad} must fail closed")
        except pr.ProfileResolutionError:
            pass

    # CLI: explicit invalid -> exit 3; valid -> JSON with source.
    proc = subprocess.run([sys.executable, str(HERE.parent / "profile_resolution.py"),
                           "--config", "API", "--cli", "SaaS"],
                          capture_output=True, text=True, env=ENV)
    assert proc.returncode == 0 and json.loads(proc.stdout)["source"] == "config", proc.stdout
    proc = subprocess.run([sys.executable, str(HERE.parent / "profile_resolution.py"),
                           "--cli", "mvp"], capture_output=True, text=True, env=ENV)
    assert proc.returncode == 3, (proc.returncode, proc.stdout)

    # --- Structured records: new validated, legacy unassessable ---
    assert pr.validate_record({"run_id": "legacy"})["assessable"] is False
    rec = pr.validate_record({"selected_profile": "API", "profile_source": "detected"})
    assert rec["assessable"] and rec["profile"] == "API" and rec["source"] == "detected"

    def run(rid, profile=None, source=None):
        r = {"run_id": rid, "eval_name": "inspect-tiny-app", "fixture": "tiny-app",
             "model_id": "m", "provider": "s", "run_index": 1,
             "detected_findings": [{"id": "FC-SEC-001", "locations": ["a.py:1"]}],
             "assigned_severities": [{"id": "FC-SEC-001", "severity": "Critical"}],
             "phase_05_classifications": [{"id": "FC-SEC-001", "classification": "Confirmed Defect"}],
             "final_health_score": 90.0}
        if profile:
            r["selected_profile"] = profile
        if source:
            r["profile_source"] = source
        return r

    # New structured records: real drift assessed.
    rep = cmp.analyze([run("n1", "API", "detected"), run("n2", "Default Certification", "detected")])
    assert rep["summary"]["profile_drift_groups"] == 1, rep["summary"]
    # Legacy records: explicitly unassessable, no guessed drift.
    rep = cmp.analyze([run("l1"), run("l2")])
    assert rep["summary"]["profile_drift_groups"] == 0, rep["summary"]
    assert all("cannot be assessed" in p.get("note", "") for p in rep["profile_drift"]), rep["profile_drift"]

    # --- Documentation authority agrees with the resolver ---
    doc = PROFILE_DOC.read_text(encoding="utf-8")
    for needle in ("Explicit configuration", "Command-line flag", "Automatic detection", "Default"):
        assert needle in doc, needle
    assert doc.index("Explicit configuration") < doc.index("Command-line flag") < doc.index("Automatic detection"), \
        "certification-profiles.md precedence order drifted from config > cli > detected > default"

    # --- Report registry: derived counts, no stale hardcodings ---
    sections = rs.load_sections()
    assert len(sections) == 55, len(sections)
    conditional = {s for s in sections if s in rs.MODE_SPECIFIC}
    assert conditional == {"Fixes Applied", "Refactors Applied", "Intelligent Repair Stop"}, conditional
    fmt = REPORT_FORMAT.read_text(encoding="utf-8")
    assert "55 registered" in fmt and "52 unconditional" in fmt, "report-format registry summary missing/stale"
    for stale in ("37 documented", "53 documented"):
        assert stale not in fmt, f"stale count remains: {stale}"
    for path in ("skills/final-verification/references/audit/architecture.md",
                 "skills/final-verification/references/audit-core/certification-engine.md"):
        text = (REPO / path).read_text(encoding="utf-8")
        assert "37 documented" not in text and "all 37 report sections" not in text, path

    # --- Engine inventory: every script categorized, none stale/missing ---
    inventory = INVENTORY.read_text(encoding="utf-8")
    script_files = sorted(p.name for p in HERE.parent.glob("*.py")) + sorted(p.name for p in HERE.glob("*.py"))
    for name in script_files:
        assert name in inventory, f"{name} missing from the engine inventory"
    for label in ("Stage-facing", "Internal validation", "Tests"):
        assert label in inventory, f"inventory missing category label: {label}"
    assert "compare_eval_runs.py" in inventory

    print("test_profile_resolution self-test OK (precedence, records, registry counts, engine inventory)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_profile_resolution.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
