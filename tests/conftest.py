import os
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["STRIPE_SECRET"] = ""
os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_test_secret_123"
os.environ["APP_KEY"] = "test-aes-256-gcm-key-mpinges-32b"
os.environ["SECRET_KEY"] = "test-jwt-secret-mpinges-2026"

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import enable_sqlite_foreign_keys, get_db
from app.main import app
from app.models import Base
from app.seed import seed_database

settings.APP_ENV = "test"
settings.DATABASE_URL = "sqlite+aiosqlite:///:memory:"
settings.STRIPE_SECRET = ""
settings.STRIPE_WEBHOOK_SECRET = "whsec_test_secret_123"


@pytest_asyncio.fixture
async def db_session():
    test_engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Same pragma the application engine gets, so integrity rules match.
    from sqlalchemy import event

    event.listen(test_engine.sync_engine, "connect", enable_sqlite_foreign_keys)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as session:
        await seed_database(session)
        yield session

    await test_engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def login_as(client: AsyncClient, email: str, password: str = "password") -> dict[str, str]:
    res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
