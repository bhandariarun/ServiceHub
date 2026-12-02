from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import User
from ..schemas.user import UserOut
from ..utils.pagination import Pagination

UserSort = Literal["newest", "email"]


async def list_users(db: AsyncSession, paging: Pagination, sort: UserSort):
    order = User.created_at.desc() if sort == "newest" else User.email.asc()
    return await paging.fetch(db, select(User).order_by(order, User.id), UserOut)
