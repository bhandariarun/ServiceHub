from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from ..booking_rules import can_transition
from ..db import DB
from ..models import Booking, Service, Status, User
from ..pagination import Paging
from ..schemas import BookingCreate, BookingOut, Page, StatusUpdate, UserOut
from ..security import Admin, Customer

router = APIRouter(tags=["Bookings"])
Sort = Literal["scheduled_asc", "scheduled_desc", "newest"]


def booking_list(db, paging, status, date_from, date_to, sort, customer_id=None):
    query = select(Booking).options(joinedload(Booking.service), joinedload(Booking.customer))
    if customer_id is not None:
        query = query.where(Booking.customer_id == customer_id)
    if status is not None:
        query = query.where(Booking.status == status)
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "The start date must be on or before the end date")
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
    return paging.fetch(db, query.order_by(order[sort], Booking.id.desc()), BookingOut)


def find_booking(db, booking_id, customer_id=None, lock=False):
    query = select(Booking).where(Booking.id == booking_id)
    if customer_id is not None:
        query = query.where(Booking.customer_id == customer_id)
    if lock:
        query = query.with_for_update()
    else:
        query = query.options(joinedload(Booking.service), joinedload(Booking.customer))
    booking = db.scalar(query)
    if booking is None:
        raise HTTPException(404, "Booking not found")
    return booking


def transition(db, booking, target):
    if not can_transition(booking.status, target):
        raise HTTPException(409, f"Cannot change {booking.status} to {target}")
    booking.status = target
    db.commit()
    return booking


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(body: BookingCreate, db: DB, customer: Customer):
    service = db.get(Service, body.service_id, with_for_update=True)
    if service is None or not service.active:
        raise HTTPException(404, "Service is unavailable")
    if body.scheduled_at <= datetime.now(UTC):
        raise HTTPException(422, "Choose a time in the future")
    booking = Booking(
        customer=customer, service=service, scheduled_at=body.scheduled_at,
        details=body.details, price=service.price, status=Status.PENDING,
    )
    db.add(booking)
    db.commit()
    return booking


@router.get("/bookings", response_model=Page[BookingOut])
def my_bookings(
    db: DB, customer: Customer, paging: Paging, status: Status | None = None,
    date_from: date | None = None, date_to: date | None = None, sort: Sort = "newest",
):
    return booking_list(db, paging, status, date_from, date_to, sort, customer.id)


@router.get("/bookings/{booking_id}", response_model=BookingOut)
def my_booking(booking_id: int, db: DB, customer: Customer):
    return find_booking(db, booking_id, customer.id)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, db: DB, customer: Customer):
    booking = find_booking(db, booking_id, customer.id, lock=True)
    scheduled = booking.scheduled_at
    if scheduled.tzinfo is None:
        scheduled = scheduled.replace(tzinfo=UTC)
    if scheduled <= datetime.now(UTC):
        raise HTTPException(409, "The scheduled time has already passed")
    return transition(db, booking, Status.CANCELLED)


@router.get("/admin/bookings", response_model=Page[BookingOut])
def all_bookings(
    db: DB, admin: Admin, paging: Paging, status: Status | None = None,
    date_from: date | None = None, date_to: date | None = None, sort: Sort = "newest",
):
    return booking_list(db, paging, status, date_from, date_to, sort)


@router.get("/admin/bookings/{booking_id}", response_model=BookingOut)
def admin_booking(booking_id: int, db: DB, admin: Admin):
    return find_booking(db, booking_id)


@router.patch("/admin/bookings/{booking_id}/status", response_model=BookingOut)
def change_status(booking_id: int, body: StatusUpdate, db: DB, admin: Admin):
    return transition(db, find_booking(db, booking_id, lock=True), body.status)


@router.get("/admin/users", response_model=Page[UserOut], tags=["Users"])
def users(
    db: DB, admin: Admin, paging: Paging, sort: Literal["newest", "email"] = "newest",
):
    order = User.created_at.desc() if sort == "newest" else User.email.asc()
    return paging.fetch(db, select(User).order_by(order, User.id), UserOut)
