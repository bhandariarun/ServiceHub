# ServiceHub

ServiceHub is a service booking app. Customers can browse and filter the catalog, request an appointment, and manage their bookings. Admins can edit prices and availability, review customer requests, and update booking statuses.

## Run with Docker

From the repository root, using Docker Compose v2:

```sh
cp .env.example .env
docker compose up --build --wait
docker compose exec api python -m app.seed --demo
```

Open the [app](http://localhost:5173), [Swagger UI](http://localhost:8000/docs), or [OpenAPI JSON](http://localhost:8000/openapi.json). The API container runs the Alembic migration when it starts.

Sign in with the `ADMIN_EMAIL` and `ADMIN_PASSWORD` values in your local `.env`. Register through the app to try the customer flow. The seed command creates the admin account and adds sample services if the catalog is empty. Use `docker compose down` to stop the stack. PostgreSQL data stays in the Compose volume.

## Run without Docker

Use Python 3.11+, Node.js 22.13+, and a running PostgreSQL database. Copy `.env.example` to `.env`, create a database and database user, and update `DATABASE_URL` with the connection details. Keep the `postgresql+psycopg://` scheme.

Start the API from `backend/`:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed --demo
uvicorn app.main:create_app --factory --reload
```

In a second terminal, start Vite from `frontend/`:

```sh
npm ci
npm run dev
```

| Setting | Where it is used |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Compose uses these to create the database and construct the API connection URL. Use a URL-safe password. |
| `DATABASE_URL` | The API and Alembic use this for a standalone database connection. Compose supplies its own URL. |
| `JWT_SECRET`, `TOKEN_MINUTES` | JWT signing key and token lifetime. Use a secret of at least 32 characters and replace the demo secret outside local development. |
| `FRONTEND_ORIGIN` | Set this to the exact browser origin allowed by API CORS if the frontend URL changes. |
| `VITE_API_URL` | Defaults to `http://localhost:8000`. Set it in `frontend/.env` for Vite development or in the root `.env` for a Compose build. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Credentials used when seeding the admin account. |

## API

All routes in the table start with `/api`. To try a protected route in Swagger, send your email and password to `POST /api/auth/login`, then paste the returned `access_token` into **Authorize**.

For a quick walkthrough, register a customer and sign in, then call `GET /api/services` to find a service ID. Use that ID and a future date with a time-zone offset in the `POST /api/bookings` example. Sign in as the seeded admin and replace the token in **Authorize** to try the admin status endpoint.

| Area | Routes |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| Public catalog | `GET /services`, `GET /services/categories`, `GET /services/{id}` |
| Admin catalog | `GET /admin/services`, `POST /services`, `PUT /services/{id}`, `DELETE /services/{id}` |
| Customer bookings | `POST /bookings`, `GET /bookings`, `GET /bookings/{id}`, `POST /bookings/{id}/cancel` |
| Admin bookings | `GET /admin/bookings`, `GET /admin/bookings/{id}`, `PATCH /admin/bookings/{id}/status` |
| Admin users | `GET /admin/users` |

Lists use `page` and `page_size`. The catalog supports `q`, `category`, and `sort`. Booking lists support `status`, `date_from`, `date_to`, and `sort`. Date filters are inclusive UTC dates. The frontend displays appointment times in the browser's local time zone.

## Project layout

| Path | Purpose |
| --- | --- |
| `backend/app/api/` | FastAPI routes and role checks |
| `backend/app/core/` | Settings, JWT handling, and HTTP exceptions |
| `backend/app/db/` | SQLAlchemy base and async database sessions |
| `backend/app/models/` and `backend/app/schemas/` | Database mappings and Pydantic request and response schemas |
| `backend/app/services/` | Catalog, authentication, and booking logic |
| `backend/app/utils/` | Pagination and error response handlers |
| `backend/alembic/` and `backend/tests/` | Database migrations and API tests |
| `frontend/src/App.tsx` and `frontend/src/components/` | React routes, page components, and shared UI |
| `frontend/src/context/` and `frontend/src/lib/` | Session state, API calls, and data fetching |
| `frontend/src/index.css` | Shared styles and Tailwind utilities |

## Database and booking rules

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

Each table has creation and update timestamps. Bookings keep a copy of the price at the time of the request. Deactivation hides a service from the public catalog and preserves its booking history.

| Current status | Allowed next statuses |
| --- | --- |
| Pending | Confirmed, cancelled |
| Confirmed | In progress, cancelled |
| In progress | Completed |
| Completed or cancelled | Terminal |

Customers can only view their own bookings. They can cancel their own pending or confirmed bookings before the scheduled time. The API reads the user's current role from the database and registration creates customer accounts only. Passwords are hashed with Argon2.

The frontend stores the access and refresh tokens in browser session storage for the current tab. Refresh tokens expire 14 days after sign-in by default. Each refresh replaces the previous token, and signing out revokes the current refresh token.

PostgreSQL locks the booking row while checking and applying a status change. Booking creation locks the service row while checking availability and recording the price. Multiple customers can request the same time because the app treats bookings as requests and has no staff-capacity calendar.

## Checks

From `backend/`, after installing the dev dependencies:

```sh
python -m pytest -q
```

The default suite uses temporary SQLite files. Set `TEST_DATABASE_URL` to a PostgreSQL connection URL to include the concurrent status update test. The PostgreSQL user needs permission to create temporary test schemas.

From `frontend/`:

```sh
npm run lint
npm run build
```
