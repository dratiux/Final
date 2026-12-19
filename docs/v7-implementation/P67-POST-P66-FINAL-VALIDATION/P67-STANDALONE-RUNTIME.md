# P67 Standalone Runtime Acceptance

Executed from `/tmp/opencode/p66-project` (outside the Final repository) against the installed skill `~/.agents/skills/final`, plus repository-mode checks.

| # | Test | Command / procedure | Environment | Exit | Result | Status |
|---|---|---|---|---|---|---|
| 1 | Global skill discovery | inspect `~/.agents/skills/final/SKILL.md` | OpenCode host, v2.5.1 | 0 | present and loaded | **PASS** |
| 2 | Registry from packaged copy | `resolve_registry() == PACKAGED_REGISTRY` | installed skill | — | True | **PASS** |
| 3 | `stage_runner --plan` outside repo | `stage_runner.py --state-dir state --plan` | installed skill | 0 | plan printed | **PASS** |
| 4 | Explicit `--repo` | `--repo /mnt/…/08_Code --plan` | installed skill | 0 | plan printed | **PASS** |
| 5 | Explicit `--registry` precedence | `--registry valid.json` with `$FINAL_STAGE_REGISTRY` missing | installed skill | 0 | explicit file used | **PASS** |
| 6 | `$FINAL_STAGE_REGISTRY` | env points to a valid copy | installed skill | 0 | used | **PASS** |
| 7 | Repository-layout fallback | run from the checkout | repository | 0 | resolves `specs/final/registry.json` | **PASS** |
| 8 | Eight-stage integrity | `stage_registry.py --list` | installed skill | 0 | 8 stages | **PASS** |
| 9 | Project State initialization | `project_state.py init` | installed skill | 0 | revision 1 | **PASS** |
| 10 | Project State validation | `validate --chain` | installed skill | 0 | valid | **PASS** |
| 11 | Missing registry | `$FINAL_STAGE_REGISTRY` missing | installed skill | 2 | clear error | **PASS (fail closed)** |
| 12 | Corrupt registry | non-JSON registry | installed skill | 2 | clear parse error | **PASS (fail closed)** |
| 13 | Invalid manifest | corrupt `stage-registry.json` copy | installed skill | 2 | clear parse error | **PASS (fail closed)** |
| 14 | Registry synchronization | `stage_registry.py --sync` | repository | 0 | packaged == canonical | **PASS** |
| 15 | Registry divergence detection | tampered packaged copy + `check_packaged_consistency` | repository | raises | detected with corrective message | **PASS** |
| 16 | No unintended stage execution | inspect state after `--plan` | installed skill | — | no stage record | **PASS** |
| 17 | No repository dependency | `resolve_registry()` outside repo | installed skill | — | packaged copy | **PASS** |

## Resolution precedence (verified)

`--registry` → `--repo` → `$FINAL_STAGE_REGISTRY` → detected repository layout → packaged copy.

The current working directory is never consulted. Missing or malformed resources never fall back to a different registry silently: the selected file is read and its error is reported.

## Notes

- Test 12 and 13 exercise the same code path (invalid JSON); both are recorded.
- A planning command produced no stage record and did not modify any project file beyond state initialization from tests 9-10.
- Standalone `--validate` performs structural validation; repository-only file and packaged-consistency checks apply in repository mode (documented).
