from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import func, select

from ..db import DB
from ..models import Service
from ..pagination import Paging
from ..schemas import Page, ServiceOut, ServiceWrite
from ..security import Admin

router = APIRouter(tags=["Services"])
Sort = Literal["name", "price_asc", "price_desc", "newest"]
Search = Annotated[str | None, Query(max_length=120)]
CategoryFilter = Annotated[str | None, Query(max_length=80)]


def service_list(db, paging, q, category, sort, active):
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
    return paging.fetch(db, query.order_by(order[sort], Service.id), ServiceOut)


@router.get("/services", response_model=Page[ServiceOut])
def list_services(db: DB, paging: Paging, q: Search = None, category: CategoryFilter = None, sort: Sort = "name"):
    return service_list(db, paging, q, category, sort, True)


@router.get("/services/categories", response_model=list[str])
def categories(db: DB):
    return db.scalars(
        select(Service.category).where(Service.active.is_(True)).distinct().order_by(Service.category)
    ).all()


@router.get("/services/{service_id}", response_model=ServiceOut)
def service_details(service_id: int, db: DB):
    service = db.get(Service, service_id)
    if service is None or not service.active:
        raise HTTPException(404, "Service not found")
    return service


@router.get("/admin/services", response_model=Page[ServiceOut])
def admin_services(
    db: DB, admin: Admin, paging: Paging, q: Search = None,
    category: CategoryFilter = None, sort: Sort = "name", active: bool | None = None,
):
    return service_list(db, paging, q, category, sort, active)


@router.post("/services", response_model=ServiceOut, status_code=201)
def create_service(body: ServiceWrite, db: DB, admin: Admin):
    service = Service(**body.model_dump())
    db.add(service)
    db.commit()
    return service


@router.put("/services/{service_id}", response_model=ServiceOut)
def update_service(service_id: int, body: ServiceWrite, db: DB, admin: Admin):
    service = db.get(Service, service_id, with_for_update=True)
    if service is None:
        raise HTTPException(404, "Service not found")
    for field, value in body.model_dump().items():
        setattr(service, field, value)
    db.commit()
    return service


@router.delete("/services/{service_id}", status_code=204)
def deactivate_service(service_id: int, db: DB, admin: Admin):
    service = db.get(Service, service_id, with_for_update=True)
    if service is None:
        raise HTTPException(404, "Service not found")
    service.active = False
    db.commit()
    return Response(status_code=204)
