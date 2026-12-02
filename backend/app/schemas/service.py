from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field

from .common import Category, Details, Input, Output, Price, Title


class ServiceWrite(Input):
    name: Annotated[Title, Field(examples=["Window cleaning"])]
    description: Annotated[Details, Field(examples=["Wash exterior windows and frames."])]
    category: Annotated[Category, Field(examples=["Cleaning"])]
    price: Annotated[Price, Field(examples=["42.50"])]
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
