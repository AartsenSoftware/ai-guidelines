# C# reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## CS-STRUCT-001

```csharp
namespace MyApp.Services;
```

## CS-TYPE-001

Nullability, the null-conditional operator and pattern matching.

```csharp
#nullable enable

// Explicit nullability
public string? GetOptional() => null;
public string GetRequired() => "value";

// Null-conditional operator
var length = user?.Name?.Length ?? 0;

// Pattern matching
if (obj is string { Length: > 0 } str) Console.WriteLine(str);
```

## CS-TYPE-003

```csharp
public record User(string Id, string Email, int Age);
```

## CS-TYPE-004

```csharp
public class Config
{
    public string ApiUrl { get; init; } = string.Empty;
}
```

## CS-ERR-001

A custom exception with context that preserves the inner exception.

```csharp
public class DataProcessingException : Exception
{
    public DataProcessingException(string message, Exception? inner = null)
        : base(message, inner) { }
}

try
{
    var content = await File.ReadAllTextAsync(filePath);
    return JsonSerializer.Deserialize<Data>(content)
        ?? throw new DataProcessingException("Deserialization failed");
}
catch (FileNotFoundException ex)
{
    throw new DataProcessingException($"File not found: {filePath}", ex);
}
```

## CS-TEST-002

```csharp
using Xunit;

public class CalculatorTests
{
    [Fact]
    public void Add_TwoNumbers_ReturnsSum()
    {
        var calc = new Calculator();
        Assert.Equal(5, calc.Add(2, 3));
    }

    [Theory]
    [InlineData(0, 0, 0)]
    [InlineData(1, 2, 3)]
    [InlineData(-1, 1, 0)]
    public void Add_VariousInputs(int a, int b, int expected)
    {
        Assert.Equal(expected, new Calculator().Add(a, b));
    }
}
```

## CS-TEST-004

```csharp
using Moq;

[Fact]
public async Task GetUser_ValidId_ReturnsUser()
{
    var mockRepo = new Mock<IUserRepository>();
    mockRepo.Setup(r => r.GetByIdAsync("123"))
        .ReturnsAsync(new User { Id = "123", Name = "Test" });

    var service = new UserService(mockRepo.Object);
    var user = await service.GetUserAsync("123");

    Assert.NotNull(user);
    Assert.Equal("Test", user.Name);
    mockRepo.Verify(r => r.GetByIdAsync("123"), Times.Once);
}
```

## CS-TEST-007

```csharp
[Fact]
public async Task ProcessAsync_InvalidData_ThrowsException()
{
    var service = new DataService();
    await Assert.ThrowsAsync<ArgumentException>(() => service.ProcessAsync(null));
}
```

## CS-CONC-001

```csharp
public async Task<User> GetUserAsync(string id)
{
    var user = await _repository.GetByIdAsync(id);
    return user ?? throw new NotFoundException($"User {id} not found");
}
```
