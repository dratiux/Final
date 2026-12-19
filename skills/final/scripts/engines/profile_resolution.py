"""Canonical certification-profile resolution + eval-record validation.

Single precedence rule (authority: core/certification-profiles.md
§ Profile Selection), applied identically by every caller:

    explicit config  >  CLI flag  >  automatic detection  >  Default

Explicit inputs (config/CLI) must name a catalog profile; an unknown
explicit name is an error, never a silent fallback. A detection result
that is unknown, missing, or ambiguous falls back to Default Certification
with the reason recorded. Returns the selected profile and its source so
reports and eval records can state *why* it was selected.

Eval records: new run records must carry ``selected_profile`` and
``profile_source`` (config|cli|detected|default). Legacy records without
them are explicitly unassessable — never guess a profile for them.

Usage:
    python3 profile_resolution.py [--config NAME] [--cli NAME] \
        [--detected NAME ...] [--self-test]
Exit 0 resolved, 3 invalid explicit profile. Stdlib only.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True

from pathlib import Path

# Canonical profile catalog — single source of truth, imported by verdict.py.
PROFILES = (
    "Default Certification", "Brand Website", "Portfolio", "SaaS",
    "Enterprise", "API", "Browser Extension", "Library", "CLI",
    "Open Source", "Internal Tool", "Experimental",
)

DEFAULT_PROFILE = "Default Certification"
SOURCES = ("config", "cli", "detected", "default")

# Security policy per catalog profile. "optional" mirrors the catalog's
# Optional Gates entries; every other profile (including profiles whose
# applicability is unresolved) requires Security. Unknown is never optional:
# unresolved applicability must not silently weaken the gate.
PROFILE_SECURITY_POLICY = {
    "Default Certification": "mandatory",
    "Brand Website": "mandatory",
    "Portfolio": "mandatory",
    "SaaS": "mandatory",
    "Enterprise": "mandatory",
    "API": "mandatory",
    "Browser Extension": "mandatory",
    "Library": "optional",
    "CLI": "optional",
    "Open Source": "optional",
    "Internal Tool": "optional",
    "Experimental": "optional",
}
OPTIONAL_SECURITY_PROFILES = frozenset(
    p for p, policy in PROFILE_SECURITY_POLICY.items() if policy == "optional")

# Deterministic tie-break order for repository detection. Earlier wins only
# when scores are equal; a genuine tie between different top candidates is
# reported as ambiguous and falls back to Default (never guessed).
DETECTION_PRECEDENCE = (
    "Browser Extension", "Enterprise", "API", "SaaS", "CLI", "Library",
    "Portfolio", "Brand Website", "Open Source", "Internal Tool",
    "Experimental", "Default Certification",
)

# Bounds keep detection deterministic and cheap on large trees.
_MAX_FILES = 5000
_MAX_DEPTH = 4
_SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv",
              "venv", "__pycache__", ".next", "target", "coverage"}
_MANIFEST_LIMIT = 200_000


def _read_text(path):
    try:
        data = Path(path).read_bytes()[:_MANIFEST_LIMIT]
    except OSError:
        return ""
    return data.decode("utf-8", errors="replace")


def _read_json(path):
    try:
        return json.loads(_read_text(path))
    except ValueError:
        return None


def detect_repository_profile(root):
    """Deterministic repository-type detection from observable evidence.

    Returns {"detected": profile|None, "evidence": [str], "scores": {...},
    "ambiguous": bool, "reason": str}. Only files/directories actually present
    are evidence; a model-supplied label is never consulted. A genuine tie
    between top candidates is ambiguous and yields detected=None.
    """
    evidence, scores = [], {}

    def add(points, profile, why):
        scores[profile] = scores.get(profile, 0) + points
        evidence.append(f"{profile}: {why} (+{points})")

    root = Path(root)
    if not root.is_dir():
        return {"detected": None, "evidence": ["target directory missing"],
                "scores": {}, "ambiguous": False,
                "reason": f"target is not a directory: {root}"}

    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        if len(rel_dir.parts) >= _MAX_DEPTH:
            dirnames[:] = []
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
        for name in sorted(filenames):
            files.append((rel_dir / name).as_posix())
            if len(files) >= _MAX_FILES:
                break
        if len(files) >= _MAX_FILES:
            break
    file_set = set(files)
    suffixes = {}
    for rel in files:
        suffixes[Path(rel).suffix.lower()] = suffixes.get(Path(rel).suffix.lower(), 0) + 1

    def has(name):
        return name in file_set

    pkg = _read_json(root / "package.json") if has("package.json") else None
    if isinstance(pkg, dict):
        deps = {}
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            if isinstance(pkg.get(key), dict):
                deps.update(pkg[key])
        dep_names = set(deps)
        if pkg.get("bin"):
            add(3, "CLI", "package.json declares bin")
        if dep_names & {"express", "fastify", "koa", "hono", "@hapi/hapi",
                        "@nestjs/core", "restify"}:
            add(3, "API", "server framework dependency")
        if dep_names & {"stripe", "next-auth", "@clerk/nextjs", "passport",
                        "@auth/core", "firebase-admin"}:
            add(2, "SaaS", "authentication/billing dependency")
        if dep_names & {"next", "react", "vue", "svelte", "@remix-run/react",
                        "gatsby", "astro"}:
            add(1, "Brand Website", "web frontend dependency")
        if pkg.get("main") or pkg.get("exports") or pkg.get("types"):
            add(2, "Library", "package entry points without bin")
        if pkg.get("private") is True and not (pkg.get("bin") or pkg.get("main")):
            add(1, "Internal Tool", "private package without publish entry points")

    manifest = _read_json(root / "manifest.json") if has("manifest.json") else None
    if isinstance(manifest, dict) and manifest.get("manifest_version"):
        add(5, "Browser Extension", "manifest.json with manifest_version")

    pyproject = _read_text(root / "pyproject.toml") if has("pyproject.toml") else ""
    setup_text = ""
    for name in ("setup.py", "setup.cfg"):
        if has(name):
            setup_text += _read_text(root / name)
    python_meta = pyproject + setup_text
    if python_meta:
        low = python_meta.lower()
        if re.search(r"\[project\.scripts\]|console_scripts|entry[_-]?points", low):
            add(3, "CLI", "declared console entry point")
        if any(dep in low for dep in ('"fastapi"', "'fastapi'", "fastapi",
                                     '"flask"', "flask", '"django"', "django")):
            add(3, "API", "Python web framework dependency")
        if has("pyproject.toml") or has("setup.py"):
            add(1, "Library", "Python package metadata")

    cargo = _read_text(root / "Cargo.toml") if has("Cargo.toml") else ""
    if cargo:
        if re.search(r"^\s*\[\[bin\]\]", cargo, re.M) or has("src/main.rs"):
            add(3, "CLI", "Rust binary target")
        if re.search(r"^\s*\[lib\]", cargo, re.M):
            add(2, "Library", "Rust library target")

    go_mod = _read_text(root / "go.mod") if has("go.mod") else ""
    if go_mod:
        if any(dep in go_mod for dep in ("gin-gonic", "labstack/echo", "gofiber")):
            add(3, "API", "Go web framework dependency")
        elif has("main.go"):
            add(2, "CLI", "Go main package")

    if has("index.html") or has("public/index.html"):
        add(2, "Brand Website", "static HTML entry point")
    if has("index.html") and (has("resume.md") or has("projects") or
                             any(r.startswith("projects/") for r in file_set)):
        add(2, "Portfolio", "static site with project/resume material")
    if has("openapi.yaml") or has("openapi.json") or has("swagger.json"):
        add(4, "API", "OpenAPI/Swagger contract")
    if has("Dockerfile") or has("docker-compose.yml") or has("compose.yaml"):
        add(1, "Enterprise", "container deployment manifest")
    if any(r.startswith(("k8s/", "helm/", "terraform/", ".github/workflows/"))
           for r in file_set):
        add(2, "Enterprise", "infrastructure/CI deployment evidence")
    if has("LICENSE") or has("LICENSE.md"):
        add(1, "Open Source", "license file")
    if has("EXPERIMENTAL.md"):
        add(3, "Experimental", "explicit experimental marker")

    counts = {k: v for k, v in sorted(suffixes.items()) if v}
    if counts.get(".html", 0) >= 3 and counts.get(".css", 0) >= 1:
        add(1, "Brand Website", f"web asset mix {counts}")
    if counts.get(".py", 0) and any(
            "argparse" in _read_text(root / r) or "click" in _read_text(root / r)
            for r in files if r.endswith(".py")) and not python_meta:
        add(1, "CLI", "ad-hoc argparse/click entry point")

    scores = {k: v for k, v in scores.items() if v > 0}
    if not scores:
        return {"detected": None, "evidence": evidence, "scores": {},
                "ambiguous": False,
                "reason": "no repository-type evidence observed"}
    best = max(scores.values())
    top = [p for p, score in scores.items() if score == best]
    if len(top) > 1:
        return {"detected": None, "evidence": evidence,
                "scores": dict(sorted(scores.items())), "ambiguous": True,
                "reason": f"ambiguous detection {sorted(top)}; fell back to Default"}
    return {"detected": top[0], "evidence": evidence,
            "scores": dict(sorted(scores.items())), "ambiguous": False,
            "reason": f"selected {top[0]!r} from {best} evidence point(s)"}


def resolve_profile_with_evidence(config=None, cli=None, target=None,
                                  justification=None):
    """Resolve a profile and bind it to repository evidence.

    Precedence stays config > cli > detection > default. A selected profile
    that differs from the detected one is a recorded mismatch: it requires an
    explicit justification, and a mismatch that weakens Security (selected
    profile marks it optional while the detected profile requires it) is
    refused here and must be authorized by the owner approval path instead.
    """
    detection = (detect_repository_profile(target) if target is not None
                 else {"detected": None, "evidence": [],
                       "scores": {}, "ambiguous": False,
                       "reason": "no target supplied; detection not attempted"})
    resolved = resolve_profile(config=config, cli=cli,
                               detected=detection["detected"])
    if detection["detected"] is None and resolved["source"] in ("config", "cli") \
            and PROFILE_SECURITY_POLICY[resolved["profile"]] == "optional":
        raise ProfileResolutionError(
            f"repository detection is {('ambiguous' if detection['ambiguous'] else 'inconclusive')} "
            f"({detection['reason']}); an Optional-Security profile "
            f"{resolved['profile']!r} cannot be selected without verified "
            "repository evidence and owner authorization")
    mismatch = None
    if detection["detected"] is not None and resolved["profile"] != detection["detected"]:
        mismatch = {"selected": resolved["profile"],
                    "detected": detection["detected"],
                    "selected_security": PROFILE_SECURITY_POLICY[resolved["profile"]],
                    "detected_security": PROFILE_SECURITY_POLICY[detection["detected"]]}
        mismatch["weakens_security"] = (
            mismatch["selected_security"] == "optional"
            and mismatch["detected_security"] == "mandatory")
        if not justification or not str(justification).strip():
            raise ProfileResolutionError(
                f"selected profile {resolved['profile']!r} differs from detected "
                f"{detection['detected']!r}; an explicit recorded justification is "
                "required (never silently weaken security)")
        if mismatch["weakens_security"]:
            raise ProfileResolutionError(
                f"selected profile {resolved['profile']!r} marks Security optional "
                f"while detected {detection['detected']!r} requires it; this "
                "weakening mismatch needs owner approval, not a text justification")
    return {**resolved, "detected_profile": detection["detected"],
            "detection_evidence": detection["evidence"],
            "detection_reason": detection["reason"],
            "detection_scores": detection["scores"],
            "profile_mismatch": mismatch,
            "profile_justification": (str(justification).strip()
                                      if justification else None),
            "security_policy": PROFILE_SECURITY_POLICY[resolved["profile"]]}


class ProfileResolutionError(Exception):
    """Invalid explicit profile input (fail-closed, never silent)."""


def canonical_profile(name):
    """Catalog spelling for *name* (case-insensitive), or None."""
    if not isinstance(name, str):
        return None
    lowered = name.strip().lower()
    for profile in PROFILES:
        if profile.lower() == lowered:
            return profile
    return None


def resolve_profile(config=None, cli=None, detected=None):
    """Resolve (profile, source, reason) by canonical precedence."""
    for label, value in (("config", config), ("cli", cli)):
        if value is None:
            continue
        canonical = canonical_profile(value)
        if canonical is None:
            raise ProfileResolutionError(
                f"unknown {label} profile {value!r}; explicit profiles must be "
                f"one of: {', '.join(PROFILES)}")
        return {"profile": canonical, "source": label,
                "reason": f"explicit {label} selection"}

    detected_values = []
    if detected is not None:
        items = detected if isinstance(detected, (list, tuple)) else [detected]
        for item in items:
            canonical = canonical_profile(item)
            if canonical and canonical not in detected_values:
                detected_values.append(canonical)
    if len(detected_values) == 1:
        return {"profile": detected_values[0], "source": "detected",
                "reason": "automatic detection (Project Classification Engine)"}
    if len(detected_values) > 1:
        return {"profile": DEFAULT_PROFILE, "source": "default",
                "reason": f"ambiguous detection {detected_values}; fell back to Default"}
    return {"profile": DEFAULT_PROFILE, "source": "default",
            "reason": "no explicit or detected profile; Default Certification"}


def validate_record(run):
    """Validate structured profile fields of an eval run record.

    Returns {"assessable": bool, "profile": ..., "source": ...}.
    Legacy records (no selected_profile/profile) are unassessable, never guessed.
    Raises ProfileResolutionError on present-but-invalid values.
    """
    profile = run.get("selected_profile") or run.get("profile")
    source = run.get("profile_source")
    if profile is None and source is None:
        return {"assessable": False, "profile": None, "source": None,
                "reason": "legacy record without structured profile fields"}
    if profile is None:
        raise ProfileResolutionError("profile_source present without selected_profile")
    canonical = canonical_profile(profile)
    if canonical is None:
        raise ProfileResolutionError(f"recorded selected_profile {profile!r} is not in the catalog")
    if source is not None and source not in SOURCES:
        raise ProfileResolutionError(f"recorded profile_source {source!r} invalid; expected one of {SOURCES}")
    return {"assessable": True, "profile": canonical, "source": source,
            "reason": "structured record"}


def _must_raise(label, fn):
    try:
        fn()
    except ProfileResolutionError:
        return
    raise AssertionError(f"{label} must raise ProfileResolutionError")


def self_test():
    # Precedence: config > cli > detected > default.
    assert resolve_profile(config="API", cli="SaaS", detected="Enterprise")["profile"] == "API"
    assert resolve_profile(config="API", cli="SaaS", detected="Enterprise")["source"] == "config"
    assert resolve_profile(cli="saas", detected="Enterprise")["profile"] == "SaaS"
    assert resolve_profile(cli="saas", detected="Enterprise")["source"] == "cli"
    assert resolve_profile(detected="Library")["source"] == "detected"
    assert resolve_profile()["profile"] == DEFAULT_PROFILE

    # Case-insensitive canonicalization of explicit names.
    assert resolve_profile(cli="api")["profile"] == "API"
    assert resolve_profile(config="default certification")["profile"] == DEFAULT_PROFILE

    # Invalid explicit profiles fail closed (never silent fallback).
    _must_raise("unknown config", lambda: resolve_profile(config="mvp"))
    _must_raise("unknown cli", lambda: resolve_profile(cli="does-not-exist"))
    _must_raise("non-string cli", lambda: resolve_profile(cli=42))

    # Detection: unknown/ambiguous/missing fall back to Default with reason.
    r = resolve_profile(detected="mvp")
    assert r["profile"] == DEFAULT_PROFILE and r["source"] == "default", r
    r = resolve_profile(detected=["API", "SaaS"])
    assert r["profile"] == DEFAULT_PROFILE and "ambiguous" in r["reason"], r
    r = resolve_profile(detected=["API", "api"])
    assert r["profile"] == "API" and r["source"] == "detected", r
    r = resolve_profile(detected=[])
    assert r["source"] == "default", r

    # Structured records: new validated, legacy unassessable, invalid rejected.
    assert validate_record({"run_id": "x"})["assessable"] is False
    assert validate_record({"selected_profile": "API", "profile_source": "cli"}) == \
        {"assessable": True, "profile": "API", "source": "cli", "reason": "structured record"}
    _must_raise("recorded non-catalog profile", lambda: validate_record(
        {"selected_profile": "mvp", "profile_source": "detected"}))
    _must_raise("recorded bad source", lambda: validate_record(
        {"selected_profile": "API", "profile_source": "guessed"}))
    _must_raise("source without profile", lambda: validate_record({"profile_source": "cli"}))

    # Every catalog profile has an explicit Security policy; only the five
    # catalog Optional Gates entries are optional (unknown is never optional).
    assert set(PROFILE_SECURITY_POLICY) == set(PROFILES)
    assert set(OPTIONAL_SECURITY_PROFILES) == {
        "Library", "CLI", "Open Source", "Internal Tool", "Experimental"}

    # Evidence-based detection: observable repository characteristics only.
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="profile_detection_"))
    try:
        cli_repo = tmp / "cli"
        (cli_repo).mkdir()
        (cli_repo / "package.json").write_text(json.dumps(
            {"name": "tool", "bin": {"tool": "index.js"}}), encoding="utf-8")
        d = detect_repository_profile(cli_repo)
        assert d["detected"] == "CLI" and d["evidence"], d

        lib_repo = tmp / "lib"
        (lib_repo).mkdir()
        (lib_repo / "package.json").write_text(json.dumps(
            {"name": "lib", "main": "index.js"}), encoding="utf-8")
        assert detect_repository_profile(lib_repo)["detected"] == "Library"

        api_repo = tmp / "api"
        (api_repo).mkdir()
        (api_repo / "pyproject.toml").write_text(
            '[project]\nname = "svc"\ndependencies = ["fastapi"]\n', encoding="utf-8")
        assert detect_repository_profile(api_repo)["detected"] == "API"

        ext_repo = tmp / "ext"
        (ext_repo).mkdir()
        (ext_repo / "manifest.json").write_text(
            json.dumps({"manifest_version": 3, "name": "x"}), encoding="utf-8")
        assert detect_repository_profile(ext_repo)["detected"] == "Browser Extension"

        web_repo = tmp / "web"
        (web_repo).mkdir()
        (web_repo / "index.html").write_text("<html></html>", encoding="utf-8")
        assert detect_repository_profile(web_repo)["detected"] == "Brand Website"

        tied = tmp / "tied"
        (tied).mkdir()
        (tied / "package.json").write_text(json.dumps(
            {"name": "t", "main": "i.js"}), encoding="utf-8")
        (tied / "index.html").write_text("<html></html>", encoding="utf-8")
        td = detect_repository_profile(tied)
        assert td["detected"] is None and td["ambiguous"] is True, td

        # Detection is recorded and drives the profile when none is supplied.
        r = resolve_profile_with_evidence(target=cli_repo)
        assert r["profile"] == "CLI" and r["source"] == "detected", r
        assert r["detected_profile"] == "CLI" and r["profile_mismatch"] is None, r
        assert r["security_policy"] == "optional", r

        # Explicit mismatch: justification required; weakening needs approval.
        _must_raise("unexplained mismatch", lambda: resolve_profile_with_evidence(
            cli="API", target=cli_repo))
        r = resolve_profile_with_evidence(cli="API", target=cli_repo,
                                          justification="API surface dominates")
        assert r["profile_mismatch"]["selected"] == "API", r
        assert r["profile_justification"] == "API surface dominates", r
        _must_raise("security-weakening mismatch", lambda: resolve_profile_with_evidence(
            cli="Library", target=api_repo, justification="trust me"))
        # A mismatch that keeps Security mandatory is recordable.
        r = resolve_profile_with_evidence(cli="SaaS", target=api_repo,
                                          justification="product shell")
        assert r["profile_mismatch"]["weakens_security"] is False, r

        # Inconclusive or ambiguous detection cannot select an
        # Optional-Security profile (no verified authorization exists).
        plain = tmp / "plain"
        plain.mkdir()
        _must_raise("optional profile on inconclusive detection",
                    lambda: resolve_profile_with_evidence(cli="Library", target=plain))
        for optional in OPTIONAL_SECURITY_PROFILES:
            _must_raise(f"optional profile {optional} on ambiguous detection",
                        lambda p=optional: resolve_profile_with_evidence(cli=p, target=tied))
        # Mandatory-Security profiles remain selectable with the reason recorded.
        r = resolve_profile_with_evidence(cli="API", target=plain)
        assert r["profile"] == "API" and r["detected_profile"] is None, r
        assert r["security_policy"] == "mandatory", r
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print("profile_resolution self-test OK (precedence, invalid explicit, detection fallback, records, evidence detection)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0

    def takes(flag):
        values = []
        i = 0
        while i < len(argv):
            if argv[i] == flag and i + 1 < len(argv):
                values.append(argv[i + 1])
                i += 2
            else:
                i += 1
        return values

    try:
        result = resolve_profile(
            config=takes("--config")[0] if "--config" in argv else None,
            cli=takes("--cli")[0] if "--cli" in argv else None,
            detected=takes("--detected") or None,
        )
    except ProfileResolutionError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 3
    print(json.dumps({"ok": True, **result}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
