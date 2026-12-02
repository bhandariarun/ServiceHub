from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, Field, field_validator

from ..models.booking import Status
from .common import Details, Input, Output
from .service import ServiceOut
from .user import UserOut


class BookingCreate(Input):
    service_id: Annotated[int, Field(gt=0, examples=[1])]
    scheduled_at: Annotated[AwareDatetime, Field(
        description="Future appointment time with a UTC offset. Adjust the example before sending.",
        examples=["2035-06-15T10:30:00+05:45"],
    )]
    details: Annotated[Details, Field(examples=["Please ring the bell when you arrive."])]

    @field_validator("scheduled_at")
    @classmethod
    def future_only(cls, value: datetime) -> datetime:
        if value <= datetime.now(UTC):
            raise ValueError("Choose a time in the future")
        return value.astimezone(UTC)


class StatusUpdate(Input):
    status: Annotated[Status, Field(examples=["CONFIRMED"])]


class BookingOut(Output):
    id: int
    service_id: int
    customer_id: int
    scheduled_at: datetime
    details: str
    price: Decimal
    status: Status
    created_at: datetime
    updated_at: datetime
    service: ServiceOut
    customer: UserOut
