#!/usr/bin/env python3
"""Canonical Final stage registry resolver (stdlib only).

Single reader of specs/final/registry.json's "stages" section. Final and the
stage commands resolve stage identity (ID, command, skill, contract,
dependencies, approval policy) through this module -- there is no second
hard-coded stage table anywhere.

Structural invariants enforced by validate():
  * "stages" exists with a "stages" object and an "order" list;
  * order is a permutation of the stage keys with unique 1..N positions;
  * stage_id matches the key and the canonical "final.<name>" form;
  * commands and command names are unique and consistent;
  * skill names, skill paths, contracts and primary artifacts are unique;
  * every referenced contract is registered in the top-level "contracts";
  * dependencies reference known stages and only earlier stages (DAG, no cycle).

Usage:
    python3 stage_registry.py --validate [--repo DIR]
    python3 stage_registry.py --list [--repo DIR]
    python3 stage_registry.py --resolve <id|command|short-name> [--repo DIR]
    python3 stage_registry.py --sync      # repo mode: refresh the packaged copy
    python3 stage_registry.py --self-test

Resolution never depends on the current working directory: a repository
checkout is detected from the skill's own location, and a standalone global
installation falls back to the packaged copy shipped in references/.

Exit codes: 0 ok - 2 invalid registry or input. Stdlib only.
"""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True

from pathlib import Path

# The skill's own root: <root>/skills/final (repository) or
# <agent-skills-dir>/final (standalone global installation).
SKILL_ROOT = Path(__file__).resolve().parents[1]
# Runtime-copy of the registry shipped inside the skill, so a global
# installation never needs a repository checkout.
PACKAGED_REGISTRY = SKILL_ROOT / "references" / "stage-registry.json"
ENV_REGISTRY = "FINAL_STAGE_REGISTRY"


def development_registry():
    """The repository registry when this skill is a checkout (<repo>/skills/final)."""
    candidate = SKILL_ROOT.parents[1] / "specs" / "final" / "registry.json"
    return candidate if candidate.is_file() else None


def resolve_registry(explicit=None, repo=None):
    """Deterministic registry resolution.

    Precedence: explicit path > explicit repository > $FINAL_STAGE_REGISTRY >
    repository layout detected from the skill location > packaged copy.
    The current working directory is never consulted.
    """
    if explicit:
        return Path(explicit)
    if repo:
        return Path(repo) / "specs" / "final" / "registry.json"
    env = os.environ.get(ENV_REGISTRY, "").strip()
    if env:
        return Path(env)
    dev = development_registry()
    if dev:
        return dev
    return PACKAGED_REGISTRY
STAGE_ID_RE = re.compile(r"^final\.[a-z][a-z0-9-]*$")
COMMAND_RE = re.compile(r"^/final-[a-z][a-z0-9-]*$")

REQUIRED_STAGE_FIELDS = (
    "stage_id", "order", "display_name", "description", "command", "command_name",
    "skill", "skill_path", "script", "contract", "contract_version", "contract_file",
    "primary_artifact", "stage_record", "dependencies", "applicability",
    "required_evidence", "approval_policy",
)


class RegistryError(Exception):
    """Raised when the stage registry is missing, malformed or inconsistent."""


