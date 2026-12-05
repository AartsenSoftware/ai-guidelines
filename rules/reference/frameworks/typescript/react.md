# React reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## TS-REACT-001

```typescript
interface UserCardProps {
    user: User;
    onEdit?: (user: User) => void;
    className?: string;
}

export function UserCard({ user, onEdit, className }: UserCardProps) {
    return <div className={className}>{user.name}</div>;
}
```

## TS-REACT-002

```text
components/
├── UserProfile/
│   ├── index.ts              # Barrel export
│   ├── UserProfile.tsx       # Main component
│   ├── UserProfile.test.tsx  # Tests
│   └── types.ts              # TypeScript types
```

## TS-REACT-003

```typescript
const [count, setCount] = useState<number>(0);
const [user, setUser] = useState<User | null>(null);

// Right: functional update
setCount(prevCount => prevCount + 1);

// Wrong: direct mutation
// count = count + 1;
```

## TS-REACT-005

```typescript
// Right: proper dependencies and cleanup
useEffect(() => {
    const subscription = api.subscribe(userId);
    return () => subscription.unsubscribe();
}, [userId]);

// Wrong: missing dependencies
useEffect(() => {
    fetchUser(userId); // userId not in deps!
}, []);
```

## TS-REACT-007

```typescript
function useUser(userId: string) {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<Error | null>(null);

    useEffect(() => {
        setLoading(true);
        fetchUser(userId)
            .then(setUser)
            .catch(setError)
            .finally(() => setLoading(false));
    }, [userId]);

    return { user, loading, error };
}

// Usage
function UserProfile({ userId }: { userId: string }) {
    const { user, loading, error } = useUser(userId);
    if (loading) return <Spinner />;
    if (error) return <Error error={error} />;
    return <div>{user?.name}</div>;
}
```

## TS-REACT-009

```typescript
// useMemo for expensive computation
const sortedUsers = useMemo(() => {
    return users.sort((a, b) => a.name.localeCompare(b.name));
}, [users]);

// useCallback for stable callbacks
const handleClick = useCallback((id: string) => {
    navigate(`/user/${id}`);
}, [navigate]);
```

## TS-REACT-011

```typescript
type State = { count: number; step: number };
type Action =
  | { type: 'increment' }
  | { type: 'decrement' }
  | { type: 'setStep'; step: number };

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'increment':
      return { ...state, count: state.count + state.step };
    case 'decrement':
      return { ...state, count: state.count - state.step };
    case 'setStep':
      return { ...state, step: action.step };
    default:
      return state;
  }
}

function Counter() {
  const [state, dispatch] = useReducer(reducer, { count: 0, step: 1 });
  return (
    <div>
      <p>Count: {state.count}</p>
      <button onClick={() => dispatch({ type: 'increment' })}>+</button>
      <button onClick={() => dispatch({ type: 'decrement' })}>-</button>
    </div>
  );
}
```

## TS-REACT-013

```typescript
// Local state for component-specific data
function SearchInput() {
    const [query, setQuery] = useState('');
    return <input value={query} onChange={(e) => setQuery(e.target.value)} />;
}

// Context for app-wide state
const ThemeContext = createContext<Theme>('light');

function ThemeProvider({ children }: { children: React.ReactNode }) {
    const [theme, setTheme] = useState<Theme>('light');
    return (
        <ThemeContext.Provider value={{ theme, setTheme }}>
            {children}
        </ThemeContext.Provider>
    );
}
```

## TS-REACT-014

```typescript
import useSWR from 'swr';

const fetcher = (url: string) => fetch(url).then(r => r.json());

function UserProfile({ userId }: { userId: string }) {
  const { data, error, isLoading, mutate } = useSWR(`/api/users/${userId}`, fetcher);

  if (isLoading) return <div>Loading...</div>;
  if (error) return <div>Error: {error.message}</div>;

  return (
    <div>
      <h1>{data.name}</h1>
      <button onClick={() => mutate()}>Refresh</button>
    </div>
  );
}
```

## TS-REACT-015

```typescript
// Server Component (Next.js 13+)
// app/posts/page.tsx
async function PostsPage() {
  const posts = await fetch('https://api.example.com/posts').then(r => r.json());
  return (
    <div>
      {posts.map((post: Post) => (
        <PostCard key={post.id} post={post} />
      ))}
    </div>
  );
}

// Client Component for interactivity
// components/LikeButton.tsx
'use client';

export function LikeButton({ postId }: { postId: string }) {
  const [liked, setLiked] = useState(false);
  return <button onClick={() => setLiked(!liked)}>{liked ? 'Liked' : 'Like'}</button>;
}
```

## TS-REACT-017

```typescript
const UserCard = React.memo(({ user }: { user: User }) => {
    return <div>{user.name}</div>;
});
```

## TS-REACT-018

```typescript
import { lazy, Suspense } from 'react';

const HeavyComponent = lazy(() => import('./HeavyComponent'));

function App() {
    return (
        <Suspense fallback={<Spinner />}>
            <HeavyComponent />
        </Suspense>
    );
}
```

## TS-REACT-019

```typescript
// Wrong: creates a new function on every render
<button onClick={() => handleClick(id)}>Click</button>

// Right: use useCallback
const handleButtonClick = useCallback(() => handleClick(id), [id, handleClick]);
<button onClick={handleButtonClick}>Click</button>

// Wrong: creates a new object on every render
<UserCard user={user} style={{ margin: 10 }} />

// Right: define outside
const cardStyle = { margin: 10 };
<UserCard user={user} style={cardStyle} />
```

