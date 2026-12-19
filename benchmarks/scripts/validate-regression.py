#!/usr/bin/env python3
"""
FinalCode Regression Validation Script

Compares current release against previous release for each benchmark.
Reports unexpected differences.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional


class RegressionValidator:
    """Validates regression across benchmarks."""

    def __init__(self, benchmarks_dir: str):
        self.benchmarks_dir = Path(benchmarks_dir)
        self.results: List[Dict[str, Any]] = []

    def load_benchmark_metadata(self, benchmark_name: str) -> Dict[str, Any]:
        """Load metadata for a benchmark."""
        metadata_path = self.benchmarks_dir / "benchmarks" / benchmark_name / "metadata.json"
        if metadata_path.exists():
            with open(metadata_path, "r") as f:
                return json.load(f)
        return {}

    def load_expected_findings(self, benchmark_name: str) -> Dict[str, Any]:
        """Load expected findings for a benchmark."""
        findings_path = self.benchmarks_dir / "benchmarks" / benchmark_name / "expected-findings.json"
        if findings_path.exists():
            with open(findings_path, "r") as f:
                return json.load(f)
        return {}

    def load_golden_report(self, benchmark_name: str) -> str:
        """Load golden report for a benchmark."""
        report_path = self.benchmarks_dir / "benchmarks" / benchmark_name / "golden-report.md"
        if report_path.exists():
            with open(report_path, "r") as f:
                return f.read()
        return ""

    def validate_benchmark(self, benchmark_name: str) -> Dict[str, Any]:
        """Validate a single benchmark (structural load only).

        The nine legacy definitions contain no executable code under test;
        loading their metadata/expected/golden files is structural evidence
        only. They are therefore reported quarantined-unverified and are
        never counted as executed/verified benchmarks (ADR-003 quarantine,
        preserved byte-for-byte in place; the only executable fixture is
        benchmarks/tiny-app/ via --pipeline).
        """
        metadata = self.load_benchmark_metadata(benchmark_name)
        expected = self.load_expected_findings(benchmark_name)
        golden = self.load_golden_report(benchmark_name)
        bench_dir = self.benchmarks_dir / "benchmarks" / benchmark_name
        code_files = sorted(
            str(p.relative_to(bench_dir))
            for p in bench_dir.rglob("*")
            if p.is_file() and p.suffix in (".py", ".js", ".ts", ".tsx", ".jsx", ".rs", ".go")
        ) if bench_dir.is_dir() else []

        result = {
            "benchmark": benchmark_name,
            "metadata_loaded": bool(metadata),
            "expected_findings_loaded": bool(expected),
            "golden_report_loaded": bool(golden),
            "code_present": bool(code_files),
            "code_files": code_files,
            "execution_status": "quarantined-unverified",
            "verified": False,
            # Structural load only: never reported as an executed benchmark.
            "status": "structurally-valid" if not code_files else "valid",
            "issues": []
        }

        if not metadata:
            result["issues"].append("Missing metadata.json")
            result["status"] = "invalid"

        if not expected:
            result["issues"].append("Missing expected-findings.json")
            result["status"] = "invalid"

        if not golden:
            result["issues"].append("Missing golden-report.md")
            result["status"] = "invalid"

        return result

    def validate_all_benchmarks(self) -> Dict[str, Any]:
        """Validate all benchmarks."""
        benchmarks = [
            "react-small",
            "react-large",
            "next-production",
            "node-api",
            "express-api",
            "cloudflare-worker",
            "typescript-library",
            "production-ready",
            "intentionally-broken"
        ]

        results = []
        for benchmark in benchmarks:
            result = self.validate_benchmark(benchmark)
            results.append(result)
            self.results.append(result)

        summary = {
            "total_benchmarks": len(benchmarks),
            # "valid" is reserved for benchmarks with executable evidence;
            # structural-only loads are counted separately and never as pass.
            "valid": sum(1 for r in results if r["status"] == "valid"),
            "structurally_valid": sum(
                1 for r in results if r["status"] in ("valid", "structurally-valid")),
            "invalid": sum(1 for r in results if r["status"] == "invalid"),
            # Structural loads are not execution evidence: verified_executable
            # stays 0 in default mode; quarantined definitions are reported,
            # never counted as pass evidence (see --pipeline for tiny-app).
            "verified_executable": 0,
            "quarantined_unverified": sum(
                1 for r in results if r["execution_status"] == "quarantined-unverified"),
            "results": results
        }

        return summary

    def validate_dashboard_data(self, dashboard: Dict[str, Any],
                                benchmarks_base: Optional[Path] = None) -> List[str]:
        """Cross-check dashboard claims against actual benchmark inventory.

        A verdict, health score or finding count may only be reported for a
        benchmark that has executable code under test. Entries for
        directories without code must be explicitly quarantined-unverified,
        and the summary counts must be derived from the entries.
        """
        issues: List[str] = []
        if "summary" not in dashboard:
            issues.append("Missing summary section")
        if "benchmarks" not in dashboard:
            issues.append("Missing benchmarks section")
            return issues
        entries = dashboard.get("benchmarks")
        if not isinstance(entries, dict):
            return issues + ["benchmarks must be an object"]
        base = Path(benchmarks_base) if benchmarks_base else self.benchmarks_dir / "benchmarks"
        claim_fields = ("currentVerdict", "previousVerdict", "currentHealthScore",
                        "previousHealthScore", "currentFindings", "previousFindings")
        for name, record in sorted(entries.items()):
            if not isinstance(record, dict):
                issues.append(f"{name}: entry must be an object")
                continue
            bench_dir = base / name
            code_files = sorted(
                p for p in bench_dir.rglob("*")
                if p.is_file() and p.suffix in (".py", ".js", ".ts", ".tsx", ".jsx", ".rs", ".go")
            ) if bench_dir.is_dir() else []
            if not code_files:
                for field in claim_fields:
                    if record.get(field) is not None:
                        issues.append(f"{name}: {field} reported without executable code under test")
                if record.get("status") != "quarantined-unverified":
                    issues.append(f"{name}: no code under test but status is "
                                  f"{record.get('status')!r}, expected 'quarantined-unverified'")
        summary = dashboard.get("summary") or {}
        if summary.get("totalBenchmarks") != len(entries):
            issues.append("summary.totalBenchmarks is not derived from the benchmark entries")
        passed = sum(1 for r in entries.values() if isinstance(r, dict)
                     and r.get("currentVerdict") in ("READY TO SHIP", "READY WITH WARNINGS"))
        failed = sum(1 for r in entries.values() if isinstance(r, dict)
                     and r.get("currentVerdict") == "NOT READY")
        if summary.get("passed") != passed:
            issues.append(f"summary.passed ({summary.get('passed')}) != derived {passed}")
        if summary.get("failed") != failed:
            issues.append(f"summary.failed ({summary.get('failed')}) != derived {failed}")
        verified = passed + failed
        if summary.get("verifiedExecutable", 0) != verified:
            issues.append(f"summary.verifiedExecutable ({summary.get('verifiedExecutable')}) "
                          f"!= derived {verified}")
        return issues

    def validate_regression_dashboard(self) -> Dict[str, Any]:
        """Validate regression dashboard exists and is valid."""
        dashboard_path = self.benchmarks_dir / "regression-dashboard.json"
        if not dashboard_path.exists():
            return {"status": "missing", "issues": ["regression-dashboard.json not found"]}

        with open(dashboard_path, "r") as f:
            dashboard = json.load(f)

        issues = self.validate_dashboard_data(dashboard)

        return {
            "status": "valid" if not issues else "invalid",
            "issues": issues,
            "summary": dashboard.get("summary", {})
        }

    def validate_tracked_results(self) -> Dict[str, Any]:
        """Reject stale/fabricated claims in the tracked validation results."""
        path = self.benchmarks_dir / "validation-results.json"
        if not path.exists():
            return {"status": "missing", "issues": ["validation-results.json not found"]}
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError) as exc:
            return {"status": "invalid", "issues": [f"unreadable: {exc}"]}
        issues = []
        summary = data.get("benchmarks") or {}
        results = summary.get("results") or []
        for record in results:
            if not isinstance(record, dict):
                issues.append("benchmark result is not an object")
                continue
            if record.get("execution_status") == "quarantined-unverified" \
                    and (record.get("verified") or record.get("status") == "valid"):
                issues.append(f"{record.get('benchmark')}: quarantined benchmark "
                              "reported as verified/valid")
        verified = sum(1 for r in results if isinstance(r, dict) and r.get("verified"))
        if summary.get("verified_executable", 0) != verified:
            issues.append("verified_executable is not derived from the results")
        quarantined = sum(1 for r in results if isinstance(r, dict)
                          and r.get("execution_status") == "quarantined-unverified")
        if summary.get("quarantined_unverified") != quarantined:
            issues.append("quarantined_unverified is not derived from the results")
        return {"status": "valid" if not issues else "invalid", "issues": issues}

    def validate_coverage(self) -> Dict[str, Any]:
        """Validate coverage tracking exists and is valid."""
        coverage_path = self.benchmarks_dir / "coverage.json"
        if not coverage_path.exists():
            return {"status": "missing", "issues": ["coverage.json not found"]}

        with open(coverage_path, "r") as f:
            coverage = json.load(f)

        issues = []
        if "coverage" not in coverage:
            issues.append("Missing coverage section")
        if "overallCoverage" not in coverage:
            issues.append("Missing overallCoverage section")

        return {
            "status": "valid" if not issues else "invalid",
            "issues": issues,
            "overallCoverage": coverage.get("overallCoverage", {})
        }

    def validate_rule_stability(self) -> Dict[str, Any]:
        """Validate rule stability registry exists and is valid."""
        stability_path = self.benchmarks_dir / "rule-stability.json"
        if not stability_path.exists():
            return {"status": "missing", "issues": ["rule-stability.json not found"]}

        with open(stability_path, "r") as f:
            stability = json.load(f)

        issues = []
        if "rules" not in stability:
            issues.append("Missing rules section")
        if "summary" not in stability:
            issues.append("Missing summary section")

        return {
            "status": "valid" if not issues else "invalid",
            "issues": issues,
            "summary": stability.get("summary", {})
        }

    def validate_rule_validation_matrix(self) -> Dict[str, Any]:
        """Validate rule validation matrix exists and is valid."""
        matrix_path = self.benchmarks_dir / "rule-validation-matrix.json"
        if not matrix_path.exists():
            return {"status": "missing", "issues": ["rule-validation-matrix.json not found"]}

        with open(matrix_path, "r") as f:
            matrix = json.load(f)

        issues = []
        if "rules" not in matrix:
            issues.append("Missing rules section")

        return {
            "status": "valid" if not issues else "invalid",
            "issues": issues,
            "rulesCount": len(matrix.get("rules", {}))
        }

    def validate_rule_registry_sync(self) -> Dict[str, Any]:
        """Validate the in-package rule registry is in 1:1 lockstep with the benchmark rule files.

        The product ships `skills/final/scripts/engines/rules/rule-registry.json`; this check
        guarantees it cannot drift from `rule-stability.json` / `rule-validation-matrix.json`
        (rule ids, gate, severity, classification, current version, stability).
        """
        repo_root = self.benchmarks_dir.resolve().parent
        registry_path = repo_root / "skills" / "final" / "scripts" / "engines" / "rules" / "rule-registry.json"
        stability_path = self.benchmarks_dir / "rule-stability.json"
        matrix_path = self.benchmarks_dir / "rule-validation-matrix.json"

        if not registry_path.exists():
            return {"status": "missing", "issues": ["skills/final/scripts/engines/rules/rule-registry.json not found"]}
        if not stability_path.exists() or not matrix_path.exists():
            return {"status": "missing", "issues": ["benchmark rule files not found"]}

        with open(registry_path, "r") as f:
            registry = json.load(f)
        with open(stability_path, "r") as f:
            stability = json.load(f)["rules"]
        with open(matrix_path, "r") as f:
            matrix = json.load(f)["rules"]

        issues = []
        rules = {r["ruleId"]: r for r in registry.get("rules", [])}

        if len(rules) != len(registry.get("rules", [])):
            issues.append("Duplicate ruleId values in registry")

        for rid, s in sorted(stability.items()):
            if rid not in rules:
                issues.append(f"{rid}: in stability but missing from package registry")
            elif rid not in matrix:
                issues.append(f"{rid}: in package registry but missing from validation matrix")
            else:
                r, m = rules[rid], matrix[rid]
                if r.get("gate") != m.get("gate"):
                    issues.append(f"{rid}: gate mismatch (registry={r.get('gate')} matrix={m.get('gate')})")
                if r.get("severity") != m.get("severity"):
                    issues.append(f"{rid}: severity mismatch (registry={r.get('severity')} matrix={m.get('severity')})")
                if r.get("classification") != m.get("classification"):
                    issues.append(f"{rid}: classification mismatch (registry={r.get('classification')} matrix={m.get('classification')})")
                if r.get("version") != s.get("currentVersion"):
                    issues.append(f"{rid}: version mismatch (registry={r.get('version')} stability={s.get('currentVersion')})")
                if r.get("stability") != s.get("stability"):
                    issues.append(f"{rid}: stability mismatch (registry={r.get('stability')} stability={s.get('stability')})")

        for rid in rules:
            if rid not in stability:
                issues.append(f"{rid}: in package registry but missing from stability")

        return {
            "status": "valid" if not issues else "invalid",
            "issues": issues,
            "rulesCount": len(rules)
        }

    def run_validation(self) -> Dict[str, Any]:
        """Run full validation suite."""
        print("Running FinalCode Regression Validation...")
        print("=" * 60)

        # Validate benchmarks
        print("\n1. Validating benchmarks...")
        benchmark_results = self.validate_all_benchmarks()
        print(f"   Total: {benchmark_results['total_benchmarks']}")
        print(f"   Valid: {benchmark_results['valid']}")
        print(f"   Invalid: {benchmark_results['invalid']}")
        print(f"   Quarantined (unverified, no executable code, not counted as verified): "
              f"{benchmark_results['quarantined_unverified']}")

        # Validate regression dashboard
        print("\n2. Validating regression dashboard...")
        dashboard_result = self.validate_regression_dashboard()
        print(f"   Status: {dashboard_result['status']}")
        if dashboard_result.get("summary"):
            print(f"   Overall Stability: {dashboard_result['summary'].get('overallStability', 'N/A')}")

        # Validate coverage
        print("\n3. Validating coverage...")
        coverage_result = self.validate_coverage()
        print(f"   Status: {coverage_result['status']}")
        if coverage_result.get("overallCoverage"):
            print(f"   Overall Coverage: {coverage_result['overallCoverage'].get('average', 'N/A')}")

        # Validate rule stability
        print("\n4. Validating rule stability...")
        stability_result = self.validate_rule_stability()
        print(f"   Status: {stability_result['status']}")
        if stability_result.get("summary"):
            print(f"   Total Rules: {stability_result['summary'].get('totalRules', 'N/A')}")

        # Validate rule validation matrix
        print("\n5. Validating rule validation matrix...")
        matrix_result = self.validate_rule_validation_matrix()
        print(f"   Status: {matrix_result['status']}")
        print(f"   Rules Defined: {matrix_result.get('rulesCount', 'N/A')}")

        # Validate in-package rule registry sync
        print("\n6. Validating in-package rule registry sync...")
        registry_result = self.validate_rule_registry_sync()
        print(f"   Status: {registry_result['status']}")
        print(f"   Registry Rules: {registry_result.get('rulesCount', 'N/A')}")
        for issue in registry_result.get("issues", []):
            print(f"   - {issue}")

        # Validate the tracked results themselves (no stale/fabricated claims).
        print("\n7. Validating tracked validation results...")
        tracked_result = self.validate_tracked_results()
        print(f"   Status: {tracked_result['status']}")
        for issue in tracked_result.get("issues", []):
            print(f"   - {issue}")

        # Summary
        print("\n" + "=" * 60)
        print("VALIDATION SUMMARY")
        print("=" * 60)

        all_valid = (
            benchmark_results["invalid"] == 0
            and dashboard_result["status"] == "valid"
            and coverage_result["status"] == "valid"
            and stability_result["status"] == "valid"
            and matrix_result["status"] == "valid"
            and registry_result["status"] == "valid"
            and tracked_result["status"] == "valid"
        )

        print(f"Overall Status: {'PASS' if all_valid else 'FAIL'}")

        return {
            "benchmarks": benchmark_results,
            "dashboard": dashboard_result,
            "coverage": coverage_result,
            "stability": stability_result,
            "matrix": matrix_result,
            "ruleRegistrySync": registry_result,
            "trackedResults": tracked_result,
            "overallStatus": "PASS" if all_valid else "FAIL"
        }


# ---------------------------------------------------------------------------
# Executable tiny-app pipeline (P23, ADR-003)
#
# Executes the actual candidate scripts (FinalSecurity scanner, health
# scorer) on the derived scanner findings, and the verdict runner, as
# separate subprocesses over benchmarks/tiny-app/source/. Results are
# derived from those executions; expected.json is only a comparison
# reference and is never refreshed automatically. Raw step evidence
# (argv/exit/stdout/stderr/parsed output) is retained in the report.
# Process separation with a temp cwd/out-dir and the fixture read-only is
# isolation of evidence, NOT a sandbox claim: candidate code runs with the
# invoking user's privileges, never against the protected installation.
# ---------------------------------------------------------------------------

def _sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _repo_root(benchmarks_dir):
    return Path(benchmarks_dir).resolve().parent


def _candidate_identity(role_paths):
    identity = {}
    for role, path in sorted(role_paths.items()):
        p = Path(path)
        identity[role] = {
            "path": str(p),
            "sha256": _sha256_file(p) if p.is_file() else None,
        }
    return identity


def _source_revision(repo_root):
    def git(*args):
        try:
            proc = subprocess.run(["git", *args], cwd=str(repo_root),
                                  capture_output=True, text=True, timeout=10)
            return proc.stdout.strip() if proc.returncode == 0 else None
        except Exception:
            return None
    return {"head": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain"))}


def _run_step(name, argv, cwd, timeout):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    raw = {"step": name, "argv": [str(a) for a in argv],
           "exit_code": None, "stdout": "", "stderr": "",
           "timed_out": False, "parsed": None, "parse_error": None}
    try:
        proc = subprocess.run([str(a) for a in argv], cwd=str(cwd), env=env,
                              capture_output=True, text=True, timeout=timeout)
        raw["exit_code"] = proc.returncode
        raw["stdout"] = proc.stdout[-20000:]
        raw["stderr"] = proc.stderr[-20000:]
    except subprocess.TimeoutExpired as exc:
        raw["timed_out"] = True
        raw["stdout"] = (exc.stdout or b"").decode("utf-8", "replace")[-20000:] \
            if isinstance(exc.stdout, bytes) else ""
        raw["stderr"] = (exc.stderr or b"").decode("utf-8", "replace")[-20000:] \
            if isinstance(exc.stderr, bytes) else ""
    except OSError as exc:
        raw["stderr"] = f"spawn failed: {exc}"
    return raw


def _parse_json_stdout(raw):
    try:
        raw["parsed"] = json.loads(raw["stdout"])
    except (ValueError, TypeError) as exc:
        raw["parse_error"] = f"stdout is not valid JSON: {exc}"
    return raw["parsed"]


def _derive_findings(observations):
    """Pipeline-owned mapping: scanner observations -> Confirmed findings."""
    ordered = sorted(observations,
                     key=lambda o: (o.get("path", ""), o.get("line", 0),
                                    o.get("pattern", "")))
    findings = []
    for i, obs in enumerate(ordered, start=1):
        path = obs.get("path", "?")
        line = obs.get("line", "?")
        findings.append({
            "id": f"FC-SEC-{i:03d}",
            "severity": "Critical",
            "status": "Confirmed",
            "category": "Security",
            "classification": "Security Vulnerability",
            "evidence": (f"FinalSecurity observation {obs.get('pattern')} at "
                         f"{path}:{line} (line hash {obs.get('line_sha256')})"),
            "affected_files": [f"{path}:{line}"],
            "impact": "Credential-shaped material present in fixture source (pipeline-derived).",
            "root_cause": "Deterministic scanner observation mapped by the benchmark pipeline.",
            "preventive_recommendation": "Remove credential-shaped material from source fixtures.",
            "recommended_fix": "P0: remove the flagged material; re-run the pipeline.",
            "verification_method": "Re-run validate-regression.py --pipeline; observation must clear.",
            "confidence": "High",
        })
    return findings


def _execute_once(fixture_dir, candidate_paths, config, timeout, workdir):
    """One full execution: scanner -> derive findings -> health -> verdict."""
    source_dir = Path(fixture_dir) / "source"
    steps = []
    drift = []

    out_dir = Path(workdir) / "scanner-out"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = _run_step("scanner",
                    [sys.executable, candidate_paths["scanner"], "--target",
                     str(source_dir), "--out-dir", str(out_dir)],
                    workdir, timeout)
    steps.append(raw)
    report = None
    if raw["timed_out"]:
        drift.append({"kind": "TIMEOUT", "detail": "scanner step timed out"})
    elif raw["exit_code"] != 0:
        drift.append({"kind": "EXECUTION_FAILURE",
                      "detail": f"scanner exited {raw['exit_code']}: {raw['stderr'][:300]}"})
    else:
        reports = sorted(p for p in out_dir.glob("*-security.json")
                         if "envelope" not in p.name)
        if not reports:
            raw["parse_error"] = "scanner produced no security report"
            drift.append({"kind": "MISSING_EVIDENCE",
                          "detail": "scanner produced no security report in out-dir"})
        else:
            try:
                report = json.loads(reports[-1].read_text(encoding="utf-8"))
                raw["parsed"] = {"files_scanned": report.get("files_scanned"),
                                 "observations": report.get("observations"),
                                 "pattern_set_digest": report.get("pattern_set_digest"),
                                 "manifest_digest": report.get("manifest_digest")}
            except (OSError, ValueError) as exc:
                raw["parse_error"] = f"scanner report unreadable: {exc}"
                drift.append({"kind": "MALFORMED_OUTPUT",
                              "detail": f"scanner report unreadable: {exc}"})
    if report is None or drift:
        return None, steps, drift

    observations = report.get("observations")
    if not isinstance(observations, list) or not isinstance(report.get("files_scanned"), int):
        drift.append({"kind": "MALFORMED_OUTPUT",
                      "detail": "scanner report lacks observations/files_scanned"})
        return None, steps, drift
    findings = _derive_findings(observations)
    findings_path = Path(workdir) / "derived-findings.json"
    findings_path.write_text(json.dumps({"findings": findings}, indent=2),
                             encoding="utf-8")

    raw_h = _run_step("health",
                      [sys.executable, candidate_paths["health"], str(findings_path)],
                      workdir, timeout)
    steps.append(raw_h)
    if raw_h["timed_out"]:
        drift.append({"kind": "TIMEOUT", "detail": "health step timed out"})
    elif raw_h["exit_code"] != 0:
        drift.append({"kind": "EXECUTION_FAILURE",
                      "detail": f"health exited {raw_h['exit_code']}: {raw_h['stderr'][:300]}"})
    else:
        _parse_json_stdout(raw_h)
        if raw_h["parse_error"] or not isinstance(raw_h["parsed"], dict) \
                or "score" not in (raw_h["parsed"] or {}):
            drift.append({"kind": "MALFORMED_OUTPUT",
                          "detail": "health output lacks a numeric score"})
            return None, steps, drift
    if drift:
        return None, steps, drift

    # No exception is ever passed: the benchmark must exercise the real
    # blocker path. A bypass-dependent READY is not a successful benchmark.
    raw_v = _run_step("verdict",
                      [sys.executable, candidate_paths["verdict"], str(findings_path),
                       "--proposed", "READY TO SHIP",
                       "--profile", config.get("verdict_profile", "API")],
                      workdir, timeout)
    steps.append(raw_v)
    if raw_v["timed_out"]:
        drift.append({"kind": "TIMEOUT", "detail": "verdict step timed out"})
        return None, steps, drift
    _parse_json_stdout(raw_v)
    if raw_v["parse_error"] or not isinstance(raw_v["parsed"], dict) \
            or "verdict" not in (raw_v["parsed"] or {}):
        if raw_v["exit_code"] not in (0, 1, 2, 3):
            drift.append({"kind": "EXECUTION_FAILURE",
                          "detail": f"verdict exited {raw_v['exit_code']}"})
        else:
            drift.append({"kind": "MALFORMED_OUTPUT",
                          "detail": "verdict output is not a verdict JSON object"})
        return None, steps, drift

    health = raw_h["parsed"]
    verdict = raw_v["parsed"]
    # The scanner's own manifest_digest binds the absolute target path, so
    # it is not portable across fixture locations/machines. Normalization
    # pins a digest over the relative per-file manifest entries only; the
    # raw manifest_digest stays in the retained raw report evidence.
    manifest_files = ((report.get("manifest") or {}).get("files")) or []
    manifest_files_digest = hashlib.sha256(json.dumps(
        manifest_files, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    normalized = {
        "scanner": {
            "files_scanned": report.get("files_scanned"),
            "observations": sorted(
                [{"pattern": o.get("pattern"), "path": o.get("path"),
                  "line": o.get("line"), "line_hash": o.get("line_sha256")}
                 for o in observations if isinstance(o, dict)],
                key=lambda o: (o["path"] or "", o["line"] or 0, o["pattern"] or "")),
            "pattern_set_digest": report.get("pattern_set_digest"),
            "manifest_files_digest": manifest_files_digest,
        },
        "health": {
            "score": health.get("score"),
            "grade": health.get("grade"),
            "classification": health.get("classification"),
            "deduction_finding_ids": sorted(
                d.get("finding") for d in health.get("deductions", [])
                if isinstance(d, dict) and d.get("finding")),
        },
        "verdict": {
            "exit_code": raw_v["exit_code"],
            "verdict": verdict.get("verdict"),
            "security_state": verdict.get("security_state"),
            "critical_security_blockers": verdict.get("critical_security_blockers") or [],
        },
    }
    return normalized, steps, drift


def run_pipeline(benchmarks_dir, fixture_dir=None, expected_path=None,
                 candidate_overrides=None, timeout=None, repeat=None):
    """Execute the tiny-app pipeline; return the full report dict.

    Fail-closed: fixture drift, version mismatch, missing/invalid expected
    evidence, execution failure/timeout/malformed output, normalized
    mismatch, or repeat nondeterminism each produce a named drift kind and
    ``status: FAIL``. The expected artifact is never modified.
    """
    benchmarks_dir = Path(benchmarks_dir)
    fixture_dir = Path(fixture_dir) if fixture_dir else benchmarks_dir / "tiny-app"
    expected_path = Path(expected_path) if expected_path else fixture_dir / "expected.json"
    repo_root = _repo_root(benchmarks_dir)
    drift = []

    report = {
        "benchmark": "tiny-app",
        "mode": "pipeline",
        "status": "FAIL",
        "drift": drift,
        "runs": [],
        "normalized": None,
        "comparison": None,
        "candidate": None,
        "fixture": None,
        "environment": {"python": sys.version.split()[0],
                        "executable": sys.executable,
                        "platform": sys.platform},
    }

    fixture_file = fixture_dir / "fixture.json"
    if not fixture_file.is_file():
        drift.append({"kind": "MISSING_EVIDENCE",
                      "detail": f"fixture.json not found in {fixture_dir}"})
        return report
    try:
        fixture = json.loads(fixture_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        drift.append({"kind": "INVALID_EVIDENCE",
                      "detail": f"fixture.json unreadable: {exc}"})
        return report
    config = fixture.get("pipeline_config") or {}
    timeout = int(timeout or config.get("timeout_seconds") or 30)
    repeat = int(repeat or config.get("repeat") or 1)
    report["fixture"] = {"fixture_id": fixture.get("fixture_id"),
                         "version": fixture.get("version"),
                         "source_files": fixture.get("source_files")}

    # Fixture integrity: every manifest file present with matching digest,
    # and no extra source files (manifest drift in either direction fails).
    manifest = fixture.get("source_files") or {}
    actual_files = {}
    source_dir = fixture_dir / "source"
    if source_dir.is_dir():
        for p in sorted(source_dir.rglob("*")):
            if p.is_file():
                actual_files[str(p.relative_to(fixture_dir))] = _sha256_file(p)
    for rel, digest in sorted(manifest.items()):
        if rel not in actual_files:
            drift.append({"kind": "FIXTURE_DRIFT",
                          "detail": f"manifest file missing: {rel}"})
        elif actual_files[rel] != digest:
            drift.append({"kind": "FIXTURE_DRIFT",
                          "detail": f"manifest digest mismatch: {rel}"})
    for rel in sorted(set(actual_files) - set(manifest)):
        drift.append({"kind": "FIXTURE_DRIFT",
                      "detail": f"unmanifested source file: {rel}"})
    if drift:
        return report

    # Expected evidence: present, parseable, version-compatible.
    expected_doc = None
    if not expected_path.is_file():
        drift.append({"kind": "MISSING_EVIDENCE",
                      "detail": f"expected artifact not found: {expected_path}"})
        return report
    try:
        expected_doc = json.loads(expected_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        drift.append({"kind": "INVALID_EVIDENCE",
                      "detail": f"expected artifact unreadable: {exc}"})
        return report
    if expected_doc.get("fixture_version") != fixture.get("version"):
        drift.append({"kind": "FIXTURE_VERSION_MISMATCH",
                      "detail": f"expected fixture_version "
                                f"{expected_doc.get('fixture_version')!r} != fixture "
                                f"version {fixture.get('version')!r}"})
        return report
    expected = expected_doc.get("expected")
    if not isinstance(expected, dict):
        drift.append({"kind": "INVALID_EVIDENCE",
                      "detail": "expected artifact lacks an 'expected' object"})
        return report
    report["expected"] = expected

    # Candidate identity: default repo scripts, or explicit overrides
    # (overrides exist so tests can prove defective/changed candidates fail).
    role_paths = {}
    for role, rel in (fixture.get("candidate_roles") or {}).items():
        role_paths[role] = Path(candidate_overrides[role]) \
            if candidate_overrides and role in candidate_overrides \
            else repo_root / rel
    missing_roles = [r for r in ("scanner", "health", "verdict")
                     if r not in role_paths or not Path(role_paths[r]).is_file()]
    if missing_roles:
        drift.append({"kind": "INVALID_EVIDENCE",
                      "detail": f"candidate script missing for roles: {missing_roles}"})
        return report
    candidate = _candidate_identity(role_paths)
    report["candidate"] = {
        "roles": candidate,
        "source_revision": _source_revision(repo_root),
        "timeout_seconds": timeout,
        "repeat": repeat,
    }

    normalized_runs = []
    with tempfile.TemporaryDirectory(prefix="tiny_app_pipeline_") as td:
        for i in range(repeat):
            workdir = Path(td) / f"run{i}"
            workdir.mkdir(parents=True, exist_ok=True)
            normalized, steps, step_drift = _execute_once(
                fixture_dir, role_paths, config, timeout, workdir)
            report["runs"].append({
                "run": i,
                "steps": steps,
                "normalized": normalized,
                "drift": step_drift,
            })
            drift.extend(step_drift)
            if normalized is not None:
                normalized_runs.append(normalized)
    if drift:
        return report
    if not normalized_runs:
        drift.append({"kind": "MISSING_EVIDENCE",
                      "detail": "no execution produced a normalized result"})
        return report
    if any(n != normalized_runs[0] for n in normalized_runs[1:]):
        drift.append({"kind": "DETERMINISM_VIOLATION",
                      "detail": "repeated executions produced different normalized results"})
        return report

    normalized = normalized_runs[0]
    report["normalized"] = normalized
    comparison = {}
    pinned_candidate = expected_doc.get("candidate_sha256") or {}
    candidate_changed = any(
        pinned_candidate.get(role) != identity.get("sha256")
        for role, identity in candidate.items())
    mismatch_kind = {"scanner": "STALE_EXPECTED", "health": "SCORE_MISMATCH",
                     "verdict": "VERDICT_MISMATCH"}
    for section in ("scanner", "health", "verdict"):
        exp = expected.get(section)
        obs = normalized.get(section)
        comparison[section] = {"match": exp == obs, "expected": exp, "observed": obs}
        if exp != obs:
            kind = mismatch_kind[section]
            if section == "scanner" and candidate_changed and \
                    pinned_candidate.get("scanner") != candidate["scanner"]["sha256"]:
                kind = "STALE_EXPECTED"
            drift.append({"kind": kind,
                          "detail": f"{section} normalized result differs from expected"
                                    + (" (candidate digest also changed from the "
                                       "blessed candidate; expected may be stale)"
                                       if candidate_changed else "")})
    report["comparison"] = comparison
    report["candidate_changed_from_blessed"] = candidate_changed
    if not drift:
        report["status"] = "PASS"
    return report


def main(argv=None):
    """Main entry point.

    This is a CI/development validator, not a runtime skill artifact writer.
    Local runs default to benchmarks/validation-results.json; CI passes
    --output with a controlled runner-workspace path so the tracked result
    file is not overwritten.
    """
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default=None,
        help="where to write validation results (default: benchmarks/validation-results.json)",
    )
    parser.add_argument("--pipeline", action="store_true",
                        help="execute the tiny-app benchmark pipeline (actual candidate execution)")
    parser.add_argument("--fixture-dir", default=None,
                        help="pipeline fixture directory (default: benchmarks/tiny-app)")
    parser.add_argument("--expected", default=None,
                        help="expected artifact path (default: <fixture-dir>/expected.json)")
    parser.add_argument("--scanner", default=None, help="candidate scanner script override")
    parser.add_argument("--health", default=None, help="candidate health scorer override")
    parser.add_argument("--verdict", default=None, help="candidate verdict script override")
    parser.add_argument("--timeout", type=int, default=None,
                        help="per-step timeout seconds (default: fixture config)")
    parser.add_argument("--repeat", type=int, default=None,
                        help="repeat executions for determinism proof (default: fixture config)")
    args = parser.parse_args(argv)

    benchmarks_dir = os.path.join(os.path.dirname(__file__), "..")

    if args.pipeline:
        overrides = {role: path for role, path in
                     (("scanner", args.scanner), ("health", args.health),
                      ("verdict", args.verdict)) if path}
        report = run_pipeline(benchmarks_dir, fixture_dir=args.fixture_dir,
                              expected_path=args.expected,
                              candidate_overrides=overrides or None,
                              timeout=args.timeout, repeat=args.repeat)
        print("Running tiny-app executable pipeline...")
        print(f"Candidate: { {r: i['sha256'][:12] if i['sha256'] else None for r, i in (report.get('candidate') or {}).get('roles', {}).items()} }")
        print(f"Normalized: {json.dumps(report.get('normalized'), sort_keys=True)}")
        for d in report["drift"]:
            print(f"DRIFT [{d['kind']}] {d['detail']}")
        print(f"Overall Status: {report['status']}")
        output_path = args.output or os.path.join(benchmarks_dir, "validation-results.json")
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nResults saved to: {output_path}")
        sys.exit(0 if report["status"] == "PASS" else 1)

    validator = RegressionValidator(benchmarks_dir)
    result = validator.run_validation()

    # Save results
    output_path = args.output or os.path.join(benchmarks_dir, "validation-results.json")
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\nResults saved to: {output_path}")

    # Exit with appropriate code
    sys.exit(0 if result["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
