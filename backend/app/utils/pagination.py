from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy import func, select

from sqlalchemy.ext.asyncio import AsyncSession

from ..schemas.common import Page


class Pagination:
    def __init__(
        self,
        page: Annotated[int, Query(ge=1, le=100000, description="Page number, starting at 1.")] = 1,
        page_size: Annotated[int, Query(ge=1, le=100, description="Maximum number of records per page.")] = 12,
    ):
        self.page = page
        self.page_size = page_size

    async def fetch(self, db: AsyncSession, query, schema):
        count = select(func.count()).select_from(query.order_by(None).subquery())
        rows = (await db.scalars(
            query.offset((self.page - 1) * self.page_size).limit(self.page_size)
        )).all()
        return Page[schema](
            items=[schema.model_validate(row) for row in rows],
            total=await db.scalar(count),
            page=self.page,
            page_size=self.page_size,
        )


Paging = Annotated[Pagination, Depends()]
