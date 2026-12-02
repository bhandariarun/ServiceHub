from datetime import datetime

from pydantic import EmailStr

from ..models.role import Role
from .common import Output


class UserOut(Output):
    id: int
    name: str
    email: EmailStr
    role: Role
    created_at: datetime
