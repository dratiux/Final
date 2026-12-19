#!/usr/bin/env python3
"""Generate host command surfaces from the canonical stage registry.

Single source of truth: specs/final/registry.json ("product" + "stages").
This tool renders:
  .opencode/commands/<command>.md          (OpenCode repo-local)
  hosts/opencode/commands/<command>.md     (byte mirror checked by the installer test)
  hosts/gemini/commands/<command>.toml     (Gemini CLI command wrappers)

It never touches the legacy /finalcode surfaces (retired separately) or the
plugin (which reads the same registry).

Usage:
    python3 scripts/generate-host-surfaces.py [--check] [--repo DIR] [--self-test]
Exit codes: 0 generated/clean - 1 drift in --check mode - 2 invalid registry.
"""
import argparse
import json
import sys
import tempfile

sys.dont_write_bytecode = True

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_registry(repo):
    sys.path.insert(0, str(Path(repo) / "skills" / "final" / "scripts"))
    try:
        from stage_registry import StageRegistry
    finally:
        sys.path.pop(0)
    return StageRegistry.load(Path(repo) / "specs" / "final" / "registry.json")


def _deps_text(entry, stages):
    deps = entry.get("dependencies") or []
    if not deps:
        return "none (first stage)"
    return ", ".join(f"`{d}` approved and valid" for d in deps)


def render_opencode(entry, stages, product=None):
    """Return the OpenCode command markdown for the product or one stage."""
    if entry is None:
        return (
            "---\n"
            "description: Final - orchestrate the eight-stage project lifecycle: establish intent, "
            "select the starting stage, coordinate approvals, and resume interrupted work\n"
            "---\n\n"
            "You are Final, the parent product and workflow orchestrator for the complete project "
            "lifecycle. Follow `skills/final/SKILL.md`.\n\n"
            "1. Load and validate the shared Project State when present "
            "(`skills/final/scripts/project_state.py`); inspect available project context "
            "(existing code, docs, prior stage artifacts).\n"
            "2. Establish intent: decide whether the user already has sufficiently defined "
            "requirements or needs guided Discovery. Never ask for information already available.\n"
            "3. Resolve the canonical stage registry (`skills/final/scripts/stage_registry.py --list`) "
            "and select the first stage whose prerequisites are not demonstrably satisfied. A skipped "
            "stage needs a recorded justification (satisfied or not applicable) and approval.\n"
            "4. Present the stage plan (run / skip / reopen, with reasons) and request approval before "
            "consequential work.\n"
            "5. Dispatch ONE stage at a time; the stage validates its prerequisites, produces artifacts "
            "and evidence, and updates Project State through the state engine.\n"
            "6. After each stage, report outputs, evidence, limitations, blockers and the next "
            "recommendation. Wait for explicit approval; never transition automatically.\n"
            "7. Resume interrupted work from Project State artifacts, never from assumed conversation "
            "memory.\n\n"
            "User request: $ARGUMENTS\n"
        )
    short = entry["stage_id"].split(".", 1)[1]
    contract_dir = entry["contract_file"].split("/", 1)[0]
    return (
        "---\n"
        f"description: Final {entry['display_name']} stage ({entry['order']} of 8) - run only this "
        "stage, then stop for approval\n"
        "---\n\n"
        f"Run only the Final {entry['display_name']} stage for this request.\n\n"
        "1. Load the shared Project State when present "
        "(`skills/final/scripts/project_state.py --state-dir <dir> show`) and never re-ask what it "
        "records.\n"
        f"2. Validate prerequisites: {_deps_text(entry, stages)}.\n"
        f"3. Follow `{entry['skill_path']}` and the contract "
        f"`specs/final/{contract_dir}/1.{contract_dir}.md`.\n"
        f"4. Produce the stage outputs and evidence; validate them with "
        f"`{Path(entry['skill_path']).parent}/scripts/{entry['script']}`.\n"
        "5. Report the stage result, outputs, evidence, blockers, Project State changes and the "
        "recommended next stage.\n"
        "6. Stop. Never start the next stage; it requires explicit user approval.\n\n"
        "Request: $ARGUMENTS\n"
    )


def _toml(value):
    return json.dumps(value, ensure_ascii=False)


def render_gemini(entry):
    if entry is None:
        return ("description = " + _toml("Final - orchestrate the eight-stage project lifecycle") + "\n"
                "prompt = " + _toml(
                    "Use the Final skill (skills/final/SKILL.md) to orchestrate this request across "
                    "the eight-stage lifecycle. Load Project State, establish intent, select the "
                    "starting stage, request approval at each boundary, and never auto-advance. "
                    "Request: {{args}}") + "\n")
    contract_dir = entry["contract_file"].split("/", 1)[0]
    return (
        "description = " + _toml(
            f"Final {entry['display_name']} stage ({entry['order']}/8): run only this stage") + "\n"
        "prompt = " + _toml(
            f"Run only the Final {entry['display_name']} stage. Follow {entry['skill_path']} and "
            f"specs/final/{contract_dir}/1.{contract_dir}.md. Validate prerequisites, produce outputs "
            "and evidence, update Project State through its engine, report the result and the "
            "recommended next stage, then stop without starting it. Request: {{args}}") + "\n"
    )


def planned_files(registry):
    """Map relative path -> exact bytes for every generated surface."""
    stages = {sid: registry.get(sid) for sid in registry.stage_ids}
    product = registry.product
    files = {}

    def add_pair(name, entry):
        content = render_opencode(entry, stages)
        files[f".opencode/commands/{name}.md"] = content
        files[f"hosts/opencode/commands/{name}.md"] = content
        files[f"hosts/gemini/commands/{name}.toml"] = render_gemini(entry)

    add_pair(product.get("command_name", "final"), None)
    for sid in registry.stage_ids:
        entry = stages[sid]
        add_pair(entry["command_name"], entry)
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
    class _Reg:
        stage_ids = ("final.discovery", "final.requirements")
        product = {"command_name": "final", "name": "Final"}

        def get(self, sid):
            i = self.stage_ids.index(sid) + 1
            deps = [] if i == 1 else [self.stage_ids[0]]
            return {"stage_id": sid, "order": i, "display_name": sid.split(".")[1].title(),
                    "description": "x", "command": f"/final-{sid.split('.')[1]}",
                    "command_name": f"final-{sid.split('.')[1]}",
                    "skill": f"final-{sid.split('.')[1]}",
                    "skill_path": f"skills/final-{sid.split('.')[1]}/SKILL.md",
                    "script": "stage.py", "contract": sid,
                    "contract_file": f"{sid.split('.')[1]}/1.{sid.split('.')[1]}.md",
                    "dependencies": deps}

    files = planned_files(_Reg())
    assert len(files) == 9  # 3 surfaces x (product + 2 stages)
    assert files[".opencode/commands/final.md"] == files["hosts/opencode/commands/final.md"]
    assert "final-requirements" in files[".opencode/commands/final-requirements.md"]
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
    print("generate-host-surfaces self-test OK (deterministic render, mirror parity, check-mode drift)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="generate-host-surfaces.py")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--repo", default=str(REPO_ROOT))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    try:
        registry = _load_registry(args.repo)
    except Exception as exc:
        print(f"registry error: {exc}", file=sys.stderr)
        return 2
    files = planned_files(registry)
    drift = apply(args.repo, files, check=args.check)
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
