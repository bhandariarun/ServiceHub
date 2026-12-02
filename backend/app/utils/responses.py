import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger("uvicorn.error")


async def http_error(request: Request, error: HTTPException) -> JSONResponse:
    return JSONResponse({"detail": error.detail}, status_code=error.status_code, headers=error.headers)


async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    errors = [
        {"loc": entry["loc"], "msg": entry["msg"], "type": entry["type"]}
        for entry in error.errors()
    ]
    return JSONResponse({"detail": errors}, status_code=422)


async def unexpected_error(request: Request, error: Exception) -> JSONResponse:
    logger.error("Unhandled error for %s %s", request.method, request.url.path, exc_info=error)
    return JSONResponse({"detail": "Something went wrong"}, status_code=500)
