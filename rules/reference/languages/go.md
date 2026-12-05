# Go reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## GO-TOOL-006

```go
func NewUserService(
    repo UserRepository,
    logger Logger,
) *UserService {
    return &UserService{repo: repo, logger: logger}
}
```

## GO-NAME-001

```go
package user      // Good
package users     // Bad: plural
package user_service  // Bad: underscore
```

## GO-NAME-002

```go
func NewUser(name string) *User {}      // Exported
func validateEmail(email string) bool {} // Unexported

const MaxRetries = 3
const bufferSize = 1024  // Unexported
```

## GO-NAME-005

```go
var userID int           // Good
var db *sql.DB           // Good
var user_id int          // Bad: underscore
var HttpStatus int       // Bad: acronym mixed case
```

## GO-STRUCT-001

```
myproject/
├── cmd/                    # Application entry points
├── internal/               # Private code (not importable)
├── pkg/                    # Public library code
├── api/                    # API definitions
├── configs/                # Configuration files
├── scripts/                # Build and automation
├── deployments/            # Infrastructure
├── test/                   # Test data and fixtures
├── docs/                   # Documentation
├── go.mod
├── go.sum
├── Makefile
└── README.md
```

## GO-TYPE-001

```go
type Reader interface {
    Read(p []byte) (n int, err error)
}

type UserRepository interface {
    Find(id int) (*User, error)
    Save(user *User) error
}
```

## GO-TYPE-002

```go
func SaveUser(repo UserRepository, user *User) error {
    return repo.Save(user)
}

func NewUser(name string) *User {
    return &User{Name: name}
}
```

## GO-TYPE-003

```go
type TimestampedLogger struct {
    Logger
}

func (t *TimestampedLogger) Log(message string) {
    t.Logger.Log(fmt.Sprintf("[%s] %s", time.Now(), message))
}
```

## GO-ERR-001

```go
file, err := os.Open("config.json")
if err != nil {
    return nil, fmt.Errorf("open config: %w", err)
}
defer file.Close()
```

## GO-ERR-002

```go
if err != nil {
    return nil, fmt.Errorf("operation: %w", err)
}
```

## GO-ERR-003

```go
var (
    ErrNotFound = errors.New("not found")
    ErrInvalid  = errors.New("invalid")
)

if errors.Is(err, ErrNotFound) {
    // Handle
}
```

## GO-ERR-004

```go
type ValidationError struct {
    Field   string
    Message string
}

func (e *ValidationError) Error() string {
    return fmt.Sprintf("validation: %s: %s", e.Field, e.Message)
}
```

## GO-TEST-003

```go
func TestValidateEmail_WithInvalidFormat_ReturnsError(t *testing.T) {}
func TestUserRepository_FindByID_WhenNotFound_ReturnsError(t *testing.T) {}
```

## GO-TEST-005

```go
func TestAdd(t *testing.T) {
    tests := []struct {
        name     string
        a, b     int
        expected int
    }{
        {"positive", 2, 3, 5},
        {"negative", -5, -3, -8},
        {"mixed", 10, -4, 6},
        {"zero", 0, 0, 0},
    }

    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            result := Add(tt.a, tt.b)
            if result != tt.expected {
                t.Errorf("Add(%d,%d)=%d, want %d",
                    tt.a, tt.b, result, tt.expected)
            }
        })
    }
}
```

## GO-TEST-006

```go
func TestUserCreation(t *testing.T) {
    user := CreateUser("test@example.com")
    assert.NotNil(t, user)        // Continue on failure
    assert.Equal(t, "test@example.com", user.Email)

    user2, err := CreateUserValidated("invalid")
    require.Error(t, err)          // Stop on failure
    require.Nil(t, user2)
}
```

## GO-TEST-007

```go
func TestDivide_ByZero(t *testing.T) {
    _, err := Divide(10, 0)
    require.Error(t, err)
    assert.ErrorIs(t, err, ErrDivideByZero)
}

func TestValidateUser(t *testing.T) {
    err := ValidateUser(&User{Email: ""})
    require.Error(t, err)

    var valErr *ValidationError
    assert.ErrorAs(t, err, &valErr)
    assert.Equal(t, "email", valErr.Field)
}
```

## GO-TEST-008

```go
func TestMain(m *testing.M) {
    setup()
    code := m.Run()
    teardown()
    os.Exit(code)
}
```

## GO-TEST-009

```go
func setupTestDB(t *testing.T) *sql.DB {
    t.Helper()
    db, err := sql.Open("sqlite3", ":memory:")
    require.NoError(t, err)

    t.Cleanup(func() { db.Close() })
    return db
}
```

## GO-TEST-010

```go
db := setupDB(t)
t.Cleanup(func() { db.Close() })
```

## GO-TEST-011

```
internal/user/
├── user.go
├── user_test.go          # White-box tests
└── repository_test.go

test/
├── integration/
│   └── user_integration_test.go
└── testdata/
    └── users.json        # Test fixtures
```

