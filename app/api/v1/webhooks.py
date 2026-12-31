"""Stripe webhooks: signature-verified, deduplicated, method-matched."""

import logging

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.order import Order
from app.models.payment import Payment
from app.models.payment_event import StripeEvent
from app.services.order_service import OrderService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = logging.getLogger(__name__)


async def _already_processed(db: AsyncSession, event_id: str) -> bool:
    """Record the event id; return True if this is a redelivery.

    Inserting first (rather than reading first) closes the race between two
    concurrent deliveries of the same event.
    """
    db.add(StripeEvent(event_id=event_id, event_type=""))
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        return True
    return False


@router.post("/stripe")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=400, detail="Stripe webhook secret is not configured.")
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing stripe-signature header.")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    except Exception as exc:
        if "SignatureVerification" in type(exc).__name__:
            raise HTTPException(status_code=400, detail="Invalid signature")
        raise HTTPException(status_code=400, detail="Webhook verification failed")

    event_dict = event.to_dict() if hasattr(event, "to_dict") else dict(event)
    event_id = event_dict.get("id") or ""
    event_type = event_dict.get("type") or ""

    if event_id and await _already_processed(db, event_id):
        logger.info("Stripe event %s already processed; ignoring", event_id)
        return {"ok": True, "duplicate": True}

    if event_type in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        obj = event_dict.get("data", {}).get("object", {})
        # `completed` fires even when a delayed payment method has not settled yet.
        if event_type == "checkout.session.completed" and obj.get("payment_status") != "paid":
            await db.commit()
            return {"ok": True, "ignored": "payment not settled"}
        meta = obj.get("metadata") or {}
        order_id_raw = meta.get("order_id") if isinstance(meta, dict) else getattr(meta, "order_id", None)
        stripe_id = obj.get("id") if isinstance(obj, dict) else getattr(obj, "id", None)
        payment_intent = (
            obj.get("payment_intent") if isinstance(obj, dict) else getattr(obj, "payment_intent", None)
        )
        amount_total = obj.get("amount_total") if isinstance(obj, dict) else getattr(obj, "amount_total", None)
        currency = obj.get("currency") if isinstance(obj, dict) else getattr(obj, "currency", None)
        if order_id_raw:
            order = await db.get(Order, int(order_id_raw))
            if not order:
                raise HTTPException(status_code=400, detail="Unknown order in webhook metadata.")
            if amount_total is not None and round(float(amount_total), 2) != round(float(order.total) * 100, 2):
                raise HTTPException(status_code=400, detail="Webhook amount does not match the order total.")
            if currency and currency.lower() != (order.currency or "zar").lower():
                raise HTTPException(status_code=400, detail="Webhook currency does not match the order.")

            # Only an order that was actually started on Stripe may be settled
            # by a Stripe event. An Ozow order must never be flipped to paid by
            # an unrelated Stripe delivery.
            res = await db.execute(select(Payment).where(Payment.order_id == order.id))
            payment = res.scalar_one_or_none()
            if payment is None or payment.method != "stripe":
                await db.commit()
                logger.warning(
                    "Stripe event %s targets order %s paid with %r; refusing to mark paid",
                    event_id,
                    order.id,
                    payment.method if payment else "no payment",
                )
                return {"ok": True, "ignored": "payment method is not stripe"}

            # Capture the PaymentIntent before mark_paid refreshes the order:
            # it is what makes a later refund possible.
            if payment_intent:
                payment.stripe_payment_intent = payment_intent
            await OrderService.mark_paid(db, order.id, stripe_id=stripe_id, method="stripe")

    await db.commit()
    return {"ok": True}
