---
id: PY-FASTAPI
dimension: framework
title: FastAPI
extends: [PY]
globs: ["**/*.py"]
detect:
  contains:
    - file: pyproject.toml
      pattern: fastapi
    - file: requirements*.txt
      pattern: fastapi
---

# FastAPI

## Project structure

- **PY-FASTAPI-001** (should): Lay out the application as `app/main.py`, `app/config.py` and `app/dependencies.py` with the packages `models/`, `routers/`, `services/` and `db/`.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-001)
- **PY-FASTAPI-002** (should): Manage database migrations with Alembic.

## Endpoints

- **PY-FASTAPI-003** (should): Declare endpoints and other code that does I/O (database, HTTP, file I/O) with `async def`.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-003)
- **PY-FASTAPI-004** (should): Declare CPU-bound endpoints with plain `def`.
- **PY-FASTAPI-005** (should): Define separate Pydantic models for the request, the response and internal use.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-005)
- **PY-FASTAPI-006** (should): Validate every path, query and body parameter with constraints in `Path`, `Query` or `Field`.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-006)
- **PY-FASTAPI-007** (should): Provide database sessions, authentication, token validation, pagination and other shared logic through `Depends()` dependencies.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-007)
- **PY-FASTAPI-008** (should): Return consistent error responses through global exception handlers registered with `@app.exception_handler`.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-008)
- **PY-FASTAPI-009** (should): Document the API with OpenAPI.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-009)

## Database and authentication

- **PY-FASTAPI-010** (should): Access the database with async SQLAlchemy, using `create_async_engine` and `async_sessionmaker`.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-010)
- **PY-FASTAPI-011** (should): Authenticate clients with JWT tokens.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-011)

## Testing

- **PY-FASTAPI-012** (should): Test endpoints with `TestClient`.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-012)
- **PY-FASTAPI-013** (should): Run endpoint tests against an in-memory database such as `sqlite:///:memory:`.
- **PY-FASTAPI-014** (should): Replace dependencies in tests through `app.dependency_overrides`.
