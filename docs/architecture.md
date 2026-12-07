# Backend architecture

This document describes the backend without depending on Java details, so it can also serve as
the specification for re-implementing the backend in another language. The React frontend and
the MySQL schema stay the same for any implementation that follows it.

## Layers

```
Browser (React) ──HTTP/JSON──▶ controller ──▶ service ──▶ repository ──▶ MySQL
```

| Layer | Responsibility | Java package |
| --- | --- | --- |
| controller | URLs, request validation, HTTP status codes; finds the signed-in customer | `nz.webshop.controller` |
| service | Business rules and transactions | `nz.webshop.service` |
| repository | Database access only | `nz.webshop.repository` |
| model | Tables and fixed values (`OrderStatus`, `Role`) | `nz.webshop.model` |
| dto | JSON request and response shapes | `nz.webshop.dto` |
| exception | Domain errors and their mapping to problem responses | `nz.webshop.exception` |
| config | Security, Google sign-in redirects | `nz.webshop.config` |

Rule: calls only go down. Controllers never use repositories, services do not use HTTP or
security types, and repositories contain no business rules.

| Area | Controller | Service | Repository | Model |
| --- | --- | --- | --- | --- |
| Products | `ProductController` | `ProductService` | `ProductRepository` | `Product` |
| Categories | `CategoryController` | `CategoryService` | `CategoryRepository` | `Category` |
| Sign-in state | `AuthController` | `AccountService` | `CustomerRepository` | `Customer`, `Role` |
| Profile | `AccountController` | `AccountService` | `CustomerRepository` | `Customer` |
| Orders | `OrderController` | `OrderService` | `OrderRepository` | `Order`, `OrderLine`, `OrderStatus` |
| Administration | `AdminController` | `AdminService`, `OrderService` | product, category and order repositories | |
| Health | `HealthController` | `HealthService` | database connection check | |

## API

All responses are JSON. Money is a decimal string such as `"24.90"`; the currency is `NZD`.
Dates are ISO-8601 UTC instants. Errors use RFC 9457 problem responses with a `detail` message.
Every change (`POST`, `PUT`, `DELETE`) needs the session's CSRF token in the header named by
`/api/auth/csrf`.

### Public

| Method and path | Result |
| --- | --- |
| `GET /api/health` | `{"status":"UP"}` 200, or `{"status":"DOWN"}` 503; never cached |
| `GET /api/categories` | `[{id, name}]` sorted by name |
| `GET /api/products?q=&categoryId=&page=0&size=12` | `{items, page, size, totalItems, totalPages}`; search in name and description, size 1–48 |
| `GET /api/products/{id}` | `{id, name, description, price, currency, stock, imagePath, category: {id, name}}` |
| `GET /api/auth/me` | `{authenticated, loginAvailable, customer?}` |
| `GET /api/auth/csrf` | `{headerName, token}` |
| `GET /oauth2/authorization/google` | Starts Google sign-in (framework) |
| `POST /api/auth/logout` | 204, ends the session (framework) |

### Signed-in customer

| Method and path | Result |
| --- | --- |
| `PUT /api/account` `{displayName, recipient, address}` | Customer `{id, email, displayName, role, recipient, address}` |
| `POST /api/orders` `{requestKey, recipient, address, lines: [{productId, quantity}]}` | Order |
| `GET /api/orders?page=0` | `[{id, status, total, currency, createdAt}]`, newest first, 25 per page |
| `GET /api/orders/{id}` | Order `{id, customerId, status, recipient, address, total, currency, createdAt, lines: [{productId, name, unitPrice, quantity}]}` |
| `POST /api/orders/{id}/cancel` | Order |

### Administrator

| Method and path | Result |
| --- | --- |
| `GET /api/admin/products?page=0` | `[{id, name, description, price, stock, imagePath, categoryId}]`, 25 per page |
| `POST /api/admin/products` | `{"saved": true}` |
| `PUT /api/admin/products/{id}` (body includes `expectedStock`) | `{"saved": true}` |
| `DELETE /api/admin/products/{id}` | 200 |
| `POST /api/admin/categories`, `PUT /api/admin/categories/{id}` `{name}` | `{"saved": true}` |
| `DELETE /api/admin/categories/{id}` | 200 |
| `GET /api/admin/orders?page=0`, `GET /api/admin/orders/{id}` | All customers' orders |
| `PUT /api/admin/orders/{id}/status` `{status: "SHIPPED" or "CANCELLED"}` | Order |

## Business rules

**Identity and roles**

- Sign-in is Google OpenID Connect only, and the Google email must be verified.
- A customer is identified by Google issuer and subject, never by email. The first sign-in
  creates the customer with role `CUSTOMER`.
- Admin rights come only from the `customers.role` column and are read on every admin request.
  Session authorities never grant admin rights.
- Customer ids always come from the session, never from the request body.

**Checkout**

