# Core workflow reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## BASE-FLOW-009

```python
# Waste: features users don't want
class UserProfile:
    favorite_color = None  # Does anyone care?
    zodiac_sign = None     # Really?

# Lean: essentials only
class UserProfile:
    name = None
    email = None
    # Add more when requested
```

## BASE-FLOW-018

| Template | Format | Example |
|---|---|---|
| Ubiquitous | The `<system>` shall `<action>` | The system shall encrypt all data at rest using AES-256 |
| Event-driven | WHEN `<trigger>`, the `<system>` shall `<action>` | WHEN a user submits a form, the system shall validate all required fields |
| State-driven | WHILE `<state>`, the `<system>` shall `<action>` | WHILE a user session is active, the system shall refresh the auth token every 15 minutes |
| Optional | WHERE `<condition>`, the `<system>` shall `<action>` | WHERE a user has premium subscription, the system shall enable advanced features |
| Unwanted | IF `<condition>`, THEN the `<system>` shall `<action>` | IF invalid credentials are provided, THEN the system shall return a 401 error |

```markdown
[REQ-AUTH-001] The system shall encrypt passwords using bcrypt with cost factor 12

[REQ-AUTH-002] WHEN a user logs in with valid credentials, the system shall create a session token valid for 24 hours

[REQ-AUTH-004] IF a user attempts to access a protected resource without authentication, THEN the system shall return HTTP 401
```

## BASE-FLOW-020

Specification:

```markdown
## [SPEC-PAY-001] Process Payment

WHEN a user confirms payment,
the system shall charge the payment method and create an order.

**Acceptance Criteria:**
- Payment method charged successfully
- Order created with status "Processing"
```

Implementation:

```python
async def process_payment(user_id: int, payment_method_id: str, amount: Decimal) -> Order:
    """
    Process payment and create order.

    Implements: [SPEC-PAY-001]
    """
    charge = await stripe.charges.create(
        amount=int(amount * 100),
        payment_method=payment_method_id,
        customer=user_id,
    )  # [SPEC-PAY-001:AC1]

    order = Order(user_id=user_id, amount=amount, status=OrderStatus.PROCESSING)
    await db.save(order)  # [SPEC-PAY-001:AC2]
    return order
```

Test:

```python
async def test_process_payment_success():
    """
    Test: [TEST-PAY-001]
    Spec: [SPEC-PAY-001]
    """
    user = await create_test_user()
    payment_method = await create_test_payment_method(user)

    order = await process_payment(user.id, payment_method.id, Decimal('99.99'))

    assert order.status == OrderStatus.PROCESSING  # [SPEC-PAY-001:AC2]
```

Traceability matrix (BASE-FLOW-022):

```markdown
| Spec ID | Description | Status | Implementation | Tests | Coverage |
|---------|-------------|--------|----------------|-------|----------|
| SPEC-AUTH-001 | User Login | Implemented | `src/auth/login.py` | TEST-AUTH-001, TEST-AUTH-002 | 100% |
| SPEC-PAY-001 | Process Payment | Implemented | `src/payments/process.py` | TEST-PAY-001, TEST-PAY-002 | 100% |
```

## BASE-FLOW-035

```
<type>: <short description>

<optional longer description>

<optional footer>
```

```bash
# Good
git commit -m "feat: add token masking function"
git commit -m "test: add property tests for encryption"
git commit -m "fix: handle null values in validation logic"

# Bad
git commit -m "updates"
git commit -m "wip"
git commit -m "fix stuff"
```

## BASE-FLOW-052

````markdown
```diff
- [old code]
+ [new code]
```

**Why:** [Explanation]
**Context:** [ADR/doc reference]
**Learning:** [Resource link]
````

## BASE-FLOW-055

