# Repository semantic map

`semantic_map.py` builds a deterministic, machine-readable map of a
repository's static structure: files, Python symbols, import and call
relationships, dependency cycles, and analysis limits.

It is **not** a runtime call graph, a defect detector, or a certification
engine.

## Where it lives

- Single implementation: `skills/final/scripts/engines/semantic_map.py`.
- Artifact: `final.semantic-map/1`, schema version `1`.

It requires no workflow state and creates no approval and does not
authorize any lifecycle transition. Map persistence is an explicit
`build --output FILE` write; every other mode is read-only. Writing the
map inside the repository changes its working-tree state; prefer an
external output path.

## Supported languages and parsers

| Language | Parser | Status |
|---|---|---|
| Python | Standard-library `ast` | Supported |
| JavaScript / TypeScript, Markdown, JSON, TOML, YAML, shell, C, and other text | None bundled | Unsupported, recorded |
| Binary artifacts | None | Excluded, recorded |

Nothing is installed or downloaded. A language without a parser is
reported as unsupported or partially analyzed, never as fully mapped.

## Discovery and exclusions

- The root is a real directory; Git is used when available
  (`ls-files` plus non-ignored untracked files). Without Git, a bounded
  filesystem walk is used and the limitation is recorded.
- `--tracked-only` excludes untracked files and therefore requires Git
  metadata; it fails closed without Git.
- Excluded directories: `.git`, `__pycache__`, `node_modules`, virtual
  environments, `dist`, `build`, `.next`, coverage and tool caches.
- Binary suffixes are excluded.
- `--include`/`--exclude` globs refine selection; exclusion wins.
- Unsafe paths (absolute, `..`, NUL, backslash) are recorded as invalid.
- Every file gets an explicit disposition: analyzed, excluded, unsupported,
  unreadable, invalid, malformed-encoding, parse-error, or limit.
- Symlinks are never followed.

## Deterministic limits

- 20,000 analyzed files (50,000 inventory entries; 200,000 visited
  directories; depth 64).
- 2 MiB per source file.
- 256 MiB total analyzed source.
- 5,000 symbols per file.
- 200,000 relationships and calls.
- 500 dependency cycles.

Reaching a limit sets `completeness.truncated` and is recorded as a
warning; the map never claims complete analysis in that case.

## Symbol and dependency model (summary)

- Symbols have stable IDs derived from language, relative file, kind,
  qualified name, and ordinal. IDs are independent of line moves and
  discovery order; they change when a symbol is renamed or its file
  moves.
- Imports and calls are resolved by deterministic name rules (module
  index, package index, sibling basenames). Potential and unresolved
  relationships are never promoted to verified edges.
- Internal dependency cycles are recorded as strongly connected
  components.

## Map identity and freshness

The canonical digest is SHA-256 over the canonical JSON of the map,
excluding the `digest` field, the whole `repository` object, and
run-generated metadata. It includes file hashes, symbols,
dependencies, calls, parser/analyzer versions, and configuration.
`validate --map MAP --root REPO` rejects malformed maps, modified
maps, a different commit or dirty state, changed file sets, changed
source bytes, a changed parser version, a changed analyzer version,
or a changed configuration whose digest no longer matches. The digest
is not a signature and does not prove that symbols were derived from
the bytes.

## Impact queries

The CLI supports:

- direct and transitive dependents of a file;
- symbols defined in a file;
- callers of a resolved symbol;
- impact of a changed file: affected files, affected symbols,
  callers, unresolved-relationship count, and coverage limitations.

## CLI

`${CLAUDE_SKILL_DIR}` is the directory containing the installed `final`
skill's `SKILL.md` (Claude Code sets it automatically; outside Claude Code,
set it to that absolute path). The script path never depends on the current
working directory.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" build --root . --output /tmp/map.json
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" validate --map /tmp/map.json --root .
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" summary --map /tmp/map.json
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" symbols --map /tmp/map.json --file "${CLAUDE_SKILL_DIR}/SKILL.md"
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" deps --map /tmp/map.json --file "${CLAUDE_SKILL_DIR}/SKILL.md"
python3 "${CLAUDE_SKILL_DIR}/scripts/engines/semantic_map.py" impact --map /tmp/map.json --file "${CLAUDE_SKILL_DIR}/SKILL.md"
```

Exit codes: `0` ok, `1` map incomplete or invalid, `2` invalid input.

## Security boundary

Repository content is untrusted. The analyzer:

- never imports or executes repository code;
- never installs dependencies;
- invokes Git with fsmonitor, hooks, optional locks, and system/global
  config disabled, plus a scrubbed environment, timeout, and output
  bound;
- uses bounded reads and parser input limits;
- records per-file failures and continues;
- reports a map as incomplete when any eligible file fails or a limit
  is hit.

Remaining limitations: `ast` is a parser, not a type checker;
import/call resolution is name-based; dynamic behavior is not modeled.

## What the map does not prove

It does not prove runtime behavior, test coverage, security, code
quality, or that every dependency or caller was found.
