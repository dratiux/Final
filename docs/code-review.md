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

Python only, using the standard-library `ast` parser. JavaScript,
TypeScript, and other languages are recorded as unsupported; binary
changes are recorded without source findings. A change set containing only
unsupported source (for example a JavaScript-only diff) is **NOT
REVIEWED** — never `COMPLETE`/`PARTIAL`-as-clean — with the limitation
"No rules for javascript yet; nothing was reviewed".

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
considerations. Local rules are deterministic AST checks. Rule set
version: `1`.

| Rule | Category | Severity | Detects |
|---|---|---|---|
| `WU08-SEC-001` | Security | High | `eval()` / `exec()` |
| `WU08-SEC-002` | Security | High | `pickle.load(s)` / `yaml.load` |
| `WU08-SEC-003` | Security | High | `subprocess.*(shell=True)` |
| `WU08-SEC-004` | Security | High | `os.system()` |
| `WU08-SEC-005` | Security | Medium | Hardcoded credential-shaped assignment |
| `WU08-ERR-001` | Error Handling | Medium | Exception handler containing only `pass` |
| `WU08-ERR-002` | Error Handling | Medium | Bare `except:` |
| `WU08-COR-001` | Correctness | Low | Statement after unconditional `return`/`raise`/`break`/`continue` |
| `WU08-CON-001` | Change Consistency | Medium | Removed definition still referenced by a mapped caller |

`WU08-ERR-001` (`except …: pass`) inside a `tests/` path is capped at
Informational severity; test paths are excluded by default regardless.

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
