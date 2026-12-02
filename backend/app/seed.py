import argparse
import asyncio
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .core.config import settings
from .core.security import passwords
from .db.session import make_engine
from .models import Role, Service, User
from .schemas.auth import Register

SERVICES = [
    ("Home cleaning", "Cleaning", "A thorough clean of kitchens, bathrooms and living areas.", "65.00"),
    ("Deep kitchen clean", "Cleaning", "Degrease and clean kitchen surfaces, cabinets and appliances.", "95.00"),
    ("Plumbing visit", "Repairs", "Find the cause of leaks, slow drains or low water pressure.", "55.00"),
    ("Electrical inspection", "Repairs", "Check outlets, lights and breakers for common faults.", "75.00"),
    ("Garden tidy-up", "Outdoors", "Trim shrubs, clear leaves and tidy garden beds.", "80.00"),
    ("Furniture assembly", "Assembly", "Assemble flat-pack furniture and check that all fittings are secure.", "45.00"),
]


async def seed():
    parser = argparse.ArgumentParser(description="Create the administrator and optionally seed demo services")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    config = settings()
    if not config.admin_email or not config.admin_password.get_secret_value():
        parser.error("Set ADMIN_EMAIL and ADMIN_PASSWORD first")
    credentials = Register(
        name="ServiceHub Admin", email=config.admin_email,
        password=config.admin_password.get_secret_value(),
    )
    email = credentials.email.lower()
    engine = make_engine()
    try:
        async with AsyncSession(engine) as db, db.begin():
            admin = await db.scalar(select(User).where(User.email == email))
            if admin is not None and admin.role != Role.ADMIN:
                parser.error("ADMIN_EMAIL already belongs to a customer")
            if admin is None:
                db.add(User(
                    name=credentials.name, email=email, role=Role.ADMIN,
                    password_hash=passwords.hash(credentials.password),
                ))
            if args.demo and await db.scalar(select(Service.id).limit(1)) is None:
                db.add_all([
                    Service(name=name, category=category, description=description, price=Decimal(price))
                    for name, category, description, price in SERVICES
                ])
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
