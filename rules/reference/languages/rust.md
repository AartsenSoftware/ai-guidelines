# Rust reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## RS-NAME-001

```rust
pub struct UserService;
```

## RS-NAME-003

```rust
const MAX_RETRIES: u32 = 3;
```

## RS-STRUCT-002

```rust
if let Some(user) = find_user("123") {
    println!("{}", user.email);
}
```

## RS-ERR-001

```rust
pub fn read_config(path: &Path) -> Result<Config, ConfigError> {
    let contents = fs::read_to_string(path)
        .map_err(|e| ConfigError::FileRead(e))?;
    serde_json::from_str(&contents)
        .map_err(|e| ConfigError::ParseError(e))
}
```

## RS-ERR-002

```rust
use thiserror::Error;

#[derive(Error, Debug)]
pub enum DataError {
    #[error("File not found: {0}")]
    FileNotFound(String),
    #[error(transparent)]
    IoError(#[from] std::io::Error),
}
```

## RS-ERR-003

```rust
#[derive(Error, Debug)]
pub enum DataError {
    #[error(transparent)]
    IoError(#[from] std::io::Error),
}
```

## RS-TEST-001

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_add() {
        assert_eq!(add(2, 3), 5);
    }
}
```

## RS-TEST-002

```rust
#[test]
#[should_panic(expected = "divide by zero")]
fn test_divide_by_zero() {
    divide(10, 0);
}
```

## RS-TEST-003

```rust
#[tokio::test]
async fn test_async_function() {
    assert!(fetch_data().await.is_ok());
}
```

## RS-TEST-004

```rust
use proptest::prelude::*;

proptest! {
    #[test]
    fn test_reversible(s in "\\PC*") {
        let rev: String = s.chars().rev().collect();
        assert_eq!(s, rev.chars().rev().collect::<String>());
    }
}
```
