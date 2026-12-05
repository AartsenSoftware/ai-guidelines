# Testing and quality reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## BASE-TEST-007

```python
# 1. RED: Write failing test
def test_calculate_total_price():
    cart = ShoppingCart()
    cart.add_item(Item("Book", price=10.00), quantity=2)
    assert cart.calculate_total() == 20.00  # FAILS (method doesn't exist)

# 2. GREEN: Minimal code to pass
class ShoppingCart:
    def __init__(self):
        self.items = []

    def add_item(self, item, quantity):
        self.items.append((item, quantity))

    def calculate_total(self):
        return sum(item.price * qty for item, qty in self.items)

# 3. REFACTOR: Improve design
class ShoppingCart:
    def calculate_total(self):
        return sum(self._item_total(item, qty) for item, qty in self.items)

    def _item_total(self, item, quantity):
        return item.price * quantity
```

## BASE-TEST-016

```python
def test_user_can_update_profile():
    # ARRANGE - Set up test data
    user = User(name="Alice", email="alice@example.com")
    db.session.add(user)
    db.session.commit()

    # ACT - Perform the action
    result = user.update_profile(name="Alice Smith")

    # ASSERT - Verify the outcome
    assert result is True
    assert user.name == "Alice Smith"
    assert user.email == "alice@example.com"  # Unchanged
```

## BASE-TEST-020

| Good | Bad |
|---|---|
| `test_add_positive_numbers_returns_sum()` | `test_function_1()` |
| `test_divide_by_zero_raises_error()` | `test_user()` |
| `test_create_user_with_duplicate_email_returns_error()` | `test_it_works()` |

## BASE-TEST-021

| Pattern | Example | Use case |
|---|---|---|
| Inverse operations | `decode(encode(x)) == x` | Serialization, encoding, compression |
| Invariants | `sorted(x)[i] <= sorted(x)[i+1]` | Data structures, algorithms |
| Idempotency | `normalize(normalize(x)) == normalize(x)` | Normalization, cleanup operations |
| Commutativity | `a + b == b + a` | Mathematical operations |
| Associativity | `(a + b) + c == a + (b + c)` | Grouping operations |

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sorting_is_idempotent(lst):
    """Property: sort(sort(x)) == sort(x)"""
    assert sorted(sorted(lst)) == sorted(lst)

@given(st.text())
def test_encode_decode_inverse(text):
    """Property: decode(encode(x)) == x"""
    assert base64_decode(base64_encode(text)) == text
```

```typescript
import fc from 'fast-check';

test('reversing twice gives original', () => {
  fc.assert(fc.property(fc.integer(), (n) => reverse(reverse(n)) === n));
});
```

## BASE-TEST-028

```python
# Bad: duplicated setup
def test_user_can_login():
    user = User(email="test@example.com", password="hashed")
    db.save(user)
    assert login("test@example.com", "password") is True

def test_user_can_update_profile():
    user = User(email="test@example.com", password="hashed")
    db.save(user)
    assert user.update_profile(name="New") is True

# Good: shared fixture
@pytest.fixture
def test_user(db):
    user = User(email="test@example.com", password="hashed")
    db.save(user)
    return user

def test_user_can_login(test_user):
    assert login("test@example.com", "password") is True

def test_user_can_update_profile(test_user):
    assert test_user.update_profile(name="New") is True
```

## BASE-TEST-035

Coverage shows which lines ran; mutation testing shows whether the tests would notice if those
lines were wrong.

```python
def apply_discount(total: float, threshold: float = 100.0) -> float:
    """10% off orders at or above the threshold."""
    if total >= threshold:
        return round(total * 0.9, 2)
    return total

def test_large_order_gets_discount():
    assert apply_discount(200.0) == 180.0

def test_small_order_pays_full_price():
    assert apply_discount(50.0) == 50.0
```

Line and branch coverage are both 100%, but mutmut 3.8.0 kills only 4 of 9 mutants (44%): no test
checks the boundary value or the rounding. Two tests kill the other five:

```python
def test_discount_applies_at_exact_threshold():
    assert apply_discount(100.0) == 90.0

def test_discount_rounds_to_cents():
    assert apply_discount(100.01) == 90.01
```

A Python gate at 70% in GitHub Actions:

```yaml
- run: rm -rf mutants && mutmut run
- run: mutmut export-cicd-stats   # writes mutants/mutmut-cicd-stats.json
- run: jq -e '.killed / .total >= 0.7' mutants/mutmut-cicd-stats.json   # exit 1 below 70%
```

## BASE-TEST-046

```python
# Problem: time-dependent test
def test_session_expires():
    session = create_session()
    time.sleep(61)  # Flaky!
    assert session.is_expired()

# Solution: control time
def test_session_expires(freeze_time):
    session = create_session()
    freeze_time.tick(delta=timedelta(minutes=61))
    assert session.is_expired()
```

## BASE-TEST-052

```python
def test_password_reset_link_sent():
    """AC1: User receives email with reset link"""
    user = create_user(email='test@example.com')
    response = request_password_reset(user.email)

    assert response.status_code == 200
    assert email_sent_to(user.email)
    assert 'reset link' in latest_email().body

def test_password_reset_link_expires_after_one_hour():
    """AC2: Reset link expires after 1 hour"""
    user = create_user()
    token = generate_reset_token(user)

    with time_travel(minutes=61):
        response = reset_password(token, new_password='NewPass123!')
        assert response.status_code == 400
        assert 'expired' in response.json()['error'].lower()
```

## BASE-TEST-054

```gherkin
AC1: Successful login
  Given a registered user
  When they enter correct email and password
  Then they are redirected to dashboard
  And session is created

AC2: Invalid password
  Given a registered user
  When they enter incorrect password
  Then they see error "Invalid credentials"
  And session is not created
```

| Practice | Bad | Good |
|---|---|---|
| Business language | "POST /api/users with valid payload" | "User completes registration form" |
| Behaviour | "Click button with id='submit-btn'" | "User submits the form" |
| No implementation details | `Given database table "users" has record with id=5` | `Given a registered user exists` |
| Concrete outcomes | `Then system processes the request` | `Then order status is "Processing" and email is sent` |

## BASE-TEST-079

```python
# Before
def potential_energy(mass, height):
    return mass * 9.81 * height

# After
GRAVITATIONAL_CONSTANT = 9.81

def potential_energy(mass, height):
    return mass * GRAVITATIONAL_CONSTANT * height
```
