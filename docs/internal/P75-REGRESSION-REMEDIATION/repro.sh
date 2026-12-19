#!/usr/bin/env bash
# P75 reproduction harness. Usage: repro.sh <label> <output-dir>
# Runs the eight original reproductions against whatever checkout is at REPO.
set -u
LABEL="${1:?label}"
OUT="${2:?output dir}"
REPO="${P75_REPO:-/mnt/nubiria/Projects/Final/08_Code}"
PY=python3
mkdir -p "$OUT"
cd "$REPO" || exit 99
WORK="$OUT/work"
rm -rf "$WORK"; mkdir -p "$WORK"

record() { # record <id> <command...>
  local id="$1"; shift
  local dir="$OUT/$id"; mkdir -p "$dir"
  printf '%s\n' "$*" > "$dir/command.txt"
  { "$@" > "$dir/stdout.txt" 2> "$dir/stderr.txt"; echo $? > "$dir/exit_code.txt"; } 
}

# Shared finding fixture (schema-valid).
$PY - "$WORK" <<'PY'
import json, sys
from pathlib import Path
w = Path(sys.argv[1])
def finding(status):
    return {"id":"FC-SEC-001","classification":"Security Vulnerability",
            "severity":"Critical","status":status,"category":"Security",
            "evidence":"AWS access key id observed in source (redacted)",
            "affected_files":["config.py:1"],"impact":"credential exposure",
            "root_cause":"hardcoded credential","preventive_recommendation":"use env/secret manager",
            "recommended_fix":"remove and rotate","verification_method":"rescan",
            "confidence":"High"}
(w/"d1-needs-verification.json").write_text(json.dumps({"findings":[finding("Needs Verification")]},indent=2))
(w/"d1-confirmed.json").write_text(json.dumps({"findings":[finding("Confirmed")]},indent=2))
(w/"d1-empty.json").write_text(json.dumps({"findings":[]},indent=2))
(w/"d1-attest.json").write_text(json.dumps({"gates_executed":["architecture"],
    "security_exception":"known issue, accepted for now"},indent=2))
# A repo containing a leaked AWS-shaped credential (synthetic, not real).
r = w/"d2-repo"; r.mkdir()
(r/"config.py").write_text('AWS_ACCESS_KEY_ID = "AKIA' + 'Z'*16 + '"\n')
# D6 fixture: SECRET_KEY assignment with a harmless synthetic value.
s = w/"d6-repo"; s.mkdir()
(s/"settings.py").write_text('SECRET_KEY = "p75-synthetic-not-a-real-secret"\nDEBUG = True\n')
PY

# ---- D1: profile + free-text exception bypass -------------------------------
record d1-needs-verification-cli $PY skills/final/scripts/engines/verdict.py "$WORK/d1-needs-verification.json" --proposed "READY TO SHIP" --profile CLI --gate-attestation "$WORK/d1-attest.json"
record d1-confirmed-cli $PY skills/final/scripts/engines/verdict.py "$WORK/d1-confirmed.json" --proposed "READY TO SHIP" --profile CLI --gate-attestation "$WORK/d1-attest.json"
mkdir -p "$OUT/d1-all-profiles"
for p in "Default Certification" "Brand Website" "Portfolio" "SaaS" "Enterprise" "API" "Browser Extension" "Library" "CLI" "Open Source" "Internal Tool" "Experimental"; do
  slug=$(echo "$p" | tr ' ' '-')
  $PY skills/final/scripts/engines/verdict.py "$WORK/d1-needs-verification.json" --proposed "READY TO SHIP" --profile "$p" --gate-attestation "$WORK/d1-attest.json" > "$OUT/d1-all-profiles/$slug.stdout" 2> "$OUT/d1-all-profiles/$slug.stderr"
  echo "$?" > "$OUT/d1-all-profiles/$slug.exit"
done
# Profile is a free model/CLI input: no repository evidence is consulted.
record d1-profile-flag-only grep -n "profile=opt(\"--profile\")\|--profile" skills/final/scripts/engines/verdict.py

