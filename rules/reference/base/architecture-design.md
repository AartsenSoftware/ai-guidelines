# Architecture and design reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## BASE-ARCH-005

Depend on an abstraction that is injected, not on a hardcoded concrete class.

```python
# Bad: hardcoded EmailSender in the constructor
# Good: depend on an abstraction
class NotificationService:
    def __init__(self, sender: MessageSender):
        self.sender = sender
```

## BASE-ARCH-006

```python
# Good: dependencies injected
class OrderService:
    def __init__(self, payment_gateway, email_service):
        self.payment_gateway = payment_gateway
        self.email_service = email_service

    def process_order(self, order):
        self.payment_gateway.charge(order.total)
        self.email_service.send_confirmation(order.customer_email)

# Easy to test with mocks
def test_process_order():
    mock_payment = Mock()
    mock_email = Mock()
    service = OrderService(mock_payment, mock_email)

    service.process_order(Order(total=100, customer_email="test@example.com"))

    mock_payment.charge.assert_called_once_with(100)
    mock_email.send_confirmation.assert_called_once()
```

## BASE-ARCH-019

Entities, value objects, an aggregate root and a repository contract. Money uses `Decimal` (or
integer cents), never float: `0.1 + 0.2 != 0.3`.

```python
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

# Entity: equality and hash by identity, not attributes
class User:
    def __init__(self, id: str, email: str):
        self.id = id
        self.email = email
    def __eq__(self, other):
        if not isinstance(other, User):
            return NotImplemented
        return self.id == other.id
    def __hash__(self):
        return hash(self.id)

# Value Object: immutable, compared by value
@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str
    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Currency mismatch")
        return Money(self.amount + other.amount, self.currency)

@dataclass(frozen=True)
class LineItem:
    product_id: str
    quantity: int
    unit_price: Money

# Aggregate Root: the only way to change its line items
class Order:
    def __init__(self, id: str):
        self.id = id
        self._line_items: list[LineItem] = []
    def add_item(self, product_id: str, quantity: int, unit_price: Money):
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        self._line_items.append(LineItem(product_id, quantity, unit_price))

# Repository: persistence contract the domain depends on
class OrderRepository(Protocol):
    def find_by_id(self, order_id: str) -> Order | None: ...
    def save(self, order: Order) -> None: ...
```

## BASE-ARCH-023

```python
# Port (interface)
class OrderRepository(ABC):
    def save(self, order): pass

# Adapter (implementation)
class PostgresOrderRepository(OrderRepository):
    def save(self, order):
        # Postgres-specific
        pass

# Domain uses port, not adapter
class OrderService:
    def __init__(self, repository: OrderRepository):
        self.repository = repository

# Wire at entry point
repository = PostgresOrderRepository(connection_string)
service = OrderService(repository)
```

## BASE-ARCH-029

```markdown
# ADR-NNNN: [Decision Title]

## Status
[Proposed | Accepted | Rejected | Deprecated | Superseded by ADR-NNNN] - YYYY-MM-DD

## Context
[Problem, forces, and constraints. State facts without advocating]

## Decision
[What we will do, in active voice: "We will ..."]

## Consequences
**Positive:** [Benefits]
**Negative:** [Costs and trade-offs we accept]
**Neutral:** [Other effects the team must live with]

## Alternatives Considered
| Option | Why not chosen |
|--------|----------------|
| [Option] | [Reason] |

## Related
- Supersedes: [ADR-NNNN, or none]
- Links: [Issue, PR, spec, diagram]
```

Superseding a decision: write the new ADR with `Supersedes: ADR-0007` under Related; in the old
ADR change only the Status to `Superseded by ADR-0012 - YYYY-MM-DD` and leave the body intact.

## BASE-ARCH-033

A tracer bullet for product search touches every layer with the least possible logic; ranking,
filtering and autocomplete are added in later iterations.

```python
# 1. Database
CREATE TABLE products (id UUID, name VARCHAR(255), price DECIMAL);

# 2. Repository
class ProductRepository:
    def search(self, query: str):
        return db.execute("SELECT * FROM products WHERE name ILIKE %s LIMIT 20", (f"%{query}%",)).fetchall()

# 3. Service
class SearchService:
    def search(self, query: str):
        return self.product_repo.search(query)

# 4. API
@app.get("/api/search")
def search(q: str):
    return {"results": search_service.search(q)}

# 5. UI
<input id="search" />
<div id="results"></div>
```

## BASE-ARCH-040

```python
# Bad (stateful): lost on restart
class ShoppingCart:
    carts = {}

# Good (stateless)
class ShoppingCart:
    def __init__(self):
        self.redis = redis.from_url(os.environ['REDIS_URL'])

    def add_item(self, user_id, item):
        self.redis.lpush(f'cart:{user_id}', json.dumps(item))
```

## BASE-ARCH-047

```python
import signal, sys

def graceful_shutdown(signum, frame):
    print("Shutting down gracefully...")
    # Finish current requests
    # Close DB connections
    # Flush logs
    sys.exit(0)

signal.signal(signal.SIGTERM, graceful_shutdown)
```

## BASE-ARCH-077

```python
# Before: nested
def calculate_discount(customer, order):
    if customer.is_premium:
        if order.total > 1000:
            if customer.loyalty_years > 5:
                return order.total * 0.20

# After: guards
def calculate_discount(customer, order):
    if not customer.is_premium:
        return 0
    if order.total <= 1000:
        return order.total * 0.10
    if customer.loyalty_years > 5:
        return order.total * 0.20
    return order.total * 0.15
```

## BASE-ARCH-093

```python
# Before: method uses another class more than its own
class Account:
    def overdraft_charge(self):
        if self.type.is_premium():
            return 10
        return 20

# After: moved to AccountType
class AccountType:
    def overdraft_charge(self):
        return 10 if self.is_premium() else 20

class Account:
    def overdraft_charge(self):
        return self.type.overdraft_charge()
```

## BASE-ARCH-102

```python
# Bad: require explicit configuration
# $ tool process --input-file data.csv --output-file out.json --format json --encoding utf-8

# Good: intelligent defaults
@click.command()
@click.argument('input_file')
@click.option('--output-file', default=None)
@click.option('--format', default=None)  # Auto-detect
@click.option('--encoding', default='utf-8')
def process(input_file, output_file, format, encoding):
    """Process a file with smart defaults"""
    if output_file is None:
        output_file = input_file.replace('.csv', '.json')
    if format is None:
        format = detect_format(output_file)
    do_process(input_file, output_file, format, encoding)

# $ tool process data.csv
```

## BASE-ARCH-111

```python
# Bad: cryptic errors
except Exception as e:
    click.echo(f"Error: {e}")
    sys.exit(1)

# Good: helpful errors with context
except VersionNotFound:
    click.echo(f"Version '{version}' not found.\n")
    click.echo("Available versions:")
    for v in get_available_versions()[-5:]:
        click.echo(f"  - {v}")
    click.echo("\nTo see all versions: mytool list-versions")
    sys.exit(1)
```
