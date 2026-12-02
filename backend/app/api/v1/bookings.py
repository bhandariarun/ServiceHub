from datetime import date

from fastapi import APIRouter

from ...db.session import DB
from ...models.booking import Status
from ...schemas.booking import BookingCreate, BookingOut, StatusUpdate
from ...schemas.common import Page
from ...services import booking_service as bookings
from ...utils.pagination import Paging
from ..deps import Admin, Customer
from ..docs import ROLE_REQUIRED, errors

router = APIRouter(tags=["Bookings"])


@router.post(
    "/bookings", response_model=BookingOut, status_code=201,
    summary="Request a booking",
    description="Customer only. Use a future date and time with a UTC offset. The request starts as PENDING.",
    responses=errors(
        access=ROLE_REQUIRED,
        missing="The service is missing or inactive.",
        validation="The request is invalid or the scheduled time is no longer in the future.",
    ),
)
async def create_booking(body: BookingCreate, db: DB, customer: Customer):
    return await bookings.create_booking(body, db, customer)


@router.get(
    "/bookings", response_model=Page[BookingOut],
    summary="List your bookings",
    description="Customer only. Filters by status and inclusive UTC appointment dates.",
    responses=errors(
        access=ROLE_REQUIRED,
        validation="The filters are invalid or the start date is after the end date.",
    ),
)
async def my_bookings(
    db: DB, customer: Customer, paging: Paging, status: Status | None = None,
    date_from: date | None = None, date_to: date | None = None, sort: bookings.BookingSort = "newest",
):
    return await bookings.booking_list(db, paging, status, date_from, date_to, sort, customer.id)


@router.get(
    "/bookings/{booking_id}", response_model=BookingOut,
    summary="Get one of your bookings",
    description="Customer only. Returns the booking, its original price, and the service details.",
    responses=errors(
        access=ROLE_REQUIRED,
        missing="The booking is missing or belongs to another customer.",
        validation=True,
    ),
)
async def my_booking(booking_id: int, db: DB, customer: Customer):
    return await bookings.find_booking(db, booking_id, customer.id)


@router.post(
    "/bookings/{booking_id}/cancel", response_model=BookingOut,
    summary="Cancel one of your bookings",
    description="Customer only. Pending and confirmed bookings can be cancelled before the scheduled time.",
    responses=errors(
        access=ROLE_REQUIRED,
        missing="The booking is missing or belongs to another customer.",
        conflict="The status or appointment time prevents cancellation.",
        validation=True,
    ),
)
async def cancel_booking(booking_id: int, db: DB, customer: Customer):
    return await bookings.cancel_booking(booking_id, db, customer.id)


@router.get(
    "/admin/bookings", response_model=Page[BookingOut],
    summary="List all bookings",
    description="Admin only. Filters by status and inclusive UTC appointment dates.",
    responses=errors(
        access=ROLE_REQUIRED,
        validation="The filters are invalid or the start date is after the end date.",
    ),
)
async def all_bookings(
    db: DB, admin: Admin, paging: Paging, status: Status | None = None,
    date_from: date | None = None, date_to: date | None = None, sort: bookings.BookingSort = "newest",
):
    return await bookings.booking_list(db, paging, status, date_from, date_to, sort)


@router.get(
    "/admin/bookings/status-counts",
    summary="Count bookings by status",
    responses=errors(access=ROLE_REQUIRED),
)
async def booking_status_counts(db: DB, admin: Admin) -> dict[Status, int]:
    return await bookings.booking_status_counts(db)


@router.get(
    "/admin/bookings/{booking_id}", response_model=BookingOut,
    summary="Get a booking for administration",
    description="Admin only. Includes the customer and service details.",
    responses=errors(access=ROLE_REQUIRED, missing="The booking does not exist.", validation=True),
)
async def admin_booking(booking_id: int, db: DB, admin: Admin):
    return await bookings.find_booking(db, booking_id)


@router.patch(
    "/admin/bookings/{booking_id}/status", response_model=BookingOut,
    summary="Update a booking status",
    description=(
        "Admin only. Pending requests can be confirmed or cancelled. Confirmed bookings can start or be cancelled. "
        "In-progress bookings can be completed. Completed and cancelled bookings are terminal."
    ),
    responses=errors(
        access=ROLE_REQUIRED,
        missing="The booking does not exist.",
        conflict="The requested status transition is not allowed.",
        validation=True,
    ),
)
async def change_status(booking_id: int, body: StatusUpdate, db: DB, admin: Admin):
    return await bookings.change_status(booking_id, body.status, db)
