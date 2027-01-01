# Worked example: Tiny project (`linecount.py`)

Profile: **`tiny`** — a single-file Python CLI helper that counts non-empty
lines in one or more files. Every stage is named and recorded, proportional
to the size of the work (roughly 1–2 screens total).

---

### 1. Discovery (`/final-discovery`)
- **Problem:** Quickly count non-empty, non-comment lines across text files without installing packages.
- **User:** Local developer on Python 3.9+.
- **Constraints:** Stdlib only; no recursive directory walk; exit `1` if a named file is missing.
- **Success signal:** `python3 linecount.py a.py b.py` prints per-file counts and a total.

### 2. Requirements (`/final-requirements`)
- **REQ-001 (Must):** Accept 1+ file paths on argv; print `<count> <path>` per file and `<total> total`.
- **REQ-002 (Must):** Skip blank lines and lines starting with `#` after stripping leading whitespace.
- **REQ-003 (Must):** On a missing path, print an error to `stderr` and exit `1`.

### 3. Architecture (`/final-architecture`)
Single module `linecount.py` using `sys.argv` and `pathlib.Path` (no external deps, no network, no writes).

### 4. Design (`/final-design`)
- CLI: `python3 linecount.py <file> [<file> ...]`
- No args → print usage to `stderr`, exit `2`.
- Missing file → `error: <path> not found` to `stderr`, exit `1`.
- Output: right-aligned integer, single space, POSIX path.

### 5. Planning (`/final-planning`)
1. Implement `count_lines(path)` and `main(argv)` in `linecount.py`. *(Covers REQ-001..003)*
2. Run manual test against a temp file, blank/comment lines, and a missing path.
3. Run `code_review.py` on the diff (optional sanity check).

### 6. Development (`/final-development`)
- **Changed:** `linecount.py` (added, 28 lines, `sha256:<recorded>`).
- **Tests run:**
  - `python3 linecount.py sample.py` → `pass` (printed `4 sample.py`, `4 total`, exit `0`).
  - `python3 linecount.py missing.py` → `pass` (printed error to stderr, exit `1`).
- **Deviations:** None.

### 7. Verification (`/final-verification`)
- **REQ-001..003:** Pass (observed outputs above).
- **Static review (`code_review.py`):** `COMPLETE`, `0` findings (`clean: true`).
- **Not evaluated:** Binary files, non-UTF-8 encodings, files >100 MiB.
- **Verdict:** `READY` (with stated limits).

### 8. Delivery (`/final-delivery`)
- **Artifact:** `linecount.py` (`sha256:<recorded>`).
- **Rollback:** Delete `linecount.py`.
- **Carried-forward limits:** UTF-8 text files only; no globbing or recursion.