## TS-REACT-021

```typescript
class ErrorBoundary extends React.Component<
    { children: React.ReactNode },
    { hasError: boolean }
> {
    constructor(props) {
        super(props);
        this.state = { hasError: false };
    }

    static getDerivedStateFromError() {
        return { hasError: true };
    }

    componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
        console.error('Error caught:', error, errorInfo);
    }

    render() {
        if (this.state.hasError) {
            return <h1>Something went wrong.</h1>;
        }
        return this.props.children;
    }
}

// Testing an error boundary
it('should catch and display error', () => {
  render(<ErrorBoundary><ThrowError /></ErrorBoundary>);
  expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
});
```

## TS-REACT-022

```typescript
function LoginForm() {
  const [formData, setFormData] = useState({ email: '', password: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const newErrors: Record<string, string> = {};
    if (!formData.email) newErrors.email = 'Email required';
    if (!formData.password) newErrors.password = 'Password required';

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    // Submit
  };

  return (
    <form onSubmit={handleSubmit}>
      <input name="email" value={formData.email} onChange={handleChange} />
      {errors.email && <span>{errors.email}</span>}
      <input name="password" type="password" value={formData.password} onChange={handleChange} />
      {errors.password && <span>{errors.password}</span>}
      <button type="submit">Login</button>
    </form>
  );
}
```

## TS-REACT-025

```typescript
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

const loginSchema = z.object({
  email: z.string().email(),
  password: z.string().min(8),
});

type LoginFormData = z.infer<typeof loginSchema>;

function LoginForm() {
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormData) => {
    await login(data);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register('email')} type="email" />
      {errors.email && <span>{errors.email.message}</span>}
      <input {...register('password')} type="password" />
      {errors.password && <span>{errors.password.message}</span>}
      <button type="submit" disabled={isSubmitting}>Login</button>
    </form>
  );
}
```

## TS-REACT-026

```typescript
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';

function App() {
  return (
    <BrowserRouter>
      <nav>
        <Link to="/">Home</Link>
        <Link to="/about">About</Link>
      </nav>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/users/:id" element={<UserDetailPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
}

// Protected routes
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div>Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
```

## TS-REACT-028

```typescript
// CSS Modules
import styles from './Button.module.css';

function Button({ children }: { children: React.ReactNode }) {
  return <button className={styles.button}>{children}</button>;
}

// Tailwind
function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border bg-card p-6 shadow-sm">
      <h3 className="text-2xl font-semibold">{title}</h3>
      <div className="mt-4 text-sm">{children}</div>
    </div>
  );
}
```

## TS-REACT-030

```typescript
// Semantic
<nav>
    <ul>
        <li><a href="/">Home</a></li>
    </ul>
</nav>

// ARIA for custom components
<button aria-label="Close dialog" onClick={onClose}>×</button>
<input type="text" aria-describedby="email-help" aria-invalid={!!error} />
```

## TS-REACT-032

```typescript
describe('Button Component', () => {
  it('should render with correct text', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole('button', { name: /click me/i })).toBeInTheDocument();
  });

  it('should call onClick when clicked', async () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Click me</Button>);
    await userEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});

// Form interactions
it('should submit form with correct data', async () => {
  const onSubmit = vi.fn();
  render(<LoginForm onSubmit={onSubmit} />);

  await userEvent.type(screen.getByLabelText(/email/i), 'test@example.com');
  await userEvent.type(screen.getByLabelText(/password/i), 'password123');
  await userEvent.click(screen.getByRole('button', { name: /submit/i }));

  expect(onSubmit).toHaveBeenCalledWith({ email: 'test@example.com', password: 'password123' });
});

// Context provider
const renderWithAuth = (component: React.ReactElement, authValue = {}) => {
  return render(
    <AuthContext.Provider value={authValue}>{component}</AuthContext.Provider>
  );
};

// Snapshots
it('should match snapshot', () => {
  const { container } = render(<Button variant="primary">Click me</Button>);
  expect(container.firstChild).toMatchSnapshot();
});
```

## TS-REACT-033

```typescript
// Avoid: container.querySelector('.button'), getByTestId()
// Prefer:
const button = screen.getByRole('button', { name: /submit/i });
const input = screen.getByLabelText(/email/i);
```

## TS-REACT-034

```typescript
import { waitFor } from '@testing-library/react';

it('should update state after async operation', async () => {
  const { getByText } = render(<AsyncComponent />);
  await waitFor(() => {
    expect(getByText('Data loaded')).toBeInTheDocument();
  }, { timeout: 3000 });
});
```

## TS-REACT-035

```typescript
import { renderHook, act } from '@testing-library/react';

test('useCounter increments', () => {
  const { result } = renderHook(() => useCounter(0));
  act(() => result.current.increment());
  expect(result.current.count).toBe(1);
});
```

## TS-REACT-036

```typescript
import { rest } from 'msw';
import { setupServer } from 'msw/node';

const server = setupServer(
  rest.get('/api/users', (req, res, ctx) => {
    return res(ctx.json([{ id: '1', name: 'John' }]));
  })
);

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

test('loads users', async () => {
  render(<UserList />);
  await waitFor(() => expect(screen.getByText('John')).toBeInTheDocument());
});
```
