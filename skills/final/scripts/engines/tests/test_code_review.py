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
    # Byte-stable fixtures: pin line endings so the deterministic base<->target
    # diff the engine reviews is computed on the exact source bytes on every
    # platform. Without this, a machine with core.autocrlf=true rewrites the
    # working-tree checkout to CRLF while the stored blob stays LF, so the
    # engine (correctly) diffs every line and the "unchanged line" negative
    # fixtures below would over-report. This is a robustness fix to the fixture,
    # not a loosening: no assertion in this file is changed.
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "config", "core.eol", "lf")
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


def _can_symlink(tmp):
    """Probe whether this environment can create symlinks.

    On a non-elevated Windows account without SeCreateSymbolicLinkPrivilege,
    os.symlink raises WinError 1314. The CLI symlink-rejection sub-assertions
    are only executable where link creation itself works (CI/linux); guard
    them so a missing capability is an environment limit, not a test failure.
    """
    target = tmp / "_symlink-target.json"
    target.write_text("{}", encoding="utf-8")
    probe = tmp / "_symlink-probe.json"
    try:
        probe.symlink_to(target)
        return True
    except OSError:
        return False
    finally:
        try:
            probe.unlink()
        except OSError:
            pass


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
                     'API_TOKEN = "s3cr3t9876543210"\n'),
    "WU08-SEC-006": ('def ok(cur, uid):\n    return cur.execute("SELECT * FROM users WHERE id = ?", (uid,))\n',
                     'def bad(cur, uid):\n    return cur.execute(f"SELECT * FROM users WHERE id = {uid}")\n'),
    "WU08-SEC-007": ('import hashlib\ndef ok(d):\n    return hashlib.sha256(d).hexdigest()\n',
                     'import hashlib\ndef bad(d):\n    return hashlib.md5(d).hexdigest()\n'),
    "WU08-SEC-008": ('import requests\ndef ok(u):\n    return requests.get(u, verify=True)\n',
                     'import requests\ndef bad(u):\n    return requests.get(u, verify=False)\n'),
    "WU08-SEC-009": ('import tempfile\ndef ok():\n    return tempfile.mkstemp()\n',
                     'import tempfile\ndef bad():\n    return tempfile.mktemp()\n'),
    "WU08-SEC-010": ('import xml.etree.ElementTree as ET\ndef ok():\n    return 1\n',
                     'import xml.etree.ElementTree as ET\ndef bad(s):\n    return ET.fromstring(s)\n'),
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


def _con_rule_off_case(tmp):
    # rules: off must also suppress the impact rule WU08-CON-001.
    repo, base = _repo(tmp, {"app.py": "def helper():\n    return 1\n",
                             "caller.py": "from app import helper\n\ndef use():\n    return helper()\n"})
    _write(repo, "app.py", "def other():\n    return 2\n")
    artifact = cr.review(repo, base, working_tree=True)
    impact = [f for f in artifact["findings"] if f["rule_id"] == "WU08-CON-001"]
    assert impact, artifact["findings"]
    _write(repo, ".final.yml", "rules:\n  WU08-CON-001: off\n")
    artifact = cr.review(repo, base, working_tree=True)
    ids = {f["rule_id"] for f in artifact["findings"]}
    assert "WU08-CON-001" not in ids, ids
    recorded = artifact["run"]["config"]["final_yml"]
    assert recorded["present"] is True
    assert recorded["disabled_rules"] == ["WU08-CON-001"], recorded
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True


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
    assert binary["completeness"]["status"] == "not-reviewed", binary["completeness"]
    assert binary["verdict"]["review"] == "NOT REVIEWED", binary["verdict"]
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


def _head(repo):
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          check=True, capture_output=True, text=True).stdout.strip()


