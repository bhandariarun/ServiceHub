from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from .config import settings
from .db import DB
from .models import Role, User
from .schemas import Token

passwords = PasswordHash.recommended()
dummy_hash = passwords.hash("servicehub-invalid-login")
bearer = HTTPBearer(auto_error=False)
ISSUER = "servicehub"
AUDIENCE = "servicehub-api"


def issue_token(user: User) -> Token:
    now = datetime.now(UTC)
    lifetime = timedelta(minutes=settings().token_minutes)
    token = jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + lifetime, "iss": ISSUER, "aud": AUDIENCE},
        settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    return Token(access_token=token, expires_in=int(lifetime.total_seconds()))


def unauthorized():
    return HTTPException(401, "Please sign in with valid credentials", {"WWW-Authenticate": "Bearer"})


def current_user(db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise unauthorized()
    try:
        claims = jwt.decode(
            credentials.credentials,
            settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["exp", "sub", "iat"]},
        )
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_admin(user: CurrentUser):
    if user.role != Role.ADMIN:
        raise HTTPException(403, "Administrator access required")
    return user


def require_customer(user: CurrentUser):
    if user.role != Role.CUSTOMER:
        raise HTTPException(403, "Customer access required")
    return user


Admin = Annotated[User, Depends(require_admin)]
Customer = Annotated[User, Depends(require_customer)]
