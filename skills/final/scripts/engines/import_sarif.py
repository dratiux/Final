#!/usr/bin/env python3
"""Optional SARIF 2.1.0 ingestion bridge for Final (stdlib only).

Normalizes SARIF 2.1.0 reports produced by external analyzers (Ruff, Bandit,
Semgrep, ESLint, CodeQL, tsc, etc.) into Final's evidence-bound finding shape
(compatible with ``validate_findings``), grounded against actual source bytes
under ``--root``.

It never executes repository code, never writes workflow state, and never
claims a finding is ``Confirmed``: imported static-analysis findings are
always emitted with ``status: "Detected"``.

Usage:
    python3 import_sarif.py import --root REPO --sarif FILE [FILE ...]
        [--changed-files FILE | --base REV [--target REV]]
        --output OUT.json [--force]
    python3 import_sarif.py --self-test
Exit codes: 0 ok, 2 invalid input.
"""
import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artifact_identity  # noqa: E402
import validate_findings  # noqa: E402

ARTIFACT = "final.sarif-import/1"
SCHEMA_VERSION = 1
MAX_SARIF_BYTES = 50 * 1024 * 1024
MAX_SOURCE_BYTES = 2 * 1024 * 1024
MAX_RESULTS = 10000
MAX_EXCERPT = 500

LEVEL_TO_SEVERITY = {
    "error": "High",
    "warning": "Medium",
    "note": "Low",
    "none": "Informational",
}
_SECURITY_HINTS = (
    "sec", "vuln", "cwe", "owasp", "inject", "sqli", "xss", "csrf",
    "ssrf", "secret", "password", "token", "auth", "crypto", "tls", "ssl",
    "deserial", "exec", "eval", "traversal", "xxe", "xml", "shell", "command",
    "bandit", "s10", "s30", "s50", "s60",
)


class SarifImportError(Exception):
    """Invalid or unsafe SARIF import input."""


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(obj):
    return "sha256:" + artifact_identity.sha256_text(_canonical(obj))


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalize_uri(uri):
    """Normalize a SARIF artifact URI to a repo-relative POSIX path, or None."""
    if not isinstance(uri, str) or not uri.strip():
        return None
    text = uri.strip()
    if text.lower().startswith("file://"):
        parsed = urllib.parse.urlparse(text)
        text = urllib.parse.unquote(parsed.path or "")
        # Windows drive URL like file:///C:/foo -> C:/foo (rejected as absolute below)
        if len(text) >= 3 and text[0] == "/" and text[2] == ":":
            text = text[1:]
    else:
        text = urllib.parse.unquote(text)
    text = text.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    if not text or "\x00" in text:
        return None
    return text


def _is_confined_rel(rel_path):
    if not rel_path or rel_path.startswith("/"):
        return False
    if len(rel_path) >= 2 and rel_path[1] == ":" and rel_path[0].isalpha():
        return False
    parts = rel_path.split("/")
    if any(part == ".." for part in parts):
        return False
    return True


def _strip_root_prefix(norm_path, root):
    """If SARIF emitted an absolute path inside root, make it repo-relative."""
    root_posix = root.resolve().as_posix().rstrip("/")
    candidate = norm_path
    if candidate.startswith(root_posix + "/"):
        return candidate[len(root_posix) + 1:]
    if os.name == "nt" and candidate.lower().startswith(root_posix.lower() + "/"):
        return candidate[len(root_posix) + 1:]
    return norm_path


def _is_security(rule_id, message, tags):
    hay = " ".join([
        str(rule_id or ""),
        str(message or ""),
        " ".join(str(t) for t in (tags or ())),
    ]).lower()
    return any(token in hay for token in _SECURITY_HINTS)


