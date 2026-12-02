from pydantic import BaseModel


class ErrorDetail(BaseModel):
    detail: str


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ValidationDetail(BaseModel):
    detail: list[ValidationIssue]


UNAUTHORIZED = {
    401: {
        "model": ErrorDetail,
        "description": "Invalid credentials or a missing, invalid, or expired bearer token.",
        "headers": {"WWW-Authenticate": {"schema": {"type": "string"}, "example": "Bearer"}},
    },
}
ROLE_REQUIRED = {
    **UNAUTHORIZED,
    403: {"model": ErrorDetail, "description": "The account does not have the required role."},
}


def errors(*, access=None, missing=None, conflict=None, validation=None):
    """Describe existing API errors in OpenAPI."""
    responses = {**(access or {})}
    if missing:
        responses[404] = {"model": ErrorDetail, "description": missing}
    if conflict:
        responses[409] = {"model": ErrorDetail, "description": conflict}
    if validation:
        responses[422] = {
            "model": ValidationDetail if validation is True else ValidationDetail | ErrorDetail,
            "description": "Request validation failed." if validation is True else validation,
        }
    return responses


TAGS = [
    {"name": "Authentication", "description": "Register as a customer, sign in, and retrieve your profile."},
    {"name": "Services", "description": "Browse the public catalog or manage availability as an admin."},
    {"name": "Bookings", "description": "Customers manage their own requests. Admins review and update all bookings."},
    {"name": "Users", "description": "Admin access to the user directory."},
    {"name": "Health", "description": "Check whether the API process is responding."},
]
