# Deterministic diff-aware code review

`code_review.py` reviews an explicit Git change set with a bounded
deterministic Python rule registry. It binds every finding to actual
source bytes and emits a review artifact.

It is not an autonomous reasoning model, a complete static-analysis
platform, or a replacement for human review. A clean result means only
that the configured rules found nothing in their documented coverage.

## Where it lives

- Single implementation: `skills/final/scripts/engines/code_review.py`.
- Artifact: `final.code-review/1`, schema version `1`.

It reuses:

- `artifact_identity` confinement for working-tree bytes;
- the `semantic_map` for repository context and impact;
- the `validate_findings` schema for finding shape.

It never executes repository code, never writes repository files, and
creates no approval and does not authorize a lifecycle transition.

## Supported change-set modes

Exactly one of `--target` or `--working-tree` is required.

| Mode | CLI | Meaning |
|---|---|---|
| Base vs target commit | `--base REV --target REV` | Committed comparison |
| Base vs working tree | `--base REV --working-tree` | Working tree (staged + unstaged + untracked) |
| Merge-base vs target | `--base REV --target REV --merge-base` | Diff from the merge base |

The index is not reviewed separately in this version; `--working-tree`
intentionally includes staged and unstaged changes and untracked files.
Git rename/copy detection is recorded as metadata, not semantic identity.

## Supported languages

Python only, using the standard-library `ast` parser. Other source
languages (`javascript`, `typescript`, `go`, `rust`, `java`, `ruby`,
`php`, `c`, `cpp`, `csharp`, `kotlin`, `swift`, `shell`, `sql`) are
classified by name and recorded as unsupported; prose/config files remain
`text` and binary changes remain excluded without source findings. A change
set containing only unsupported source language(s) (with no Python source
changes) is **NOT REVIEWED** — never `COMPLETE`/`PARTIAL`-as-clean — with
the limitation "No rules for <language> yet; nothing was reviewed" for each
language.

## Semantic-map requirements

Before relationships are trusted, the semantic map artifact is checked
for schema, repository identity, target commit/dirty state, source
hashes, parser/analyzer identity, and configuration. A supplied map
that is stale, from another repository, or from another target is
rejected for relationship use.

When no valid target map exists, the exact reasons are recorded, stale
relationships are not used, only independent file-local rules continue,
and the review is marked partial — never complete.

## Rule registry

Every rule has a stable ID and version, category, severity,
classification, confidence, limitations, and false-positive
considerations. Local rules are deterministic AST checks. Rule set version: `2`.

| Rule | Category | Severity | Detects |
|---|---|---|---|
| `WU08-SEC-001` | Security | High | `eval()` / `exec()` / `compile()` / `__import__()` (including `builtins.*` & simple aliases) |
| `WU08-SEC-002` | Security | High | `pickle.load(s)` / `marshal.load(s)` / `shelve.open()` / `yaml.unsafe_load()` / `yaml.load()` without `SafeLoader`/`CSafeLoader` |
| `WU08-SEC-003` | Security | High | `subprocess.*(shell=True)` / `subprocess.getoutput()` / `subprocess.getstatusoutput()` |
| `WU08-SEC-004` | Security | High | `os.system()` / `os.popen()` |
| `WU08-SEC-005` | Security | Medium | Hardcoded credential-shaped assignment (`Name`, `AnnAssign`, attribute, dict literal); placeholder literals skipped and evidence redacted |
| `WU08-SEC-006` | Security | High | Dynamic SQL string construction (`f-string`, `.format()`, `%`, `+`) passed directly to `.execute()` / `.executemany()` |
| `WU08-SEC-007` | Security | Medium | Weak hash `hashlib.md5()` / `hashlib.sha1()` without `usedforsecurity=False` |
| `WU08-SEC-008` | Security | High | Disabled TLS verification (`requests.*`/`httpx.*` with `verify=False`, or `ssl._create_unverified_context()`) |
| `WU08-SEC-009` | Security | Medium | Insecure temporary file creation (`tempfile.mktemp()`) |
| `WU08-SEC-010` | Security | Medium | Unsafe stdlib XML parsing (`xml.etree.ElementTree`, `xml.dom.minidom`, `xml.sax` — `parse`/`fromstring`/`parseString`) |
| `WU08-ERR-001` | Error Handling | Medium | Exception handler containing only `pass` or `...` |
| `WU08-ERR-002` | Error Handling | Medium | Bare `except:` |
| `WU08-COR-001` | Correctness | Low | Statement after unconditional `return`/`raise`/`break`/`continue` |
| `WU08-CON-001` | Change Consistency | Medium | Removed definition still referenced by a mapped caller |

