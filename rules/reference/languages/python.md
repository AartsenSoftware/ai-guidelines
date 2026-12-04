# Python reference

## PY-STRUCT-003

A default value is created once, when the function is defined, and shared by every call.

```python
# Wrong: every call without `tags` appends to the same list.
def add_tag(tag: str, tags: list[str] = []) -> list[str]:
    tags.append(tag)
    return tags


# Right
def add_tag(tag: str, tags: list[str] | None = None) -> list[str]:
    tags = [] if tags is None else tags
    tags.append(tag)
    return tags
```

## PY-ERR-001

A broad handler hides programming errors and catches `KeyboardInterrupt` and `SystemExit` as well.

```python
# Wrong: a typo inside `load` is reported as "missing configuration".
try:
    config = load(path)
except:
    config = DEFAULTS

# Right
try:
    config = load(path)
except FileNotFoundError:
    config = DEFAULTS
```
