# AGENTS.md

Working notes for anyone — human or agent — changing this repository.

## Stack map

```
app/                      FastAPI backend (the only backend)
  main.py                 app assembly, security headers, /api/health, /storefront/config
  config.py               settings; APP_ENV is required; fail-closed validation
  database.py             engine factory + SQLite foreign-key listener
  api/v1/                 HTTP surface (auth, products, cart, checkout, orders, ...)
  models/                 SQLAlchemy 2.0 declarative models
  schemas/                Pydantic v2 request/response models
  services/               business logic
    payments/             Stripe + Ozow boundaries (see below)
    order_service.py      cart -> order; server-authoritative pricing
    delivery/             adapter manager, mock adapter, pickup adapter
    security.py           password hashing, JWT mint/decode
    email.py              console / SMTP transactional email
    geocoder.py           deterministic SA place lookup
    pep_stores.py         the vetted PEP PAXI store list
    routing.py            optional street routing (straight-line fallback)
  seed.py                 idempotent demo + catalog seed
alembic/versions/         schema migrations (own the DDL)
frontend/                 React + Vite SPA (the only frontend)
mobile/                   Kotlin Multiplatform client
csrc/ rust/               optional native libraries, built by tools/build_native.sh
tests/                    backend pytest suite
```

## Commands

```bash
# Backend
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
.venv/bin/alembic upgrade head          # against a throwaway DB, never production

# Frontend
cd frontend && npm install
npx tsc -b --noEmit                     # type check
npx eslint .                            # lint (warnings are tolerated)
npx vitest run                          # unit tests
npx vite build                          # production build

# Optional native libraries (never committed; gitignored)
./tools/build_native.sh                 # builds csrc/*/lib*.so
./tools/build_native.sh --clean
```

## Conventions

- **Migrations own the DDL.** Do not patch columns at runtime. `create_all` is for a
  fresh database; `alembic upgrade head` must match it. Verify with a throwaway DB.
- **One commit per work item**, message referencing the item id
  (`W2.1 (F1.2): ...`).
- **Never weaken a test to make the suite pass.** A contract change is announced in the
  test's own diff and in the commit message.
- **Never call a live Stripe, Ozow or PEP endpoint** in tests. Mock them.
- Server-authoritative pricing, address-ownership checks, the AES-256-GCM chat scheme and
  per-endpoint RBAC are working — extend them, don't refactor them.
- Keep the optional services and their tests. They are intentionally unwired, not dead.

## Payment decision

**Stripe and Ozow only.** `payment_method` is `Literal["stripe", "ozow"]` on `CheckoutIn`;
anything else is a `422`. An omitted method defaults to `stripe`. The `CHECK` constraint on
`payments.method` keeps stored data honest, and migration `a3f9c1d47b02` converts historical
rows (`m-pesa` → `ozow`/`failed`; `mock`/`manual` → `stripe`).

The sandbox simulation is **not** a rail. It exists only when `STRIPE_SECRET` is unset and
`APP_ENV=local`, and `/storefront/config` reports `sandbox_payments` and `ozow_simulated`
so the UI can label it. `POST /checkout/mock-pay/{order_id}` is gated on the same
condition plus ownership of the order.

## Ozow: status and go-live checklist

Ozow is **simulated today**. `app/services/payments/ozow.py` defines:

- `OzowProvider` (ABC): `create_checkout(...)` and `verify_return(...)`
- `SimulatedOzowProvider`: active when no credentials are configured *and*
  `settings.is_sandbox`; returns an in-app URL `/checkout/ozow/{reference}`
- `LiveOzowProvider`: raises `NotImplementedError` naming the env vars and the two methods
- `resolve_ozow_provider()`: credentials → live stub; sandbox without credentials →
  simulation; anything else → fail closed

The deploy-time runbook, including the pre-flight checklist and the notification-path
caveat, is in **`docs/ozow-go-live.md`**.

To go live:

