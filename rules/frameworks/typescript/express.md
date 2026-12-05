---
id: TS-EXPRESS
dimension: framework
title: Express
extends: [TS]
globs: ["**/*.ts", "**/*.js"]
detect:
  contains:
    - file: package.json
      pattern: '"express"'
---

# Express

## Structure

- **TS-EXPRESS-001** (should): Organize the application in `src/` with `index.ts`, `app.ts` and the folders `config/`, `routes/`, `controllers/`, `services/`, `models/`, `middleware/` and `utils/`, with tests in `tests/`.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-001)

## Middleware

- **TS-EXPRESS-002** (should): Apply middleware in this order: security, parsing, logging, compression, routes, error handling.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-002)
- **TS-EXPRESS-003** (should): Type custom middleware parameters as `Request`, `Response` and `NextFunction`.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-003)
- **TS-EXPRESS-004** (should): Set security headers with `helmet`.

## Routing and controllers

- **TS-EXPRESS-005** (should): Organize routes by resource.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-005)
- **TS-EXPRESS-006** (should): Define routes in modules with `Router`.
- **TS-EXPRESS-007** (should): Apply validation middleware in the route definition, before the controller.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-007)
- **TS-EXPRESS-008** (should): Limit controllers to HTTP handling and delegate business logic to services.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-008)
- **TS-EXPRESS-009** (should): Return a consistent response structure from every controller.

## Error handling

- **TS-EXPRESS-010** (should): Handle errors in one centralized error-handling middleware.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-010)

## Testing

- **TS-EXPRESS-011** (should): Write integration tests with supertest.
  [Example](../../reference/frameworks/typescript/express.md#ts-express-011)
- **TS-EXPRESS-012** (should): Test every route and its error cases.
