# P55 CI Failure Remediation

## 1. Defect found

While reproducing the candidate in a **fresh Git worktree**, the release evidence run reported:

```
T-INTEGRITY: fail
```

Root cause: `skills/final/scripts/engines/validate_skill_integrity.py` detected the repository root with

```python
if os.path.isdir(os.path.join(p, ".git")):
    return p
```

In a linked worktree (and in a submodule), `.git` is a **file** containing `gitdir: …`, so `_repo_root` returned `None`. Repo-relative references (`skills/…`, `specs/…`) then appeared broken and the integrity check failed. The same defect would affect any contributor or CI checkout that uses a worktree.

## 2. Correction

Commit `5f8382d`:

```python
# .git is a directory in a normal checkout and a file in a Git
# worktree or submodule; both are valid repository roots.
if os.path.exists(os.path.join(p, ".git")):
    return p
```

Regression assertion added to the validator's self-test: a temporary tree with a `.git` **file** must resolve as the repository root.

## 3. Verification

| Check | Result |
|---|---|
| `validate_skill_integrity.py --self-test` | pass (including the new worktree case) |
| Validator in the main checkout | pass |
| Validator in a fresh worktree (with the fix) | pass |
| Release evidence in a fresh worktree at `5f8382d` | `status: complete`, 16/16 checks pass |

## 4. Consequences

- The P54 candidate `4a0890b` and its subject `sha256:36600b4a…` are **superseded**.
- New candidate `5f8382d`, new subject `sha256:9a3bc8df…`, new evidence `sha256:ec168473…`, Delivery reevaluated to `READY_FOR_OWNER_APPROVAL`.
- No failure was suppressed, no test skipped, no security assertion weakened. The fix makes validation stricter (correct repo-root detection), not looser.