`WU08-ERR-001` (`except …: pass` / `...`) inside a `tests/` path is capped at
Informational severity; test paths are excluded by default regardless.

## Inline suppressions

Suppress a specific intentional finding inline with a strict, auditable comment:

```python
eval(expr)  # final: ignore WU08-SEC-001 -- sandboxed expression
# final: ignore WU08-SEC-003, WU08-SEC-007 -- legacy helper
subprocess.run(cmd, shell=True)
```

- A trailing inline comment applies only to the same line; a comment-only line
  applies only to the line immediately below.
- Blanket `# final: ignore` with no rule IDs is **rejected** and recorded as a
  limitation warning — it never suppresses findings.
- Every applied suppression is recorded in the artifact under
  `suppressions: [{file, line, rule_id, reason}]`, counted in the PR comment
  (`Suppressed: N`), and covered by the review digest, `validate`, and `replay`.

## Optional SARIF 2.1.0 import (`import_sarif.py`)

For multi-language coverage without writing language parsers, ingest SARIF
2.1.0 reports from external tools (Ruff, Bandit, Semgrep, ESLint, CodeQL,
`tsc`, etc.):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/import_sarif.py" import \
  --root . --sarif ruff.sarif semgrep.sarif \
  [--changed-files review.json | --base HEAD~1 [--target HEAD]] \
  --output /tmp/external-findings.json --force
```

It emits `final.sarif-import/1` with a canonical digest, tool inventory,
`counts` (`findings`, `rejected`, `filtered_out`), and `findings` validated
against `validate_findings`. Every finding is grounded against actual source
bytes under `--root` (`source_file_sha256`, bounded `excerpt`, verified line
bounds), rejects paths escaping `--root` or missing/out-of-bounds files as
limitations, and always uses `status: "Detected"` (never `"Confirmed"`).
SARIF levels map to `error` → `High`, `warning` → `Medium`, `note` → `Low`,
`none` → `Informational`.

Rules run only on added/changed lines for local findings. `WU08-CON-001`
is an impact finding on an unchanged caller line and is marked
`impact_finding: true`.

## Finding evidence

Each finding carries: canonical run-local ID plus `rule_id`/`rule_version`;
severity, classification, status, confidence from the rule; title,
description, and evidence; relative file path, side, start/end line and
AST columns when available; changed-line overlap and impact flag; bounded
source excerpt and source-file SHA-256; related files/symbols, target
identity, change-set digest, and semantic-map digest; all fields required
by the findings schema.

Findings are deduplicated by rule, file, side, line range, and evidence.
IDs are stable for identical inputs but are run-local, not cross-revision
symbol identity.

Severity is potential impact; confidence is evidence strength. No
numerical confidence percentages are used.

**Status vocabulary.** `Detected` is the status of evidence-checked static
rules: source bytes matched a pattern and the finding was validated against
those bytes, but no code was executed. `Needs Verification` marks a heuristic
impact finding. `Confirmed` is reserved for findings proven by execution or
direct reproduction and is never emitted by the deterministic rule engine.
`Potential Defect` is the static-analysis defect classification;
`Confirmed Defect` is reserved for a defect proven at runtime.

## Impact analysis

For each analyzed changed file that exists in the semantic map, the
artifact records affected files, truncation at the global traversal
budget, and removed-symbol impact findings. Deleted, unsupported,
unparsed, or map-unusable files record limitations instead. It never
claims the impact set contains every runtime-dependent component.

## Completeness and verdict

| Status | Meaning |
|---|---|
| `complete` | Valid identities, every changed supported file parsed, map usable, no truncation or limit breach, findings validated |
| `partial` | Safe analysis was possible but coverage is incomplete |
| `blocked` | Essential prerequisites prevented meaningful analysis |
| `invalid` | The change set or artifact violates the contract |
| `not-reviewed` | Only unsupported-language source was changed (verdict `NOT REVIEWED`); nothing was reviewed, so it is never clean |

The verdict records the review status, finding count, `reviewed_source_files`,
`no_changes`, and `clean`. `clean` means complete with zero findings; it
applies equally to a docs-only change set (zero analyzed source files),
because completeness already certifies that the entire change set was
processed under a usable map. `clean` is not an approval. `blocked` is
reserved for a change set with in-scope source that cannot be analyzed
and no more specific partial/invalid reason.

## Determinism and identity

- The change-set digest covers mode, base/target identity, and per-file
  old/new SHA-256 values.
- The canonical review digest excludes wall-clock time and run ID.
- Identical bytes, mode, map identity, analyzer/rule version, and
  configuration produce the same digest.
- Command output and timestamps are not claimed to be byte-reproducible.

## Validation and replay

`validate` independently checks schema, identities, the recomputed
change-set digest, source hashes, semantic-map digest, analyzer/rule
registry, configuration digest, finding rule IDs/versions/paths/lines/
columns/excerpts, canonical ID order and digest, and completeness/verdict
consistency.

`replay` re-executes the same review and compares canonical digests.
Validation alone does not prove that the analyzer originally ran;
replay does re-execute.

## Resource limits

- 5,000 changed files.
- 2 MiB per source file.
- 256 MiB total analyzed source (base + target).
- 10,000 findings.
- 50,000 impact entries globally.
- 256 MiB review artifact input.
- 20,000 diff lines before the bounded hash-multiset fallback.

Every breach is recorded and prevents a complete claim. Changed-line
ranges beyond 200 and removed-symbol caller lists beyond 20 are
recorded as truncated.

## Repository configuration (`.final.yml`)

A repository may place a `.final.yml` at its root to scope the review without
adding a dependency. All four keys are optional; an absent or empty file
means built-in behaviour, and a malformed file produces a warning recorded
in the artifact's `limitations` while the engine falls back to built-in
behaviour.

```yaml
# Path globs excluded from the analyzed change set (slash-separated).
# Test directories and fixtures are excluded by built-in default even
# without this file; listing them documents the exclusion.
ignore:
  - "tests/*"
  - "*/tests/*"
  - "fixtures/*"
  - "*/fixtures/*"
  - "test_*.py"
  - "vendor/*"
  - "*.log"