def _docs_only_cases(tmp):
    # A docs-only change set (no analyzed Python source) must be a clean
    # COMPLETE review, not demoted to PARTIAL by a missing source hash in the
    # map or an unrecognized docs extension. Target (commit) mode is used
    # because it is the mode that re-compares the map against the target.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n",
                             "README.rst": "Title\n=====\n\nOriginal intro text.\n"})
    _git(repo, "checkout", "-qb", "docs-pr")
    _write(repo, "README.rst", "Title\n=====\n\nRewritten intro with a new sentence.\n")
    _git(repo, "commit", "-qam", "docs-only change")
    docs_head = _head(repo)
    artifact = cr.review(repo, base, target=docs_head)
    assert artifact["completeness"]["status"] == "complete", artifact["completeness"]
    assert not artifact["limitations"], artifact["limitations"]
    assert artifact["semantic_map"]["usable"] is True, artifact["semantic_map"]
    assert artifact["semantic_map"]["reasons"] == []
    assert artifact["verdict"]["review"] == "COMPLETE"
    assert artifact["verdict"]["clean"] is True
    assert artifact["verdict"]["reviewed_source_files"] == 0
    assert artifact["findings"] == []
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True

    # A real source finding is not clean (and the review is still complete):
    # app.py gains an eval() while README.rst stays put.
    _git(repo, "checkout", "-qb", "source-pr", docs_head)
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    _git(repo, "commit", "-qam", "source change")
    source_head = _head(repo)
    artifact = cr.review(repo, base, target=source_head)
    assert artifact["completeness"]["status"] == "complete", artifact["completeness"]
    assert any(f["rule_id"] == "WU08-SEC-001" for f in artifact["findings"]), \
        artifact["findings"]
    assert artifact["verdict"]["clean"] is False
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)

    # A mixed commit (source + docs together) reports only the source finding;
    # the docs change adds no finding and does not block completeness.
    _git(repo, "checkout", "-qb", "mixed-pr", base)
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    _write(repo, "README.rst", "Title\n=====\n\nMixed-commit docs rewrite.\n")
    _git(repo, "commit", "-qam", "mixed change")
    mixed_head = _head(repo)
    artifact = cr.review(repo, base, target=mixed_head)
    assert artifact["completeness"]["status"] == "complete", artifact["completeness"]
    assert artifact["findings"], artifact["completeness"]
    assert all(f["file"] == "app.py" for f in artifact["findings"]), \
        artifact["findings"]
    assert artifact["verdict"]["clean"] is False
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)


