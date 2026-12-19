# StockFlow: Multi-tenant Inventory Management

A multi-tenant stock management system. Each company signs up on its own, gets
its own users, warehouses, products and stock, and can never see another
company's data.

**Stack:** Django + Django REST Framework (backend), React with Vite (frontend),
PostgreSQL (database), JWT authentication (SimpleJWT).

## Demo credentials

| Role | Email | Password |
|---|---|---|
| Admin | [Silicon@gmail.com] | [Silicon@123] |
| Manager | [manager@silicon.com] | [Manager@123] |
| Staff | [manager@silicon.com] | [Staff@123] |

Company: [company name]. There is no seed command, so these accounts were
created through the app. To see tenant isolation, sign up a second company.

## Setup (without Docker)

### 1. Database
Install PostgreSQL and create an empty database named `stockflow`.

### 2. Backend
```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and fill in your own values (secret key,
database name, user, password, host, port). Then:
```
python manage.py migrate
python manage.py runserver
```
The API runs at http://127.0.0.1:8000/api/v1/

### 3. Frontend
```
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

### 4. Tests
```
cd backend
python manage.py test
```

## Architecture

- **accounts app:** companies (tenants), the custom email-login user, roles,
  signup, JWT login/refresh, `/auth/me/`, and Admin-only user creation.
- **inventory app:** warehouses, products, stock levels, the stock-movement
  ledger and the reports.
- **React app:** one API client with a token interceptor, and pages for
  login/signup, products, warehouses, movements, reports and users.

### Tenant isolation (three locks on every request)
1. **Authentication:** every endpoint requires a valid JWT (default
   `IsAuthenticated`), except signup and login.
2. **Role permissions:** reusable permission classes (`IsCompanyMember`,
   `IsManagerOrReadOnly`, `IsAdmin`, `IsAdminOrManager`) implement the role table.
3. **Tenant scoping:** every ViewSet's `get_queryset` filters by the caller's
   company, so another company's record returns **404** (not 403, which would
   confirm the record exists). The company on new records comes from the
   logged-in user, never from the request body. Product and warehouse ids sent
   in a movement are checked against the caller's company in the serializer.

### Roles
| Role | Can do |
|---|---|
| Admin | Everything, including creating users |
| Manager | Manage products and warehouses, all movements, reports |
| Staff | Read products, record stock in and out (no transfers), no reports |

The role is read from the database on every request, so a role change takes
effect immediately even with an unexpired token.

## Key decisions and trade-offs

- **Stock levels:** I keep an immutable ledger (`StockMovement`) **and** a
  `StockLevel` table (current quantity per product per warehouse), updated in
  the same transaction. This gives fast reads and a simple negative-stock
  check. The risk is the two drifting apart, which I limit by changing stock
  only through the movement endpoint. Movements can't be edited or deleted
  through the API (PUT, PATCH and DELETE return 405).
- **Atomic transfers:** a movement runs inside `transaction.atomic()`; if any
  step fails, the deduction is rolled back. The source row is locked with
  `select_for_update` to avoid two requests spending the same stock.
- **Negative stock:** controlled per company by `allow_negative_stock`
  (default: not allowed).
- **SKU** is unique per company (database constraint plus serializer check).
- **Money** uses `DecimalField`, never floats.
- **Tokens** are stored in `localStorage` and refreshed automatically on a 401.
  Trade-off: readable by scripts if the site has an XSS bug; an HttpOnly
  cookie would be safer but needs more setup.
- **Role-based UI** only hides buttons. The backend enforces the real rules.

## Tests
`python manage.py test` covers: tenant isolation (list and detail return only
own company; other company's record is 404), role permissions, SKU uniqueness
per tenant, stock in/out, negative stock rejection, transfers, failed
transfers changing nothing, Staff not being allowed to transfer, and report
access. [Update the number of tests that pass: __ tests, all passing.]

## What I skipped, and why (time-boxed task)
- Weighted average cost: valuation uses the product cost price instead.
- ADJUSTMENT and RETURN movement types, and suppliers.
- Audit log.
- Invite-by-email flow, changing roles and deactivating users from the UI
  (an Admin creates Manager and Staff users directly; roles can be changed in
  the Django admin).
- Rate limiting on auth endpoints.
- Django-filter, pagination and OpenAPI docs (drf-spectacular is installed but
  not configured); the frontend search is client-side.
- Dashboard page, edit forms, responsive layout.
- Seed command, Docker and docker-compose.
- Product barcode, and all bonus items.

## What I would do with more time
1. Weighted average cost and the remaining movement types.
2. Audit log for movements and user or role changes.
3. Full user management (invites, role changes, deactivation).
4. Pagination, filtering and the OpenAPI docs.
5. Docker setup, a seed command and linting in CI.
6. HttpOnly cookie for the refresh token.