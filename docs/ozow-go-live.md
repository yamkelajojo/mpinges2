# Ozow go-live runbook

**Status: simulated.** `SimulatedOzowProvider` serves the prototype today — no money
moves. This document is what to change to take real Ozow payments, and how to verify it
before you do.

## Where the boundary lives

`app/services/payments/ozow.py` defines the `OzowProvider` boundary with two methods,
selected by `resolve_ozow_provider()`:

| Configuration | Provider |
|---|---|
| `OZOW_MERCHANT_ID` + `OZOW_API_KEY` set | `LiveOzowProvider` (a stub until implemented) |
| unset, and `APP_ENV` is a sandbox (`local`/`test`) | `SimulatedOzowProvider` |
| unset, anything else | fails closed (`OzowUnavailable`) |

The routers never talk to Ozow directly: `app/api/v1/checkout.py` calls
`create_checkout` / `verify_return` and mutates order state only after
`verified=True`. Do not change the endpoints or the response shapes — the plug-in point
is the provider, nothing else.

## Going live

1. **Environment.** Set `OZOW_MERCHANT_ID`, `OZOW_API_KEY` and `OZOW_NOTIFY_URL`.
   The notify URL is the public URL Ozow posts its signed notification to. It is
   server-to-server, so it must tolerate the buyer's browser not being there.
2. **Implement `LiveOzowProvider.create_checkout`** against Ozow's published API: build
   the payment request (merchant id, transaction reference, amount, return/cancel/notify
   URLs, and the `hashCheck` computed over the fields in Ozow's documented order), POST
   it, and return an `OzowCheckout` whose `checkout_url` is the redirect URL Ozow
   returns.
3. **Implement `LiveOzowProvider.verify_return`**: recompute the `hashCheck` over the
   returned fields and compare it in constant time. Return `verified=True` only when the
   reference exists, the amount matches the order total to the cent, and the currency is
   ZAR. On any mismatch return `verified=False` with the reason — never raise for a
   merely *unverified* return.
4. **Nothing else changes.** Checkout already uses `checkout.checkout_url`;
   `complete_ozow` already structures receive → verify → mutate; the sandbox `mock-pay`
   path is gated on sandbox + order ownership and stays unreachable in production.

## Pre-flight checklist

- [ ] Ozow sandbox credentials issued; `resolve_ozow_provider()` selects the live provider
- [ ] `create_checkout` covered by mocked-HTTP tests (creation, signature failure)
- [ ] `verify_return` covered by tests: valid hash, tampered hash, wrong amount, wrong currency
- [ ] **Notify path authenticates as a provider, not as the buyer** — see the caveat below
- [ ] Notify URL reachable from the public internet; repeated notifications are idempotent
- [ ] A live-sandbox ZAR 0.01 payment end-to-end marks the order paid exactly once
- [ ] Cancel path (`POST /api/v1/checkout/ozow/{reference}/cancel`) still leaves the order
      **pending** — not paid, and not cancelled, because the buyer may simply return
- [ ] `APP_ENV=production` boot re-checked (fail-closed rules still pass)
- [ ] `AGENTS.md` "Ozow: status and go-live checklist" section updated to live

## Caveat: the notify URL is not the buyer's return URL

`POST /api/v1/checkout/ozow/{reference}/complete` currently authorizes by *order
ownership* (`_assert_order_access`). That is right for the buyer's browser returning from
Ozow, but a server-to-server notification arrives with no session, so for an order
belonging to a signed-in customer it would be rejected with `403` — and for a guest order
it would be accepted only because guests have no owner to check.

Before go-live, the notification path must authenticate as **Ozow** (a signature computed
over the payload with `OZOW_API_KEY`, verified in constant time) rather than relying on
the buyer's cookie. Add that path — do not point `OZOW_NOTIFY_URL` at `/complete` as-is.

## Related

- `AGENTS.md` — the payment decision, provider inventory, and the Ozow checklist
- `app/config.py` — the `OZOW_*` settings and their production validation
- `tests/test_payments.py` — the payment-surface contract tests
