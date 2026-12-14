# Mpinge's Fashion Boutique — Python 3.12 + FastAPI Rebuild

A luxury South African online fashion boutique built end-to-end with a **100% Python 3.12 backend** (FastAPI + SQLAlchemy 2.0 async + Alembic + Pydantic v2) and a **React 18 + Vite + TypeScript + Shopify Polaris 13 + `react-feather`** frontend.

> **Zero PHP, zero Composer, zero `lucide-react`, zero TypeScript backend logic.**

## Stack
- **Backend (100% Python):** Python 3.12, FastAPI, SQLAlchemy 2.0 async, Alembic, Pydantic v2, `python-jose` (JWT), `passlib[bcrypt]`, `stripe`, `cryptography` (`AESGCM`), `aiosqlite` / `asyncpg`, WebSockets + polling fallback.
- **Frontend:** React 18, Vite, TypeScript, Shopify Polaris 13 (`@shopify/polaris`), Feather icons (`react-feather`), Zustand, React Router v6, Leaflet (`react-leaflet` + OpenStreetMap).
- **Testing:** `pytest` + `pytest-asyncio` + `httpx.AsyncClient` (backend); `vitest` + React Testing Library (frontend).

## Quickstart

```bash
# 1. Backend (Python 3.12)
source .venv/bin/activate
cp .env.example .env          # or configure DATABASE_URL for Postgres/SQLite
alembic upgrade head
python -m app.seed            # seeds 4 roles, 14 products, orders, encrypted chat
uvicorn app.main:app --reload --port 8000

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev                   # Vite dev server on :5173
```

To build the production SPA served directly by FastAPI:
```bash
cd frontend && npm run build
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Storefront photos live in `frontend/public/images`; the frontend build copies them to `frontend/dist/images` for FastAPI to serve at `/images/`. Their Pexels source IDs are recorded in `frontend/public/images/SOURCES.txt`.

The storefront versions local image URLs with `?v=1` to avoid reusing earlier cached fallback responses. Bump that version when replacing image files under the same names.

## Seeded Demo Accounts (password: `password`)
| Email | Role | Access |
|-------|------|--------|
| `seller@mpinge.test` | `seller` | Full admin (orders, delivery, chat, disputes, catalog, payouts, settings, staff) |
| `supervisor@mpinge.test` | `supervisor` | Orders, delivery, chat only (403 on catalog/payouts/settings/staff & dispute resolution) |
| `developer@mpinge.test` | `developer` | Full admin & system access |
| `customer@mpinge.test` | `customer` | Storefront, cart, checkout, order tracking, encrypted chat, disputes, notifications |

## Key Features
- **Storefront & Lookbook:** Cinematic AW '26 campaign, 5 curated worlds (Women, Homme, Unisex, Petit Mpinge, Objects), 14 products with size × colour variants, wishlist, slide-over bag drawer, free-shipping progress bar (R1,500 threshold).
- **Cart & Checkout:** Guest & authenticated carts (signed cookie session, merges on login), inline South African address geocoding, Stripe Checkout Session in ZAR (gracefully creates a `pending` order with sandbox simulation / manual reconciliation when `STRIPE_SECRET` is unset), and signature-verified `POST /api/v1/webhooks/stripe`.
- **Delivery Adapter:** Pluggable `AdapterManager` with `MockAdapter` (`processing → shipped → out_for_delivery → delivered`) and `PepAdapter` placeholder raising `NotImplementedError`.
- **Encrypted Per-Order Chat:** AES-256-GCM via `cryptography` (`AESGCM`) with unique 96-bit nonces. Only `ciphertext` + `iv` are stored in the database; decrypted strictly for order participants and authorised staff. Live WebSocket updates with polling fallback.
- **Disputes & Notifications:** Customers open disputes/exchanges; seller/developer resolves (`refund` / `partial` / `reject`); supervisors are blocked with 403. Every order status change creates an in-app notification.
- **Maps:** Interactive `react-leaflet` OpenStreetMap pin plus Google Maps deep link.

## Running Tests
```bash
# Backend (25 pytest tests)
.venv/bin/pytest -v

# Frontend (Vitest + RTL)
cd frontend && npm run test:run
```
