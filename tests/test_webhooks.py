import hashlib
import hmac
import json
import time
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.order import Order


def _stripe_sig(payload: bytes, secret: str, ts: int | None = None) -> str:
    timestamp = ts or int(time.time())
    signed = f"{timestamp}.".encode() + payload
    digest = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


@pytest.mark.asyncio
async def test_stripe_webhook_valid_signature_marks_order_paid(client: AsyncClient, db_session: AsyncSession):
    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    assert pending is not None

    event = {
        "id": "evt_test_1",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_test_webhook_123",
                "metadata": {"order_id": str(pending.id)},
                "payment_status": "paid",
                "amount_total": int(round(pending.total * 100)),
                "currency": "zar",
            }
        },
    }
    payload = json.dumps(event).encode()
    sig = _stripe_sig(payload, settings.STRIPE_WEBHOOK_SECRET)

    res = await client.post(
        "/api/v1/webhooks/stripe",
        content=payload,
        headers={"stripe-signature": sig, "content-type": "application/json"},
    )
    assert res.status_code == 200
    await db_session.refresh(pending)
    assert pending.status == "paid"


@pytest.mark.asyncio
async def test_stripe_webhook_invalid_signature_returns_400(client: AsyncClient):
    payload = b'{"type":"checkout.session.completed","data":{"object":{}}}'
    res = await client.post(
        "/api/v1/webhooks/stripe",
        content=payload,
        headers={"stripe-signature": "t=12345,v1=invalidsig", "content-type": "application/json"},
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_stripe_webhook_unpaid_or_mismatched_session_is_rejected(client: AsyncClient, db_session: AsyncSession):
    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    assert pending is not None

    counter = {"n": 0}

    def send(obj: dict):
        counter["n"] += 1
        event = {
            "id": f"evt_test_2_{counter['n']}",
            "type": "checkout.session.completed",
            "data": {"object": obj},
        }
        payload = json.dumps(event).encode()
        return client.post(
            "/api/v1/webhooks/stripe",
            content=payload,
            headers={"stripe-signature": _stripe_sig(payload, settings.STRIPE_WEBHOOK_SECRET), "content-type": "application/json"},
        )

    base = {"id": "cs_x", "metadata": {"order_id": str(pending.id)}, "payment_status": "paid",
            "amount_total": int(round(pending.total * 100)), "currency": "zar"}

    res = await send({**base, "payment_status": "unpaid"})
    assert res.status_code == 200
    await db_session.refresh(pending)
    assert pending.status == "pending"

    res = await send({**base, "amount_total": 1})
    assert res.status_code == 400
    await db_session.refresh(pending)
    assert pending.status == "pending"


async def _send_event(client: AsyncClient, event: dict):
    payload = json.dumps(event).encode()
    return await client.post(
        "/api/v1/webhooks/stripe",
        content=payload,
        headers={
            "stripe-signature": _stripe_sig(payload, settings.STRIPE_WEBHOOK_SECRET),
            "content-type": "application/json",
        },
    )


def _session_event(event_id: str, order_id: int, total: float, **overrides) -> dict:
    obj = {
        "id": "cs_test_dedupe",
        "payment_intent": "pi_test_dedupe",
        "metadata": {"order_id": str(order_id)},
        "payment_status": "paid",
        "amount_total": int(round(total * 100)),
        "currency": "zar",
    }
    obj.update(overrides)
    return {"id": event_id, "type": "checkout.session.completed", "data": {"object": obj}}


@pytest.mark.asyncio
async def test_stripe_webhook_dedupes_a_repeated_event(client: AsyncClient, db_session: AsyncSession):
    """Stripe retries deliveries; the same event id must only take effect once."""
    pending = (
        await db_session.execute(select(Order).where(Order.status == "pending"))
    ).scalars().first()
    assert pending is not None

    event = _session_event("evt_dedupe_1", pending.id, pending.total)

    first = await _send_event(client, event)
    assert first.status_code == 200
    await db_session.refresh(pending)
    assert pending.status == "paid"

    # Replay the identical delivery. It must be acknowledged and ignored.
    second = await _send_event(client, event)
    assert second.status_code == 200
    assert second.json().get("duplicate") is True

    await db_session.refresh(pending)
    assert pending.status == "paid"


@pytest.mark.asyncio
async def test_stripe_webhook_refuses_to_pay_an_ozow_order(
    client: AsyncClient, db_session: AsyncSession
):
    """A Stripe event must never settle an order started on another rail."""
    from app.models.payment import Payment

    pending = (
        await db_session.execute(select(Order).where(Order.status == "pending"))
    ).scalars().first()
    assert pending is not None

    payment = (
        await db_session.execute(select(Payment).where(Payment.order_id == pending.id))
    ).scalar_one()
    payment.method = "ozow"
    await db_session.commit()

    event = _session_event("evt_method_mismatch", pending.id, pending.total)
    res = await _send_event(client, event)
    assert res.status_code == 200
    assert res.json().get("ignored") == "payment method is not stripe"

    await db_session.refresh(pending)
    assert pending.status == "pending"


@pytest.mark.asyncio
async def test_stripe_webhook_captures_the_payment_intent(
    client: AsyncClient, db_session: AsyncSession
):
    """The intent is what makes refunds possible later."""
    from app.models.payment import Payment

    pending = (
        await db_session.execute(select(Order).where(Order.status == "pending"))
    ).scalars().first()
    assert pending is not None

    event = _session_event("evt_intent_1", pending.id, pending.total, payment_intent="pi_captured_9")
    res = await _send_event(client, event)
    assert res.status_code == 200

    payment = (
        await db_session.execute(select(Payment).where(Payment.order_id == pending.id))
    ).scalar_one()
    assert payment.stripe_payment_intent == "pi_captured_9"
