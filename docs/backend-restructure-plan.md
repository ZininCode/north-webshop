# Backend restructure plan

Status: approved by the user on 2026-12-07; implemented on branch `refactor/layered-backend`
(not merged, not deployed). See [implementation status](implementation-status.md) for the
verified result and [backend architecture](architecture.md) for the resulting design.

## Goal

Reorganise the backend into the classic Spring Boot layers (`controller/`, `service/`,
`repository/`, `model/`) used by the original WebshopJava project, without the former
`catalogue` and `shop` groupings. The result should be easy to read for a reviewer, follow
standard Spring Boot practice, avoid unnecessary patterns, and be straightforward to re-implement
in another language later.

Unchanged by this restructure:

- API paths, JSON field names, status codes and error messages (the React frontend is untouched)
- database schema and Flyway migrations (no new migration)
- configuration, environment variables, JAR name and deployment files
- dependencies (no Lombok, mapping library or other new library)
- row locking, idempotent checkout, price snapshots, ownership checks and the health endpoint

## Target structure

```
nz/webshop/
├── WebshopApplication.java
├── controller/   HTTP only: URLs, request validation, status codes
│   ├── ProductController      GET /api/products, /api/products/{id}
│   ├── CategoryController     GET /api/categories
│   ├── AuthController         GET /api/auth/me, /api/auth/csrf
│   ├── AccountController      PUT /api/account
│   ├── OrderController        /api/orders, /api/orders/{id}, /api/orders/{id}/cancel
│   ├── AdminController        /api/admin/**
│   └── HealthController       GET /api/health
├── service/      business rules
│   ├── ProductService, CategoryService, AccountService
│   └── OrderService, AdminService, HealthService
├── repository/   database access only (Spring Data JPA)
│   ├── ProductRepository, CategoryRepository
│   └── CustomerRepository, OrderRepository
├── model/        tables and fixed values
│   ├── Product, Category, Customer, Order, OrderLine
│   └── OrderStatus, Role
├── dto/          JSON request/response records, one per file
├── exception/    NotFoundException, ConflictException, InvalidRequestException,
│                 UnauthorizedException, ApiExceptionHandler
└── config/       SecurityConfig, GoogleLoginRedirects
```

Layer rule: calls only go down, `controller → service → repository`. Controllers never use a
repository. Services do not use HTTP or Spring Security types. Repositories contain no business
rules.

## Mapping from the former classes

| Former | New |
|---|---|
| `catalogue/CatalogueController` | `ProductController` + `CategoryController` |
| `catalogue/CatalogueService` | `ProductService` + `CategoryService` |
| `catalogue/Product`, `Category`, repositories | `model/`, `repository/` |
| `catalogue/CatalogueDtos`, `shop/ShopDtos` | separate records in `dto/` |
| `shop/ShopController` | `AuthController` + `AccountController` + `OrderController` |
| `shop/Accounts` | `AccountService` + `CustomerRepository` + `Customer`, `Role` |
| `shop/Orders` | `OrderService` + `OrderRepository` + `Order`, `OrderLine`, `OrderStatus` |
| `shop/AdminController`, `AdminService` | `controller/AdminController`, `service/AdminService` |
| `error/ApiErrors` | `exception/ApiExceptionHandler` + domain exceptions |
| `health/*` | `controller/HealthController`, `service/HealthService` |

## Technical decisions

1. **Spring Data JPA for every table.** Stock and order locking use repository methods with
   `@Lock(PESSIMISTIC_WRITE)`, which issue the same `SELECT … FOR UPDATE` as before. The
   customer upsert at login remains one native SQL statement because it must be atomic.
   `ddl-auto=validate` checks the entities against the Flyway schema at startup.
2. **One database-backed admin check.** The role is read from the `customers` table on each
   admin request, so a session authority alone never grants admin rights and role changes apply
   immediately. Implemented as one `@PreAuthorize` on `AdminController` (Spring method security)
   rather than a filter rule in `SecurityConfig`: a filter-level denial returned an empty 403,
   whereas method security keeps the existing `Administrator access required.` problem detail.
3. **Controllers resolve the signed-in customer** and pass a plain `customerId` to services.
4. **Domain exceptions** replace `ResponseStatusException` in services; `ApiExceptionHandler`
   maps them to the same `ProblemDetail` responses as before.
5. **Frontend contract kept:** `403` for unauthenticated requests, `{"saved": true}` from admin
   saves, prices and totals as decimal strings, and the same field names. Only the `createdAt`
   format changed, to a standard ISO-8601 instant (`2026-12-07T11:07:47.121877Z` instead of
   `2026-12-07T11:07:47.121+00:00`); the frontend's `new Date(...)` reads both as the same time.

## Steps

Each step is a commit on `refactor/layered-backend` and must pass the backend tests.

1. Move product/category, health, config and error code into the layer packages; split the
   catalogue controller and service; move DTOs and tests.
2. Add `OrderStatus`, `Role` and the domain exceptions with `ApiExceptionHandler`.
3. Accounts: `Customer`, `CustomerRepository`, `AccountService`, `AuthController`,
   `AccountController`; one central admin check.
4. Orders: `Order`, `OrderLine`, `OrderRepository`, `OrderService`, `OrderController`.
5. Admin: `AdminService` uses the shared repositories.
6. Clean-up: remove the old packages, consistent formatting, no `Map`/`Object` responses.
7. Documentation: README architecture section, `docs/architecture.md`, status and changelog.

## Tests

Test behaviour is preserved; set-up code changes where it mocked `JdbcTemplate` or called the
old classes. Tests mirror the main packages (`controller/`, `service/`, `dto/`, `config/`); the
MySQL tests that exercise the full application live in `nz.webshop` as `PublicApiMySqlTest` and
`SignedInApiMySqlTest`.

Run from `backend/`:

```sh
SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest --no-daemon
```

A local browser check (browsing, Google login, checkout, cancellation, admin pages) remains a
user-performed step.

## Out of scope

Deployment, frontend changes, new libraries (OpenAPI UI, ArchUnit), Spring Boot Actuator and
tidying the wider `docs/` folder. Each would be a separate decision.