def _read_bounded_json(path, max_bytes=MAX_SARIF_BYTES):
    target = Path(path).resolve()
    try:
        raw = artifact_identity.confined_filesystem_bytes(
            target.parent, target.name, max_bytes=max_bytes)
    except artifact_identity.ArtifactPathError as exc:
        raise SarifImportError(f"cannot read SARIF file {path}: {exc}") from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise SarifImportError(f"invalid JSON in SARIF file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SarifImportError(f"SARIF root must be a JSON object: {path}")
    if data.get("version") != "2.1.0":
        raise SarifImportError(
            f"unsupported SARIF version {data.get('version')!r} in {path}; expected '2.1.0'")
    if not isinstance(data.get("runs"), list):
        raise SarifImportError(f"SARIF 'runs' must be a list in {path}")
    return data, hashlib.sha256(raw).hexdigest()


def _load_changed_files(changed_files_path=None, root=None, base=None, target=None):
    """Return a set of allowed POSIX relative paths, or None when unfiltered."""
    if changed_files_path:
        p = Path(changed_files_path).resolve()
        try:
            raw = artifact_identity.confined_filesystem_bytes(
                p.parent, p.name, max_bytes=MAX_SARIF_BYTES)
            data = json.loads(raw.decode("utf-8"))
        except (artifact_identity.ArtifactPathError, UnicodeDecodeError, ValueError) as exc:
            raise SarifImportError(f"cannot read changed-files list: {exc}") from exc
        allowed = set()
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict) and isinstance((data.get("change_set") or {}).get("files"), list):
            items = [f.get("new_path") for f in data["change_set"]["files"]
                     if isinstance(f, dict) and f.get("change_type") != "deleted"]
        elif isinstance(data, dict) and isinstance(data.get("files"), list):
            items = data["files"]
        else:
            raise SarifImportError("changed-files JSON must be a list or review artifact")
        for item in items:
            if isinstance(item, str) and item.strip():
                norm = _normalize_uri(item)
                if norm:
                    allowed.add(norm)
        return allowed
    if base:
        if root is None:
            raise SarifImportError("--base requires --root")
        args = ["git", "-C", str(Path(root).resolve()), "diff", "--name-only",
                "-z", "--diff-filter=ACMR", base]
        if target:
            args.append(target)
        proc = subprocess.run(args, capture_output=True)
        if proc.returncode != 0:
            raise SarifImportError(
                f"git diff failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
        allowed = {os.fsdecode(part).replace("\\", "/")
                   for part in proc.stdout.split(b"\0") if part}
        if not target:
            untracked = subprocess.run(
                ["git", "-C", str(Path(root).resolve()),
                 "ls-files", "-o", "--exclude-standard", "-z"],
                capture_output=True)
            if untracked.returncode == 0:
                allowed.update(
                    os.fsdecode(part).replace("\\", "/")
                    for part in untracked.stdout.split(b"\0") if part)
        return allowed
    return None


def _excerpt(lines, start, end, limit=MAX_EXCERPT):
    if not lines or start < 1:
        return ""
    return "\n".join(lines[start - 1:min(len(lines), end)])[:limit]


def _artifact_digest(artifact):
    body = {k: v for k, v in artifact.items() if k != "digest"}
    if isinstance(body.get("run"), dict):
        body["run"] = {k: v for k, v in body["run"].items() if k != "generated_at"}
    if isinstance(body.get("repository"), dict):
        body["repository"] = {k: v for k, v in body["repository"].items() if k != "root"}
    return _digest(body)


def import_sarif(root, sarif_paths, *, changed_files=None):
    """Import one or more SARIF 2.1.0 files grounded under ``root``."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise SarifImportError(f"root is not a directory: {root}")
    if not sarif_paths:
        raise SarifImportError("at least one SARIF file is required")
    allowed_set = set(changed_files) if changed_files is not None else None

    findings = []
    limitations = []
    tools = []
    rejected = 0
    filtered_out = 0
    truncated = False
    source_cache = {}
    inputs = []

    for sarif_path in sarif_paths:
        data, sarif_sha = _read_bounded_json(sarif_path)
        inputs.append({"name": Path(sarif_path).name, "sha256": sarif_sha})
        for run in data.get("runs") or []:
            if not isinstance(run, dict):
                limitations.append(f"{Path(sarif_path).name}: skipped non-object run entry")
                continue
            tool_obj = run.get("tool") if isinstance(run.get("tool"), dict) else {}
            driver = tool_obj.get("driver") if isinstance(tool_obj.get("driver"), dict) else {}
            tool_name = str(driver.get("name") or "unknown-tool").strip() or "unknown-tool"
            tool_version = str(driver.get("version") or "").strip() or None
            rule_meta = {}
            for rule in driver.get("rules") or []:
                if isinstance(rule, dict) and rule.get("id"):
                    rule_meta[str(rule["id"])] = rule
            tool_count = 0
            for result in run.get("results") or []:
                if len(findings) >= MAX_RESULTS:
                    truncated = True
                    limitations.append(f"SARIF import limit reached ({MAX_RESULTS} findings)")
                    break
                if not isinstance(result, dict):
                    rejected += 1
                    continue
                rule_id = str(result.get("ruleId") or "external-rule")
                meta = rule_meta.get(rule_id) or {}
                default_cfg = meta.get("defaultConfiguration") if isinstance(
                    meta.get("defaultConfiguration"), dict) else {}
                level = str(result.get("level")
                            or default_cfg.get("level")
                            or "warning").lower()
                severity = LEVEL_TO_SEVERITY.get(level, "Informational")
                msg_obj = result.get("message") if isinstance(result.get("message"), dict) else {}
                msg_text = str(msg_obj.get("text") or "").strip()
                short_desc = ((meta.get("shortDescription") or {}).get("text")
                              if isinstance(meta.get("shortDescription"), dict) else "")
                title = str(short_desc or rule_id).strip()
                if not msg_text:
                    msg_text = title
                props = meta.get("properties") if isinstance(meta.get("properties"), dict) else {}
                tags = props.get("tags") if isinstance(props.get("tags"), list) else []

                locations = result.get("locations") or []
                if not locations or not isinstance(locations[0], dict):
                    rejected += 1
                    limitations.append(f"{tool_name}:{rule_id}: missing physical location")
                    continue
                phys = locations[0].get("physicalLocation") or {}
                if not isinstance(phys, dict):
                    rejected += 1
                    limitations.append(f"{tool_name}:{rule_id}: malformed physicalLocation")
                    continue
                art_loc = phys.get("artifactLocation") or {}
                raw_uri = art_loc.get("uri") if isinstance(art_loc, dict) else None
                norm = _normalize_uri(raw_uri)
                if not norm:
                    rejected += 1
                    limitations.append(f"{tool_name}:{rule_id}: missing artifact URI")
                    continue
                rel_path = _strip_root_prefix(norm, root)
                if not _is_confined_rel(rel_path):
                    rejected += 1
                    limitations.append(
                        f"{tool_name}:{rule_id}: rejected path outside root ({raw_uri})")
                    continue
                if allowed_set is not None and rel_path not in allowed_set:
                    filtered_out += 1
                    continue

                if rel_path not in source_cache:
                    try:
                        raw_src = artifact_identity.confined_filesystem_bytes(
                            root, rel_path, max_bytes=MAX_SOURCE_BYTES)
                        text = raw_src.decode("utf-8")
                        source_cache[rel_path] = (
                            hashlib.sha256(raw_src).hexdigest(),
                            text.splitlines(),
                            None,
                        )
                    except (artifact_identity.ArtifactPathError, UnicodeDecodeError) as exc:
                        source_cache[rel_path] = (None, None, str(exc))
                file_sha, src_lines, src_err = source_cache[rel_path]
                if src_err is not None:
                    rejected += 1
                    limitations.append(f"{rel_path}: {src_err} ({tool_name}:{rule_id})")
                    continue

                region = phys.get("region") if isinstance(phys.get("region"), dict) else {}
                start_line = region.get("startLine", 1)
                end_line = region.get("endLine", start_line)
                if (not isinstance(start_line, int) or isinstance(start_line, bool)
                        or start_line < 1
                        or not isinstance(end_line, int) or isinstance(end_line, bool)
                        or end_line < start_line
                        or end_line > len(src_lines)):
                    rejected += 1
                    limitations.append(
                        f"{rel_path}: out-of-bounds line range {start_line}-{end_line} "
                        f"({tool_name}:{rule_id})")
                    continue
                start_col = region.get("startColumn")
                end_col = region.get("endColumn")
                start_col = start_col if isinstance(start_col, int) and start_col >= 1 else None
                end_col = end_col if isinstance(end_col, int) and end_col >= 1 else None

                sec = _is_security(rule_id, msg_text, tags)
                findings.append({
                    "id": None,
                    "classification": "Security Vulnerability" if sec else "Potential Defect",
                    "severity": severity,
                    "status": "Detected",
                    "category": "Security" if sec else "External Analysis",
                    "confidence": "Moderate",
                    "title": title,
                    "description": msg_text,
                    "evidence": f"[{tool_name}] {rule_id}: {msg_text}",
                    "affected_files": [rel_path],
                    "impact": f"Reported by external analyzer {tool_name}; requires review.",
                    "root_cause": msg_text,
                    "preventive_recommendation": (
                        f"Address or suppress {rule_id} in {tool_name} configuration."
                    ),
                    "recommended_fix": f"Review {rel_path}:{start_line} against {tool_name} rule {rule_id}.",
                    "verification_method": (
                        f"External SARIF 2.1.0 import from {tool_name} plus source-byte validation."
                    ),
                    "tool": tool_name,
                    "external_rule_id": rule_id,
                    "sarif_level": level,
                    "file": rel_path,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_col": start_col,
                    "end_col": end_col,
                    "excerpt": _excerpt(src_lines, start_line, end_line),
                    "source_file_sha256": file_sha,
                    "file_sha256": file_sha,
                })
                tool_count += 1
            tools.append({
                "name": tool_name,
                "version": tool_version,
                "findings": tool_count,
            })
            if truncated:
                break

    findings.sort(key=lambda f: (
        f["file"], f["start_line"], f["end_line"], f["tool"],
        f["external_rule_id"], f["evidence"]))
    deduped, seen = [], set()
    for f in findings:
        key = (f["file"], f["start_line"], f["end_line"], f["tool"],
               f["external_rule_id"], f["evidence"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(f)
    for index, finding in enumerate(deduped, 1):
        finding["id"] = f"FC-EXT-{index:03d}"

    contract_errors = validate_findings.validate(deduped)
    if contract_errors:
        raise SarifImportError("imported finding failed contract: " + "; ".join(contract_errors[:5]))

    artifact = {
        "artifact": ARTIFACT,
        "schema_version": SCHEMA_VERSION,
        "run": {"generated_at": _now(), "inputs": inputs,
                "filtered_by_changed_files": allowed_set is not None},
        "repository": {"root": str(root)},
        "tools": tools,
        "counts": {
            "findings": len(deduped),
            "rejected": rejected,
            "filtered_out": filtered_out,
        },
        "findings": deduped,
        "limitations": sorted(set(limitations)),
        "truncated": truncated,
        "digest": None,
    }
    artifact["digest"] = _artifact_digest(artifact)
    return artifact


def _write_json(path, data, force=False):
    target = Path(path).resolve()
    if target.exists() and not force:
        raise SarifImportError(f"output already exists: {target} (use --force to overwrite)")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def self_test():
    with tempfile.TemporaryDirectory(prefix="final_sarif_import_") as tmpdir:
        tmp = Path(tmpdir)
        repo = tmp / "repo"
        repo.mkdir()
        (repo / "app.py").write_text("import os\nx = eval('1')\n", encoding="utf-8")
        (repo / "web.ts").write_text("export const a = 1;\n", encoding="utf-8")
        outside = tmp / "secret.txt"
        outside.write_text("outside\n", encoding="utf-8")
        sample = {
            "version": "2.1.0",
            "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "runs": [
                {
                    "tool": {"driver": {"name": "ruff", "version": "0.8.0",
                                        "rules": [{"id": "S307",
                                                   "shortDescription": {"text": "Use of eval"}}]}},
                    "results": [
                        {
                            "ruleId": "S307",
                            "level": "error",
                            "message": {"text": "Use of possibly insecure function eval"},
                            "locations": [{"physicalLocation": {
                                "artifactLocation": {"uri": "app.py"},
                                "region": {"startLine": 2, "endLine": 2, "startColumn": 5}}}],
                        },
                        {
                            "ruleId": "EXT-ESC",
                            "level": "warning",
                            "message": {"text": "escape attempt"},
                            "locations": [{"physicalLocation": {
                                "artifactLocation": {"uri": "../secret.txt"},
                                "region": {"startLine": 1}}}],
                        },
                        {
                            "ruleId": "EXT-MISS",
                            "level": "note",
                            "message": {"text": "missing file"},
                            "locations": [{"physicalLocation": {
                                "artifactLocation": {"uri": "nope.py"},
                                "region": {"startLine": 1}}}],
                        },
                        {
                            "ruleId": "EXT-OOB",
                            "level": "warning",
                            "message": {"text": "line out of bounds"},
                            "locations": [{"physicalLocation": {
                                "artifactLocation": {"uri": "app.py"},
                                "region": {"startLine": 99}}}],
                        },
                    ],
                },
                {
                    "tool": {"driver": {"name": "eslint", "version": "9.0.0"}},
                    "results": [
                        {
                            "ruleId": "no-unused-vars",
                            "level": "warning",
                            "message": {"text": "'a' is assigned a value but never used"},
                            "locations": [{"physicalLocation": {
                                "artifactLocation": {"uri": "web.ts"},
                                "region": {"startLine": 1}}}],
                        }
                    ],
                },
            ],
        }
        sarif_file = tmp / "combined.sarif"
        sarif_file.write_text(json.dumps(sample), encoding="utf-8")
        art = import_sarif(repo, [sarif_file])
        assert art["artifact"] == ARTIFACT
        assert art["counts"] == {"findings": 2, "rejected": 3, "filtered_out": 0}, art["counts"]
        assert validate_findings.validate(art["findings"]) == []
        by_tool = {f["tool"]: f for f in art["findings"]}
        assert set(by_tool) == {"ruff", "eslint"}
        rf = by_tool["ruff"]
        assert rf["severity"] == "High" and rf["status"] == "Detected"
        assert rf["classification"] == "Security Vulnerability"
        assert rf["source_file_sha256"] == hashlib.sha256((repo / "app.py").read_bytes()).hexdigest()
        assert "eval" in rf["excerpt"]
        ef = by_tool["eslint"]
        assert ef["severity"] == "Medium" and ef["status"] == "Detected"
        assert ef["file"] == "web.ts"
        assert all(f["status"] != "Confirmed" for f in art["findings"])
        assert any("outside root" in lim for lim in art["limitations"]), art["limitations"]
        assert any("out-of-bounds" in lim for lim in art["limitations"]), art["limitations"]
        assert art["digest"] == _artifact_digest(art)
        # Filtering by changed files keeps only web.ts (app.py x2 + nope.py filtered out).
        filtered = import_sarif(repo, [sarif_file], changed_files=["web.ts"])
        assert filtered["counts"]["findings"] == 1
        assert filtered["counts"]["filtered_out"] == 3, filtered["counts"]
        assert filtered["findings"][0]["file"] == "web.ts"
        # Invalid SARIF version is rejected.
        bad_sarif = tmp / "bad.sarif"
        bad_sarif.write_text(json.dumps({"version": "1.0.0", "runs": []}), encoding="utf-8")
        try:
            import_sarif(repo, [bad_sarif])
            raise AssertionError("unsupported SARIF version must fail")
        except SarifImportError:
            pass
    print("import_sarif self-test OK (SARIF 2.1.0, confinement, line bounds, "
          "source hashes, honest Detected status, changed-files filter, digest)")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        self_test()
        return 0
    parser = argparse.ArgumentParser(prog="import_sarif.py")
    sub = parser.add_subparsers(dest="command", required=True)
    imp = sub.add_parser("import", help="Import SARIF 2.1.0 findings grounded to repo bytes")
    imp.add_argument("--root", required=True)
    imp.add_argument("--sarif", nargs="+", required=True)
    imp.add_argument("--changed-files", default=None)
    imp.add_argument("--base", default=None)
    imp.add_argument("--target", default=None)
    imp.add_argument("--output", required=True)
    imp.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    try:
        allowed = _load_changed_files(
            changed_files_path=args.changed_files,
            root=args.root, base=args.base, target=args.target)
        artifact = import_sarif(args.root, args.sarif, changed_files=allowed)
        _write_json(args.output, artifact, force=args.force)
    except SarifImportError as exc:
        print(f"import_sarif error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "artifact": artifact["artifact"],
        "digest": artifact["digest"],
        "counts": artifact["counts"],
        "tools": artifact["tools"],
        "limitations": len(artifact["limitations"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
