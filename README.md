# ServiceHub

ServiceHub is a service booking app. Visitors can search and filter the public catalog. Customers can request appointments, track their bookings, and cancel eligible requests. Admins can manage the catalog, update booking statuses, and see booking counts by status on their dashboard.

The frontend uses React, TypeScript, Vite, and Tailwind CSS. The API uses FastAPI, Pydantic, and async SQLAlchemy, with PostgreSQL and Alembic migrations. Docker Compose runs PostgreSQL, the API, and the frontend served by Nginx.

## Run with Docker

With Docker and Compose v2, copy the configuration template from the repository root.

```sh
cp .env.example .env
```

In `.env`, replace the placeholders for `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `JWT_SECRET`. Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` if you plan to seed demo data. Remove the placeholder lines for `DATABASE_URL`, `TOKEN_MINUTES`, `FRONTEND_ORIGIN`, and `VITE_API_URL` to use Compose's generated database URL and local defaults.

### Build and start

Run these commands from the repository root to build the API and web images, then start the stack in the background and wait for the health checks.

```sh
docker compose build
docker compose up -d --wait
```

The API container applies Alembic migrations at startup. Open the [web app](http://localhost:5173), [Swagger UI](http://localhost:8000/docs), or [OpenAPI schema](http://localhost:8000/openapi.json).

### Seed demo data

Once the stack is ready, run the seed command inside the API container. It uses the configured admin credentials and adds six sample services if the catalog is empty.

```sh
docker compose exec api python -m app.seed --demo
```

Refresh the web app to see the sample services. Omit `--demo` to create just the administrator. Sign in with the credentials you configured locally. Use **Register** in the web app to create a customer account. Re-running the seed command with the same administrator email keeps the existing password.

### Stop the stack

Stop the containers and keep them available for the next startup.

```sh
docker compose stop
```

Use `docker compose up -d --wait` to start them again. To stop and remove the containers and Compose network, use `docker compose down`. Both stop commands preserve PostgreSQL data in the `pgdata` volume.

## Run without Docker

Use Python 3.12 and Node.js 22.13 or later in the 22.x series to match CI, plus a running PostgreSQL database. Copy `.env.example` to `.env` at the repository root. Create a database and a user that can run migrations in it, then set `DATABASE_URL` and `JWT_SECRET`. Use the `postgresql+psycopg://` scheme for the URL. Replace or remove the other placeholder lines using the configuration table below.

Start the API from `backend/`:

```sh
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:create_app --factory --reload
```

In a second terminal, start Vite from `frontend/`:

```sh
npm ci
npm run dev
```

If you set admin credentials, run `python -m app.seed --demo` from `backend/` with the virtual environment active. Use the same local URLs as the Docker setup.

## Configuration

Keep actual credentials, signing keys, and connection strings in your local environment or ignored `.env` files. The committed `.env.example` uses placeholders. Generate a private signing key with `openssl rand -hex 32`. For a standalone PostgreSQL URL, use the shape `postgresql+psycopg://<user>:<password>@<host>:<port>/<database>` and URL-encode any reserved characters in the credentials.

| Setting | Where it is used |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Compose uses these to create the database and construct the API connection URL. Use a URL-safe password. |
| `DATABASE_URL` | The API and Alembic use this for a standalone database connection. Compose supplies its own URL. |
| `JWT_SECRET` | Required JWT signing key, at least 32 characters. |
| `TOKEN_MINUTES` | Access token lifetime. Defaults to 60 minutes. |
| `REFRESH_TOKEN_DAYS` | Backend setting for refresh-session lifetime, measured from sign-in. Defaults to 14 days. To configure it with Compose, pass it in the API container environment. |
| `FRONTEND_ORIGIN` | Set this to the browser origin allowed by API CORS if the frontend URL changes. Local origins using `localhost` or `127.0.0.1` allow both names on the same scheme and port. |
| `VITE_API_URL` | Browser-facing API origin, without the `/api` suffix. Defaults to `http://localhost:8000`. Set it in `frontend/.env` for Vite development or in the root `.env` for a Compose build. The value is public and bundled into the frontend. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Required by the seed command. Use a valid email address and a password of 8 to 128 characters. |

## API

All routes in the table start with `/api`. The API also exposes `GET /health` at the root. To try a protected route in Swagger, send your email and password to `POST /api/auth/login`, then paste the returned `access_token` into **Authorize**.

For a quick walkthrough, register a customer and sign in, then call `GET /api/services` to find a service ID. Use that ID and a future date with a time-zone offset in the `POST /api/bookings` example. Sign in as the seeded admin and replace the token in **Authorize** to try the admin status endpoint.

| Area | Routes |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| Public catalog | `GET /services`, `GET /services/categories`, `GET /services/{id}` |
| Admin catalog | `GET /admin/services`, `POST /services`, `PUT /services/{id}`, `DELETE /services/{id}` |
| Customer bookings | `POST /bookings`, `GET /bookings`, `GET /bookings/{id}`, `POST /bookings/{id}/cancel` |
| Admin bookings | `GET /admin/bookings`, `GET /admin/bookings/status-counts`, `GET /admin/bookings/{id}`, `PATCH /admin/bookings/{id}/status` |
| Admin users | `GET /admin/users` |

Paginated lists use `page` and `page_size`. The catalog supports `q`, `category`, and `sort`. The admin catalog also accepts `active`. Booking lists support `status`, `date_from`, `date_to`, and `sort`. Date filters are inclusive UTC dates. The frontend displays appointment times in the browser's local time zone.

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
| `compose.yaml` and `.github/workflows/ci-cd.yml` | Local container orchestration and GitHub Actions workflow |

## Database and booking rules

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : places
    USERS ||--o{ REFRESH_SESSIONS : signs_in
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
    REFRESH_SESSIONS {
        string token_hash PK
        int user_id FK
        datetime expires_at
    }
```

Users, services, and bookings have creation and update timestamps. Bookings keep a copy of the USD price at the time of the request. Deactivation hides a service from the public catalog and preserves its booking history.

| Current status | Allowed next statuses |
| --- | --- |
| Pending | Confirmed, cancelled |
| Confirmed | In progress, cancelled |
| In progress | Completed |
| Completed or cancelled | Terminal |

Customers can only view their own bookings. They can cancel their own pending or confirmed bookings before the scheduled time. The API reads the user's current role from the database and registration creates customer accounts only. Passwords are hashed with Argon2.

The frontend stores the access and refresh tokens in browser session storage. The API stores only the refresh token hash. Each successful refresh replaces the previous token and keeps the original expiry. The sign-out endpoint revokes the supplied refresh token.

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

GitHub Actions applies migrations and runs backend tests against PostgreSQL, lints and builds the frontend, and builds both container images. Successful runs on `main` publish commit-tagged images to GitHub Container Registry. The web image uses the repository's `VITE_API_URL` variable at build time when it is set.

## License

ServiceHub is available under the [MIT License](LICENSE).
