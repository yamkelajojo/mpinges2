from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import (
    addresses,
    admin,
    auth,
    cart,
    chat,
    checkout,
    delivery,
    disputes,
    notifications,
    orders,
    products,
    webhooks,
)
from app.config import PAYMENT_METHODS, settings
from app.database import AsyncSessionLocal, Base, engine, get_db
from app.models.setting import StoreSetting

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure schema exists & seed idempotently on startup when not running pytest.
    # Demo users (known password) are only seeded in local dev, never production/staging.
    if settings.APP_ENV != "test":
        # create_all only makes the schema for a fresh database. Existing
        # databases are upgraded by alembic, which owns the DDL; patching
        # columns at boot hides a missing migration and silently diverges from
        # the models.
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        from app.seed import seed_database
        async with AsyncSessionLocal() as db:
            await seed_database(db, include_demo_users=settings.APP_ENV == "local")
    yield


# The interactive docs are a local development convenience. In production they
# enumerate every route and every request model, which is a map of the attack
# surface; they are only mounted outside production environments.
_DOCS_ENABLED = settings.APP_ENV in ("local", "test")

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Mpinge's Fashion Boutique — Python 3.12 FastAPI + SQLAlchemy 2.0 async backend.",
    lifespan=lifespan,
    docs_url="/docs" if _DOCS_ENABLED else None,
    redoc_url="/redoc" if _DOCS_ENABLED else None,
    openapi_url="/openapi.json" if _DOCS_ENABLED else None,
)

# Origins are explicit; `*` with credentials is rejected by browsers anyway.
_ALLOWED_ORIGINS = [settings.APP_URL] if settings.APP_URL else []
if settings.APP_ENV in ("local", "test"):
    _ALLOWED_ORIGINS += [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
_ALLOWED_ORIGINS = list(dict.fromkeys(o.rstrip("/") for o in _ALLOWED_ORIGINS if o))

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Baseline headers for every response.

    The storefront is served from the same origin as the API, so the policies
    are written against that: scripts and styles come from self, map tiles are
    fetched from OpenStreetMap, and no third-party script host is allowed.
    """
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "img-src 'self' data: blob: https://*.tile.openstreetmap.org; "
        "connect-src 'self' https://api.open-meteo.com https://*.tile.openstreetmap.org; "
        "font-src 'self' data:; "
        "style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'",
    )
    if settings.is_production:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains; preload"
        )
    return response


@app.get("/api/health")
async def health():
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        return {"ok": True, "backend": "python-fastapi", "app": settings.APP_NAME}
    except Exception:
        # Never echo the exception: it can carry connection strings, table names
        # and driver internals to anyone who can reach the health endpoint.
        return JSONResponse(status_code=500, content={"ok": False, "error": "database unavailable"})


@app.get("/api/v1/storefront/config")
async def storefront_config(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    from app.api.v1.admin import DEFAULT_SETTINGS
    res = await db.execute(select(StoreSetting))
    stored = {s.key: s.value for s in res.scalars().all()}
    return {
        "settings": {**DEFAULT_SETTINGS, **stored},
        "stripe_enabled": settings.stripe_enabled,
        "ozow_configured": settings.ozow_configured,
        # The storefront needs these to decide what it may render: the sandbox
        # payment button, and whether the Ozow redirect is a simulation.
        "sandbox_payments": settings.is_sandbox and not settings.STRIPE_SECRET,
        "ozow_simulated": settings.is_sandbox and not settings.ozow_configured,
        "payment_methods": list(PAYMENT_METHODS),
        "delivery_adapter": settings.DELIVERY_ADAPTER,
    }


# Mount all v1 JSON + WebSocket routers
API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(products.router, prefix=API_PREFIX)
app.include_router(cart.router, prefix=API_PREFIX)
app.include_router(delivery.router, prefix=API_PREFIX)
app.include_router(checkout.router, prefix=API_PREFIX)
app.include_router(webhooks.router, prefix=API_PREFIX)
app.include_router(orders.router, prefix=API_PREFIX)
app.include_router(addresses.router, prefix=API_PREFIX)
app.include_router(notifications.router, prefix=API_PREFIX)
app.include_router(chat.router, prefix=API_PREFIX)
app.include_router(disputes.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)

# Serve built Vite frontend + static images when present
if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")
if (FRONTEND_DIST / "images").exists():
    app.mount("/images", StaticFiles(directory=FRONTEND_DIST / "images"), name="images")
elif (ROOT_DIR / "frontend" / "public" / "images").exists():
    app.mount("/images", StaticFiles(directory=ROOT_DIR / "frontend" / "public" / "images"), name="images")

UPLOAD_DIR = ROOT_DIR / settings.UPLOADS_DIR
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class SafeStaticFiles(StaticFiles):
    """Static files served with nosniff so uploaded content is never interpreted as HTML/JS."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
        return response


app.mount("/uploads", SafeStaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/{full_path:path}", include_in_schema=False)
async def spa_fallback(full_path: str, request: Request):
    if full_path.startswith(("api/", "images/", "uploads/")) or full_path in ("docs", "redoc", "openapi.json"):
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    candidate = FRONTEND_DIST / full_path
    if full_path and candidate.is_file() and FRONTEND_DIST in candidate.resolve().parents:
        return FileResponse(candidate)
    index_file = FRONTEND_DIST / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    return JSONResponse(
        content={
            "app": settings.APP_NAME,
            "backend": "FastAPI (Python 3.12)",
            "docs": "/docs",
            "hint": "Run `cd frontend && npm run build` to serve the Vite storefront.",
        }
    )
