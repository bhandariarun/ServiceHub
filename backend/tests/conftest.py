import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.schema import CreateSchema, DropSchema
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, get_db
from app.main import create_app
from app.models import Role, User
from app.security import passwords


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'test.sqlite3'}")
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("JWT_SECRET", "a-long-signing-key-that-is-only-used-for-tests")
    settings.cache_clear()
    engine = create_engine(url)
    schema = None
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
    elif engine.dialect.name == "postgresql":
        schema = f"test_{uuid4().hex}"
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema))
        engine = engine.execution_options(schema_translate_map={None: schema})
    else:
        raise ValueError("Tests support SQLite and PostgreSQL")

    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            db.add(User(name="Admin", email="admin@example.com", role=Role.ADMIN,
                        password_hash=passwords.hash("test-password")))
            db.commit()

        def session():
            with Session(engine, expire_on_commit=False) as db:
                yield db

        app = create_app()
        app.dependency_overrides[get_db] = session
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if schema:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()
        settings.cache_clear()
