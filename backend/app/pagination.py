from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy import func, select

from .schemas import Page


class Pagination:
    def __init__(
        self,
        page: Annotated[int, Query(ge=1, le=100000)] = 1,
        page_size: Annotated[int, Query(ge=1, le=100)] = 12,
    ):
        self.page = page
        self.page_size = page_size

    def fetch(self, db, query, schema):
        count = select(func.count()).select_from(query.order_by(None).subquery())
        rows = db.scalars(
            query.offset((self.page - 1) * self.page_size).limit(self.page_size)
        ).all()
        return Page[schema](
            items=[schema.model_validate(row) for row in rows],
            total=db.scalar(count),
            page=self.page,
            page_size=self.page_size,
        )


Paging = Annotated[Pagination, Depends()]
