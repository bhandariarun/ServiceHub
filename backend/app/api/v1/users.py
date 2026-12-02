from fastapi import APIRouter

from ...db.session import DB
from ...schemas.common import Page
from ...schemas.user import UserOut
from ...services.user_service import UserSort, list_users
from ...utils.pagination import Paging
from ..deps import Admin
from ..docs import ROLE_REQUIRED, errors

router = APIRouter(prefix="/admin/users", tags=["Users"])


@router.get(
    "", response_model=Page[UserOut],
    summary="List users",
    description="Admin only. Sort by newest account or by email.",
    responses=errors(access=ROLE_REQUIRED, validation=True),
)
async def users(db: DB, admin: Admin, paging: Paging, sort: UserSort = "newest"):
    return await list_users(db, paging, sort)
