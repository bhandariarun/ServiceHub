from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..core.exceptions import forbidden, unauthorized
from ..core.security import decode_user_id
from ..db.session import DB
from ..models import Role, User

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise unauthorized()
    try:
        user_id = decode_user_id(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
    user = await db.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(role: Role):
    async def check(user: CurrentUser) -> User:
        if user.role != role:
            label = "Administrator" if role == Role.ADMIN else "Customer"
            raise forbidden(f"{label} access required")
        return user

    return check


Admin = Annotated[User, Depends(require_role(Role.ADMIN))]
Customer = Annotated[User, Depends(require_role(Role.CUSTOMER))]
