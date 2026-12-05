# Python reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## PY-TOOL-001

```bash
black src/ tests/
ruff check src/ tests/
mypy src/
```

## PY-TOOL-005

```toml
[tool.black]
line-length = 100
target-version = ['py311']

[tool.ruff]
line-length = 100
select = ["E", "F", "I", "N", "W"]

[tool.mypy]
python_version = "3.11"
strict = true
```

## PY-NAME-001

```python
MAX_RETRIES = 3

class DataProcessor:
    def __init__(self):
        self._cache = {}

    def process_item(self, item: dict) -> None:
        is_valid = self._validate(item)
```

## PY-STRUCT-001

```python
message = f"Hello, {name}"
```

## PY-STRUCT-002

```python
with open('file.txt') as f:
    content = f.read()
```

## PY-STRUCT-003

```python
result = [item * 2 for item in items if item > 0]
```

## PY-STRUCT-004

```python
# Wrong
def append_to_list(item, lst=[]):
    lst.append(item)

# Correct
def append_to_list(item, lst: list[int] | None = None) -> list[int]:
    if lst is None:
        lst = []
    lst.append(item)
    return lst
```

## PY-TYPE-001

```python
def process_data(items: list[int]) -> list[int]:
    """Double all values in the input list."""
    return [x * 2 for x in items]
```

## PY-TYPE-003

```python
@dataclass
class User:
    name: str
    email: str
    age: int | None = None
```

## PY-ERR-002

```python
class DataProcessingError(Exception):
    """Raised when data processing fails."""
    pass

try:
    data = json.load(f)
except FileNotFoundError as e:
    raise DataProcessingError(
        f"File not found: {path} | Remediation: Verify path exists"
    ) from e
except json.JSONDecodeError as e:
    raise DataProcessingError(
        f"Invalid JSON in {path}: {e} | Remediation: Validate format"
    ) from e
```

## PY-TEST-001

```bash
pip install pytest pytest-cov pytest-mock

pytest                                        # Run all tests
pytest tests/test_module.py::test_name       # Run specific test
pytest --cov=src --cov-report=term-missing   # Coverage with missing lines
```

## PY-TEST-002

```
project/
├── src/mymodule/
│   ├── __init__.py
│   └── core.py
├── tests/
│   ├── conftest.py
│   └── test_core.py
└── pyproject.toml
```

## PY-TEST-004

```python
def test_validation_rejects_empty_input():
    """Validation raises ValueError for empty input."""

def test_api_returns_404_for_missing_resource():
    """API returns 404 for non-existent resource."""
```

## PY-TEST-005

```python
def test_validation_raises_on_negative():
    """Validation raises ValueError for negative input."""
    with pytest.raises(ValueError, match="must be positive"):
        validate_score(-10)
```

## PY-TEST-006

```python
@pytest.fixture
def sample_user() -> dict:
    """Sample user data."""
    return {"name": "Test User", "email": "test@example.com"}

def test_load_data(sample_user):
    assert sample_user["name"] == "Test User"
```

## PY-TEST-007

```python
@pytest.mark.parametrize("input,expected", [
    (0, 0),
    (1, 2),
    (5, 10),
    (-3, -6),
])
def test_double(input, expected):
    """Double function produces correct output."""
    assert double(input) == expected
```

## PY-TEST-008

```python
def test_api_call_with_mock(mocker):
    """Fetch data from mocked API."""
    mock_get = mocker.patch('requests.get')
    mock_get.return_value.json.return_value = {"status": "success"}

    result = fetch_data("https://api.example.com")

    assert result["status"] == "success"
    mock_get.assert_called_once_with("https://api.example.com")

def test_file_read_with_mock(mocker):
    """Load JSON from mocked file."""
    mocker.patch('builtins.open', mocker.mock_open(
        read_data='{"key": "value"}'
    ))
    result = load_json_file("config.json")
    assert result == {"key": "value"}

@pytest.fixture
def mock_database(mocker):
    """Mock database connection."""
    mock_db = mocker.MagicMock()
    mock_db.query.return_value = [{"id": 1, "name": "Test"}]
    return mock_db
```

## PY-TEST-011

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
addopts = [
    "--strict-markers",
    "--cov=src",
    "--cov-report=term-missing",
    "--cov-fail-under=80",
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
```

## PY-TEST-013

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sort_idempotent(lst):
    """Sorting twice equals sorting once."""
    assert sorted(lst) == sorted(sorted(lst))
```

## PY-TEST-014

```python
@pytest.mark.integration
def test_database_integration():
    """Database integration test."""

@pytest.mark.skipif(
    not os.getenv("DATABASE_URL"),
    reason="No DATABASE_URL configured"
)
def test_database_connection():
    """Database connection test (requires DATABASE_URL)."""
```

Run only unit tests with `pytest -m "not integration"` and only integration tests with
`pytest -m integration`.

## PY-TEST-016

```python
@pytest.fixture
def temp_database():
    """Create temporary database for testing."""
    db = create_test_database()
    yield db
    db.drop_all_tables()  # Cleanup after test
```

## PY-TEST-017

```python
@pytest.mark.asyncio
async def test_async_function():
    """Async function test."""
    result = await async_fetch_data()
    assert result is not None
```

## PY-TEST-018

```python
def test_file_processing(tmp_path):
    """File processing with temporary directory."""
    input_file = tmp_path / "input.txt"
    input_file.write_text("test data")
    result = process_file(input_file)
    assert result is not None
```

## PY-TEST-019

```python
def test_with_env_var(monkeypatch):
    """Test using environment variable."""
    monkeypatch.setenv("API_KEY", "test-key")
    result = get_api_client()
    assert result.api_key == "test-key"
```

## PY-DEP-001

```python
# Standard library
import os
from pathlib import Path
from typing import Any

# Third-party
import requests

# Local
from myapp.config import settings
```

## PY-DOC-001

```python
def validate_input(data: dict[str, Any]) -> None:
    """Validate input data structure.

    Args:
        data: Input data dictionary

    Raises:
        ValueError: If data is invalid
    """
    if 'required_field' not in data:
        raise ValueError("Missing required_field")
```

## PY-DOC-002

```python
def calculate_score(
    base_score: int, multiplier: float, bonus: int = 0
) -> float:
    """Calculate final score with multiplier and bonus.

    Args:
        base_score: Initial score value
        multiplier: Score multiplier factor
        bonus: Additional bonus points (default: 0)

    Returns:
        Final calculated score

    Raises:
        ValueError: If base_score is negative

    Examples:
        >>> calculate_score(100, 1.5, 10)
        160.0
    """
    if base_score < 0:
        raise ValueError("base_score must be non-negative")
    return (base_score * multiplier) + bonus
```

## PY-SEC-001

```python
path = Path(file_path).resolve()
if not path.is_file():
    raise FileNotFoundError(f"File not found: {path}")
if path.suffix not in ['.json', '.csv']:
    raise ValueError(f"Unsupported file type: {path.suffix}")
```

## PY-SEC-002

```python
subprocess.run(
    ['convert', str(input_path), str(output_path)],
    check=True,
    timeout=60,
)
```
