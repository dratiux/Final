#!/usr/bin/env python3
"""WU-08 deterministic diff-aware review tests.

Real temporary Git repositories, real ast parsing and the real CLI entry point.

Usage:
    python3 test_code_review.py --self-test
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = HERE.parent
sys.path.insert(0, str(ENGINES))
sys.dont_write_bytecode = True

import code_review as cr  # noqa: E402
import semantic_map  # noqa: E402

CLI = ENGINES / "code_review.py"


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _repo(tmp, files):
    repo = tmp / ("repo-" + str(len(list(tmp.iterdir()))))
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "T")
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    base = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          check=True, capture_output=True, text=True).stdout.strip()
    return repo, base


def _write(repo, rel, text):
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")


RULE_FIXTURES = {
    "WU08-SEC-001": ('def ok():\n    return 1\n',
                     'def bad():\n    return eval("1")\n'),
    "WU08-SEC-002": ('def ok():\n    return 1\n',
                     'import pickle\n\ndef bad(data):\n    return pickle.loads(data)\n'),
    "WU08-SEC-003": ('def ok():\n    return 1\n',
                     'import subprocess\n\ndef bad(cmd):\n    return subprocess.run(cmd, shell=True)\n'),
    "WU08-SEC-004": ('def ok():\n    return 1\n',
                     'import os\n\ndef bad(cmd):\n    return os.system(cmd)\n'),
    "WU08-SEC-005": ('API_TOKEN = "short"\n',
                     'API_TOKEN = "supersecretvalue"\n'),
    "WU08-ERR-001": ('def ok():\n    return 1\n',
                     'def bad():\n    try:\n        return 1\n    except Exception:\n        pass\n'),
    "WU08-ERR-002": ('def ok():\n    return 1\n',
                     'def bad():\n    try:\n        return 1\n    except:\n        return 2\n'),
    "WU08-COR-001": ('def ok():\n    return 1\n',
                     'def bad():\n    return 1\n    value = 2\n'),
}


def _rule_cases(tmp):
    for rule_id, (base_text, target_text) in RULE_FIXTURES.items():
        repo, base = _repo(tmp, {"app.py": base_text})
        _write(repo, "app.py", target_text)
        artifact = cr.review(repo, base, working_tree=True, semantic_map_path=None)
        ids = {f["rule_id"] for f in artifact["findings"]}
        assert rule_id in ids, (rule_id, ids)
        # Negative fixture: rule-shaped content on unchanged lines is not
        # re-reported when an unrelated line changes.
        repo2, base2 = _repo(tmp, {"app.py": target_text})
        _write(repo2, "app.py", target_text + "\n# unrelated change\n")
        clean = cr.review(repo2, base2, working_tree=True)
        assert rule_id not in {f["rule_id"] for f in clean["findings"]}, rule_id


def _impact_rule_case(tmp):
    repo, base = _repo(tmp, {"app.py": "def helper():\n    return 1\n",
                            "caller.py": "from app import helper\n\ndef use():\n    return helper()\n"})
    _write(repo, "app.py", "def other():\n    return 2\n")
    artifact = cr.review(repo, base, working_tree=True)
    impact = [f for f in artifact["findings"] if f["rule_id"] == "WU08-CON-001"]
    assert impact, artifact["findings"]
    assert impact[0]["impact_finding"] is True
    assert impact[0]["changed_line_overlap"] is False
    assert impact[0]["confidence"] in ("Moderate", "Weak")


def _change_modes(tmp):
    repo, base = _repo(tmp, {"old.py": "def old():\n    return 1\n",
                            "keep.py": "def keep():\n    return 2\n"})
    # Working-tree mode sees staged and unstaged changes plus untracked files.
    _write(repo, "keep.py", "def keep():\n    return 3\n")
    _write(repo, "new.py", "def new():\n    return 4\n")
    artifact = cr.review(repo, base, working_tree=True)
    paths = {f["new_path"] for f in artifact["change_set"]["files"]}
    assert {"keep.py", "new.py"} <= paths, paths
    # Committed target mode.
    _git(repo, "add", "-A"); _git(repo, "commit", "-qm", "change")
    target = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                            check=True, capture_output=True, text=True).stdout.strip()
    committed = cr.review(repo, base, target=target)
    assert committed["target"]["mode"] == "commit"
    assert committed["change_set"]["files"]
    # Merge-base mode.
    merged = cr.review(repo, base, target=target, merge_base=True)
    assert merged["base"]["mode"] == "merge-base-target"
    # Deletion and rename.
    _git(repo, "mv", "old.py", "renamed.py")
    _git(repo, "commit", "-qm", "rename")
    rename_target = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                   check=True, capture_output=True, text=True).stdout.strip()
    renamed = cr.review(repo, target, target=rename_target)
    assert any(f["change_type"] == "renamed" for f in renamed["change_set"]["files"]), \
        renamed["change_set"]["files"]
    _git(repo, "rm", "-q", "keep.py"); _git(repo, "commit", "-qm", "delete")
    deleted_target = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                    check=True, capture_output=True, text=True).stdout.strip()
    deleted = cr.review(repo, rename_target, target=deleted_target)
    assert any(f["change_type"] == "deleted" for f in deleted["change_set"]["files"])
    # Binary, unsupported source and empty diff.
    repo2, base2 = _repo(tmp, {"image.png": b"\x89PNG\r\n\x1a\n",
                              "script.js": "export const x = 1;\n"})
    _write(repo2, "script.js", "export const x = 2;\n")
    _write(repo2, "image.png", b"\x89PNG\r\n\x1a\nchanged")
    binary = cr.review(repo2, base2, working_tree=True)
    statuses = {f["new_path"]: f for f in binary["change_set"]["files"]}
    assert statuses.get("script.js")["change_type"] == "modified"
    assert statuses.get("image.png")["binary"] is True
    assert binary["completeness"]["status"] == "partial", binary["completeness"]
    empty = cr.review(repo2, base2, target=base2)
    assert empty["change_set"]["files"] == []
    assert empty["findings"] == []


def _semantic_cases(tmp):
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    initial_map = semantic_map.analyze(repo)
    map_path = tmp / "stale-map.json"
    map_path.write_text(json.dumps(initial_map), encoding="utf-8")
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    stale = cr.review(repo, base, working_tree=True, semantic_map_path=map_path)
    assert stale["semantic_map"]["usable"] is False, stale["semantic_map"]
    replayed = cr.replay_review(stale, repo)
    assert replayed["match"], replayed
    assert stale["semantic_map"]["reasons"], stale["semantic_map"]
    assert stale["completeness"]["status"] == "partial"
    # Wrong repository map.
    other, _ = _repo(tmp, {"other.py": "def other():\n    return 1\n"})
    wrong_path = tmp / "wrong-map.json"
    wrong_path.write_text(json.dumps(semantic_map.analyze(other)), encoding="utf-8")
    wrong = cr.review(repo, base, working_tree=True, semantic_map_path=wrong_path)
    assert wrong["semantic_map"]["usable"] is False
    # Parser/analyzer/config mutation is rejected by map validation.
    tampered = copy.deepcopy(initial_map)
    tampered["analyzer"]["parsers"][0]["version"] = "0.0"
    tampered["digest"] = semantic_map.map_digest(tampered)
    tampered_path = tmp / "tampered-map.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    bad_parser = cr.review(repo, base, working_tree=True,
                           semantic_map_path=tampered_path)
    assert bad_parser["semantic_map"]["usable"] is False
    assert any("parser version" in r for r in bad_parser["semantic_map"]["reasons"])


def _base_parse_case(tmp):
    repo, base = _repo(tmp, {"app.py": "def broken(:\n"})
    _write(repo, "app.py", "def fixed():\n    return eval('1')\n")
    artifact = cr.review(repo, base, working_tree=True)
    assert any(f["rule_id"] == "WU08-SEC-001" for f in artifact["findings"]), \
        artifact["findings"]
    assert any("base parse error" in reason for reason in artifact["limitations"])


def _validation_cases(tmp):
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    artifact = cr.review(repo, base, working_tree=True)
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)

    def tampered(mutate):
        probe = copy.deepcopy(artifact)
        mutate(probe)
        probe["digest"] = cr.review_digest(probe)
        return cr.validate_review(probe, repo)

    assert any("unknown rule" in e for e in tampered(
        lambda a: a["findings"][0].update(rule_id="WU08-FAKE-999")))
    assert any("not in the change set" in e or "source unavailable" in e for e in tampered(
        lambda a: a["findings"][0].update(file="../escape.py")))
    assert any("line range" in e for e in tampered(
        lambda a: a["findings"][0].update(start_line=0, end_line=9999)))
    assert any("column" in e for e in tampered(
        lambda a: a["findings"][0].update(start_col=-1)))
    assert any("excerpt" in e for e in tampered(
        lambda a: a["findings"][0].update(excerpt="forged")))
    assert any("source hash" in e for e in tampered(
        lambda a: a["findings"][0].update(file_sha256="0" * 64)))
    assert any("digest" in e for e in cr.validate_review(
        dict(artifact, findings=[dict(artifact["findings"][0], excerpt="x")]), repo))
    assert any("repository commit" in e for e in tampered(
        lambda a: a["repository"].update(commit="0" * 40)))
    assert any("configuration digest" in e for e in tampered(
        lambda a: a["run"]["config"].update(mode="tampered")))
    assert any("rule registry" in e for e in tampered(
        lambda a: a["analyzer"]["rules"][0].update(version="999")))
    assert any("semantic-map digest" in e for e in tampered(
        lambda a: a["semantic_map"].update(digest="sha256:" + "0" * 64)))
    assert any("complete review has recorded reasons" in e for e in tampered(
        lambda a: (a["completeness"].update(status="complete", reasons=["x"]))))
    assert any("clean without complete" in e for e in tampered(
        lambda a: a["verdict"].update(clean=True)))
    assert any("truncated change set" in e for e in tampered(
        lambda a: a["change_set"].update(truncated=True)))
    # Replay mismatch after a semantically meaningful edit.
    probe = copy.deepcopy(artifact)
    probe["findings"][0]["evidence"] = "altered but self-consistent"
    probe["digest"] = cr.review_digest(probe)
    assert cr.replay_review(probe, repo)["match"] is False
    # A tampered body with the original stored digest must not replay as a match.
    stale = copy.deepcopy(artifact)
    stale["findings"][0]["evidence"] = "altered while keeping the old digest"
    assert cr.replay_review(stale, repo)["match"] is False


def _determinism_cases(tmp):
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _write(repo, "app.py", "UNSAFE = eval('1')\n")
    first = cr.review(repo, base, working_tree=True)
    second = cr.review(repo, base, working_tree=True)
    assert first["digest"] == second["digest"]
    # Material configuration change changes the digest.
    config_a = {"mode": "base-working-tree", "merge_base": False,
                "max_changed_files": 5000,
                "max_source_bytes": 1, "max_findings": 10000}
    config_b = dict(config_a, max_source_bytes=2)
    assert cr._config_digest(config_a) != cr._config_digest(config_b)
    # Replay equality.
    assert cr.replay_review(first, repo)["match"] is True
    # Real CLI entry point: review an artifact and validate it.
    output = tmp / "cli-review.json"
    cli = subprocess.run(
        [sys.executable, str(CLI), "review", "--root", str(repo), "--base", base,
         "--working-tree", "--output", str(output)],
        capture_output=True, text=True)
    assert cli.returncode == 0, (cli.stdout, cli.stderr)
    assert json.loads(output.read_text(encoding="utf-8"))["artifact"] == cr.ARTIFACT
    validated = subprocess.run(
        [sys.executable, str(CLI), "validate", "--artifact", str(output),
         "--root", str(repo)], capture_output=True, text=True)
    assert validated.returncode == 0, (validated.stdout, validated.stderr)


def _output_cases(tmp):
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    inside = subprocess.run(
        [sys.executable, str(CLI), "review", "--root", str(repo), "--base", base,
         "--working-tree", "--output", str(repo / "review.json")],
        capture_output=True, text=True)
    assert inside.returncode == 2, (inside.stdout, inside.stderr)
    real = tmp / "real-output.json"
    real.write_text("{}", encoding="utf-8")
    link = tmp / "output-link.json"
    link.symlink_to(real)
    linked = subprocess.run(
        [sys.executable, str(CLI), "review", "--root", str(repo), "--base", base,
         "--working-tree", "--output", str(link)],
        capture_output=True, text=True)
    assert linked.returncode == 2, (linked.stdout, linked.stderr)
    artifact = cr.review(repo, base, working_tree=True)
    valid = tmp / "valid-artifact.json"
    valid.write_text(json.dumps(artifact), encoding="utf-8")
    artifact_link = tmp / "artifact-link.json"
    artifact_link.symlink_to(valid)
    loaded = subprocess.run(
        [sys.executable, str(CLI), "findings", "--artifact", str(artifact_link)],
        capture_output=True, text=True)
    assert loaded.returncode == 2, (loaded.stdout, loaded.stderr)


def _limit_cases(tmp):
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    for index in range(5):
        _write(repo, f"file{index}.py", f"def f{index}():\n    return eval('1')\n")
    original = cr.MAX_FINDINGS
    cr.MAX_FINDINGS = 1
    try:
        artifact = cr.review(repo, base, working_tree=True)
    finally:
        cr.MAX_FINDINGS = original
    assert len(artifact["findings"]) == 1
    assert any("finding limit" in r for r in artifact["completeness"]["reasons"])


def _security_cases(tmp):
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    sentinel = tmp / "executed"
    _write(repo, "danger.py",
           f"open({str(sentinel)!r}, 'w').write('x')\n")
    git_sentinel = tmp / "git-executed"
    fsmon = tmp / "fsmon.sh"
    fsmon.write_text(f"#!/bin/sh\ntouch {git_sentinel}\n", encoding="utf-8")
    fsmon.chmod(0o755)
    _git(repo, "config", "core.fsmonitor", str(fsmon))
    hook = repo / ".git" / "hooks" / "post-index-change"
    hook.write_text(f"#!/bin/sh\ntouch {git_sentinel}\n", encoding="utf-8")
    hook.chmod(0o755)
    ext = tmp / "external-diff.sh"
    ext.write_text(f"#!/bin/sh\ntouch {git_sentinel}\ncat \"$2\"\n", encoding="utf-8")
    ext.chmod(0o755)
    _git(repo, "config", "diff.external", str(ext))
    artifact = cr.review(repo, base, working_tree=True)
    assert not sentinel.exists(), "repository code was executed"
    assert not git_sentinel.exists(), "Git-configured code was executed"
    _git(repo, "config", "--unset", "core.fsmonitor")
    _git(repo, "config", "--unset", "diff.external")
    # Parser resource limits fail closed rather than crashing.
    _write(repo, "deep.py", "x = " + "(" * 5000 + ")" * 5000 + "\n")
    deep = cr.review(repo, base, working_tree=True)
    assert deep["completeness"]["status"] in ("partial", "invalid")
    # No workflow state or approval files were created in the repository.
    assert not list(repo.rglob("*.approval.json"))
    assert not (repo / ".final").exists()


def self_test():
    with tempfile.TemporaryDirectory(prefix="wu08_review_") as tmpdir:
        tmp = Path(tmpdir)
        _rule_cases(tmp)
        _impact_rule_case(tmp)
        _change_modes(tmp)
        _semantic_cases(tmp)
        _base_parse_case(tmp)
        _validation_cases(tmp)
        _determinism_cases(tmp)
        _limit_cases(tmp)
        _output_cases(tmp)
        _security_cases(tmp)
    print("test_code_review self-test OK (all rule positives/negatives, impact finding, "
          "change modes, rename/delete/binary/unsupported/empty, stale and wrong maps, "
          "artifact tamper matrix, replay mismatch, determinism, limits, no code "
          "execution, no state mutation)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_code_review.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
