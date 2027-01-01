#!/usr/bin/env python3
"""Generate the OpenCode and Gemini CLI command surfaces.

Single source of truth: the stage table below (the nine commands: the
parent `final` plus the eight stages). This tool renders:
  .opencode/commands/<command>.md          (OpenCode repo-local)
  hosts/opencode/commands/<command>.md     (byte mirror checked by the installer test)
  hosts/gemini/commands/<command>.toml     (Gemini CLI command wrappers)

The rendered surfaces are thin: they point at the skill SKILL.md files.
They contain no capability logic, no lifecycle state, and no approval.

Usage:
    python3 scripts/generate-host-surfaces.py [--check] [--self-test]
Exit codes: 0 generated/clean - 1 drift in --check mode - 2 invalid input.
"""
import argparse
import json
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# command -> (stage order or None, display name, skill path, recommended next stage text)
STAGE_TABLE = [
    ("final", None, "Final", "skills/final/SKILL.md",
     "the recommended next stage after each stage; the owner decides whether to continue"),
    ("final-discovery", 1, "Discovery", "skills/final-discovery/SKILL.md", "**Requirements**"),
    ("final-requirements", 2, "Requirements", "skills/final-requirements/SKILL.md", "**Architecture**"),
    ("final-architecture", 3, "Architecture", "skills/final-architecture/SKILL.md", "**Design**"),
    ("final-design", 4, "Design", "skills/final-design/SKILL.md", "**Planning**"),
    ("final-planning", 5, "Planning", "skills/final-planning/SKILL.md", "**Development**"),
    ("final-development", 6, "Development", "skills/final-development/SKILL.md", "**Verification**"),
    ("final-verification", 7, "Verification", "skills/final-verification/SKILL.md", "**Delivery**"),
    ("final-delivery", 8, "Delivery", "skills/final-delivery/SKILL.md",
     "the end of the eight stages"),
]


def _toml(value):
    return json.dumps(value, ensure_ascii=False)


def _skill_lookup(skill_path):
    return (
        f"Load `{skill_path}` from the first path that exists: "
        f"`./.agents/{skill_path}`, `./{skill_path}`, "
        f"or the host's global skills directory (`{skill_path}`)"
    )


def opencode_product_md():
    return (
        "---\n"
        'description: "Final - the eight-stage project workflow entry point"\n'
        "---\n\n"
        f"You are Final, the parent workflow. {_skill_lookup('skills/final/SKILL.md')}.\n\n"
        "1. Read the parent skill's instructions and the request.\n"
        "2. Establish intent from the request and the repository context.\n"
        "3. Select the starting stage from the project context.\n"
        "4. Run one stage at a time; after each stage, report the result and the recommended next stage, then stop for the owner to decide.\n"
        "5. Never auto-advance; never start the next stage on your own.\n\n"
        "User request: $ARGUMENTS\n"
    )


def _step3(next_text):
    if next_text == "the end of the eight stages":
        return "3. Report the result and the outputs; this is the end of the eight stages."
    return f"3. Report the result and the outputs; the recommended next stage is {next_text}."


def opencode_stage_md(entry):
    command, order, display, skill_path, next_text = entry
    order_text = f"({order} of 8)" if order else ""
    description = (f"Final {display} stage {order_text} - "
                   "run only this stage, then stop for the owner to decide") \
        if order else "Final - the eight-stage project workflow entry point"
    lines = [
        "---",
        f"description: {json.dumps(description)}",
        "---",
        "",
        f"Run only the Final {display} stage for this request.",
        "",
        f"1. {_skill_lookup(skill_path)}.",
        f"2. Do the {display.lower()} process as written there.",
        _step3(next_text),
        "4. Stop. Never start the next stage on your own.",
        "",
        "Request: $ARGUMENTS",
        "",
    ]
    return "\n".join(lines)


def gemini_product_toml():
    return (
        "description = " + _toml("Final - the eight-stage project workflow entry point") + "\n"
        "prompt = " + _toml(
            f"You are Final, the parent workflow. {_skill_lookup('skills/final/SKILL.md')}. "
            "Establish intent from the request and the repository context, "
            "select the starting stage from the project context, run one stage "
            "at a time; after each stage, report the result and the "
            "recommended next stage, then stop for the owner to decide. "
            "Never auto-advance. Request: {{args}}") + "\n"
    )


def _step3_sentence(next_text):
    if next_text == "the end of the eight stages":
        return "Report the result and the outputs; this is the end of the eight stages"
    return f"Report the result and the outputs; the recommended next stage is {next_text}"


def gemini_stage_toml(entry):
    command, order, display, skill_path, next_text = entry
    prompt = (
        f"Run only the Final {display} stage for this request. "
        f"{_skill_lookup(skill_path)}. "
        f"Do the {display.lower()} process as written there. "
        + _step3_sentence(next_text)
        + ". Then stop without starting the next stage. "
        + "Request: {{args}}"
    )
    return (
        "description = " + _toml(f"Final {display} stage ({order}/8): run only this stage") + "\n"
        "prompt = " + _toml(prompt) + "\n"
    )


def planned_files():
    """Map relative path -> exact bytes for every generated surface."""
    files = {}
    files[".opencode/commands/final.md"] = opencode_product_md()
    files["hosts/opencode/commands/final.md"] = files[".opencode/commands/final.md"]
    files["hosts/gemini/commands/final.toml"] = gemini_product_toml()
    for entry in STAGE_TABLE:
        command = entry[0]
        if entry[1] is None:
            continue  # the product command is rendered separately
        content = opencode_stage_md(entry)
        files[f".opencode/commands/{command}.md"] = content
        files[f"hosts/opencode/commands/{command}.md"] = content
        files[f"hosts/gemini/commands/{command}.toml"] = gemini_stage_toml(entry)
    return files


def apply(root, files, check=False):
    drift = []
    for rel, content in sorted(files.items()):
        path = Path(root) / rel
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                drift.append(rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return drift


def self_test():
    files = planned_files()
    assert len(files) == 3 * len(STAGE_TABLE)
    assert files[".opencode/commands/final.md"] == files["hosts/opencode/commands/final.md"]
    assert ".opencode/commands/final-discovery.md" in files
    assert "./.agents/skills/final/SKILL.md" in files[".opencode/commands/final.md"]
    assert "./.agents/skills/final-discovery/SKILL.md" in files["hosts/gemini/commands/final-discovery.toml"]
    assert "{{args}}" in files["hosts/gemini/commands/final-discovery.toml"]
    tmp = Path(tempfile.mkdtemp(prefix="final_surfaces_"))
    try:
        assert apply(tmp, files, check=True) == sorted(files)  # nothing exists yet
        apply(tmp, files)
        assert apply(tmp, files, check=True) == []
        target = tmp / ".opencode/commands/final.md"
        target.write_text("tampered\n", encoding="utf-8")
        assert apply(tmp, files, check=True) == [".opencode/commands/final.md"]
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print("generate-host-surfaces self-test OK "
          "(deterministic render, mirror parity, check-mode drift)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="generate-host-surfaces.py")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    files = planned_files()
    drift = apply(REPO_ROOT, files, check=args.check)
    if args.check:
        if drift:
            print("host surface drift: " + ", ".join(drift), file=sys.stderr)
            return 1
        print(f"host surfaces OK ({len(files)} files)")
    else:
        print(f"generated {len(files)} host surface files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
