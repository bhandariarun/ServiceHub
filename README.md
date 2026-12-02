# ServiceHub

ServiceHub is a small booking app. Customers browse the catalog, request a time and follow up on their bookings. Staff use the admin screens to manage the catalog and take requests from pending to completed.

## Run it locally

You'll need Docker with Compose. From the repository root, run:

```sh
cp .env.example .env
docker compose up --build --wait
docker compose exec api python -m app.seed --demo
```

Open [ServiceHub](http://localhost:5173). The API container applies the Alembic migration on startup.

Sign in as **admin@example.com** with **ServiceHubDemo123!** using the default local environment. Create a customer account from the registration screen. The seed command creates the admin from `ADMIN_EMAIL` and `ADMIN_PASSWORD`. The `--demo` flag also adds sample services to an empty catalog. Change the example credentials and JWT secret before using the app outside your machine. Compose interpolates the PostgreSQL password into a connection URL, so use a URL-safe password in `POSTGRES_PASSWORD`.

### Run without Docker

Use Python 3.11+, Node 22+, and a running PostgreSQL database. Copy `.env.example` to `.env` and point `DATABASE_URL` at your database. In one terminal:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed --demo
uvicorn app.main:create_app --factory --reload
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

Vite defaults to `http://localhost:8000` for the API. If you change that address, set `VITE_API_URL` in `frontend/.env` for Vite or in the root `.env` for Compose. Set `FRONTEND_ORIGIN` to the actual browser origin if you change the frontend port.

## API

[Swagger UI](http://localhost:8000/docs) has request bodies, query parameters and response schemas. The [OpenAPI JSON](http://localhost:8000/openapi.json) is available from the running API.

For protected endpoints, call `POST /api/auth/login` with your email and password, then paste the returned `access_token` into Swagger's **Authorize** dialog.

| Area | Routes under `/api` |
| --- | --- |
| Authentication | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Public catalog | `GET /services`, `GET /services/categories`, `GET /services/{id}` |
| Admin catalog | `GET /admin/services`, `POST /services`, `PUT /services/{id}`, `DELETE /services/{id}` |
| Customer bookings | `POST /bookings`, `GET /bookings`, `GET /bookings/{id}`, `POST /bookings/{id}/cancel` |
| Admin bookings | `GET /admin/bookings`, `GET /admin/bookings/{id}`, `PATCH /admin/bookings/{id}/status` |
| Admin users | `GET /admin/users` |

Lists use `page` and `page_size`. The catalog supports `q`, `category` and `sort`. Booking lists support `status`, `date_from`, `date_to` and `sort`.

## How it works

The frontend uses React, Vite and Tailwind CSS. FastAPI handles validation and access checks, and SQLAlchemy handles each request's database session. The frontend keeps the short-lived bearer token in tab session storage. The API checks the signature, issuer, audience and expiration, then reads the current role from the database. Registration always creates a customer, and passwords are hashed with Argon2.

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : places
    SERVICES ||--o{ BOOKINGS : receives

    USERS {
        int id PK
        string email UK
        string name
        string password_hash
        string role
    }
    SERVICES {
        int id PK
        string name
        string category
        text description
        decimal price
        boolean active
    }
    BOOKINGS {
        int id PK
        int customer_id FK
        int service_id FK
        datetime scheduled_at
        text details
        decimal price
        string status
    }
```

All three tables have creation and update timestamps. PostgreSQL enforces unique emails, foreign keys, allowed role and status values, and nonnegative prices. Booking lists load the customer and service alongside each booking. They use indexed customer, status and time columns for common filters. Deactivating a service hides it from the public catalog and preserves existing bookings and their original prices. Prices are in USD.

| Current status | Next status |
| --- | --- |
| Pending | Confirmed or cancelled |
| Confirmed | In progress or cancelled |
| In progress | Completed |
| Completed or cancelled | Terminal |

Customers can cancel their own future pending or confirmed bookings. The API scopes customer detail and cancellation queries by owner. PostgreSQL row locks serialize conflicting bookings and service edits, so creation sees a consistent price and availability. Status changes lock the booking row before checking the current state. Several customers can request the same service at the same time because bookings represent requests and there is no staff-capacity calendar. The browser displays appointment times in local time, while API date filters use inclusive UTC dates.

## Tests

From `backend/`, run `python -m pytest -q` after installing `requirements-dev.txt`. The default suite uses a temporary SQLite database. Set `TEST_DATABASE_URL` to a PostgreSQL URL to run the same checks and the concurrent status update test. The PostgreSQL user needs permission to create schemas. Each test uses a temporary schema.

From `frontend/`, run `npm run build` to check TypeScript and build the frontend.

## Screenshots

| Customer | Admin |
| --- | --- |
| [Service catalog](docs/screenshots/service-catalog.png) | [Service management](docs/screenshots/admin-services.png) |
| [My bookings](docs/screenshots/my-bookings.png) | [Completed booking](docs/screenshots/admin-booking.png) |
| [Catalog on mobile](docs/screenshots/service-catalog-mobile.png) | |