```go
func loadTestData(t *testing.T, file string) []byte {
    t.Helper()
    data, err := os.ReadFile(filepath.Join("testdata", file))
    require.NoError(t, err)
    return data
}
```

## GO-TEST-012

```go
type MockUserRepository struct {
    mock.Mock
}

func (m *MockUserRepository) FindByID(id int) (*User, error) {
    args := m.Called(id)
    return args.Get(0).(*User), args.Error(1)
}

func TestUserService_GetUser(t *testing.T) {
    mockRepo := new(MockUserRepository)
    mockRepo.On("FindByID", 1).Return(&User{ID: 1}, nil)

    service := NewUserService(mockRepo)
    user, err := service.GetUser(1)

    require.NoError(t, err)
    assert.Equal(t, 1, user.ID)
    mockRepo.AssertExpectations(t)
}
```

## GO-TEST-013

```go
type stubRepository struct {
    users map[int]*User
}

func (s *stubRepository) FindByID(id int) (*User, error) {
    return s.users[id], nil
}
```

## GO-TEST-014

```go
func TestAPIClient(t *testing.T) {
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusOK)
        fmt.Fprint(w, `{"id":1,"email":"test@example.com"}`)
    }))
    defer server.Close()

    client := NewAPIClient(server.URL)
    user, _ := client.FetchUser(1)
    assert.Equal(t, 1, user.ID)
}
```

## GO-TEST-015

```go
type TimeProvider interface {
    Now() time.Time
}

type mockTime struct{ currentTime time.Time }
func (m *mockTime) Now() time.Time { return m.currentTime }

scheduler := NewScheduler(mockTime)
```

## GO-TEST-016

```go
output := RenderTemplate(data)
goldenFile := "testdata/output.golden"
if *update {
    os.WriteFile(goldenFile, []byte(output), 0644)
}
expected, _ := os.ReadFile(goldenFile)
assert.Equal(t, string(expected), output)
```

## GO-TEST-017

```go
func TestConcurrentCounter(t *testing.T) {
    counter := NewCounter()
    var wg sync.WaitGroup

    for i := 0; i < 10; i++ {
        wg.Add(1)
        go func() {
            defer wg.Done()
            for j := 0; j < 100; j++ {
                counter.Increment()
            }
        }()
    }

    wg.Wait()
    assert.Equal(t, 1000, counter.Value())
}
```

## GO-TEST-019

```go
//go:build !test
// +build !test

func init() {
    // Startup code (hard to test)
}
```

## GO-TEST-020

```go
// +build integration

func TestUserRepository_Integration(t *testing.T) {
    if testing.Short() {
        t.Skip("skipping integration test")
    }

    db := setupRealDB(t)
    repo := NewUserRepository(db)
    user := &User{Email: "test@example.com"}

    err := repo.Save(user)
    require.NoError(t, err)
    assert.NotZero(t, user.ID)
}
```

```bash
go test -short ./...           # Unit tests only
go test -tags=integration ./   # Integration tests
go test ./...                  # All tests
```

## GO-DEP-001

```go
import (
    "fmt"
    "time"

    "github.com/user/pkg"

    "myproject/internal/service"
)
```

## GO-PERF-001

```go
// Good
result := make([]int, 0, len(items))
for _, item := range items {
    result = append(result, item*2)
}

// Bad
result := []int{}  // Reallocates on each append
```

## GO-PERF-002

```go
var builder strings.Builder
for _, word := range words {
    builder.WriteString(word)
}
return builder.String()
```

## GO-PERF-004

```go
func BenchmarkHashFunction(b *testing.B) {
    tests := []struct {
        name  string
        input string
    }{
        {"short", "hello"},
        {"long", strings.Repeat("x", 10000)},
    }

    for _, tt := range tests {
        b.Run(tt.name, func(b *testing.B) {
            for i := 0; i < b.N; i++ {
                Hash(tt.input)
            }
        })
    }
}
```

## GO-CONC-001

```go
var wg sync.WaitGroup
for _, item := range items {
    wg.Add(1)
    go func(item Item) {
        defer wg.Done()
        process(item)
    }(item)
}
wg.Wait()
```

## GO-CONC-002

```go
for _, item := range items {
    wg.Add(1)
    go func(item Item) {   // item passed as a parameter
        defer wg.Done()
        process(item)
    }(item)
}
```

## GO-CONC-003

```go
select {
case <-ctx.Done():
    return
default:
    // Work
}
```

## GO-CONC-004

```go
ch := make(chan int, 10)      // Buffered
func send(ch chan<- int) {}    // Send-only
func recv(ch <-chan int) {}    // Receive-only
defer close(ch)               // Close from sender
```

## GO-CONC-006

```go
type Counter struct {
    mu    sync.Mutex
    value int
}

func (c *Counter) Increment() {
    c.mu.Lock()
    defer c.mu.Unlock()
    c.value++
}
```
