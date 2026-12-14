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
    print("profile_resolution self-test OK (precedence, invalid explicit, detection fallback, records)")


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
