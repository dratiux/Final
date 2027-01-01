# Worked example: Standard project (`GET /v1/bookmarks`)

Profile: **`standard`** — adding a paginated, authenticated bookmarks list
endpoint to an existing Python web API. Each stage produces concise,
traceable artifacts without heavyweight bureaucracy.

---

### 1. Discovery (`/final-discovery`)
- **Context:** Existing FastAPI + PostgreSQL service; users already create bookmarks via `POST /v1/bookmarks`.
- **Problem:** Clients need to list their own bookmarks in reverse-chronological order with stable pagination.
- **Constraints:** Reuse existing auth middleware and DB pool; p95 latency target <150 ms; no new third-party dependencies.
- **Open question resolved (owner):** Soft-deleted bookmarks are excluded by default (`DEC-001`).

### 2. Requirements (`/final-requirements`)
- **REQ-001 (Must):** `GET /v1/bookmarks?limit=20&cursor=<opaque>` returns only bookmarks owned by the authenticated user.
- **REQ-002 (Must):** Default `limit=20`, max `limit=100`; invalid values return `422`.
- **REQ-003 (Must):** Unauthenticated requests return `401`.
- **REQ-004 (Must):** Soft-deleted rows (`deleted_at IS NOT NULL`) are excluded.
- **REQ-005 (Should):** Response includes `next_cursor` (`null` on final page).

### 3. Architecture (`/final-architecture`)
- **Components:** `api/bookmarks.py` (route + validation) → `repo/bookmarks.py` (parameterized keyset query) → existing `bookmarks` table.
- **Key decision (ADR-001):** Keyset pagination on `(created_at DESC, id DESC)` instead of `OFFSET`, avoiding skipped/duplicated rows under concurrent writes.
- **Trust boundary:** `user_id` comes strictly from the verified auth context, never from query parameters.

### 4. Design (`/final-design`)
- **Request:** `GET /v1/bookmarks?limit=2&cursor=eyJ...`
- **Response (`200 OK`):**
  ```json
  {
    "items": [
      {"id": "bm_02", "url": "https://example.org", "created_at": "2027-01-01T00:00:00Z"}
    ],
    "next_cursor": "eyJ..."
  }
  ```
- **Errors:** `401` missing/invalid auth, `400` malformed cursor, `422` `limit < 1` or `limit > 100`.
- **Index:** Composite index `(user_id, created_at DESC, id DESC) WHERE deleted_at IS NULL`.

### 5. Planning (`/final-planning`)
1. Add DB migration for composite partial index *(REQ-004, latency)*.
2. Add parameterized `list_by_user(user_id, limit, cursor)` in `repo/bookmarks.py` *(REQ-001, REQ-004, REQ-005)*.
3. Add route handler and cursor validation in `api/bookmarks.py` *(REQ-002, REQ-003)*.
4. Add unit/integration tests covering ownership isolation, pagination stability, and error codes.
5. **Rollback:** Revert PR; the partial index is additive and safe to leave or drop separately.

### 6. Development (`/final-development`)
- **Changed files:** `migrations/004_bookmarks_idx.sql`, `repo/bookmarks.py`, `api/bookmarks.py`, `tests/test_bookmarks_list.py` (with SHA-256 recorded in manifest).
- **Tests run:** `pytest tests/test_bookmarks_list.py` → `pass` (9/9).
- **Deviation:** Malformed cursor returns `400` with structured error JSON instead of plain text (recorded).

### 7. Verification (`/final-verification`)
- **Acceptance matrix:** REQ-001..005 all mapped to passing test cases.
- **Deterministic review (`code_review.py`):** `COMPLETE`, `0` findings (parameterized SQL verified; no `WU08-SEC-006`).
- **Not evaluated:** Production-scale load test at >1M rows (deferred to staging).
- **Verdict:** `READY` (note: load test not evaluated).

### 8. Delivery (`/final-delivery`)
- **Release identity:** `v1.8.0` (commit `<sha>`).
- **Verification link:** Staging smoke test pending after deploy.
- **Rollback:** Revert commit + optional `DROP INDEX idx_bookmarks_user_created`.
- **Carried-forward limits:** Load test >1M rows not evaluated; cursor format is internal and unversioned.
