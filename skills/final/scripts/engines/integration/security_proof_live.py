#!/usr/bin/env python3
"""Protected-installation integration test for the security proof engine.

This is NOT a deterministic unit test. It requires a real Class 1 protected
installation and is therefore run only in a qualified environment.

Statuses (printed as JSON, and reflected in the exit code):
  PASS                            0
  FAIL                            1
  SKIPPED_ENVIRONMENT_NOT_QUALIFIED 2

A skip is never reported as a pass.
"""
import json
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import security_proof as sp  # noqa: E402


def main():
    root = sp.DEFAULT_PROTECTED_ROOT
    trust, reasons, _metadata = sp.classify_installation(root)
    if trust != "protected":
        print(json.dumps({"status": "SKIPPED_ENVIRONMENT_NOT_QUALIFIED",
                          "protected_root": str(root),
                          "reasons": reasons}, indent=2))
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="security_proof_live_"))
    try:
        repo = tmp / "repo"
        repo.mkdir()
        (repo / "app.py").write_text('KEY = "AKIA' + "Z" * 16 + '"\n', encoding="utf-8")
        result = sp.run_scan(repo, tmp / "out")  # real protected root, no injection
        problems = []
        if not (result["proof_path"] and result["valid"]):
            problems.append(f"proof invalid: {result}")
        if result["trust_class"] != "protected":
            problems.append(f"expected Class 1, got {result['trust_class']}")
        proof = {}
        if result["proof_path"]:
            proof = json.loads(Path(result["proof_path"]).read_text(encoding="utf-8"))
            scanner = str(proof.get("scanner", {}).get("path", ""))
            if not scanner.startswith(str(root)):
                problems.append(f"scanner not resolved from the protected root: {scanner}")
        # The caller of this test lives in the repository, outside the protected
        # root, so it must not inherit Class 1 trust.
        if result["trusted"] is not False:
            problems.append("repo-resident caller must not be trusted")
        if "verifier component outside protected root" not in " ".join(result["reasons"]):
            problems.append(f"missing outside-root reason: {result['reasons']}")
        if result["proof_path"]:
            ver = sp.verify_bundle(result["proof_path"], target=repo)
            if not ver["valid"]:
                problems.append(f"bundle does not verify: {ver}")
        if problems:
            print(json.dumps({"status": "FAIL", "problems": problems,
                              "trust_class": result["trust_class"],
                              "reasons": result["reasons"]}, indent=2))
            return 1
        print(json.dumps({"status": "PASS", "protected_root": str(root),
                          "trust_class": result["trust_class"],
                          "trusted": result["trusted"],
                          "scanner": str(proof.get("scanner", {}).get("path"))}, indent=2))
        return 0
    finally:
        try:
            shutil.rmtree(tmp)
        except OSError as exc:
            print(f"warning: cleanup failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
