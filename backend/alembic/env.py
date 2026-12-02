import asyncio

from alembic import context

import app.models  # Register every mapped table on Base.metadata.
from app.core.config import settings
from app.db.base import Base
from app.db.session import make_engine

options = {"target_metadata": Base.metadata, "compare_type": True}


def run_migrations(connection=None):
    if connection is None:
        context.configure(url=settings().database_url, literal_binds=True, **options)
    else:
        context.configure(connection=connection, **options)
    with context.begin_transaction():
        context.run_migrations()


async def run_online():
    engine = make_engine()
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations()
else:
    asyncio.run(run_online())
