---
id: TS-REACT
dimension: framework
title: React
extends: [TS]
globs: ["**/*.tsx", "**/*.jsx"]
detect:
  contains:
    - file: package.json
      pattern: '"react"'
---

# React

## Components

- **TS-REACT-001** (should): Write components as function components with hooks.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-001)
- **TS-REACT-002** (should): Give each component its own folder with an `index.ts` barrel export, the component file, its test file and a `types.ts`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-002)

## Hooks

- **TS-REACT-003** (should): Use functional updates (`setCount(prev => prev + 1)`) when the new state derives from the previous state.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-003)
- **TS-REACT-004** (must): Never mutate state directly; change it through the state setter.
- **TS-REACT-005** (should): Include every dependency of a `useEffect` in its dependency array.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-005)
- **TS-REACT-006** (should): Return a cleanup function from a `useEffect` that subscribes to something.
- **TS-REACT-007** (should): Extract reusable logic into custom hooks.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-007)
- **TS-REACT-008** (should): Prefix the name of every custom hook with `use`.
- **TS-REACT-009** (should): Wrap expensive computations in `useMemo`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-009)
- **TS-REACT-010** (should): Wrap callbacks that need a stable identity in `useCallback`.
- **TS-REACT-011** (should): Use `useReducer` for complex state logic.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-011)
- **TS-REACT-012** (should): Type the actions of a `useReducer` as a discriminated union.

## State and data

- **TS-REACT-013** (should): Keep state local first, use Context for shared state and an external library for complex global state.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-013)
- **TS-REACT-014** (should): Manage server state with SWR or React Query.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-014)
- **TS-REACT-015** (should): Fetch data in Server Components.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-015)
- **TS-REACT-016** (should): Use Client Components (`'use client'`) for interactivity.

## Performance

- **TS-REACT-017** (should): Wrap components in `React.memo` to prevent unnecessary re-renders.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-017)
- **TS-REACT-018** (should): Split large components into separate bundles with `lazy` and `Suspense`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-018)
- **TS-REACT-019** (should): Avoid inline functions in JSX props; pass a handler created with `useCallback`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-019)
- **TS-REACT-020** (should): Avoid creating objects inline in JSX props; define them outside the component or with `useMemo`.

## Errors

- **TS-REACT-021** (should): Catch rendering errors with Error Boundaries.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-021)

## Forms

- **TS-REACT-022** (should): Build forms from controlled components.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-022)
- **TS-REACT-023** (should): Validate form input on submit.
- **TS-REACT-024** (should): Show validation errors after the user has interacted with the field.
- **TS-REACT-025** (should): Use React Hook Form for complex forms with validation.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-025)

## Routing and styling

- **TS-REACT-026** (should): Route single-page applications with React Router.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-026)
- **TS-REACT-027** (should): Route full-stack applications with the Next.js App Router.
- **TS-REACT-028** (should): Choose one styling approach for the project.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-028)
- **TS-REACT-029** (should): Use CSS Modules for scoped styles and Tailwind for utility-first styling.

## Accessibility

- **TS-REACT-030** (should): Use semantic HTML elements in JSX.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-030)
- **TS-REACT-031** (should): Add ARIA attributes to custom components that are not semantic elements.

## Testing

- **TS-REACT-032** (should): Test components with React Testing Library.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-032)
- **TS-REACT-033** (should): Query elements by role or label (`getByRole`, `getByLabelText`) instead of `container.querySelector` or `getByTestId`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-033)
- **TS-REACT-034** (should): Wait for asynchronous DOM updates with `waitFor`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-034)
- **TS-REACT-035** (should): Test custom hooks with `renderHook`.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-035)
- **TS-REACT-036** (should): Mock API calls in tests with MSW.
  [Example](../../reference/frameworks/typescript/react.md#ts-react-036)
