from contextlib import asynccontextmanager
import re

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import async_sessionmaker
from starlette.exceptions import HTTPException

from .api.docs import TAGS
from .api.v1 import auth, bookings, services, users
from .core.config import settings
from .db.session import make_engine
from .utils.responses import http_error, unexpected_error, validation_error


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = make_engine()
    app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield
    finally:
        await engine.dispose()


def create_app():
    frontend_origin = settings().frontend_origin
    allowed_origins = [frontend_origin]
    local_origin = re.fullmatch(r"(https?://)(localhost|127\.0\.0\.1)(:[0-9]+)?", frontend_origin)
    if local_origin:
        scheme, host, port = local_origin.groups()
        alternate_host = "127.0.0.1" if host == "localhost" else "localhost"
        allowed_origins.append(f"{scheme}{alternate_host}{port or ''}")

    app = FastAPI(
        title="ServiceHub API",
        version="1.0.0",
        description=(
            "Browse the catalog, request service appointments, or manage bookings as an admin.\n\n"
            "For protected endpoints, call `POST /api/auth/login`, then paste the returned "
            "`access_token` into **Authorize**."
        ),
        openapi_tags=TAGS,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    for router in (auth.router, services.router, bookings.router, users.router):
        app.include_router(router, prefix="/api")

    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(Exception, unexpected_error)

    @app.get("/health", tags=["Health"], summary="Check API health")
    async def health():
        return {"status": "ok"}

    return app
