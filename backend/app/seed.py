import argparse
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .db import engine
from .models import Role, Service, User
from .schemas import Register
from .security import passwords

SERVICES = [
    ("Home cleaning", "Cleaning", "A thorough clean of kitchens, bathrooms and living areas.", "65.00"),
    ("Deep kitchen clean", "Cleaning", "Degrease and clean kitchen surfaces, cabinets and appliances.", "95.00"),
    ("Plumbing visit", "Repairs", "Find the cause of leaks, slow drains or low water pressure.", "55.00"),
    ("Electrical inspection", "Repairs", "Check outlets, lights and breakers for common faults.", "75.00"),
    ("Garden tidy-up", "Outdoors", "Trim shrubs, clear leaves and tidy garden beds.", "80.00"),
    ("Furniture assembly", "Assembly", "Assemble flat-pack furniture and check that all fittings are secure.", "45.00"),
]


def main():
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
    with Session(engine()) as db, db.begin():
        admin = db.scalar(select(User).where(User.email == email))
        if admin is not None and admin.role != Role.ADMIN:
            parser.error("ADMIN_EMAIL already belongs to a customer")
        if admin is None:
            db.add(User(
                name=credentials.name, email=email, role=Role.ADMIN,
                password_hash=passwords.hash(credentials.password),
            ))
        if args.demo and db.scalar(select(Service.id).limit(1)) is None:
            db.add_all([
                Service(name=name, category=category, description=description, price=Decimal(price))
                for name, category, description, price in SERVICES
            ])


if __name__ == "__main__":
    main()
