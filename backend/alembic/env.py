from alembic import context

from app import models
from app.config import settings
from app.db import engine


def migrate():
    options = {"target_metadata": models.Base.metadata, "compare_type": True}
    if context.is_offline_mode():
        context.configure(url=settings().database_url, literal_binds=True, **options)
        with context.begin_transaction():
            context.run_migrations()
    else:
        with engine().connect() as connection:
            context.configure(connection=connection, **options)
            with context.begin_transaction():
                context.run_migrations()


migrate()
