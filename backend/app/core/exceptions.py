from fastapi import HTTPException


def unauthorized() -> HTTPException:
    return HTTPException(401, "Please sign in with valid credentials", {"WWW-Authenticate": "Bearer"})


def forbidden(message: str) -> HTTPException:
    return HTTPException(403, message)


def not_found(message: str) -> HTTPException:
    return HTTPException(404, message)


def conflict(message: str) -> HTTPException:
    return HTTPException(409, message)


def invalid(message: str) -> HTTPException:
    return HTTPException(422, message)
