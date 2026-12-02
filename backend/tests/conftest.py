import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app import main
from app.core.config import settings
from app.core.security import passwords
from app.db.base import Base
from app.models import Role, User


def enable_foreign_keys(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = make_url(os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'test.sqlite3'}"))
    async_url = url.set(drivername="sqlite+aiosqlite") if url.get_backend_name() == "sqlite" else url
    monkeypatch.setenv("DATABASE_URL", async_url.render_as_string(hide_password=False))
    monkeypatch.setenv("JWT_SECRET", "a-long-signing-key-that-is-only-used-for-tests")
    settings.cache_clear()
    engine = create_engine(url)
    async_engine = create_async_engine(async_url)
    schema = None
    try:
        if engine.dialect.name == "sqlite":
            event.listen(engine, "connect", enable_foreign_keys)
            event.listen(async_engine.sync_engine, "connect", enable_foreign_keys)
        elif engine.dialect.name == "postgresql":
            schema = f"test_{uuid4().hex}"
            with engine.begin() as connection:
                connection.execute(CreateSchema(schema))
            options = {"schema_translate_map": {None: schema}}
            engine.update_execution_options(**options)
            async_engine.update_execution_options(**options)
        else:
            raise ValueError("Tests support SQLite and PostgreSQL")

        Base.metadata.create_all(engine)
        with Session(engine) as db:
            db.add(User(name="Admin", email="admin@example.com", role=Role.ADMIN,
                        password_hash=passwords.hash("test-password")))
            db.commit()

        monkeypatch.setattr(main, "make_engine", lambda: async_engine)
        with TestClient(main.create_app()) as test_client:
            yield test_client
    finally:
        if schema:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()
        settings.cache_clear()
