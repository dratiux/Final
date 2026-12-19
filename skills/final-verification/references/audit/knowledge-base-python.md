# FinalCode Knowledge Base — Python

## Framework Detection Signals

| Signal | Confidence |
|--------|-----------|
| `pyproject.toml` or `setup.py` present | High |
| `requirements.txt` or `requirements*.txt` present | High |
| `.py` files present | Medium |
| Dockerfile with python base image | High |
| `Makefile` with pip/uv targets | Medium |
| Framework imports (`fastapi`, `flask`, `django`, `httpx`, `pydantic`) | High |

## Best Practices

### Error Handling

| Practice | Description |
|----------|-------------|
| Specific exceptions | Catch specific exception types, never bare `except:` or unqualified `except Exception` unless at a top-level boundary |
| Exception chaining | Use `raise X from e` to preserve the original traceback |
| Custom exceptions | Define domain exceptions inheriting from a base class for the project |
| Resource cleanup | Use `contextlib.contextmanager` or `with` blocks for open resources |

### Security

| Practice | Description |
|----------|-------------|
| Secrets in environment | Read secrets from environment variables or a secret manager; never commit credential values |
| Input validation | Validate external input; prefer pydantic models over raw dicts at trust boundaries |
| Parameterized queries | Use parameterized SQL via the driver or an ORM; never f-string concatenation |
| Deserialization safety | Never `pickle.loads` on untrusted data; use JSON for cross-boundary data |
| Dependency pinning | Pin dependencies in a lockfile; run `pip-audit` / `safety` in CI |

### Performance

| Practice | Description |
|----------|-------------|
| Caching | Use `functools.lru_cache` for pure expensive functions |
| Async I/O | Use `asyncio` for I/O-bound concurrency; never block the event loop |
| Lazy imports | Defer expensive third-party imports out of the hot path |
| Connection pooling | Reuse database/HTTP connections instead of opening per request |

### Style & Structure

| Practice | Description |
|----------|-------------|
| Typed API surface | Annotate public functions; `mypy` in strict mode for libraries |
| Docstrings | Use Google/RST docstrings for public modules and functions |
| Packaging | Prefer `pyproject.toml` + a modern build backend |
| Linting | Run Ruff (or Black + isort + Ruff) pre-commit and in CI |

## Known Anti-Patterns

### Error Handling

| Anti-Pattern | Issue | Fix |
|-------------|-------|-----|
| Bare `except:` or unqualified `except Exception` | Swallows bugs and system exits | Catch specific exception types; log and rethrow at boundaries |
| `except: pass` | Silent failure, untraceable data loss | Handle or log; never swallow silently |
| Missing `raise ... from e` | Loses root cause in tracebacks | Chain exceptions explicitly |
| Broad `finally` cleanup hiding errors | Masks the original exception | Reraise after cleanup or use try/else/finally properly |

### Security

| Anti-Pattern | Issue | Fix |
|-------------|-------|-----|
| Hardcoded secrets/credentials | Credential exposure (release blocker) | Move to environment variables or a secret manager |
| `DEBUG = True` shipped | Leaks stack traces and debug UI in production | Bind to environment; assert `False` in production |
| Unrestricted file upload/save | Path traversal, arbitrary execution | Validate, store outside web root, sanitize names |
| `eval` / `exec` on input | Code injection | Replace with a safe parser (json, ast.literal_eval) |
| SQL string concatenation | SQL injection | Use parameterized queries |

### Performance

| Anti-Pattern | Issue | Fix |
|-------------|-------|-----|
| Blocking I/O in async handlers | Event loop stalls, global latency | Use async drivers or offload to a thread pool |
| N+1 queries | Query explosion at scale | Eager loading, batch, or join |
| Per-request connection open | Exhaustion, latency | Use connection pooling |

## Common False Positives

### Pattern: Bare `except Exception` at a top-level boundary

**Observation:** `except Exception` in a handler
**Context:** Top-level request/cron boundary where recovery (log + generic 500) is intended
**Verdict:** Needs verification — acceptable at a documented boundary with logging and rethrow-as-HTTP-error; still a defect as a mid-call-site catch

### Pattern: `print` in a script

**Observation:** `print()` used for output
**Context:** CLI scripts and one-off utilities
**Verdict:** False positive — `print` is the correct output channel for CLI scripts; flag as Engineering Recommendation when used in application libraries (use `logging`)

### Pattern: Unpinned `requirements.txt`

**Observation:** `requests` without a version pin
**Context:** Internal tool with a lockfile, or a dev-only file that is regenerated
**Verdict:** Needs verification — pin production dependencies; a lockfile satisfies the requirement for the runtime set

### Pattern: Missing `__init__.py` in subpackages

**Observation:** A Python directory without `__init__.py`
**Context:** Python 3.3+ namespace packages are legitimate
**Verdict:** False positive when the package is intentionally a namespace package; otherwise verify packaging intent

## Idiomatic Patterns

### Settings via environment

```python
import os

class Settings:
    def __init__(self) -> None:
        self.debug: bool = os.getenv("APP_DEBUG", "0") == "1"
        self.database_url: str = os.environ["DATABASE_URL"]  # required, fail fast
```

### Typed fast-fail for required config

```python
def require(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(f"Required environment variable {key!r} is not set")
    return value
```

### Safe deserialization boundary

```python
import json

def parse_payload(raw: bytes) -> dict:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError("Malformed payload") from e
    if not isinstance(data, dict):
        raise ValueError("Payload must be an object")
    return data
```

### Exception chain at a boundary

```python
def handle(request) -> Response:
    try:
        return process(request)
    except ValueError as e:
        raise BadRequest("Invalid input") from e
    except TimeoutError as e:
        raise Unavailable("Upstream timeout") from e
```

## Version-Specific Considerations

### Python 3.8+

| Feature | Consideration |
|---------|---------------|
| `:=` walrus operator | Can obscure intent; flag when it buries a condition |
| Positional-only params `/` | Enforce stable call signatures in libraries |
| `typing.Protocol` | Structural typing for duck-typed interfaces |

### Python 3.10+

| Feature | Consideration |
|---------|---------------|
| `match`/`case` | Use for exhaustive value dispatch; not general branching |
| `X | Y` union syntax | Preferred over `typing.Union` |
| `ParamSpec` / `TypeVarTuple` | Advanced generics for decorators and variadics |

### Python 3.11+

| Feature | Consideration |
|---------|---------------|
| Exception groups | Raise/`except*` for parallel failure reporting |
| Improved `typing` | Better introspection and self-referential types |

## Integration Concerns

### Python + Framework (FastAPI / Flask / Django)

| Concern | Recommendation |
|---------|----------------|
| Error handling | Let the framework's error handler translate domain exceptions to HTTP status |
| Input validation | Use pydantic models at the API boundary, not inside handlers |
| Debug flag | `DEBUG` must be environment-driven and `False` in production |
| Health checks | Provide a liveness endpoint that does not hit the database |

### Python + Databases

| Concern | Recommendation |
|---------|----------------|
| Connection management | Use connection pooling (SQLAlchemy pool, pgbouncer) |
| Migrations | Use Alembic or Django migrations; never manual DDL |
| Query building | Use an ORM or query builder to avoid injection |
| Transactions | Explicit transaction boundaries; avoid autocommit sprawl |

### Python + CLI

| Concern | Recommendation |
|---------|----------------|
| Argument parsing | Use `argparse` / `click` with typed options |
| Exit codes | Use distinct exit codes for distinct failure classes |
| Output | `print` for data, `logging` (stderr) for diagnostics |
