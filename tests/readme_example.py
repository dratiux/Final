#!/usr/bin/env python3
"""Run the README §10.6 example block exactly as written (network test).

Extracts the first bash block after the "A real example" heading, runs it
twice in a row (a fresh mktemp directory each time, so the second paste
must also succeed), and asserts the documented output: COMPLETE verdict,
one High WU08-SEC-001 finding on app.py:3, validate valid, replay match
reproducing the printed digest. The Final clone URL is swapped for this
checkout so CI exercises the PR's engine, not whatever is on main; every
other command runs verbatim against the public scratch repo
(dratiux/final-review-scratch), so this test needs network access.

Usage:
    python3 tests/readme_example.py --self-test
Exit codes: 0 ok, 1 documented output drifted, 2 usage/input error.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parent.parent
README = REPO_ROOT / "README.md"
FINAL_URL = "https://github.com/dratiux/Final.git"


def extract_example():
    text = README.read_text(encoding="utf-8")
    heading = text.find("## 10.6 A real example")
    if heading < 0:
        raise AssertionError("README example heading not found")
    section = text[heading:]
    match = re.search(r"```bash\n(.*?)```", section, re.DOTALL)
    if not match:
        raise AssertionError("README example bash block not found")
    block = match.group(1)
    # No hardcoded review digest may creep back in: it binds the Python
    # parser version, so a fixed sha256:...64hex cannot reproduce.
    if re.search(r"sha256:[0-9a-f]{64}", section):
        raise AssertionError(
            "README example documents a hardcoded sha256 digest; "
            "document the printed digest + replay instead")
    for needle in ('"completeness": "complete"', "COMPLETE",
                   "[High] WU08-SEC-001", "app.py:3", "eval(user_input)",
                   '"valid": true', '"match": true'):
        if needle not in section:
            raise AssertionError(f"README example does not document: {needle}")
    return block


def _bash():
    found = shutil.which("bash")
    if found:
        return found
    candidate = Path(r"C:\Program Files\Git\bin\bash.exe")
    if candidate.is_file():
        return str(candidate)
    raise AssertionError("bash not found; the README example needs bash")


def _run_block(block, cwd):
    # Swap only the Final clone source for this checkout (PR code); the
    # scratch clone and every other command run exactly as written.
    local_block = block.replace(FINAL_URL,
                                 str(REPO_ROOT).replace("\\", "/"))
    assert local_block != block, "Final clone URL not found in example block"
    proc = subprocess.run([_bash(), "-c", local_block], cwd=str(cwd),
                          capture_output=True, text=True, timeout=600)
    return proc


def self_test():
    block = extract_example()
    outputs = []
    for attempt in (1, 2):
        with tempfile.TemporaryDirectory(prefix="readme_example_") as tmp:
            proc = _run_block(block, Path(tmp))
            out = proc.stdout + proc.stderr
            assert proc.returncode == 0, \
                f"run {attempt}: example block exited {proc.returncode}\n{out[-3000:]}"
            assert '"completeness": "complete"' in out, out[-2000:]
            assert '"review": "COMPLETE"' in out, out[-2000:]
            assert '"findings": 1' in out, out[-2000:]
            assert '"clean": false' in out, out[-2000:]
            assert '"valid": true' in out, out[-2000:]
            assert '"match": true' in out, out[-2000:]
            # The finding the README documents.
            assert "WU08-SEC-001" in out, out[-2000:]
            assert "app.py" in out and "eval(user_input)" in out, out[-2000:]
            # Reproducibility: replay reproduces the printed digest.
            original = re.search(r'"original": "(sha256:[0-9a-f]{64})"', out)
            replayed = re.search(r'"replayed": "(sha256:[0-9a-f]{64})"', out)
            assert original and replayed, out[-2000:]
            assert original.group(1) == replayed.group(1), \
                (original.group(1), replayed.group(1))
            outputs.append(original.group(1))
            print(f"readme_example run {attempt} OK "
                  f"(digest {original.group(1)})")
    assert outputs[0] == outputs[1], \
        f"digest drifted between runs: {outputs}"
    print("readme_example self-test OK (network: example block run twice "
          "verbatim, documented COMPLETE/High finding/validate/replay, "
          "digest reproduced, no hardcoded digest)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: readme_example.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
