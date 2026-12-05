# Java reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## JAVA-STRUCT-001

```java
var users = new ArrayList<User>();
```

## JAVA-STRUCT-002

```java
if (obj instanceof String str && str.length() > 0) System.out.println(str);
```

## JAVA-STRUCT-003

```java
var status = switch (userStatus) {
    case ACTIVE -> "User is active";
    case INACTIVE -> "User is inactive";
    default -> throw new IllegalStateException("Unknown: " + userStatus);
};
```

## JAVA-TYPE-001

```java
public record User(String id, String email, int age) {}
```

## JAVA-TYPE-002

```java
public Optional<User> findUser(String id) { return repository.findById(id); }
```

## JAVA-TYPE-003

```java
public void process(User user) { Objects.requireNonNull(user); }
```

## JAVA-TYPE-004

```java
public void setEmail(@NonNull String email) { this.email = email; }
```

## JAVA-ERR-001

A domain exception that extends `RuntimeException`, thrown with context and the original cause.

```java
public class DataProcessingException extends RuntimeException {
    public DataProcessingException(String message, Throwable cause) {
        super(message, cause);
    }
}

public Data processFile(Path filePath) {
    try {
        return objectMapper.readValue(Files.readString(filePath), Data.class);
    } catch (IOException e) {
        throw new DataProcessingException("Failed to process: " + filePath, e);
    }
}
```

## JAVA-TEST-002

```java
@Test
void add_TwoNumbers_ReturnsSum() {
    var calc = new Calculator();
    assertEquals(5, calc.add(2, 3));
}

@ParameterizedTest
@ValueSource(ints = {1, 2, 3})
void isPositive_ValidNumbers_ReturnsTrue(int n) {
    assertTrue(n > 0);
}
```

## JAVA-TEST-003

```java
@ExtendWith(MockitoExtension.class)
class UserServiceTest {
    @Mock private UserRepository repository;

    @Test
    void getUser_ValidId_ReturnsUser() {
        when(repository.findById("123")).thenReturn(Optional.of(new User("123", "user@test.com")));
        var user = new UserService(repository).getUserById("123");
        assertTrue(user.isPresent());
        assertEquals("user@test.com", user.get().email());
    }
}
```
