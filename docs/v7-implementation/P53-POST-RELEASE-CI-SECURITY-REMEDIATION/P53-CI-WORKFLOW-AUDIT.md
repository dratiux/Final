# P53 CI Workflow Audit

Workflow: `.github/workflows/ci.yml` (redesigned). Hosted runner: `ubuntu-latest`, Python 3.x, Node 20, unprivileged, no protected installation.

## 1. Step audit (deterministic job)

| Step | OS | Privileges | External deps | Filesystem | Network | Env assumptions | Deterministic | Type |
|---|---|---|---|---|---|---|---|---|
| checkout | ubuntu | none | actions/checkout | repo only | GitHub | none | yes | setup |
| setup-python | ubuntu | none | actions/setup-python | runner toolcache | GitHub | none | yes | setup |
| setup-node | ubuntu | none | actions/setup-node | runner toolcache | GitHub | none | yes | setup |
| Skill integrity | ubuntu | none | Python stdlib | repo | none | repo checkout | yes | unit |
| Stage registry | ubuntu | none | stdlib | repo | none | repo checkout | yes | unit |
| Script self-tests | ubuntu | none | stdlib; node for none | temp dirs | none | **must not need a protected root** (fixed) | yes | unit |
| Host surfaces | ubuntu | none | stdlib | repo | none | repo checkout | yes | unit |
| Identity scan | ubuntu | none | stdlib | repo | none | repo checkout | yes | unit |
| Link check | ubuntu | none | stdlib | repo | none | repo checkout | yes | unit |
| Version sync | ubuntu | none | stdlib | repo | none | git tag optional | yes | unit |
| Release docs | ubuntu | none | stdlib | repo | none | repo checkout | yes | unit |
| Plugin tests | ubuntu | none | Node 20 | repo | none | none | yes | unit |
| Benchmark regression | ubuntu | none | stdlib | temp output | none | repo checkout | yes | unit |
| Tiny-app pipeline | ubuntu | none | stdlib | temp output | none | repo checkout | yes | unit |
| Candidate gate | ubuntu | none | stdlib | repo | none | no candidate expected | yes | release-gate |
| Spec drift | ubuntu | none | stdlib | repo | none | repo checkout | yes | unit |

## 2. Integration job

| Aspect | Design |
|---|---|
| Runner | `${{ vars.FINAL_SECURITY_RUNNER || 'ubuntu-latest' }}` |
| Qualification | Checks for `/usr/local/lib/final-trusted`; sets `qualified` output |
| Execution | Runs only when qualified |
| Unqualified result | `SKIPPED_ENVIRONMENT_NOT_QUALIFIED` (notice annotation), never a pass |
| Required context | `FINAL_SECURITY_INTEGRATION_REQUIRED` variable; when `true`, a skip blocks the aggregate |

## 3. Aggregate semantics

| Condition | Result |
|---|---|
| Deterministic job fails | `FAIL` |
| Integration runs and fails | `FAIL` |
| Integration skipped and required | `BLOCKED` (workflow fails) |
| Integration skipped and not required | `PASS_WITH_INTEGRATION_SKIPPED` (explicit in the summary) |
| All pass | `PASS` |

The summary is machine-readable JSON. A skipped mandatory integration can never make the workflow green.

## 4. Other findings

- The deterministic loop previously re-ran `skills/final/scripts/*.py` twice through overlapping globs; the workflow now enumerates disjoint globs.
- The plugin test now runs explicitly with Node set up.
- The integration test lives outside the deterministic globs (`engines/integration/`), so it cannot be collected accidentally.
