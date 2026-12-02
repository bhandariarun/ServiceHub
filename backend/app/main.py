import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .config import settings
from .routers import auth, bookings, services

logger = logging.getLogger("uvicorn.error")


def create_app():
    app = FastAPI(title="ServiceHub API", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings().frontend_origin],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    for router in (auth.router, services.router, bookings.router):
        app.include_router(router, prefix="/api")

    @app.get("/health", tags=["Health"])
    def health():
        return {"status": "ok"}

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        return JSONResponse({"detail": error.detail}, status_code=error.status_code, headers=error.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        errors = [
            {"loc": entry["loc"], "msg": entry["msg"], "type": entry["type"]}
            for entry in error.errors()
        ]
        return JSONResponse({"detail": errors}, status_code=422)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception):
        logger.error("Unhandled error for %s %s", request.method, request.url.path, exc_info=error)
        return JSONResponse({"detail": "Something went wrong"}, status_code=500)

    return app
