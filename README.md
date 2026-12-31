# Mpinge's Fashion Boutique — FastAPI + React

A South African online fashion boutique: a **FastAPI + SQLAlchemy 2.0 async + Alembic + Pydantic v2**
backend and a **React 18 + Vite + TypeScript + Shopify Polaris 13** frontend.

This README describes what the code actually does today. Where something is a
placeholder or a simulation, it says so.

## Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2,
  PyJWT, `passlib[bcrypt]`, `stripe`, `cryptography` (AESGCM), `aiosqlite` / `asyncpg`,
  WebSockets, `smtplib` (stdlib) for transactional email.
- **Frontend:** React 18, Vite, TypeScript, Shopify Polaris 13, `react-feather`, Zustand,
  React Router v6, maplibre-gl for the PEP PAXI store map.
- **Optional extras** (not required to run): `routing` adds `networkx`/`osmnx` for
  street-level routing; `extras` adds the kept-but-unwired services (semantic search,
  image pipeline, compression, OCR, fraud detection).
- **Mobile:** Kotlin Multiplatform / Compose Multiplatform client in `mobile/`.
- **Testing:** `pytest` + `pytest-asyncio` + `httpx.AsyncClient`; `vitest`.

## Requirements

- Python 3.11 or newer (the project requires `>=3.11`; 3.12 works too).
- Node 20+ for the frontend.
- The Java/Android SDK is only needed to build the mobile app.

## Quickstart

```bash
# 1. Backend
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env          # APP_ENV=local is required; there is no default
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed  # demo accounts, 14 products, orders, encrypted chat
.venv/bin/uvicorn app.main:app --reload --port 8000

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev                   # Vite dev server on :5173
```

To serve the built SPA from FastAPI:

```bash
cd frontend && npm run build
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Storefront photos live in `frontend/public/images`. The build copies them to
`frontend/dist/images` for FastAPI to serve at `/images/`. Their Pexels source IDs are
recorded in `frontend/public/images/SOURCES.txt`.

## Configuration

`APP_ENV` is **required** and must be one of `local`, `test`, `staging`, `production`.
There is no default: a process that does not know which environment it is in refuses to
start rather than quietly running as development.

In `production` the app refuses to boot unless every placeholder has been replaced. See
`.env.example` for the full list. The short version:

| Setting | Production requirement |
|---|---|
| `SECRET_KEY` | unique, at least 32 characters |
| `APP_KEY` | unique (AES-256-GCM chat key) |
| `STRIPE_SECRET` | set (card payments are the primary rail) |
| `DATABASE_URL` | not SQLite |
| `EMAIL_DRIVER` | `smtp` with `SMTP_HOST` (console mail is local-only) |
| `COOKIE_SECURE` | forced to `true` |

Demo accounts are seeded **only** when `APP_ENV=local`.

## Payments

There are exactly two payment rails: **Stripe** (card) and **Ozow** (instant EFT).

- `payment_method` is a `Literal["stripe", "ozow"]`. Any other value — including the
  retired `m-pesa` and `mock` rails — is rejected with **422** by validation in every
  environment. There is no legacy path.
- An omitted `payment_method` defaults to `stripe`, never to a simulation.
- A historical `m-pesa` payment is migrated to `ozow`/`failed`; `mock`/`manual` become
  `stripe` (migration `a3f9c1d47b02`), then a `CHECK` constraint keeps the column honest.

**Ozow is simulated.** With no `OZOW_*` credentials and `APP_ENV=local`, a checkout
returns a URL for an in-app page (`/checkout/ozow/{reference}`) that says it is a
simulation. No money moves. Going live means setting `OZOW_MERCHANT_ID`,
`OZOW_API_KEY` and `OZOW_NOTIFY_URL` and implementing the two methods on
`LiveOzowProvider` — nothing else changes. See `docs/ozow-go-live.md` for the runbook
and `AGENTS.md` for the checklist.

**The sandbox fallback is not a payment method.** When `STRIPE_SECRET` is unset *and*
`APP_ENV=local`, an order can be completed through the development simulation, and
`/storefront/config` exposes `sandbox_payments`/`ozow_simulated` so the UI can label it
honestly. It cannot be selected as a rail and it is unavailable outside `local`.

Refunds are real: dispute resolution and paid-order cancellation call
`stripe.Refund.create` first and only write the refunded state if Stripe succeeded. A
failed refund leaves the payment and the dispute untouched and returns `502`.

## Fulfilment

PEP PAXI is a **pickup network**, not a carrier integration — there is no PEP API to call.
A pickup order is fulfilled by the local pickup adapter; the placeholder `pep` adapter is
refused explicitly and is not offered as a global setting in the admin.

An order that has not been paid cannot be fulfilled (`409`). Pickup destinations are
validated against the vetted store list in `app/data/pep_stores.py`; an unknown id is
rejected with `422` and the stored name and coordinates come from that list.

## Key features

- **Storefront & lookbook:** AW '26 campaign, 14 products with size × colour variants,
  wishlist, slide-over bag, free-shipping progress bar whose threshold comes from the
  store configuration.
- **Cart & checkout:** guest and authenticated carts (signed cookie session, merged on
  login), South African address geocoding, Stripe Checkout in ZAR, Ozow redirect,
  signature-verified `POST /api/v1/webhooks/stripe` with event-id deduplication.
- **Delivery:** `AdapterManager` with a `MockAdapter` (`processing → shipped →
  out_for_delivery → delivered`) and a pickup adapter for PEP PAXI points.
- **Encrypted per-order chat:** AES-256-GCM with unique 96-bit nonces; only `ciphertext`
  and `iv` are stored. Live WebSocket updates, authenticated by cookie only, with polling
  fallback.
- **Disputes & notifications:** customers open disputes/exchanges; seller or developer
  resolves with a real refund; supervisors are blocked with `403`.
- **Accounts:** password reset with single-use, hashed, expiring tokens; logout and
  password change invalidate every outstanding token.
- **Guest orders:** look up an order by reference plus the email used at checkout.
- **Maps:** PEP PAXI store map with a route from the atelier.

## Running tests

```bash
# Backend
.venv/bin/python -m pytest -q

# Frontend
cd frontend && npm run test:run
```

There is no rating or review system. The catalog therefore seeds no ratings, and the
product page shows no star rating; the columns exist for a future reviews feature.

## Known gaps

- **Ozow** is simulated; the live adapter is a documented stub.
- **PEP PAXI** has no carrier integration (by design — it is a pickup network).
- **Routing** falls back to a straight line unless the optional `routing` extra is installed.
- **Semantic search, image pipeline, compression, OCR and fraud detection** are kept in the
  tree with their tests but are not wired into the application.
- **The mobile app** is a working client but is not built in CI here (no Android SDK in the
  development sandbox). The iOS keychain token store is a documented stub.
