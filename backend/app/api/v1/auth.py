from fastapi import APIRouter

from ...db.session import DB
from ...schemas.auth import Login, Register, Token
from ...schemas.user import UserOut
from ...services.auth_service import login_user, register_user
from ..deps import CurrentUser
from ..docs import UNAUTHORIZED, errors

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register", response_model=UserOut, status_code=201,
    summary="Register a customer",
    description="Creates a customer account. Sign in separately to get a token.",
    responses=errors(conflict="The email is already registered.", validation=True),
)
async def register(body: Register, db: DB):
    return await register_user(db, body)


@router.post(
    "/login", response_model=Token,
    summary="Sign in",
    description="Returns a bearer token and its lifetime in seconds.",
    responses=errors(access=UNAUTHORIZED, validation=True),
)
async def login(body: Login, db: DB):
    return await login_user(db, body)


@router.get(
    "/me", response_model=UserOut,
    summary="Get your profile",
    description="Returns the signed-in account and its current role.",
    responses=errors(access=UNAUTHORIZED),
)
async def profile(user: CurrentUser):
    return user
