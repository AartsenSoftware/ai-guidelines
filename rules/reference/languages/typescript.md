# TypeScript reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## TS-TOOL-001

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "lib": ["ES2022"],
    "outDir": "./dist",
    "rootDir": "./src",
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "esModuleInterop": true,
    "forceConsistentCasingInFileNames": true,
    "skipLibCheck": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist"]
}
```

## TS-TOOL-002

```json
{
  "parser": "@typescript-eslint/parser",
  "extends": [
    "eslint:recommended",
    "plugin:@typescript-eslint/recommended",
    "plugin:@typescript-eslint/recommended-requiring-type-checking",
    "prettier"
  ],
  "rules": {
    "@typescript-eslint/no-explicit-any": "error",
    "@typescript-eslint/explicit-function-return-type": "warn",
    "@typescript-eslint/no-unused-vars": "error"
  }
}
```

## TS-TOOL-003

```json
{ "semi": true, "singleQuote": true, "printWidth": 100, "tabWidth": 2 }
```

## TS-NAME-004

```typescript
const MAX_RETRIES = 3;
interface UserData { firstName: string; isActive: boolean; }
class DataProcessor {
  #validate(item: unknown): boolean { return item != null; }
}
```

## TS-TYPE-001

```typescript
function processData(items: number[]): number[] {
  return items.map(x => x * 2);
}

interface User { id: string; email: string; age?: number; }
function getUser(id: string): Promise<User> { /* ... */ }
```

## TS-ERR-001

```typescript
class DataProcessingError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'DataProcessingError';
  }
}

async function processFile(filePath: string): Promise<Data> {
  try {
    const content = await fs.readFile(filePath, 'utf-8');
    return JSON.parse(content);
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new DataProcessingError(
        `Invalid JSON in ${filePath}: ${error.message} | Remediation: Validate JSON format`
      );
    }
    throw new DataProcessingError(
      `Failed to read file: ${filePath} | Remediation: Check file exists and permissions`
    );
  }
}
```

## TS-TEST-003

```text
src/
├── Button.tsx
├── Button.test.tsx
├── utils/
│   ├── formatters.ts
│   └── formatters.test.ts
└── services/
    ├── api.ts
    └── api.test.ts
```

## TS-TEST-004

```typescript
it('should throw on invalid email', () => {
  expect(() => validateEmail('invalid')).toThrow('Invalid email format');
});

it('should handle async errors', async () => {
  await expect(fetchUser('invalid-id')).rejects.toThrow('User not found');
});
```

## TS-TEST-006

```typescript
describe('Database Operations', () => {
  let db: Database;

  beforeEach(async () => {
    db = await createTestDatabase();
    await db.migrate();
  });

  afterEach(async () => {
    await db.rollback();
    await db.close();
  });

  it('should insert user', async () => {
    const user = await db.users.create({ email: 'test@example.com', name: 'Test User' });
    expect(user.id).toBeDefined();
  });
});
```

## TS-TEST-007

```typescript
it.each([
  ['valid@email.com', true],
  ['invalid-email', false],
  ['', false],
])('validates email "%s" as %s', (email, isValid) => {
  expect(validateEmail(email)).toBe(isValid);
});
```

## TS-TEST-008

```typescript
// Mock functions
const mockFetch = vi.fn().mockResolvedValue({
  ok: true,
  json: async () => ({ data: 'test' }),
});

// Mock modules
vi.mock('./logger', () => ({
  log: vi.fn(),
  error: vi.fn(),
}));

// Partial mocks
vi.spyOn(utils, 'formatDate').mockReturnValue('2024-01-01');
expect(utils.formatDate(new Date())).toBe('2024-01-01');
expect(utils.capitalize('test')).toBe('Test'); // Unmocked
```

## TS-TEST-009

```typescript
it('should have correct return type', () => {
  const result = parseUser({ name: 'John', age: 30 });
  expectTypeOf(result).toEqualTypeOf<User>();
  expect(result).toHaveProperty('name');
});
```

## TS-TEST-010

```typescript
interface User { id: string; email: string; role: 'admin' | 'user'; }
const createMockUser = (overrides?: Partial<User>): User => ({
  id: '123',
  email: 'test@example.com',
  role: 'user',
  ...overrides,
});
it('should handle admin user', () => {
  const admin = createMockUser({ role: 'admin' });
});
```

## TS-TEST-011

```typescript
it('should debounce input', async () => {
  vi.useFakeTimers();
  render(<SearchInput onChange={onChange} />);
  await userEvent.type(screen.getByRole('textbox'), 'test');
  vi.advanceTimersByTime(500);
  expect(onChange).toHaveBeenCalledWith('test');
  vi.useRealTimers();
});
```

## TS-TEST-012

```json
{
  "jest": {
    "collectCoverageFrom": ["src/**/*.{ts,tsx}", "!src/**/*.d.ts"],
    "coverageThreshold": {
      "global": { "branches": 80, "functions": 80, "lines": 80, "statements": 80 }
    }
  }
}
```

```typescript
export default defineConfig({
  test: {
    coverage: {
      provider: 'v8',
      thresholds: { lines: 80, functions: 80, branches: 80, statements: 80 },
    },
  },
});
```

## TS-DEP-001

```typescript
// Node.js built-ins
import * as fs from 'fs/promises';
import { join } from 'path';

// Third-party packages
import express from 'express';
import { z } from 'zod';

// Local imports (absolute, then relative)
import { config } from '@/config';
import { User } from './types';
```

## TS-DOC-001

```typescript
/**
 * Validates user input data
 * @param data - User input object
 * @returns True if valid
 * @throws {ValidationError} If data structure is invalid
 */
function validateInput(data: unknown): boolean {
  if (typeof data !== 'object' || data === null) {
    throw new ValidationError('Invalid data structure');
  }
  return true;
}
```

## TS-SEC-001

```typescript
const UserSchema = z.object({
  email: z.string().email(),
  age: z.number().int().positive().optional(),
  role: z.enum(['admin', 'user', 'guest']),
});
type User = z.infer<typeof UserSchema>;
```
