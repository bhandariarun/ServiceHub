from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..db import DB
from ..models import Role, User
from ..schemas import Login, Register, Token, UserOut
from ..security import CurrentUser, dummy_hash, issue_token, passwords, unauthorized

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: Register, db: DB):
    user = User(
        name=body.name,
        email=body.email.lower(),
        password_hash=passwords.hash(body.password),
        role=Role.CUSTOMER,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That email is already registered") from None
    return user


@router.post("/login", response_model=Token)
def login(body: Login, db: DB):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    valid = passwords.verify(body.password, user.password_hash if user else dummy_hash)
    if not valid or user is None:
        raise unauthorized()
    return issue_token(user)


@router.get("/me", response_model=UserOut)
def profile(user: CurrentUser):
    return user