```typescript
// interfaces/user-service.ts - DEFINED FIRST

export interface UserService {
  createUser(data: CreateUserDTO): Promise<User>;
  getUser(id: string): Promise<User | null>;
  updateUser(id: string, data: UpdateUserDTO): Promise<User>;
  deleteUser(id: string): Promise<void>;
}

// Now parallel tasks implement this contract:
// Task A: UserService with database
// Task B: API endpoints using UserService
// Task C: UI components using API
// Task D: Integration tests
```

## BASE-FLOW-059

```markdown
# Parallel Development Tracker

## Active Tasks
- [Task A] User authentication (feature/auth, Claude 1, ETA: 2h)
  - Files: src/auth/*, tests/auth/*
- [Task B] Recommendations (feature/recommendations, Claude 2, ETA: 1h)
  - Files: src/recommendations/*, tests/recommendations/*

## Interface Contracts
- Auth Service: src/interfaces/auth-service.ts
- Recommendation Engine: src/interfaces/recommender.ts
```

## BASE-FLOW-065

```typescript
// Understand both changes, combine if needed
function calculateTotal(items) {
  return items.reduce((sum, item) => {
    const itemTotal = item.price * (item.quantity || 1);  // From task-b
    const itemWithTax = itemTotal * (1 + item.taxRate);    // From HEAD
    return sum + itemWithTax;
  }, 0);
}
```

## BASE-FLOW-071

```bash
# Correct
git tag -a 2025-12-21-v1.0.0-release -m "Release notes"

# Wrong
git tag 2025-12-21-v1.0.0-release
```

## BASE-FLOW-074

```bash
2025-12-21-v0.1.0-add-user-authentication      # New feature
2025-12-21-v0.1.1-fix-login-validation         # Bug fix
2025-12-21-v1.0.0-implement-payment-gateway    # Breaking change
2025-12-21-v0.1.2-security-patch-xss           # Security fix
```

```bash
v1.0.0                    # Production release
v1.2.0-alpha.1            # Alpha release
v1.2.0-rc.1               # Release candidate
v1.2.0+build.123          # Build metadata
```

## BASE-FLOW-077

```bash
LAST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
TAG_NAME="2025-12-21-v0.2.0-brief-description"

git tag -a "${TAG_NAME}" -m "$(cat <<MSG
Brief Summary of Changes

Changes since ${LAST_TAG:-initial commit}:
$(git log ${LAST_TAG}..HEAD --oneline --no-merges)

Files Changed:
$(git diff ${LAST_TAG}..HEAD --stat 2>/dev/null || git diff --stat)
MSG
)"

git push origin "${TAG_NAME}"
```

## BASE-FLOW-083

```markdown
## [2025-12-21-v0.2.0-api-improvements] - 2025-12-21

### Added
- Bulk operations API endpoint
- Request rate limiting

### Fixed
- Memory leak in connection pooling
- Cache invalidation race condition
```

## BASE-FLOW-087

```python
class PaymentProcessor(Protocol):
    """Payment processing interface.

    All payment providers must implement this interface.
    See: docs/billing/payment-processing.md
    """

    def charge(self, amount: Money, source: PaymentSource) -> PaymentResult:
        """Charge a payment source.

        Args:
            amount: Amount to charge (must be positive)
            source: Payment source (card, bank account, etc.)

        Returns:
            PaymentResult with transaction ID if successful

        Raises:
            PaymentDeclined: If payment is declined
            InvalidPaymentSource: If source is invalid
        """
        ...
```

## BASE-FLOW-095

```markdown
# Decision Log

## YYYY-MM-DD: [Decision Title]
**Context:** [Why this came up]
**Decision:** [What we decided]
**Impact:** [Cost/benefit]
**Status:** [In Progress|Complete|Deferred]
**Revisit:** [When to reconsider, if applicable]
```

## BASE-FLOW-099

```python
# Waste: optimizing before measuring
def get_dashboard(user_id):
    # Multi-layer caching before knowing if needed
    pass

# Lean: measure first
def get_dashboard(user_id):
    return db.query(...).all()
    # If slow -> measure -> optimize
```
