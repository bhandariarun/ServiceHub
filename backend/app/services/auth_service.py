from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..core.config import settings
from ..core.exceptions import conflict, unauthorized
from ..core.security import dummy_hash, issue_token, passwords
from ..models import RefreshSession, Role, User
from ..schemas.auth import Login, Register, SessionTokens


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


def token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def session_tokens(user_id: int, refresh_token: str) -> SessionTokens:
    return SessionTokens(**issue_token(user_id).model_dump(), refresh_token=refresh_token)


async def login_user(db: AsyncSession, body: Login) -> SessionTokens:
    user = await db.scalar(select(User).where(User.email == body.email.lower()))
    valid = await run_in_threadpool(passwords.verify, body.password, user.password_hash if user else dummy_hash)
    if not valid or user is None:
        raise unauthorized()
    now = datetime.now(UTC)
    refresh_token = token_urlsafe(32)
    tokens = session_tokens(user.id, refresh_token)
    await db.execute(delete(RefreshSession).where(RefreshSession.expires_at <= now))
    db.add(RefreshSession(
        token_hash=token_hash(refresh_token),
        user_id=user.id,
        expires_at=now + timedelta(days=settings().refresh_token_days),
    ))
    await db.commit()
    return tokens


async def refresh_login(db: AsyncSession, refresh_token: str) -> SessionTokens:
    replacement = token_urlsafe(32)
    user_id = await db.scalar(
        update(RefreshSession)
        .where(
            RefreshSession.token_hash == token_hash(refresh_token),
            RefreshSession.expires_at > datetime.now(UTC),
        )
        .values(token_hash=token_hash(replacement))
        .returning(RefreshSession.user_id)
    )
    if user_id is None:
        raise unauthorized()
    tokens = session_tokens(user_id, replacement)
    await db.commit()
    return tokens


async def revoke_refresh_token(db: AsyncSession, refresh_token: str) -> None:
    await db.execute(delete(RefreshSession).where(RefreshSession.token_hash == token_hash(refresh_token)))
    await db.commit()
