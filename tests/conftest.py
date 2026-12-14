import os
import subprocess
import sys
from uuid import uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from booking_management_system import database
from booking_management_system.config import settings
from booking_management_system.main import app


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def sessions(anyio_backend):
    name = f"test_booking_{uuid4().hex}"
    admin = await asyncpg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password,
        database=settings.postgres_db,
    )
    await admin.execute(f"CREATE DATABASE {name}")
    engine = create_async_engine(settings.database_url.set(database=name))
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    try:
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            env={**os.environ, "POSTGRES_DB": name},
            check=True,
        )
        # Запросы и фоновые задачи должны обращаться к одной тестовой базе.
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(database, "SessionLocal", sessions)
            patch.setattr(database, "engine", engine)
            yield sessions
    finally:
        await engine.dispose()
        await admin.execute(f"DROP DATABASE {name}")
        await admin.close()


@pytest.fixture(scope="session")
async def client(sessions):
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