def load_registry(path=None, repo=None):
    path = resolve_registry(path, repo)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise RegistryError(f"cannot read registry {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise RegistryError(f"registry {path} is not a JSON object")
    return data


def _stages_section(registry):
    section = registry.get("stages")
    if not isinstance(section, dict):
        raise RegistryError("registry has no 'stages' object")
    stages = section.get("stages")
    order = section.get("order")
    if not isinstance(stages, dict) or not stages:
        raise RegistryError("registry 'stages.stages' must be a non-empty object")
    if not isinstance(order, list) or sorted(order) != sorted(stages):
        raise RegistryError("registry 'stages.order' must list exactly the stage keys")
    return stages, order


def validate(registry):
    """Return a list of human-readable errors (empty when valid)."""
    errors = []
    try:
        stages, order = _stages_section(registry)
    except RegistryError as exc:
        return [str(exc)]

    contracts = registry.get("contracts")
    if not isinstance(contracts, dict):
        contracts = {}

    seen_commands, seen_skills, seen_contracts, seen_artifacts = {}, {}, {}, {}
    positions = []
    for key in order:
        entry = stages[key]
        if not isinstance(entry, dict):
            errors.append(f"{key}: stage entry is not an object")
            continue
        for field in REQUIRED_STAGE_FIELDS:
            if field not in entry:
                errors.append(f"{key}: missing required field {field!r}")
        sid = entry.get("stage_id")
        if sid != key:
            errors.append(f"{key}: stage_id {sid!r} does not match its key")
        if not isinstance(sid, str) or not STAGE_ID_RE.match(sid or ""):
            errors.append(f"{key}: invalid stage_id {sid!r}")
        pos = entry.get("order")
        positions.append(pos)
        command = entry.get("command")
        if not isinstance(command, str) or not COMMAND_RE.match(command or ""):
            errors.append(f"{key}: invalid command {command!r}")
        if command != f"/{entry.get('command_name')}":
            errors.append(f"{key}: command {command!r} does not match command_name")
        for field, seen in (("command", seen_commands), ("skill", seen_skills),
                            ("contract", seen_contracts),
                            ("primary_artifact", seen_artifacts)):
            value = entry.get(field)
            if value in seen:
                errors.append(f"{key}: duplicate {field} {value!r} (also {seen[value]})")
            seen[value] = key
        contract = entry.get("contract")
        if contract not in contracts:
            errors.append(f"{key}: contract {contract!r} is not registered in 'contracts'")
        deps = entry.get("dependencies")
        if not isinstance(deps, list):
            errors.append(f"{key}: dependencies must be a list")
            deps = []
        for dep in deps:
            if dep not in stages:
                errors.append(f"{key}: unknown dependency {dep!r}")
            elif stages[dep].get("order", 0) >= (pos or 0):
                errors.append(f"{key}: dependency {dep!r} must precede the stage")
        ap = entry.get("approval_policy")
        if not isinstance(ap, dict) or not ap.get("output") or not ap.get("transition"):
            errors.append(f"{key}: approval_policy must declare output and transition classes")

    if sorted(positions) != list(range(1, len(order) + 1)):
        errors.append(f"stage order values must be unique 1..{len(order)}, got {positions}")

    product = registry.get("product")
    if product is not None:
        if not isinstance(product, dict):
            errors.append("product must be an object")
        else:
            pcmd = product.get("command")
            if pcmd in seen_commands:
                errors.append(f"product command {pcmd!r} collides with a stage command")
            if product.get("lifecycle_stages") != len(order):
                errors.append("product.lifecycle_stages must equal the number of stages")
            if not product.get("name") or not product.get("command_name"):
                errors.append("product requires name and command_name")
    return errors


class StageRegistry:
    """Resolved view over the validated stage registry."""

    def __init__(self, registry):
        errors = validate(registry)
        if errors:
            raise RegistryError("; ".join(errors))
        self._raw = registry
        self._stages, self._order = _stages_section(registry)

    @classmethod
    def load(cls, path=None, repo=None):
        return cls(load_registry(path, repo))

    @property
    def stage_ids(self):
        return tuple(self._order)

    @property
    def product(self):
        return self._raw.get("product") or {}

    def get(self, stage_id):
        try:
            return self._stages[stage_id]
        except KeyError:
            raise RegistryError(f"unknown stage {stage_id!r}") from None

    def by_command(self, command):
        for entry in self._stages.values():
            if entry["command"] == command:
                return entry
        raise RegistryError(f"unknown stage command {command!r}")

    def resolve(self, token):
        """Resolve an ID, command, short name or skill name to a stage entry."""
        token = str(token or "").strip()
        candidates = {s: e for s, e in self._stages.items()}
        if token in candidates:
            return candidates[token]
        if token.startswith("/"):
            return self.by_command(token)
        for entry in self._stages.values():
            short = entry["stage_id"].split(".", 1)[1]
            if token in (short, entry["skill"]):
                return entry
        raise RegistryError(f"cannot resolve stage token {token!r}")

    def next_stage(self, stage_id):
        entry = self.get(stage_id)
        idx = self._order.index(stage_id)
        if idx + 1 >= len(self._order):
            return None
        return self._stages[self._order[idx + 1]]

    def previous_stage(self, stage_id):
        self.get(stage_id)
        idx = self._order.index(stage_id)
        return self._stages[self._order[idx - 1]] if idx > 0 else None

    def check_files(self, repo_root):
        """Verify every declared skill, contract and stage script exists."""
        root = Path(repo_root)
        errs = []
        for sid in self.stage_ids:
            entry = self.get(sid)
            for rel in (entry["skill_path"], f"specs/final/{entry['contract_file']}"):
                if not (root / rel).is_file():
                    errs.append(f"{sid}: missing {rel}")
            script = Path(entry["skill_path"]).parent / "scripts" / entry["script"]
            if not (root / script).is_file():
                errs.append(f"{sid}: missing {script}")
        return errs


def _fixture(order, stages, contracts):
    return {"contracts": contracts,
            "stages": {"registry_type": "final.stage-registry", "version": "1.0",
                       "order": order, "stages": stages}}


def self_test():
    import copy
    import tempfile

    def stage(i, name, deps, contract):
        return {
            "stage_id": f"final.{name}", "order": i, "display_name": name.title(),
            "description": f"{name} work.", "command": f"/final-{name}",
            "command_name": f"final-{name}", "skill": f"final-{name}",
            "skill_path": f"skills/final-{name}/SKILL.md",
            "script": f"{name}_stage.py",
            "contract": f"final.{contract}", "contract_version": "1",
            "contract_file": f"{contract}/1.{contract}.md",
            "primary_artifact": f"final.{name}-record/1",
            "stage_record": "final.stage-record/1", "dependencies": deps,
            "applicability": "always", "required_evidence": ["stage-record"],
            "approval_policy": {"output": ["A1"], "transition": ["A2"]},
        }

    contracts = {f"final.{n}": {"contract_id": f"final.{n}"}
                 for n in ("discovery", "requirements", "architecture")}
    good = _fixture(["final.discovery", "final.requirements", "final.architecture"],
                    {"final.discovery": stage(1, "discovery", [], "discovery"),
                     "final.requirements": stage(2, "requirements", ["final.discovery"], "requirements"),
                     "final.architecture": stage(3, "architecture", ["final.requirements"], "architecture")},
                    contracts)
    assert validate(good) == []

    reg = StageRegistry(good)
    assert reg.stage_ids[0] == "final.discovery"
    assert reg.resolve("/final-requirements")["order"] == 2
    assert reg.resolve("architecture")["stage_id"] == "final.architecture"
    assert reg.next_stage("final.discovery")["stage_id"] == "final.requirements"
    assert reg.previous_stage("final.discovery") is None
    assert reg.next_stage("final.architecture") is None
    try:
        reg.resolve("/final-design")
        raise AssertionError("unknown command must raise")
    except RegistryError:
        pass

    # Tamper matrix: each mutation must be rejected.
    def expect_error(mutate, label):
        bad = copy.deepcopy(good)
        mutate(bad)
        errs = validate(bad)
        assert errs, f"{label} must be rejected"
        try:
            StageRegistry(bad)
            raise AssertionError(f"{label} must not construct")
        except RegistryError:
            pass

    expect_error(lambda r: r["stages"]["stages"]["final.requirements"].update(contract="final.missing"),
                 "unregistered contract")
    expect_error(lambda r: r["stages"]["stages"]["final.requirements"].update(
        dependencies=["final.architecture"]), "forward dependency")
    expect_error(lambda r: r["stages"]["stages"]["final.requirements"].update(
        order=1, command="/final-discovery", command_name="final-discovery"), "duplicate command/order")
    expect_error(lambda r: r["stages"]["stages"]["final.requirements"].pop("approval_policy"),
                 "missing approval policy")
    expect_error(lambda r: r["stages"]["order"].pop(), "order/keys mismatch")
    expect_error(lambda r: r["stages"]["stages"]["final.architecture"].update(stage_id="final.wrong"),
                 "stage_id/key mismatch")
    expect_error(lambda r: r["stages"]["stages"]["final.requirements"].update(
        command="/bad-command", command_name="bad-command"), "invalid command")

    # Registry resolution precedence (never the current directory).
    import os
    work = Path(tempfile.mkdtemp(prefix="final_registry_"))
    try:
        explicit = work / "explicit.json"
        explicit.write_text("{}", encoding="utf-8")
        assert resolve_registry(explicit=explicit) == explicit
        assert resolve_registry(repo=work) == work / "specs" / "final" / "registry.json"
        old_env = os.environ.get(ENV_REGISTRY)
        os.environ[ENV_REGISTRY] = str(explicit)
        try:
            assert resolve_registry() == explicit
        finally:
            if old_env is None:
                os.environ.pop(ENV_REGISTRY, None)
            else:
                os.environ[ENV_REGISTRY] = old_env
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)
    # Missing registry file fails closed.
    try:
        load_registry(Path(tempfile.gettempdir()) / "does-not-exist-final-registry.json")
        raise AssertionError("missing registry must fail")
    except RegistryError:
        pass
    print("stage_registry self-test OK (order, uniqueness, contract refs, DAG, tamper matrix, resolution)")


