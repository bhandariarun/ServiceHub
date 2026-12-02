from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from ..schemas.auth import Token
from .config import settings

passwords = PasswordHash.recommended()
dummy_hash = passwords.hash("servicehub-invalid-login")
ISSUER = "servicehub"
AUDIENCE = "servicehub-api"


def issue_token(user_id: int) -> Token:
    now = datetime.now(UTC)
    lifetime = timedelta(minutes=settings().token_minutes)
    token = jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + lifetime, "iss": ISSUER, "aud": AUDIENCE},
        settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    return Token(access_token=token, expires_in=int(lifetime.total_seconds()))


def decode_user_id(token: str) -> int:
    claims = jwt.decode(
        token,
        settings().jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        issuer=ISSUER,
        audience=AUDIENCE,
        options={"require": ["exp", "sub", "iat"]},
    )
    return int(claims["sub"])
