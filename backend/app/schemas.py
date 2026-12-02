from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator,
)

from .models import Role, Status

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Category = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Details = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
T = TypeVar("T")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Login(Input):
    email: Annotated[EmailStr, Field(max_length=254)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


class Register(Login):
    name: Name
    password: Annotated[str, Field(min_length=8, max_length=128)]


class UserOut(Output):
    id: int
    name: str
    email: EmailStr
    role: Role
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ServiceWrite(Input):
    name: Title
    description: Details
    category: Category
    price: Price
    active: bool = True


class ServiceOut(Output):
    id: int
    name: str
    description: str
    category: str
    price: Decimal
    active: bool
    created_at: datetime
    updated_at: datetime


class BookingCreate(Input):
    service_id: Annotated[int, Field(gt=0)]
    scheduled_at: AwareDatetime
    details: Details

    @field_validator("scheduled_at")
    @classmethod
    def future_only(cls, value: datetime) -> datetime:
        if value <= datetime.now(UTC):
            raise ValueError("Choose a time in the future")
        return value.astimezone(UTC)


class StatusUpdate(Input):
    status: Status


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


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