def _opt(argv, name):
    return argv[argv.index(name) + 1] if name in argv else None


def check_packaged_consistency(dev_registry):
    """The packaged copy must be byte-identical to the canonical registry."""
    if not PACKAGED_REGISTRY.is_file():
        raise RegistryError(f"packaged registry missing: {PACKAGED_REGISTRY}")
    if PACKAGED_REGISTRY.read_bytes() != Path(dev_registry).read_bytes():
        raise RegistryError("packaged stage registry is out of sync with "
                            "specs/final/registry.json; run: stage_registry.py --sync")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    repo = _opt(argv, "--repo")
    explicit = _opt(argv, "--registry")
    try:
        if "--sync" in argv:
            dev = development_registry()
            if dev is None:
                raise RegistryError("--sync requires a repository checkout")
            PACKAGED_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dev, PACKAGED_REGISTRY)
            print(f"packaged registry synchronized from {dev}")
            return 0
        registry = StageRegistry.load(explicit, repo)
        if "--validate" in argv:
            dev = development_registry() if not (repo or explicit) else None
            if repo or explicit:
                dev_root = Path(repo) if repo else Path(explicit).parents[2]
                errors = registry.check_files(dev_root)
            elif dev is not None:
                check_packaged_consistency(dev)
                errors = registry.check_files(dev.parents[2])
            else:
                errors = []  # standalone: files live in the installed skill tree
            if errors:
                raise RegistryError("; ".join(errors))
            print(f"stage registry OK: {len(registry.stage_ids)} stages")
        elif "--list" in argv:
            for entry in registry._stages.values():
                print(f"{entry['order']}. {entry['stage_id']}  {entry['command']}  {entry['skill_path']}")
        elif "--resolve" in argv:
            token = argv[argv.index("--resolve") + 1]
            print(json.dumps(registry.resolve(token), indent=2, sort_keys=True))
        else:
            print("usage: stage_registry.py --validate | --list | --resolve TOKEN | --sync | --self-test")
            return 2
    except (RegistryError, IndexError) as exc:
        print(f"stage-registry error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
