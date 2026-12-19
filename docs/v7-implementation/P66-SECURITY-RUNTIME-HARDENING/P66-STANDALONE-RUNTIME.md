# P66 Standalone Runtime

## 1. Original failure (reproduced against the installed skill)

```
$ python3 ~/.agents/skills/final/scripts/stage_runner.py --state-dir state --plan
stage-runner error: cannot read registry /home/dratiux/.agents/specs/final/registry.json:
  [Errno 2] No such file or directory
exit: 2
$ ... --repo /mnt/nubiria/Projects/Final/08_Code --plan
(same error)
```

Resolved paths before the fix: `REPO_ROOT = /home/dratiux/.agents`,
`DEFAULT_REGISTRY = /home/dratiux/.agents/specs/final/registry.json` (missing).

## 2. Root cause

`stage_registry.py` derived the registry from `Path(__file__).resolve().parents[3]`, which is the repository root in a checkout (`<repo>/skills/final/scripts/…`) but `~/.agents` in a global installation (`~/.agents/skills/final/scripts/…`). `stage_runner.py` always called `StageRegistry.load()` without forwarding `--repo`.

## 3. Resource-resolution design

Precedence (`resolve_registry`, never uses the current working directory):

1. `--registry PATH`
2. `--repo DIR` → `DIR/specs/final/registry.json`
3. `$FINAL_STAGE_REGISTRY`
4. Repository layout detected from the skill's own location (`<repo>/skills/final` → `<repo>/specs/final/registry.json`)
5. Packaged copy: `<skill>/references/stage-registry.json`

Failure to read the selected file raises a clear `RegistryError` (exit 2). Invalid JSON fails with the parse error.

## 4. Packaging changes

- `skills/final/references/stage-registry.json` is shipped inside the skill (byte-identical copy of `specs/final/registry.json`).
- `stage_registry.py --sync` refreshes it; `--validate` in repository mode fails if the two differ (no divergent registry copies).
- `stage_runner.py` forwards `--repo` to every registry load (`plan`, `check`, `begin`, `finish`, `skip`, `next`).

## 5. Standalone test results (skill copied outside any repository)

| Test | Result |
|---|---|
| `stage_runner --plan` outside repository | PASS (exit 0) |
| Explicit `--repo` override | PASS |
| Registry lists 8 stages | PASS |
| Project State init + validate | PASS |
| Missing registry | Clear fail-closed error, exit 2 |
| Invalid manifest | Clear JSON parse error, exit 2 |
| No unintended stage execution | PASS (no stage record produced) |
| No repository dependency | PASS (`resolve_registry()` returns the packaged copy) |

## 6. Installed-copy verification (after reinstall)

`~/.agents/skills/final` contains `references/stage-registry.json`, byte-identical to the canonical packaged copy, and the corrected `security-gate.md`. All standalone acceptance tests pass against this installed copy (see `P66-VALIDATION-MATRIX.md`).

## 7. Repository-mode compatibility

In the repository, resolution selects `specs/final/registry.json`; `stage_registry.py --validate` checks the 8 stages, declared files, and packaged consistency. All 43 deterministic self-tests pass.
