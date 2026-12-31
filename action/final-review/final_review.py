#!/usr/bin/env python3
"""GitHub PR review action entry point for Final (stdlib only).

Runs the deterministic diff-aware review over ``merge-base(base, head)..head``,
publishes ONE edited review comment containing the verdict, severity counts,
changed files, findings with source anchors, and a reviewed-bytes digest,
and fails only when findings cross the configured severity threshold.

Behaviour contract:
  * ``.final.yml`` in the checked-out PR head is respected by both the engine
    and this entry point (``fail_on_severity`` decides the exit gate).
  * A fork PR whose token has no comment write access skips the comment and
    fails soft (exit 0 unless the severity threshold was crossed).
  * No finding status in the comment ever claims confirmation: the engine's
    vocabulary is ``Detected`` / ``Needs Verification``.

Usage:
    python3 final_review.py --root REPO --event EVENT.json [--engines DIR]
    python3 final_review.py --self-test
Exit codes: 0 ok, 1 threshold crossed, 2 invalid input or internal error.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ENGINES = (HERE / ".." / ".." / "skills" / "final" / "scripts" / "engines").resolve()
sys.path.insert(0, str(ENGINES))
import final_config  # noqa: E402

MARKER = "<!-- final-review:managed -->"
SEVERITIES = ("Critical", "High", "Medium", "Low", "Informational")
SEVERITY_RANK = {name: len(SEVERITIES) - index
                 for index, name in enumerate(SEVERITIES)}
DEFAULT_FAIL_SEVERITY = "High"
DISCLAIMER = (
    "Static-analysis observations from the deterministic Final engine. "
    "Findings are `Detected` or `Needs Verification` — pattern- and "
    "source-validated, **not confirmed defects**; nothing here was executed."
)


class CommentAccessError(Exception):
    """The GitHub API refused to read/post/update the review comment."""


def _http_json(method, url, token, payload=None):
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "final-review-action"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers,
                                     method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            return response.status, (json.loads(body) if body else None)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise CommentAccessError(f"{method} {url} -> HTTP {exc.code}: {detail}") \
            from exc


def severity_counts(findings):
    counts = Counter(f.get("severity") for f in findings)
    return {name: counts.get(name, 0) for name in SEVERITIES}


def reviewed_bytes_digest(root, artifact):
    """Digest the exact target bytes covered by the change-set inventory."""
    root = Path(root).resolve()
    entries, total = [], 0
    for record in (artifact.get("change_set") or {}).get("files") or []:
        path = record.get("new_path")
        sha = record.get("new_sha256")
        if not path or not sha or record.get("change_type") == "deleted":
            continue
        rel = Path(path)
        if rel.is_absolute() or ".." in rel.parts:
            continue
        target = (root / rel).resolve()
        if not target.is_file() or root not in target.parents:
            continue
        raw = target.read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            continue
        total += len(raw)
        entries.append(f"{path}\0{sha}\0{len(raw)}")
    canonical = "\0".join(entries).encode("utf-8")
    return {"bytes": total,
            "files": len(entries),
            "digest": hashlib.sha256(canonical).hexdigest()}


def threshold_failed(artifact, root, fallback=DEFAULT_FAIL_SEVERITY):
    """True iff findings meet or exceed the effective fail_on_severity.

    ``.final.yml`` takes precedence over the action's fallback threshold.
    """
    cfg, _warnings = final_config.load_config(root)
    threshold = (cfg or {}).get("fail_on_severity") or fallback or \
        DEFAULT_FAIL_SEVERITY
    rank = SEVERITY_RANK.get(threshold)
    if rank is None:
        return False
    return any(SEVERITY_RANK.get(f.get("severity"), 0) >= rank
               for f in artifact.get("findings") or [])


SARIF_LEVEL = {"Critical": "error", "High": "error", "Medium": "warning",
               "Low": "note", "Informational": "note"}


def _escape_property(value):
    return (str(value).replace("%", "%25").replace("\r", "%0D")
            .replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C"))


def _escape_message(value):
    return (str(value).replace("%", "%25").replace("\r", "%0D")
            .replace("\n", "%0A"))


def render_annotations(findings):
    """GitHub workflow annotations, one per finding (Files changed tab)."""
    lines = []
    for finding in findings or []:
        path = str(finding.get("file") or "").replace("\\", "/")
        line = finding.get("start_line") or 1
        title = _escape_property(finding.get("title") or finding.get("rule_id") or "Final finding")
        message = _escape_message(
            f"{finding.get('rule_id', '')}: {finding.get('evidence') or finding.get('title') or ''}".strip(" :"))
        lines.append(f"::warning file={_escape_property(path)},line={line},"
                     f"title={title}::{message}")
    return lines


def build_sarif(artifact):
    """SARIF 2.1.0 log for the Security tab (stdlib shapes only)."""
    rules, results = [], []
    seen = set()
    for finding in artifact.get("findings") or []:
        rule_id = finding.get("rule_id") or "Final"
        if rule_id not in seen:
            seen.add(rule_id)
            rules.append({
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {"text": finding.get("title") or rule_id},
                "fullDescription": {"text": finding.get("description") or finding.get("title") or rule_id},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(
                    finding.get("severity"), "warning")},
            })
        region = {}
        if finding.get("start_line"):
            region["startLine"] = int(finding["start_line"])
        if finding.get("end_line"):
            region["endLine"] = int(finding["end_line"])
        if isinstance(finding.get("start_col"), int):
            region["startColumn"] = finding["start_col"] + 1
        if isinstance(finding.get("end_col"), int):
            region["endColumn"] = finding["end_col"] + 1
        location = {"physicalLocation": {
            "artifactLocation": {"uri": str(finding.get("file") or "").replace("\\", "/")}}}
        if region:
            location["physicalLocation"]["region"] = region
        message = finding.get("evidence") or finding.get("title") or rule_id
        results.append({
            "ruleId": rule_id,
            "level": SARIF_LEVEL.get(finding.get("severity"), "warning"),
            "message": {"text": f"{finding.get('title') or rule_id}: {message}"},
            "locations": [location],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "Final", "version": "0.5.1",
                                "informationUri": "https://github.com/dratiux/Final",
                                "rules": rules}},
            "results": results,
        }],
    }


def write_sarif(artifact, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(build_sarif(artifact), indent=2) + "\n",
                    encoding="utf-8")
    return path


def _finding_anchor(finding, server_url, repo, head_sha):
    path = str(finding.get("file") or "").replace("\\", "/")
    start = finding.get("start_line")
    end = finding.get("end_line") or start
    label = f"{path}:{start}" if start else path
    if path and head_sha and server_url and repo:
        url = f"{server_url.rstrip('/')}/{repo}/blob/{head_sha}/{path}"
        if start:
            url += f"#L{start}" + (f"-L{end}" if end and end != start else "")
        return f"[{label}]({url})"
    return label


def render_comment(artifact, digest_info, *, server_url="https://github.com",
                   repo="", head_sha="", pr_number=None,
                   yml_config=None, yml_warnings=()):
    """Render the single managed PR comment.

    Never uses the word "confirmed" for engine findings.
    """
    verdict = (artifact.get("verdict") or {}).get("review", "UNKNOWN")
    completeness = (artifact.get("completeness") or {}).get("status", "unknown")
    findings = artifact.get("findings") or []
    counts = severity_counts(findings)
    files = [r.get("new_path") for r in
             (artifact.get("change_set") or {}).get("files") or []
             if r.get("new_path")]
    unsupported = sorted({
        r.get("new_language") for r in
        (artifact.get("change_set") or {}).get("files") or []
        if r.get("new_language") == "javascript"
        and r.get("change_type") != "deleted"})
    lines = [MARKER]
    if verdict == "NOT REVIEWED" and unsupported:
        for lang in unsupported:
            lines.append(f"No rules for {lang} yet; nothing was reviewed.")
    lines.extend([
        f"## Final Review — {verdict}",
        "",
        DISCLAIMER,
        "",
        f"- Completeness: `{completeness}` | Findings: **{len(findings)}**",
        f"- Reviewed bytes: {digest_info['bytes']} across "
        f"{digest_info['files']} target file(s) — "
        f"digest `{digest_info['digest']}`",
    ])
    if yml_config:
        lines.append("- `.final.yml`: applied "
                     f"(fail_on_severity: "
                     f"`{yml_config.get('fail_on_severity') or 'not set'}`, "
                     f"ignore: {len(yml_config.get('ignore') or [])} glob(s), "
                     f"rules off: {len(yml_config.get('rules') or {})} entry(s), "
                     f"max_findings: `{yml_config.get('max_findings') or 'engine default'}`)")
    else:
        lines.append("- `.final.yml`: absent (built-in defaults)")
    for warning in yml_warnings:
        lines.append(f"- Configuration warning: {warning}")
    lines.extend(["", "### Severity counts", "",
                  "| Severity | Count |", "|---|---:|"])
    for name in SEVERITIES:
        lines.append(f"| {name} | {counts[name]} |")
    lines.extend(["", "### Changed files", ""])
    if files:
        for path in files:
            lines.append(f"- `{path}`")
    else:
        lines.append("- (none)")
    lines.extend(["", "### Findings", ""])
    if findings:
        for finding in findings:
            anchor = _finding_anchor(finding, server_url, repo, head_sha)
            lines.append(
                f"- **[{finding.get('severity')}]** "
                f"`{finding.get('rule_id')}` — {finding.get('title', '')} "
                f"({finding.get('status', 'Detected')}, "
                f"{finding.get('classification', '')}) — {anchor}")
            excerpt = finding.get("excerpt")
            if excerpt:
                snippet = " ".join(str(excerpt).split())[:200]
                lines.append(f"  > {snippet}")
    else:
        lines.append("No findings from the deterministic rule registry in "
                     "the reviewed change set. This is evidence, not approval.")
    limitations = artifact.get("limitations") or []
    if limitations:
        lines.extend(["", "### Limitations", ""])
        for item in limitations:
            lines.append(f"- {item}")
    lines.extend(["", "---",
                  "_Managed by Final Review Action: updated on each push, "
                  "one comment per pull request._"])
    return "\n".join(lines) + "\n"


def upsert_comment(api_url, repo, pr_number, token, body, transport=_http_json):
    """Create or edit the single managed comment. Raises CommentAccessError."""
    base = f"{api_url.rstrip('/')}/repos/{repo}"
    status, comments = transport("GET", f"{base}/issues/{pr_number}/comments",
                                 token)
    if status == 403 or status == 404:
        raise CommentAccessError("cannot read issue comments")
    managed = None
    for comment in comments or []:
        if MARKER in (comment.get("body") or ""):
            managed = comment
            break
    if managed is not None:
        status, result = transport(
            "PATCH", f"{base}/issues/comments/{managed['id']}",
            token, {"body": body})
    else:
        status, result = transport(
            "POST", f"{base}/issues/{pr_number}/comments",
            token, {"body": body})
    return "updated" if managed is not None else "created", result


def _set_output(name, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"{name}={value}\n")


def run(root, event, *, engines=ENGINES, token=None, api_url=None,
        server_url=None, fallback_threshold=DEFAULT_FAIL_SEVERITY,
        transport=_http_json, sarif_output=None, verbose=False):
    pr = event.get("pull_request") or {}
    pr_number = event.get("number") or pr.get("number")
    repo = (event.get("repository") or {}).get("full_name") or ""
    base_sha = (pr.get("base") or {}).get("sha")
    head_sha = (pr.get("head") or {}).get("sha")
    if not (pr_number and repo and base_sha and head_sha):
        raise ValueError("event JSON is missing pull_request number/repo/base/head")
    code_review = Path(engines) / "code_review.py"
    if not code_review.is_file():
        raise ValueError(f"code_review.py not found under {engines}")
    token = token if token is not None else os.environ.get("GITHUB_TOKEN", "")
    api_url = api_url or os.environ.get("GITHUB_API_URL", "https://api.github.com")
    server_url = server_url or os.environ.get("GITHUB_SERVER_URL", "https://github.com")

    with tempfile.TemporaryDirectory(prefix="final_review_") as tmp:
        artifact_path = Path(tmp) / "review.json"
        cmd = [sys.executable, str(code_review), "review",
               "--root", str(Path(root).resolve()),
               "--base", base_sha, "--target", head_sha, "--merge-base",
               "--output", str(artifact_path)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if not artifact_path.is_file():
            raise RuntimeError(f"review failed: {proc.stdout}\n{proc.stderr}")
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        for sub in ("validate", "replay"):
            check = subprocess.run(
                [sys.executable, str(code_review), sub,
                 "--artifact", str(artifact_path),
                 "--root", str(Path(root).resolve())],
                capture_output=True, text=True)
            if check.returncode != 0:
                print(f"::warning::Final {sub} reported an issue: "
                      f"{check.stdout.strip()} {check.stderr.strip()}")

    for annotation in render_annotations(artifact.get("findings") or []):
        print(annotation)
    sarif_path = ""
    if sarif_output:
        target_sarif = Path(sarif_output)
        if not target_sarif.is_absolute():
            target_sarif = Path(root).resolve() / target_sarif
        write_sarif(artifact, target_sarif)
        sarif_path = str(target_sarif)
        print(f"SARIF written to {sarif_path}")

    yml_config, yml_warnings = final_config.load_config(root)
    digest_info = reviewed_bytes_digest(root, artifact)
    body = render_comment(artifact, digest_info, server_url=server_url,
                          repo=repo, head_sha=head_sha, pr_number=pr_number,
                          yml_config=yml_config, yml_warnings=yml_warnings)
    skipped = False
    try:
        action, comment = upsert_comment(api_url, repo, pr_number, token,
                                         body, transport=transport)
        print(f"Final review comment {action} on #{pr_number}: "
              f"{(comment or {}).get('html_url', '')}")
    except CommentAccessError as exc:
        # Fork PRs from external contributors run with a read-only token.
        # Skip the comment and fail soft; the review itself still completes.
        # Silent by default (a green run should read clean); the skip line
        # is printed only in verbose mode.
        skipped = True
        if verbose:
            print(f"::warning::Skipping Final review comment (no write access): {exc}")

    verdict = (artifact.get("verdict") or {}).get("review", "UNKNOWN")
    count = len(artifact.get("findings") or [])
    _set_output("verdict", verdict)
    _set_output("findings_count", str(count))
    _set_output("comment_skipped", "true" if skipped else "false")
    _set_output("sarif_path", sarif_path)
    failed = threshold_failed(artifact, root, fallback=fallback_threshold)
    print(json.dumps({"verdict": verdict, "findings": count,
                      "reviewed_bytes": digest_info["bytes"],
                      "reviewed_bytes_digest": digest_info["digest"],
                      "comment_skipped": skipped,
                      "sarif_path": sarif_path,
                      "threshold_failed": failed}, indent=2))
    return 1 if failed else 0


def self_test():
    root = Path(tempfile.mkdtemp(prefix="final_action_test_"))
    try:
        (root / "app.py").write_text("def run():\n    return eval('1')\n",
                                     encoding="utf-8")
        artifact = {
            "verdict": {"review": "COMPLETE"},
            "completeness": {"status": "complete"},
            "change_set": {"files": [
                {"new_path": "app.py", "change_type": "added",
                 "new_sha256": hashlib.sha256(
                     (root / "app.py").read_bytes()).hexdigest()}]},
            "findings": [
                {"rule_id": "WU08-SEC-001", "severity": "High",
                 "status": "Detected", "classification": "Security Vulnerability",
                 "title": "Dynamic code execution", "file": "app.py",
                 "start_line": 2, "end_line": 2,
                 "excerpt": "return eval('1')"}],
            "limitations": [],
        }
        digest = reviewed_bytes_digest(root, artifact)
        assert digest["files"] == 1 and digest["bytes"] > 0 and len(digest["digest"]) == 64
        assert severity_counts(artifact["findings"])["High"] == 1
        assert severity_counts(artifact["findings"])["Critical"] == 0
        body = render_comment(artifact, digest, repo="o/r", head_sha="abc123",
                              pr_number=1, yml_config=None)
        assert MARKER in body and "COMPLETE" in body and digest["digest"] in body
        assert "app.py:2" in body and "#L2" in body
        assert "Detected" in body
        # Honest vocabulary: no finding is labelled Confirmed / Confirmed Defect.
        assert "Confirmed Defect" not in body
        assert "(Confirmed," not in body
        assert "not confirmed defects" in body
        # Annotations: workflow command on the right file/line.
        annotations = render_annotations(artifact["findings"])
        assert annotations == [
            "::warning file=app.py,line=2,title=Dynamic code execution::"
            "WU08-SEC-001: Dynamic code execution"], annotations
        # SARIF 2.1.0 shape.
        sarif = build_sarif(artifact)
        assert sarif["version"] == "2.1.0"
        run0 = sarif["runs"][0]
        assert run0["tool"]["driver"]["name"] == "Final"
        assert run0["tool"]["driver"]["rules"][0]["id"] == "WU08-SEC-001"
        result = run0["results"][0]
        assert result["ruleId"] == "WU08-SEC-001" and result["level"] == "error"
        loc = result["locations"][0]["physicalLocation"]
        assert loc["artifactLocation"]["uri"] == "app.py"
        assert loc["region"]["startLine"] == 2
        sarif_file = root / "out.sarif"
        write_sarif(artifact, sarif_file)
        assert json.loads(sarif_file.read_text(encoding="utf-8"))["version"] == "2.1.0"
        # NOT REVIEWED: first line after the marker states the language limit.
        js_artifact = dict(artifact)
        js_artifact["verdict"] = {"review": "NOT REVIEWED"}
        js_artifact["completeness"] = {"status": "not-reviewed"}
        js_artifact["change_set"] = {"files": [
            {"new_path": "app.js", "new_language": "javascript",
             "change_type": "modified"}]}
        js_artifact["findings"] = []
        js_body = render_comment(js_artifact, digest, repo="o/r",
                                 head_sha="abc123", pr_number=1)
        assert js_body.splitlines()[1] == \
            "No rules for javascript yet; nothing was reviewed.", js_body
        assert "NOT REVIEWED" in js_body
        # Default threshold is High: a High finding fails by default.
        assert DEFAULT_FAIL_SEVERITY == "High"
        assert threshold_failed(artifact, root, fallback=DEFAULT_FAIL_SEVERITY) is True
        # Threshold from .final.yml overrides the action default.
        assert threshold_failed(artifact, root, fallback="Critical") is False
        (root / ".final.yml").write_text("fail_on_severity: High\n",
                                         encoding="utf-8")
        assert threshold_failed(artifact, root, fallback="Critical") is True
        # upsert_comment edits a single managed comment, never creates a second.
        calls = []
        def fake_transport(method, url, token, payload=None):
            calls.append((method, url, payload))
            if method == "GET":
                return 200, [{"id": 7, "body": MARKER + "\nold"}]
            return 200, {"id": 7, "html_url": "https://example/comment/7"}
        action, _ = upsert_comment("https://api.github.com", "o/r", 1, "tok",
                                   body, transport=fake_transport)
        assert action == "updated" and [c[0] for c in calls] == ["GET", "PATCH"]
        # Fork / no-write-access fails soft: CommentAccessError is raised and
        # handled by run() as a skipped comment, never as a crash.
        def deny(method, url, token, payload=None):
            raise CommentAccessError("HTTP 403: Resource not accessible by integration")
        try:
            upsert_comment("https://api.github.com", "o/r", 1, "tok",
                           body, transport=deny)
        except CommentAccessError:
            pass
        else:
            raise AssertionError("403 must raise CommentAccessError")
        # Full run on a real Git repo with a denied comment (fork path):
        # fails soft with exit 0 and comment_skipped=true.
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@e.com"],
                       check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "T"],
                       check=True)
        (repo / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
        sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                             check=True, capture_output=True, text=True).stdout.strip()
        out = Path(tempfile.mkdtemp(prefix="final_action_out_"))
        output_path = os.environ.get("GITHUB_OUTPUT")
        os.environ["GITHUB_OUTPUT"] = str(out / "github_output")
        try:
            import contextlib
            import io
            event = {"number": 1, "repository": {"full_name": "o/r"},
                     "pull_request": {"base": {"sha": sha},
                                      "head": {"sha": sha}}}
            # Default: silent — no 403 line in a green run, but the skip is
            # still recorded in the outputs.
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = run(repo, event, engines=ENGINES, token="tok",
                           transport=deny)
            assert code == 0, code
            assert "403" not in buf.getvalue(), buf.getvalue()
            assert "Skipping Final review comment" not in buf.getvalue()
            outputs = (out / "github_output").read_text(encoding="utf-8")
            assert "comment_skipped=true" in outputs, outputs
            # Verbose: the skip line appears.
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = run(repo, event, engines=ENGINES, token="tok",
                           transport=deny, verbose=True)
            assert code == 0, code
            assert "Skipping Final review comment" in buf.getvalue(), \
                buf.getvalue()
            assert "403" in buf.getvalue()
        finally:
            if output_path is None:
                os.environ.pop("GITHUB_OUTPUT", None)
            else:
                os.environ["GITHUB_OUTPUT"] = output_path
            import shutil
            shutil.rmtree(out, ignore_errors=True)
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)
    print("final_review self-test OK (comment rendering, anchors, digest, "
          "severity threshold, single-comment edit, fork fail-soft)")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    parser = argparse.ArgumentParser(prog="final_review.py")
    parser.add_argument("--root", default=".")
    parser.add_argument("--event", default=os.environ.get("GITHUB_EVENT_PATH", ""))
    parser.add_argument("--engines", default=str(ENGINES))
    parser.add_argument("--token", default=None)
    parser.add_argument("--api-url", default=None)
    parser.add_argument("--server-url", default=None)
    parser.add_argument("--fail-on-severity", default=DEFAULT_FAIL_SEVERITY)
    parser.add_argument("--sarif-output",
                        default=os.environ.get("FINAL_SARIF_OUTPUT") or None)
    parser.add_argument("--verbose", action="store_true",
                        default=os.environ.get("FINAL_REVIEW_VERBOSE") in
                        ("1", "true", "True"))
    args = parser.parse_args(argv)
    if not args.event:
        print("missing --event / GITHUB_EVENT_PATH", file=sys.stderr)
        return 2
    event = json.loads(Path(args.event).read_text(encoding="utf-8"))
    try:
        return run(args.root, event, engines=args.engines, token=args.token,
                   api_url=args.api_url, server_url=args.server_url,
                   fallback_threshold=args.fail_on_severity,
                   sarif_output=args.sarif_output, verbose=args.verbose)
    except (ValueError, RuntimeError, OSError, CommentAccessError) as exc:
        print(f"::error::Final review failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