def _language_cases(tmp):
    """Named source languages are reviewed as not-reviewed, prose stays clean.

    Go-only, TS-only, docs-only and mixed Python+TS change sets: each must
    produce the right language label, the right completeness status and never
    a clean pass for a change set this review cannot cover.
    """
    def only_source(path, base_text, new_text, language):
        repo, base = _repo(tmp, {path: base_text})
        _write(repo, path, new_text)
        artifact = cr.review(repo, base, working_tree=True)
        record = artifact["change_set"]["files"][0]
        assert record["new_language"] == language, record
        assert record["binary"] is False, record
        assert artifact["completeness"]["status"] == "not-reviewed", \
            artifact["completeness"]
        assert artifact["verdict"]["review"] == "NOT REVIEWED", artifact["verdict"]
        assert artifact["verdict"]["clean"] is False
        assert artifact["findings"] == []
        assert any(f"No rules for {language} yet; nothing was reviewed" in r
                   for r in artifact["limitations"]), artifact["limitations"]
        assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
        assert cr.replay_review(artifact, repo)["match"] is True
        return artifact

    only_source("main.go", "package main\n\nfunc main() {}\n",
                "package main\n\nfunc main() { println(1) }\n", "go")
    only_source("only.ts", "export const x = 1;\n",
                "export const x = 2;\n", "typescript")
    only_source("only.js", "export const x = 1;\n",
                "export const x = 2;\n", "javascript")

    # Docs-only change set stays a clean COMPLETE review (prose, not source).
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n",
                             "notes.md": "# Title\n\nIntro.\n"})
    _git(repo, "checkout", "-qb", "md-pr")
    _write(repo, "notes.md", "# Title\n\nRewritten intro.\n")
    _git(repo, "commit", "-qam", "docs")
    artifact = cr.review(repo, base, target=_head(repo))
    record = [f for f in artifact["change_set"]["files"]
              if f["new_path"] == "notes.md"][0]
    assert record["new_language"] == "text", record
    assert artifact["completeness"]["status"] == "complete", artifact["completeness"]
    assert artifact["verdict"]["review"] == "COMPLETE"
    assert artifact["verdict"]["clean"] is True

    # Mixed Python + TypeScript: Python is analyzed and its finding is found;
    # the TS file is labelled, not-reviewed limitation recorded, PARTIAL.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n",
                             "only.ts": "export const x = 1;\n"})
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    _write(repo, "only.ts", "export const x = 2;\n")
    artifact = cr.review(repo, base, working_tree=True)
    labels = {f["new_path"]: f["new_language"]
              for f in artifact["change_set"]["files"]}
    assert labels == {"app.py": "python", "only.ts": "typescript"}, labels
    assert artifact["completeness"]["status"] == "partial", artifact["completeness"]
    assert artifact["verdict"]["review"] == "PARTIAL", artifact["verdict"]
    assert artifact["verdict"]["clean"] is False
    assert any(f["rule_id"] == "WU08-SEC-001" and f["file"] == "app.py"
               for f in artifact["findings"]), artifact["findings"]
    assert not any(f["file"] == "only.ts" for f in artifact["findings"]), \
        artifact["findings"]
    assert any("only.ts: unsupported source language typescript" in r
               for r in artifact["limitations"]), artifact["limitations"]
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True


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
    artifact = cr.review(repo, base, working_tree=True)
    if _can_symlink(tmp):
        real = tmp / "real-output.json"
        real.write_text("{}", encoding="utf-8")
        link = tmp / "output-link.json"
        link.symlink_to(real)
        linked = subprocess.run(
            [sys.executable, str(CLI), "review", "--root", str(repo), "--base", base,
             "--working-tree", "--output", str(link)],
            capture_output=True, text=True)
        assert linked.returncode == 2, (linked.stdout, linked.stderr)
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


