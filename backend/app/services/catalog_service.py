from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.exceptions import not_found
from ..models import Service
from ..schemas.service import ServiceOut, ServiceWrite
from ..utils.pagination import Pagination

ServiceSort = Literal["name", "price_asc", "price_desc", "newest"]


async def service_list(
    db: AsyncSession, paging: Pagination, q: str | None, category: str | None,
    sort: ServiceSort, active: bool | None,
):
    query = select(Service)
    if active is not None:
        query = query.where(Service.active == active)
    if q and q.strip():
        term = q.strip()
        query = query.where(
            Service.name.icontains(term, autoescape=True)
            | Service.description.icontains(term, autoescape=True)
        )
    if category and category.strip():
        query = query.where(func.lower(Service.category) == category.strip().lower())
    order = {
        "name": func.lower(Service.name),
        "price_asc": Service.price.asc(),
        "price_desc": Service.price.desc(),
        "newest": Service.created_at.desc(),
    }
    return await paging.fetch(db, query.order_by(order[sort], Service.id), ServiceOut)


async def categories(db: AsyncSession):
    return (await db.scalars(
        select(Service.category).where(Service.active.is_(True)).distinct().order_by(Service.category)
    )).all()


async def service_details(service_id: int, db: AsyncSession):
    service = await db.get(Service, service_id)
    if service is None or not service.active:
        raise not_found("Service not found")
    return service


async def create_service(body: ServiceWrite, db: AsyncSession):
    service = Service(**body.model_dump())
    db.add(service)
    await db.commit()
    return service


async def update_service(service_id: int, body: ServiceWrite, db: AsyncSession):
    service = await db.get(Service, service_id, with_for_update=True)
    if service is None:
        raise not_found("Service not found")
    for field, value in body.model_dump().items():
        setattr(service, field, value)
    await db.commit()
    return service


async def deactivate_service(service_id: int, db: AsyncSession):
    service = await db.get(Service, service_id, with_for_update=True)
    if service is None:
        raise not_found("Service not found")
    service.active = False
    await db.commit()