# Per-rule on/off switches using stable rule IDs from the registry above.
rules:
  WU08-SEC-001: off
  WU08-COR-001: on
# Minimum severity that makes the CLI/action fail. One of Critical, High,
# Medium, Low, Informational. The action's built-in default is High
# (deliberate, since 0.5.0): a High eval() finding fails the check.
# The CLI fails only when this key is set.
fail_on_severity: High
# Reporting cap on findings (in addition to the engine's 10,000 hard cap).
max_findings: 50
```

Ignored files are excluded before the change-set digest is computed, so the
digest and run ID reflect exactly what was reviewed. `rules: off` suppresses
the named rule's findings; `max_findings` truncates the canonical finding
list and records the cap limitation; `fail_on_severity` affects the CLI exit
code and the Review Action gate, not the artifact verdict. The normalized
config and any warnings are recorded in `run.config.final_yml` and covered
by the configuration digest.

## CLI

`${CLAUDE_SKILL_DIR}` is the directory containing the installed `final`
skill's `SKILL.md` (Claude Code sets it automatically; outside Claude Code,
set it to that absolute path). The script path never depends on the current
working directory.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" review --root . \
  --base HEAD~1 --target HEAD --output /tmp/review.json
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" review --root . \
  --base HEAD --working-tree --output /tmp/review.json --force
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" validate --artifact /tmp/review.json --root .
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" replay --artifact /tmp/review.json --root .
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" findings --artifact /tmp/review.json
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/code_review.py" impact --artifact /tmp/review.json
```

Exit codes: `0` complete and no findings crossing `fail_on_severity` in
`.final.yml`, `1` partial/blocked/invalid review or findings crossing that
threshold, `2` invalid input. `--output` must be outside the reviewed
repository and is written atomically through a non-symlink temporary file.

## What a clean review does not prove

It does not prove the code is defect-free, secure, tested, semantically
correct, or approved.
