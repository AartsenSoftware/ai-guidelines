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

## Application structure

- **PY-FASTAPI-001** (should): Group endpoints by resource in `APIRouter` modules and include them in the application; keep the main module to wiring.
- **PY-FASTAPI-002** (should): Start and stop shared resources in a `lifespan` handler, not at module level and not with the deprecated `on_event` hooks.

## Requests and responses

- **PY-FASTAPI-003** (must): Declare request bodies, query parameters and path parameters with type annotations or Pydantic models; never parse the raw request by hand. This applies BASE-SEC-004.
- **PY-FASTAPI-004** (must): Declare a `response_model` or a return annotation on every endpoint, using a separate output model so internal fields are never returned.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-004)
- **PY-FASTAPI-005** (should): Set the success status code in the route decorator, such as `status_code=201` for a created resource.
- **PY-FASTAPI-006** (should): Report a client error by raising `HTTPException` with a specific status code; never return an error payload with status 200.

## Dependencies and security

- **PY-FASTAPI-007** (should): Provide database sessions, settings and the current user through `Depends`, declared with `Annotated`.
- **PY-FASTAPI-008** (must): Enforce authentication and authorisation in a dependency attached to the router or the endpoint. This applies BASE-SEC-007.
- **PY-FASTAPI-009** (should): Read configuration through one settings class based on `pydantic-settings`, not through `os.environ` calls spread over the code.
- **PY-FASTAPI-010** (must): List the allowed origins explicitly in the CORS middleware of an API that uses cookies or credentials; never allow `*` there.

## Async

- **PY-FASTAPI-011** (must): Declare an endpoint `async def` only when everything it awaits is non-blocking; use `def` for code that calls blocking libraries. This applies PY-CONC-001.
  [Example](../../reference/frameworks/python/fastapi.md#py-fastapi-011)

## Testing

- **PY-FASTAPI-012** (should): Test endpoints through `TestClient` or `httpx.AsyncClient`, replacing external services with `app.dependency_overrides`.