1. Lock the customer row so the same customer's submissions run one at a time.
2. Reject duplicate product lines (400). Quantities are 1–99, at most 50 lines.
3. Fingerprint the cart (SHA-256 over length-prefixed recipient and address plus sorted
   product quantities). If the customer already used the `requestKey`, return that order when
   the fingerprint matches, otherwise reject (409).
4. Lock the products in ascending id order. Any missing product or insufficient stock rejects
   the whole order (409).
5. Store the order and its lines with each product's current name and unit price (snapshot),
   compute the total on the server, and reduce stock. All of this is one transaction.

**Order status**

- Only `PLACED` orders change status. Repeating the current status returns the order unchanged.
- Customers may cancel only their own orders; other customers' orders are reported as not found.
- Administrators may set `SHIPPED` or `CANCELLED`.
- Cancelling returns each line's quantity to stock exactly once.

**Administration**

- Editing a product requires the stock value shown when the form was opened. The check runs on
  a locked row, so a stale form cannot overwrite a checkout's stock deduction (409).
- Products and categories that are still referenced cannot be deleted (409).

## Data model

Flyway SQL migrations in `backend/src/main/resources/db/migration` own the schema; the
application only validates it. Any implementation can use the same SQL files.

| Table | Key columns |
| --- | --- |
| `categories` | `id`, unique `name` |
| `products` | `id`, `name`, `description`, `price DECIMAL(12,2)`, `currency`, `stock ≥ 0`, `image_path`, `category_id` |
| `customers` | `id`, unique (`issuer`, `subject`), `email`, `display_name`, `role`, `recipient`, `address` |
| `shop_orders` | `id`, `customer_id`, unique (`customer_id`, `request_key`), `request_hash`, `status`, `recipient`, `address`, `total DECIMAL(16,2)`, `currency`, `created_at` |
| `order_lines` | `id`, `order_id`, `product_id`, snapshot `name` and `unit_price`, `quantity` 1–99 |

## Errors

| Situation | Status | Example detail |
| --- | --- | --- |
| Invalid query or path parameter | 400 | `Invalid request parameters.` |
| Invalid request body | 400 | `Check the submitted fields and quantities.` |
| Business rule broken | 400 | `Duplicate product lines are not allowed.` |
| Not signed in | 401 | (no `detail`) |
| Missing or invalid CSRF token | 403 | (no `detail`) |
| Signed in without admin role on an admin endpoint | 403 | `Administrator access required.` |
| Missing record | 404 | `Order not found.` |
| Conflict with current state | 409 | `Insufficient stock for …` |

## Tests

| Kind | Location | Database |
| --- | --- | --- |
| Controller and security tests | `controller/*Test` | none (services mocked) |
| Service and DTO unit tests | `service/*Test`, `dto/*Test` | none |
| Full-application tests | `PublicApiMySqlTest`, `SignedInApiMySqlTest` | disposable MySQL started by the test |

The MySQL tests cover exact totals and snapshots, rollback, ownership, CSRF, admin boundaries,
cancellation, simultaneous checkouts and simultaneous retries.

## Frontend

The React frontend follows the same direction: pages call `api/`, and `api/` calls the backend.

| Part | Responsibility | Folder or file |
| --- | --- | --- |
| api | One `request()` (CSRF token, problem `detail` as the error message), DTO types, one file of calls per backend area | `frontend/src/api/` |
| pages | One component per route; admin pages in `pages/admin/` | `frontend/src/pages/` |
| components | Shared parts: layout and access guards, header, dialogs, product and order display | `frontend/src/components/` |
| state | Signed-in user, cart and sign-in dialog | `frontend/src/session.tsx` |
| rules | Cart limits and storage, checkout retry key, exact money in cents | `cart.ts`, `money.ts` |

Routes are one table in `App.tsx`. Access guards there only choose what to show; the backend
checks every request again. Data loading uses `useLoad` (cancels older requests and ignores
their late answers) and actions use `useAction` (busy flag and error message).

## Equivalents in other stacks

| Layer | Java / Spring Boot | C# / ASP.NET Core | TypeScript / NestJS | Python / FastAPI | Go |
| --- | --- | --- | --- | --- | --- |
| controller | `@RestController` | `ControllerBase` | `@Controller` | router | handler |
| service | `@Service` | service class | `@Injectable` | service module | service struct |
| repository | Spring Data JPA | EF Core `DbContext` | TypeORM / Prisma | SQLAlchemy | `database/sql` |
| model | `@Entity` | entity class | entity | model | struct |
| dto | `record` | `record` | class with validators | Pydantic model | struct with tags |
| errors | `@RestControllerAdvice` | exception middleware | exception filter | exception handler | error middleware |
| row lock | `@Lock(PESSIMISTIC_WRITE)` | `FromSql("… FOR UPDATE")` | `setLock("pessimistic_write")` | `with_for_update()` | `SELECT … FOR UPDATE` |
