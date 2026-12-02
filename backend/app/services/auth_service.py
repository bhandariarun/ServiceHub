from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..core.exceptions import conflict, unauthorized
from ..core.security import dummy_hash, issue_token, passwords
from ..models import Role, User
from ..schemas.auth import Login, Register, Token


async def register_user(db: AsyncSession, body: Register) -> User:
    user = User(
        name=body.name,
        email=body.email.lower(),
        password_hash=await run_in_threadpool(passwords.hash, body.password),
        role=Role.CUSTOMER,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise conflict("That email is already registered") from None
    return user


async def login_user(db: AsyncSession, body: Login) -> Token:
    user = await db.scalar(select(User).where(User.email == body.email.lower()))
    valid = await run_in_threadpool(passwords.verify, body.password, user.password_hash if user else dummy_hash)
    if not valid or user is None:
        raise unauthorized()
    return issue_token(user.id)
