from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from ..core.exceptions import conflict, invalid, not_found
from ..models import Booking, Service, Status, User
from ..schemas.booking import BookingCreate, BookingOut
from ..utils.pagination import Pagination
from .booking_rules import can_transition

BookingSort = Literal["scheduled_asc", "scheduled_desc", "newest"]


async def booking_status_counts(db: AsyncSession) -> dict[Status, int]:
    rows = await db.execute(select(Booking.status, func.count()).group_by(Booking.status))
    counts = {status: 0 for status in Status}
    counts.update({status: count for status, count in rows})
    return counts


async def booking_list(
    db: AsyncSession, paging: Pagination, status: Status | None,
    date_from: date | None, date_to: date | None, sort: BookingSort, customer_id: int | None = None,
):
    query = select(Booking).options(joinedload(Booking.service), joinedload(Booking.customer))
    if customer_id is not None:
        query = query.where(Booking.customer_id == customer_id)
    if status is not None:
        query = query.where(Booking.status == status)
    if date_from and date_to and date_from > date_to:
        raise invalid("The start date must be on or before the end date")
    if date_from:
        query = query.where(Booking.scheduled_at >= datetime.combine(date_from, time.min, UTC))
    if date_to and date_to != date.max:
        end = datetime.combine(date_to + timedelta(days=1), time.min, UTC)
        query = query.where(Booking.scheduled_at < end)
    order = {
        "scheduled_asc": Booking.scheduled_at.asc(),
        "scheduled_desc": Booking.scheduled_at.desc(),
        "newest": Booking.created_at.desc(),
    }
    return await paging.fetch(db, query.order_by(order[sort], Booking.id.desc()), BookingOut)


async def find_booking(
    db: AsyncSession, booking_id: int, customer_id: int | None = None, *, lock: bool = False,
) -> Booking:
    query = select(Booking).where(Booking.id == booking_id)
    if customer_id is not None:
        query = query.where(Booking.customer_id == customer_id)
    if lock:
        query = query.with_for_update().options(
            selectinload(Booking.service), selectinload(Booking.customer),
        )
    else:
        query = query.options(joinedload(Booking.service), joinedload(Booking.customer))
    booking = await db.scalar(query)
    if booking is None:
        raise not_found("Booking not found")
    return booking


async def transition(db: AsyncSession, booking: Booking, target: Status) -> Booking:
    if not can_transition(booking.status, target):
        raise conflict(f"Cannot change {booking.status} to {target}")
    booking.status = target
    await db.commit()
    return booking


async def create_booking(body: BookingCreate, db: AsyncSession, customer: User):
    service = await db.get(Service, body.service_id, with_for_update=True)
    if service is None or not service.active:
        raise not_found("Service is unavailable")
    if body.scheduled_at <= datetime.now(UTC):
        raise invalid("Choose a time in the future")
    booking = Booking(
        customer=customer, service=service, scheduled_at=body.scheduled_at,
        details=body.details, price=service.price, status=Status.PENDING,
    )
    db.add(booking)
    await db.commit()
    return booking


async def cancel_booking(booking_id: int, db: AsyncSession, customer_id: int):
    booking = await find_booking(db, booking_id, customer_id, lock=True)
    scheduled = booking.scheduled_at
    if scheduled.tzinfo is None:
        scheduled = scheduled.replace(tzinfo=UTC)
    if scheduled <= datetime.now(UTC):
        raise conflict("The scheduled time has already passed")
    return await transition(db, booking, Status.CANCELLED)


async def change_status(booking_id: int, target: Status, db: AsyncSession):
    booking = await find_booking(db, booking_id, lock=True)
    return await transition(db, booking, target)