def _config_cases(tmp):
    """Repository-scoped .final.yml: each key plus malformed fallback."""
    import final_config

    # Unit-level parser checks (each key, absent, malformed) live in
    # final_config.py --self-test; the cases below exercise the engine end to
    # end on real Git repositories with run/validate/replay consistency.
    # 1. ignore: exclude matching paths from the analyzed change set.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n",
                             "vendor/legacy.py": "def run():\n    return 1\n"})
    _git(repo, "checkout", "-qb", "cfg-ignore")
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    _write(repo, "vendor/legacy.py", "def run():\n    return eval('1')\n")
    _git(repo, "commit", "-qam", "two source findings")
    baseline = cr.review(repo, base, target=_head(repo))
    assert baseline["run"]["config"]["final_yml"]["present"] is False
    assert {f["file"] for f in baseline["findings"]} == {"app.py", "vendor/legacy.py"}
    _write(repo, ".final.yml", "ignore:\n  - \"vendor/*\"\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "add ignore config")
    artifact = cr.review(repo, base, target=_head(repo))
    assert artifact["run"]["config"]["final_yml"]["config"]["ignore"] == ["vendor/*"]
    assert {f["file"] for f in artifact["findings"]} == {"app.py"}
    assert all(r["new_path"] != "vendor/legacy.py"
               for r in artifact["change_set"]["files"])
    assert artifact["completeness"]["status"] == "complete"
    assert any("ignore: vendor/legacy.py" in r for r in artifact["limitations"])
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True

    # 2. rules: per-rule on/off.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _git(repo, "checkout", "-qb", "cfg-rules")
    _write(repo, "app.py",
           "import subprocess\n"
           "def run():\n"
           "    subprocess.Popen(cmd, shell=True)\n"
           "    return eval('1')\n")
    _write(repo, ".final.yml", "rules:\n  WU08-SEC-001: off\n  WU08-SEC-003: on\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "rules config")
    artifact = cr.review(repo, base, target=_head(repo))
    assert {f["rule_id"] for f in artifact["findings"]} == {"WU08-SEC-003"}, \
        artifact["findings"]
    assert artifact["run"]["config"]["final_yml"]["disabled_rules"] == ["WU08-SEC-001"]
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True

    # 3. max_findings: reporting cap applied at the dedup boundary.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _git(repo, "checkout", "-qb", "cfg-cap")
    _write(repo, "app.py",
           "def run():\n    return eval('1')\n"
           "import subprocess\nsubprocess.Popen(cmd, shell=True)\n")
    _write(repo, ".final.yml", "max_findings: 1\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "cap config")
    artifact = cr.review(repo, base, target=_head(repo))
    assert len(artifact["findings"]) == 1, artifact["findings"]
    assert any("max_findings 1" in r for r in artifact["limitations"]), \
        artifact["limitations"]
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True

    # 4. fail_on_severity: CLI exit code 1 only when findings cross the threshold.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _git(repo, "checkout", "-qb", "cfg-sev")
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    _write(repo, ".final.yml", "fail_on_severity: High\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "High threshold")
    head = _head(repo)
    artifact = cr.review(repo, base, target=head)
    assert cr._threshold_reached(artifact) is True
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    out = tmp / "threshold-artifact.json"
    cli = subprocess.run([sys.executable, str(CLI), "review", "--root", str(repo),
                          "--base", base, "--target", head, "--output", str(out)],
                         capture_output=True, text=True)
    assert cli.returncode == 1, cli.stdout + cli.stderr
    _write(repo, ".final.yml", "fail_on_severity: Critical\n")
    _git(repo, "commit", "-qam", "Critical threshold")
    artifact = cr.review(repo, base, target=_head(repo))
    assert cr._threshold_reached(artifact) is False
    cli = subprocess.run([sys.executable, str(CLI), "review", "--root", str(repo),
                          "--base", base, "--target", _head(repo),
                          "--output", str(out), "--force"],
                         capture_output=True, text=True)
    assert cli.returncode == 0, cli.stdout + cli.stderr

    # 5. malformed .final.yml: warn + fall back to built-in behaviour.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _git(repo, "checkout", "-qb", "cfg-bad")
    _write(repo, "app.py", "def run():\n    return eval('1')\n")
    _write(repo, ".final.yml", "rules:\n  WU08-SEC-001: maybe\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "malformed config")
    artifact = cr.review(repo, base, target=_head(repo))
    recorded = artifact["run"]["config"]["final_yml"]
    assert recorded["present"] is False
    assert recorded["warnings"] and "is not valid" in recorded["warnings"][0]
    assert any("is not valid" in r for r in artifact["limitations"])
    assert any(f["rule_id"] == "WU08-SEC-001" for f in artifact["findings"])
    assert cr.validate_review(artifact, repo) == [], cr.validate_review(artifact, repo)
    assert cr.replay_review(artifact, repo)["match"] is True
    # Parser-level per-key + malformed checks.
    final_config.self_test()


def _unsupported_and_test_path_cases(tmp):
    # JS-only diff: NOT REVIEWED (never COMPLETE/PARTIAL-as-clean), with the
    # limitation sentence, and the artifact still validates and replays.
    repo2, base2 = _repo(tmp, {"only.js": "export const x = 1;\n"})
    _write(repo2, "only.js", "export const x = 2;\n")
    artifact = cr.review(repo2, base2, working_tree=True)
    assert artifact["completeness"]["status"] == "not-reviewed", artifact["completeness"]
    assert artifact["verdict"]["review"] == "NOT REVIEWED", artifact["verdict"]
    assert artifact["verdict"]["clean"] is False
    assert artifact["findings"] == []
    assert any("No rules for javascript yet; nothing was reviewed" in r
               for r in artifact["limitations"]), artifact["limitations"]
    assert cr.validate_review(artifact, repo2) == [], cr.validate_review(artifact, repo2)
    assert cr.replay_review(artifact, repo2)["match"] is True
    # Python diff unchanged: eval() still COMPLETE with a High finding.
    repo3, base3 = _repo(tmp, {"app.py": "def ok():\n    return 1\n"})
    _write(repo3, "app.py", "def ok():\n    return eval('1')\n")
    py = cr.review(repo3, base3, working_tree=True)
    assert py["verdict"]["review"] == "COMPLETE", py["verdict"]
    assert any(f["rule_id"] == "WU08-SEC-001" and f["severity"] == "High"
               for f in py["findings"])
    # Test paths: excluded by default, and ERR-001 capped at Informational.
    repo4, base4 = _repo(tmp, {"tests/test_x.py": "def t():\n    return 1\n",
                               "app.py": "def ok():\n    return 1\n"})
    _write(repo4, "tests/test_x.py",
           "def t():\n    try:\n        return 1\n    except Exception:\n        pass\n")
    artifact = cr.review(repo4, base4, working_tree=True)
    assert not any(f["file"].startswith("tests/") for f in artifact["findings"]), \
        artifact["findings"]
    assert cr.validate_review(artifact, repo4) == [], cr.validate_review(artifact, repo4)
    import ast as _ast
    text = "def t():\n    try:\n        return 1\n    except Exception:\n        pass\n"
    direct = cr._run_local_rules(_ast.parse(text), "tests/test_x.py", "target",
                                 {1, 2, 3, 4, 5}, text.splitlines(), "0" * 64,
                                 None, None, None, frozenset())
    err = [f for f in direct if f["rule_id"] == "WU08-ERR-001"]
    assert err and err[0]["severity"] == "Informational", direct


def _phase2_rule_cases(tmp):
    """True-positive and safe-pattern checks for Phase 2 hardened/new rules.

    Runs directly against AST + _run_local_rules so the full matrix stays fast;
    end-to-end Git review coverage for every rule ID runs in _rule_cases.
    """
    import ast as _ast

    def check_rule(_base_text, new_text, rule_id, expect_hit):
        tree = _ast.parse(new_text, filename="app.py")
        lines = set(range(1, len(new_text.splitlines()) + 2))
        findings = cr._run_local_rules(
            tree, "app.py", "target", lines, new_text.splitlines(),
            "0" * 64, None, None, None, frozenset())
        hits = [f for f in findings if f["rule_id"] == rule_id]
        if expect_hit:
            assert hits, (rule_id, new_text, findings)
        else:
            assert not hits, (rule_id, new_text, hits)
        return {"findings": findings}

    # SEC-001: builtins.eval, compile, __import__, import alias
    check_rule("x = 1\n", "import builtins as b\nx = b.eval('1')\n", "WU08-SEC-001", True)
    check_rule("x = 1\n", "from builtins import exec\nexec('x=1')\n", "WU08-SEC-001", True)
    check_rule("x = 1\n", "c = compile('1+1', '<s', 'eval')\n", "WU08-SEC-001", True)
    check_rule("x = 1\n", "m = __import__('os')\n", "WU08-SEC-001", True)
    check_rule("x = 1\n", "import re\np = re.compile('a+')\n", "WU08-SEC-001", False)
    check_rule("x = 1\n", "model.eval()\n", "WU08-SEC-001", False)

    # SEC-002: from-imports, yaml.unsafe_load, marshal, shelve, SafeLoader/CSafeLoader
    check_rule("x = 1\n", "from pickle import loads\nx = loads(b'')\n", "WU08-SEC-002", True)
    check_rule("x = 1\n", "import yaml\nx = yaml.unsafe_load(s)\n", "WU08-SEC-002", True)
    check_rule("x = 1\n", "import marshal\nx = marshal.loads(b'')\n", "WU08-SEC-002", True)
    check_rule("x = 1\n", "import shelve\nx = shelve.open('db')\n", "WU08-SEC-002", True)
    check_rule("x = 1\n", "import yaml\nx = yaml.load(s, Loader=yaml.SafeLoader)\n", "WU08-SEC-002", False)
    check_rule("x = 1\n", "import yaml\nx = yaml.load(s, Loader=yaml.CSafeLoader)\n", "WU08-SEC-002", False)
    check_rule("x = 1\n", "from yaml import CSafeLoader, load\nx = load(s, Loader=CSafeLoader)\n", "WU08-SEC-002", False)

    # SEC-003 & SEC-004
    check_rule("x = 1\n", "import subprocess\nx = subprocess.getoutput('ls')\n", "WU08-SEC-003", True)
    check_rule("x = 1\n", "import subprocess\nx = subprocess.getstatusoutput('ls')\n", "WU08-SEC-003", True)
    check_rule("x = 1\n", "import os\nx = os.popen('ls')\n", "WU08-SEC-004", True)

    # SEC-005: AnnAssign, attribute assign, dict literal, placeholder skip, redaction
    art = check_rule("x = 1\n", "api_key: str = 'sk_live_9876543210'\n", "WU08-SEC-005", True)
    assert "sk_live_9876543210" not in art["findings"][0]["evidence"]
    assert "<18-char literal>" in art["findings"][0]["evidence"]
    check_rule("x = 1\n", "class C:\n    def f(self):\n        self.password = 'P@ssw0rd12345'\n", "WU08-SEC-005", True)
    check_rule("x = 1\n", "cfg = {'api_key': 'sk_live_9876543210'}\n", "WU08-SEC-005", True)
    for safe in (
        "api_key = 'changeme'\n",
        "api_key = 'placeholder_val'\n",
        "api_key = 'your_api_key_here'\n",
        "api_key = '<YOUR_TOKEN_HERE>'\n",
        "api_key = '${API_KEY_ENV}'\n",
        "api_key = 'env:API_KEY'\n",
        "api_key = 'example_value_1'\n",
    ):
        check_rule("x = 1\n", safe, "WU08-SEC-005", False)

    # ERR-001: ellipsis handler
    check_rule("x = 1\n", "try:\n    x = 2\nexcept Exception:\n    ...\n", "WU08-ERR-001", True)

    # SEC-006: SQL dynamic construction vs parameterized
    check_rule("x = 1\n", "cur.execute('SELECT * FROM t WHERE id = {}'.format(uid))\n", "WU08-SEC-006", True)
    check_rule("x = 1\n", "cur.execute('DELETE FROM t WHERE id = %s' % uid)\n", "WU08-SEC-006", True)
    check_rule("x = 1\n", "cur.execute('SELECT * FROM t WHERE id = ' + uid)\n", "WU08-SEC-006", True)
    check_rule("x = 1\n", "cur.execute('SELECT * FROM t WHERE id = ?', (uid,))\n", "WU08-SEC-006", False)
    check_rule("x = 1\n", "cur.execute(f'SELECT 1')\n", "WU08-SEC-006", False)

    # SEC-007: md5/sha1 vs usedforsecurity=False
    check_rule("x = 1\n", "import hashlib\nh = hashlib.sha1(b'x')\n", "WU08-SEC-007", True)
    check_rule("x = 1\n", "from hashlib import md5\nh = md5(b'x', usedforsecurity=False)\n", "WU08-SEC-007", False)

    # SEC-008: requests/httpx verify=False & ssl._create_unverified_context
    check_rule("x = 1\n", "import httpx\nr = httpx.get('https://x', verify=False)\n", "WU08-SEC-008", True)
    check_rule("x = 1\n", "import ssl\nc = ssl._create_unverified_context()\n", "WU08-SEC-008", True)
    check_rule("x = 1\n", "import requests\nr = requests.get('https://x', verify=True)\n", "WU08-SEC-008", False)

    # SEC-010: minidom / sax vs defusedxml
    check_rule("x = 1\n", "import xml.dom.minidom as m\nm.parseString(s)\n", "WU08-SEC-010", True)
    check_rule("x = 1\n", "from xml.sax import parse\nparse('a.xml', h)\n", "WU08-SEC-010", True)
    check_rule("x = 1\n", "import defusedxml.ElementTree as ET\nET.fromstring(s)\n", "WU08-SEC-010", False)


def _inline_suppression_cases(tmp):
    """Inline `# final: ignore` comments are strict, auditable, and replay-safe."""
    # Single rule ignore with reason (same line) + previous-line multi-rule ignore.
    repo, base = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _write(
        repo, "app.py",
        "import hashlib, subprocess\n"
        "def run(cmd):\n"
        "    eval('1')  # final: ignore WU08-SEC-001 -- sandboxed expr\n"
        "    # final: ignore WU08-SEC-003, WU08-SEC-007 -- legacy helper\n"
        "    subprocess.run(cmd, shell=True)\n"
        "    return hashlib.md5(b'a').hexdigest()\n",
    )
    art = cr.review(repo, base, working_tree=True)
    ids = {f["rule_id"] for f in art["findings"]}
    # SEC-001 (same line) and SEC-003 (line immediately below comment) suppressed;
    # SEC-007 (two lines below comment) is NOT suppressed.
    assert "WU08-SEC-001" not in ids, ids
    assert "WU08-SEC-003" not in ids, ids
    assert "WU08-SEC-007" in ids, ids
    sups = art["suppressions"]
    assert len(sups) == 2, sups
    assert any(s["rule_id"] == "WU08-SEC-001" and s["reason"] == "sandboxed expr" for s in sups)
    assert any(s["rule_id"] == "WU08-SEC-003" and s["reason"] == "legacy helper" for s in sups)
    assert cr.validate_review(art, repo) == [], cr.validate_review(art, repo)
    assert cr.replay_review(art, repo)["match"] is True

    # Blanket ignore (no rule IDs) is rejected with a limitation warning and does NOT suppress.
    repo2, base2 = _repo(tmp, {"app.py": "def run():\n    return 1\n"})
    _write(repo2, "app.py", "def run():\n    return eval('1')  # final: ignore -- skip all\n")
    art2 = cr.review(repo2, base2, working_tree=True)
    assert any(f["rule_id"] == "WU08-SEC-001" for f in art2["findings"]), art2["findings"]
    assert art2["suppressions"] == []
    assert any("blanket '# final: ignore'" in lim for lim in art2["limitations"]), art2["limitations"]
    assert cr.validate_review(art2, repo2) == [], cr.validate_review(art2, repo2)
    assert cr.replay_review(art2, repo2)["match"] is True


def self_test():
    with tempfile.TemporaryDirectory(prefix="wu08_review_") as tmpdir:
        tmp = Path(tmpdir)
        _rule_cases(tmp)
        _phase2_rule_cases(tmp)
        _inline_suppression_cases(tmp)
        _impact_rule_case(tmp)
        _con_rule_off_case(tmp)
        _change_modes(tmp)
        _semantic_cases(tmp)
        _docs_only_cases(tmp)
        _language_cases(tmp)
        _base_parse_case(tmp)
        _validation_cases(tmp)
        _determinism_cases(tmp)
        _limit_cases(tmp)
        _output_cases(tmp)
        _security_cases(tmp)
        _config_cases(tmp)
        _unsupported_and_test_path_cases(tmp)
    print("test_code_review self-test OK (all rule positives/negatives, impact finding, "
          "change modes, rename/delete/binary/unsupported/empty, stale and wrong maps, "
          "artifact tamper matrix, replay mismatch, determinism, limits, .final.yml "
          "config, no code execution, no state mutation)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    print("usage: test_code_review.py --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