1. Set `OZOW_MERCHANT_ID`, `OZOW_API_KEY`, `OZOW_NOTIFY_URL` in the environment.
2. Implement `LiveOzowProvider.create_checkout`: build Ozow's payment request
   (merchant id, transaction reference, amount, return/cancel/notify URLs, the
   `hashCheck` computed over the field string in Ozow's documented order) and POST it to
   Ozow's endpoint; return an `OzowCheckout` whose `checkout_url` is the redirect URL.
   **Do not** change the endpoint or the response shape.
3. Implement `LiveOzowProvider.verify_return`: recompute the `hashCheck` over the fields
   Ozow returns and compare it in constant time; return `Ok(verified=True)` only when the
   reference exists, the amount matches the order total to the cent, and the currency is
   ZAR. On any mismatch return `Ok(verified=False, failure_reason=...)` — never raise for
   a merely *unverified* return.
4. Point `OZOW_NOTIFY_URL` at the deployed `POST /api/v1/checkout/ozow/{reference}/complete`
   route (server-to-server, so it must tolerate the browser not being present).
5. Nothing else changes: `checkout.py` already uses `checkout.checkout_url` and
   `complete_ozow` already structures receive → verify → mutate.

Until then, an Ozow order in production cannot be created at all — `resolve_ozow_provider`
raises rather than pretending.

## PEP PAXI adapter status

PEP PAXI is a **pickup network, not a carrier integration**. There is no PEP API to call.
Pickup orders are fulfilled by the local pickup adapter and progress to `delivered`, so the
mock lifecycle keeps working. The placeholder `pep` adapter still exists and still raises
`NotImplementedError`; `POST /admin/{id}/deliver` refuses it explicitly, and the admin UI
no longer offers it as a global adapter.

`PepAdapter` remains the documented plug-in point if a real integration is ever needed.

## Gotchas

- **`APP_ENV` has no default.** `import app.main` fails without it; tests set it in
  `tests/conftest.py`.
- **SQLite cannot `ALTER TABLE` to add a constraint.** Use a unique index instead
  (`op.create_index(..., unique=True)`), which is what the cart migrations do.
- **Foreign keys are on for SQLite** via a connect listener in `database.py`. The test
  engine registers the same listener, so `PRAGMA foreign_keys` is `1` in tests too.
- **Async lazy loads raise `MissingGreenlet`.** If a handler touches a relationship
  (`order.items`, `order.payment`), eager-load it with `selectinload` in the query.
- **Emails must not block checkout.** `order_service` sends confirmations in a thread and
  swallows failures; do not make the order path depend on SMTP.
- **The JWT lives in an HttpOnly cookie**, never in `localStorage` and never in a URL query
  string. `tests/test_auth_accounts.py` asserts the invalidation behaviour.
- **`pip install -e .` needs the explicit package list** in `pyproject.toml`; automatic
  flat-layout discovery refuses to choose between `app/`, `csrc/`, `rust/`, `mobile/`,
  `frontend/` and `alembic/`.
- **Optional dependencies are guarded, not assumed.** `routing` and `extras` are extras;
  tests skip when they are absent rather than failing.
- **Sandbox payment URLs are backend-relative.** With `APP_ENV=local` and no `OZOW_*` keys the
  simulated provider returns `checkout_url = /checkout/ozow/{reference}`, which is a route of this
  backend rather than an external page — an outside browser cannot open it. Mobile resolves such
  paths against the API origin (`resolveBackendUrl` in `ImageUrls.kt`) and web navigates to them
  inside the SPA. **Real Ozow returns an absolute URL**, which both clients must leave untouched;
  see `docs/ozow-go-live.md`.
- **Mobile DTOs drift silently.** No sandbox has a JDK, so the Kotlin cannot be compiled here and
  a changed response shape only shows up at runtime. `tools/dto_sweep.sh` diffs live responses
  against every consumed DTO; run it after any response change.
