from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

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
from app.config import settings
from app.database import AsyncSessionLocal, Base, engine
from app.models.setting import StoreSetting

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


async def _ensure_lightweight_columns(conn):
    """Add new nullable columns to existing SQLite tables (create_all won't)."""
    from sqlalchemy import text

    additions = {
        "payments": {
            "reference": "VARCHAR(120)",
            "phone": "VARCHAR(32)",
        },
    }
    for table, columns in additions.items():
        existing = await conn.execute(text(f"PRAGMA table_info({table})"))
        have = {row[1] for row in existing.fetchall()}
        if not have:
            continue
        for name, ddl in columns.items():
            if name not in have:
                await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure schema exists & seed idempotently on startup when not running pytest.
    # Demo users (known password) are only seeded in local dev, never production/staging.
    if settings.APP_ENV != "test":
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await _ensure_lightweight_columns(conn)
        from app.seed import seed_database
        async with AsyncSessionLocal() as db:
            await seed_database(db, include_demo_users=settings.APP_ENV == "local")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Mpinge's Fashion Boutique — Python 3.12 FastAPI + SQLAlchemy 2.0 async backend.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        settings.APP_URL,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        return {"ok": True, "backend": "python-fastapi", "app": settings.APP_NAME}
    except Exception as exc:
        return JSONResponse(status_code=500, content={"ok": False, "error": str(exc)})


@app.get("/api/v1/storefront/config")
async def storefront_config():
    from sqlalchemy import select
    from app.api.v1.admin import DEFAULT_SETTINGS
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(StoreSetting))
        stored = {s.key: s.value for s in res.scalars().all()}
    return {
        "settings": {**DEFAULT_SETTINGS, **stored},
        "stripe_enabled": bool(settings.STRIPE_SECRET),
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