# ---- D2: scanner observations never reach the verdict ----------------------
record d2-verdict-with-target-and-exception $PY skills/final/scripts/engines/verdict.py "$WORK/d1-empty.json" --proposed "READY TO SHIP" --profile Library --security-exception "one-line free text" --target "$WORK/d2-repo"
record d2-verdict-with-target-no-exception $PY skills/final/scripts/engines/verdict.py "$WORK/d1-empty.json" --proposed "READY TO SHIP" --profile API --target "$WORK/d2-repo" --security-out-dir "$WORK/d2-out"
record d2-existing-selftest-asserts-bypass grep -n "BYPASSED" skills/final/scripts/engines/verdict.py

# ---- D3: honest scan path blocked on an ordinary machine -------------------
record d3-scan $PY skills/final/scripts/engines/security_proof.py scan --target "$WORK/d2-repo" --out-dir "$WORK/d3-out"
record d3-verdict-target $PY skills/final/scripts/engines/verdict.py "$WORK/d1-empty.json" --proposed "READY TO SHIP" --profile API --target "$WORK/d2-repo" --security-out-dir "$WORK/d3-out2"
record d3-verdict-exception $PY skills/final/scripts/engines/verdict.py "$WORK/d1-empty.json" --proposed "READY TO SHIP" --profile Library --security-exception "one-line free text" --target "$WORK/d2-repo"
record d3-protected-root-state ls -la /usr/local/lib/final-trusted

# ---- D4: gate evaluator disconnected ---------------------------------------
record d4-verdict-imports grep -n "gate_evaluator" skills/final/scripts/engines/verdict.py
mkdir -p "$OUT/d4-verdict-zero-tests-no-docs"
$PY - "$WORK" > "$OUT/d4-verdict-zero-tests-no-docs/stdout.txt" 2> "$OUT/d4-verdict-zero-tests-no-docs/stderr.txt" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, "skills/final/scripts/engines")
import verdict
proof = {"valid": True, "trusted": True, "trust_class": "protected",
         "reasons": [], "run_id": "repro", "manifest_digest": "0"*64}
r = verdict.compute_verdict([], proposed="READY TO SHIP", profile="API",
                            security_proof_result=proof)
print(json.dumps(r, indent=2))
PY
echo $? > "$OUT/d4-verdict-zero-tests-no-docs/exit_code.txt"; printf '%s\n' "compute_verdict([], READY, API, trusted stub)" > "$OUT/d4-verdict-zero-tests-no-docs/command.txt"
record d4-shadow-evaluator $PY skills/final/scripts/engines/gate_evaluator.py "$WORK/d1-empty.json" --profile API
record d4-criteria-authority grep -n '"shadow_only"\|"authority"' skills/final/scripts/engines/rules/gate-criteria.json

# ---- D5: installer symlink corruption from inside the repo -----------------
mkdir -p "$WORK/d5"; git archive HEAD | tar -x -C "$WORK/d5"
record d5-install-dry-run $PY "$WORK/d5/scripts/install-hosts.py" --host opencode --host claude-code --host gemini --target "$WORK/d5" --apply
record d5-verify $PY "$WORK/d5/scripts/install-hosts.py" --target "$WORK/d5" --verify
for f in .opencode/skills/final .claude/skills/final .gemini/skills/final; do
  mkdir -p "$OUT/d5-links"
  { echo "path: $f"; echo "readlink: $(readlink "$WORK/d5/$f" 2>&1)"; echo "resolves: $([ -e "$WORK/d5/$f" ] && echo yes || echo no)"; } > "$OUT/d5-links/$(echo "$f" | tr '/' '_').txt"
done

# ---- D6: SECRET_KEY not detected -------------------------------------------
record d6-scan-secret-key $PY skills/final/scripts/engines/final_security.py --target "$WORK/d6-repo" --out-dir "$WORK/d6-out"
record d6-scan-tiny-app $PY skills/final/scripts/engines/final_security.py --target benchmarks/tiny-app/source --out-dir "$WORK/d6-out2"
record d6-pattern-inventory grep -n 'PATTERNS = \|("' skills/final/scripts/engines/final_security.py
record d6-tiny-app-expected-observations grep -n '"observations"' benchmarks/tiny-app/expected.json

