---
id: JAVA-SPRING
dimension: framework
title: Spring Boot
extends: [JAVA]
globs: ["**/*.java"]
detect:
  contains:
    - file: pom.xml
      pattern: spring-boot
    - file: build.gradle
      pattern: spring-boot
    - file: build.gradle.kts
      pattern: spring-boot
---

# Spring Boot

## Controllers

- **JAVA-SPRING-001** (should): Use `@RestController` for REST API controllers.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-001)
- **JAVA-SPRING-002** (should): Validate request bodies with `@Valid`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-001)
- **JAVA-SPRING-003** (should): Return `ResponseEntity` from controller methods to set explicit status codes.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-001)

## Services

- **JAVA-SPRING-004** (should): Annotate service classes with `@Service`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-004)
- **JAVA-SPRING-005** (should): Use `@Transactional` for database operations.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-004)
- **JAVA-SPRING-006** (should): Mark read-only methods with `@Transactional(readOnly = true)`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-004)

## Data access

- **JAVA-SPRING-007** (should): Make repositories interfaces that extend `JpaRepository`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-007)
- **JAVA-SPRING-008** (should): Write custom queries as derived query method names or with `@Query`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-007)
- **JAVA-SPRING-009** (should): Annotate entity classes with `@Entity` and `@Table`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-009)
- **JAVA-SPRING-010** (should): Declare indexes on frequently queried columns in `@Table(indexes = ...)`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-009)
- **JAVA-SPRING-011** (should): Set entity timestamps in lifecycle callbacks (`@PrePersist`, `@PreUpdate`).
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-009)
- **JAVA-SPRING-012** (should): Put Bean Validation annotations such as `@NotNull`, `@Email` and `@Size` on request DTO fields.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-012)

## Error handling

- **JAVA-SPRING-013** (should): Handle exceptions centrally in a `@RestControllerAdvice` class.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-013)

## Configuration

- **JAVA-SPRING-014** (should): Split configuration by environment into profile files such as `application-dev.yml` and `application-prod.yml`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-014)
- **JAVA-SPRING-015** (should): Write configuration files in YAML (`application.yml`).
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-014)

## Security

- **JAVA-SPRING-016** (should): Use Spring Security for authentication.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-016)
- **JAVA-SPRING-017** (should): Validate JWTs in a filter in the Spring Security filter chain.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-016)
- **JAVA-SPRING-018** (should): Apply Spring method-level security.

## Testing

- **JAVA-SPRING-019** (should): Use `@SpringBootTest` for integration tests.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-019)
- **JAVA-SPRING-020** (should): Use `MockMvc` for controller tests.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-019)
- **JAVA-SPRING-021** (should): Use `@MockBean` to mock services in Spring tests.

## Performance

- **JAVA-SPRING-022** (should): Use connection pooling for the datasource, configured under `spring.datasource.hikari`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-014)
- **JAVA-SPRING-023** (should): Cache frequently accessed data with `@Cacheable`.
  [Example](../../reference/frameworks/java/spring-boot.md#java-spring-023)
