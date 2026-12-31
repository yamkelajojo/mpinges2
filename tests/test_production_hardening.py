"""M3: production fail-closed behaviour.

Each test asserts a property of the running application, not of the source
text, so a regression in configuration wiring is caught rather than a comment.
"""

from __future__ import annotations

import importlib

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.config import settings


@pytest.mark.asyncio
async def test_health_does_not_leak_internals(client: AsyncClient, monkeypatch):
    """A database failure must not be echoed back to the caller."""
    class _FailingSession:
        async def __aenter__(self):
            raise RuntimeError("postgres://user:super-secret@db.internal:5432/prod")

        async def __aexit__(self, *exc_info):
            return False

    def boom(*args, **kwargs):
        return _FailingSession()

    monkeypatch.setattr("app.main.AsyncSessionLocal", boom)
    res = await client.get("/api/health")
    assert res.status_code == 500
    body = res.text
    assert "super-secret" not in body
    assert "postgres://" not in body
    assert "db.internal" not in body
    assert res.json() == {"ok": False, "error": "database unavailable"}


@pytest.mark.asyncio
async def test_security_headers_are_present(client: AsyncClient):
    res = await client.get("/api/health")
    assert res.status_code == 200
    headers = res.headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


@pytest.mark.asyncio
async def test_hsts_only_in_production(client: AsyncClient, monkeypatch):
    res = await client.get("/api/health")
    assert "strict-transport-security" not in res.headers

    monkeypatch.setattr(settings, "APP_ENV", "production")
    # The middleware reads settings.is_production per request.
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as c:
        res = await c.get("/api/health")
        assert res.headers["strict-transport-security"].startswith("max-age=31536000")


@pytest.mark.asyncio
async def test_docs_are_mounted_only_in_sandbox(monkeypatch):
    """The interactive docs enumerate the whole API surface."""
    from app.main import app

    monkeypatch.setattr(settings, "APP_ENV", "local")
    assert app.docs_url == "/docs"
    assert app.openapi_url == "/openapi.json"

    monkeypatch.setattr(settings, "APP_ENV", "production")
    import app.main as main_module

    importlib.reload(main_module)
    assert main_module.app.docs_url is None
    assert main_module.app.openapi_url is None

    # Reloading with the original environment keeps the rest of the suite sane.
    monkeypatch.setattr(settings, "APP_ENV", "test")
    importlib.reload(main_module)


def test_production_refuses_placeholder_secrets(monkeypatch):
    from app.config import Settings

    from app.config import _DEFAULT_APP_KEY, _DEFAULT_SECRET_KEY

    with pytest.raises(ValueError) as exc:
        Settings(
            APP_ENV="production",
            SECRET_KEY=_DEFAULT_SECRET_KEY,
            APP_KEY=_DEFAULT_APP_KEY,
        )
    message = str(exc.value)
    assert "SECRET_KEY" in message
    assert "APP_KEY" in message
    assert "STRIPE_SECRET" in message
    assert "DATABASE_URL" in message


def test_production_accepts_real_secrets(monkeypatch):
    from app.config import Settings

    settings_obj = Settings(
        APP_ENV="production",
        SECRET_KEY="a" * 48,
        APP_KEY="b" * 48,
        STRIPE_SECRET="sk_live_123",
        DATABASE_URL="postgresql+asyncpg://user:pass@db.internal:5432/mpinge",
        EMAIL_DRIVER="smtp",
        SMTP_HOST="smtp.example.com",
        COOKIE_SECURE=False,
    )
    assert settings_obj.is_production is True
    # Cookies are forced secure; the setting cannot be opted out of.
    assert settings_obj.COOKIE_SECURE is True


def test_unknown_app_env_is_rejected():
    from app.config import Settings

    with pytest.raises(ValueError) as exc:
        Settings(APP_ENV="staging-ish")
    assert "APP_ENV" in str(exc.value)


@pytest.mark.asyncio
async def test_foreign_keys_are_enforced_on_sqlite(db_session: AsyncSession):
    """The PRAGMA is dialect-aware: it must actually be applied on SQLite."""
    result = await db_session.execute(text("PRAGMA foreign_keys"))
    assert result.scalar() == 1


def test_production_rejects_the_console_email_driver():
    """Mail that is only logged never reaches a customer."""
    from app.config import Settings

    with pytest.raises(ValueError) as exc:
        Settings(
            APP_ENV="production",
            SECRET_KEY="a" * 48,
            APP_KEY="b" * 48,
            STRIPE_SECRET="sk_live_123",
            DATABASE_URL="postgresql+asyncpg://u:p@db.internal:5432/mpinge",
            EMAIL_DRIVER="console",
        )
    assert "EMAIL_DRIVER=console" in str(exc.value)


def test_production_rejects_smtp_without_a_host():
    from app.config import Settings

    with pytest.raises(ValueError) as exc:
        Settings(
            APP_ENV="production",
            SECRET_KEY="a" * 48,
            APP_KEY="b" * 48,
            STRIPE_SECRET="sk_live_123",
            DATABASE_URL="postgresql+asyncpg://u:p@db.internal:5432/mpinge",
            EMAIL_DRIVER="smtp",
            SMTP_HOST="",
        )
    assert "SMTP_HOST" in str(exc.value)