# ---- D7: executable benchmark encodes a bypass -----------------------------
record d7-pipeline $PY benchmarks/scripts/validate-regression.py --pipeline --output "$WORK/d7-pipeline.json"
mkdir -p "$OUT/d7-pipeline-summary"
$PY - "$WORK/d7-pipeline.json" > "$OUT/d7-pipeline-summary/stdout.txt" 2>&1 <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
print(json.dumps({"status": d["status"],
                  "verdict": (d.get("normalized") or {}).get("verdict"),
                  "health": (d.get("normalized") or {}).get("health"),
                  "drift": d["drift"]}, indent=2))
PY
printf '%s\n' "python3 benchmarks/scripts/validate-regression.py --pipeline" > "$OUT/d7-pipeline-summary/command.txt"
record d7-fixture-config grep -n 'verdict_profile\|verdict_exception' benchmarks/tiny-app/fixture.json
record d7-expected-golden grep -n 'security_state\|READY TO SHIP\|"score"\|"grade"' benchmarks/tiny-app/expected.json

# ---- D8: stale artifacts + approval authentication -------------------------
mkdir -p "$OUT/d8-stale-inventory" "$OUT/d8-forged-authentication"
$PY - "$REPO" > "$OUT/d8-stale-inventory/stdout.txt" 2>&1 <<'PY'
import json, sys
from pathlib import Path
repo = Path(sys.argv[1])
dash = json.loads((repo/"benchmarks/regression-dashboard.json").read_text())
val = json.loads((repo/"benchmarks/validation-results.json").read_text())
print("dashboard entries and executable code present:")
for name, rec in sorted(dash["benchmarks"].items()):
    bdir = repo/"benchmarks/benchmarks"/name
    code = [str(p.relative_to(bdir)) for p in bdir.rglob("*")
            if p.is_file() and p.suffix in (".py",".js",".ts",".tsx",".jsx",".rs",".go")] if bdir.is_dir() else []
    print(f"  {name}: code_files={len(code)} verdict={rec.get('currentVerdict')} health={rec.get('currentHealthScore')}")
print("validation-results entries:", [(r['benchmark'], r['status'], r.get('execution_status')) for r in val['benchmarks']['results']])
print("validation summary:", {k:v for k,v in val['benchmarks'].items() if k!='results'})
print("dashboard summary:", dash["summary"])
PY
printf '%s\n' "inspect benchmarks/regression-dashboard.json + benchmarks/validation-results.json against benchmark dirs" > "$OUT/d8-stale-inventory/command.txt"
record d8-validator-default $PY benchmarks/scripts/validate-regression.py --output "$WORK/d8-validation.json"
$PY - > "$OUT/d8-forged-authentication/stdout.txt" 2> "$OUT/d8-forged-authentication/stderr.txt" <<'PY'
import json, sys
sys.path.insert(0, "skills/final/scripts")
import governance
ap = governance.build_approval(
    "APR-P75-FORGED", "A1", "final.verification",
    [{"path": "release.json", "sha256": "a"*64}], "owner", requested_by="run:agent")
ap["authentication"] = {"authenticated": True, "mechanism": "made-up",
                        "os_user": "intruder", "authenticated_at": "not-a-timestamp"}
errs = governance.validate_approval(ap)
print(json.dumps({"authentication": ap["authentication"],
                  "validate_approval_errors": errs}, indent=2))
print("ACCEPTED" if not errs else "REJECTED")
PY
echo $? > "$OUT/d8-forged-authentication/exit_code.txt"
printf '%s\n' "governance.validate_approval(approval with forged authentication block)" > "$OUT/d8-forged-authentication/command.txt"
record d8-governance-auth-validation grep -n "authentication" skills/final/scripts/governance.py
record d8-owner-approval-doc grep -n "Authentication prerequisites\|authenticated_at\|local-interactive-tty" skills/final/scripts/owner_approval.py

echo "done: $OUT"
