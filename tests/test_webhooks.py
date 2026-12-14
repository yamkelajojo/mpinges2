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

    def send(obj: dict):
        event = {"id": "evt_test_2", "type": "checkout.session.completed", "data": {"object": obj}}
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
