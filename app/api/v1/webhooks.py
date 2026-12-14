import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.order import Order
from app.services.order_service import OrderService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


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
    event_type = event_dict.get("type")
    if event_type in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        obj = event_dict.get("data", {}).get("object", {})
        # `completed` fires even when a delayed payment method has not settled yet.
        if event_type == "checkout.session.completed" and obj.get("payment_status") != "paid":
            return {"ok": True, "ignored": "payment not settled"}
        meta = obj.get("metadata") or {}
        order_id_raw = meta.get("order_id") if isinstance(meta, dict) else getattr(meta, "order_id", None)
        stripe_id = obj.get("id") if isinstance(obj, dict) else getattr(obj, "id", None)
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
            await OrderService.mark_paid(db, order.id, stripe_id=stripe_id, method="stripe")

    return {"ok": True}
