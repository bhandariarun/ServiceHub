from typing import Annotated

from fastapi import APIRouter, Query, Response

from ...db.session import DB
from ...schemas.common import Page
from ...schemas.service import ServiceOut, ServiceWrite
from ...services import catalog_service as catalog
from ...utils.pagination import Paging
from ..deps import Admin
from ..docs import ROLE_REQUIRED, errors

router = APIRouter(tags=["Services"])
Search = Annotated[str | None, Query(max_length=120, description="Text to match in a service name or description.")]
CategoryFilter = Annotated[str | None, Query(max_length=80, description="Exact category name, ignoring case.")]


@router.get(
    "/services", response_model=Page[ServiceOut],
    summary="List available services",
    description="Search by name or description, filter by category, and sort the results.",
    responses=errors(validation=True),
)
async def list_services(
    db: DB, paging: Paging, q: Search = None, category: CategoryFilter = None,
    sort: catalog.ServiceSort = "name",
):
    return await catalog.service_list(db, paging, q, category, sort, True)


@router.get(
    "/services/categories", response_model=list[str],
    summary="List available categories",
    description="Returns categories that have at least one active service.",
)
async def categories(db: DB):
    return await catalog.categories(db)


@router.get(
    "/services/{service_id}", response_model=ServiceOut,
    summary="Get an available service",
    description="Returns the public details of an active service.",
    responses=errors(missing="The service is missing or inactive.", validation=True),
)
async def service_details(service_id: int, db: DB):
    return await catalog.service_details(service_id, db)


@router.get(
    "/admin/services", response_model=Page[ServiceOut],
    summary="List services for administration",
    description="Admin only. Includes inactive services unless filtered by availability.",
    responses=errors(access=ROLE_REQUIRED, validation=True),
)
async def admin_services(
    db: DB, admin: Admin, paging: Paging, q: Search = None,
    category: CategoryFilter = None, sort: catalog.ServiceSort = "name", active: bool | None = None,
):
    return await catalog.service_list(db, paging, q, category, sort, active)


@router.post(
    "/services", response_model=ServiceOut, status_code=201,
    summary="Create a service",
    description="Admin only. Prices use USD and may have up to two decimal places.",
    responses=errors(access=ROLE_REQUIRED, validation=True),
)
async def create_service(body: ServiceWrite, db: DB, admin: Admin):
    return await catalog.create_service(body, db)


@router.put(
    "/services/{service_id}", response_model=ServiceOut,
    summary="Replace service details",
    description="Admin only. Replaces the catalog details. Existing bookings keep their original price.",
    responses=errors(access=ROLE_REQUIRED, missing="The service does not exist.", validation=True),
)
async def update_service(service_id: int, body: ServiceWrite, db: DB, admin: Admin):
    return await catalog.update_service(service_id, body, db)


@router.delete(
    "/services/{service_id}", status_code=204,
    summary="Deactivate a service",
    description="Admin only. Hides the service from the public catalog while keeping its booking history.",
    responses=errors(access=ROLE_REQUIRED, missing="The service does not exist.", validation=True),
)
async def deactivate_service(service_id: int, db: DB, admin: Admin):
    await catalog.deactivate_service(service_id, db)
    return Response(status_code=204)
