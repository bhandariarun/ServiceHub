from fastapi import APIRouter, Response

from ...db.session import DB
from ...schemas.auth import Login, RefreshRequest, Register, SessionTokens
from ...schemas.user import UserOut
from ...services.auth_service import login_user, refresh_login, register_user, revoke_refresh_token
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
    "/login", response_model=SessionTokens,
    summary="Sign in",
    description="Returns a bearer access token and a refresh token.",
    responses=errors(access=UNAUTHORIZED, validation=True),
)
async def login(body: Login, db: DB, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return await login_user(db, body)


@router.post("/refresh", response_model=SessionTokens, responses=errors(access=UNAUTHORIZED, validation=True))
async def refresh(body: RefreshRequest, db: DB, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return await refresh_login(db, body.refresh_token.get_secret_value())


@router.post("/logout", status_code=204, responses=errors(validation=True))
async def logout(body: RefreshRequest, db: DB):
    await revoke_refresh_token(db, body.refresh_token.get_secret_value())


@router.get(
    "/me", response_model=UserOut,
    summary="Get your profile",
    description="Returns the signed-in account and its current role.",
    responses=errors(access=UNAUTHORIZED),
)
async def profile(user: CurrentUser):
    return user
