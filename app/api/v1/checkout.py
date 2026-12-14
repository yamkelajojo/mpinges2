import logging

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_optional_user, read_session_id
from app.api.v1.cart import resolve_cart
from app.config import settings
from app.database import get_db
from app.models.order import Order
from app.models.payment import Payment
from app.models.user import User
from app.schemas import CheckoutIn
from app.services.order_service import OrderService
from app.services.payment_checksum import iso8583_validate_ref, luhn_validate

router = APIRouter(prefix="/checkout", tags=["checkout"])
logger = logging.getLogger(__name__)

SUPPORTED_PAYMENT_METHODS = {"stripe", "ozow", "m-pesa", "mock"}


@router.post("")
async def checkout(
    payload: CheckoutIn,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    sid = read_session_id(request)
    cart = await resolve_cart(db, user, sid, create=False)

    payment_method = (payload.payment_method or settings.DEFAULT_PAYMENT_METHOD or "mock").lower()
    if payment_method not in SUPPORTED_PAYMENT_METHODS:
        raise HTTPException(status_code=400, detail=f"Unsupported payment method: {payment_method}")

    order = await OrderService.create_order_from_cart(
        db,
        cart,
        user,
        address_id=payload.address_id,
        new_address=payload.address.model_dump() if payload.address else None,
        guest_email=str(payload.guest_email) if payload.guest_email else None,
        guest_name=payload.guest_name,
        guest_phone=payload.phone or payload.guest_phone,
        notes=payload.notes,
        delivery_adapter=payload.delivery_adapter,
        pep_store_id=payload.pep_store_id,
        pep_store_name=payload.pep_store_name,
        pep_store_address=payload.pep_store_address,
        pep_store_lat=payload.pep_store_lat,
        pep_store_lng=payload.pep_store_lng,
        payment_method=payment_method,
    )

    # --- Stripe (card) ---
    if payment_method == "stripe" and settings.STRIPE_SECRET:
        stripe.api_key = settings.STRIPE_SECRET
        try:
            session = await run_in_threadpool(
                stripe.checkout.Session.create,
                payment_method_types=["card"],
                line_items=[
                    {
                        "price_data": {
                            "currency": "zar",
                            "product_data": {"name": f"Mpinge's Order {order.order_number}"},
                            "unit_amount": int(round(float(order.total) * 100)),
                        },
                        "quantity": 1,
                    }
                ],
                mode="payment",
                success_url=f"{settings.APP_URL}/account/orders/{order.id}?paid=1",
                cancel_url=f"{settings.APP_URL}/cart",
                metadata={"order_id": str(order.id)},
            )
            pres = await db.execute(select(Payment).where(Payment.order_id == order.id))
            payment = pres.scalar_one_or_none()
            if payment:
                payment.stripe_id = session.id
                await db.commit()
            return {
                "order_id": order.id,
                "order_number": order.order_number,
                "status": order.status,
                "total": float(order.total),
                "checkout_url": session.url,
                "mode": "stripe",
            }
        except Exception:
            logger.exception("Stripe Checkout Session creation failed for order %s", order.id)
            return {
                "order_id": order.id,
                "order_number": order.order_number,
                "status": order.status,
                "total": float(order.total),
                "checkout_url": f"/account/orders/{order.id}?pending=1",
                "mode": "pending_fallback",
                "warning": "Payment provider is temporarily unavailable; the order was saved for manual reconciliation.",
            }

    # --- Ozow (instant EFT) ---
    if payment_method == "ozow":
        pres = await db.execute(select(Payment).where(Payment.order_id == order.id))
        payment = pres.scalar_one_or_none()
        ref = f"OZOW-{order.order_number}"
        if payment:
            payment.reference = ref
            payment.method = "ozow"
            await db.commit()
        ozow_url = (
            f"{settings.OZOW_CHECKOUT_URL or settings.APP_URL}/checkout/ozow"
            f"?order_id={order.id}&ref={ref}&amount={float(order.total)}"
        )
        return {
            "order_id": order.id,
            "order_number": order.order_number,
            "status": order.status,
            "total": float(order.total),
            "checkout_url": ozow_url,
            "mode": "ozow",
            "reference": ref,
            "message": "Pay via Ozow instant EFT. You will be redirected to your bank.",
        }

    # --- M-Pesa ---
    if payment_method == "m-pesa":
        phone = payload.phone or payload.guest_phone
        if not phone:
            raise HTTPException(status_code=400, detail="Phone number is required for M-Pesa payments.")
        if not iso8583_validate_ref(phone, min_len=7, max_len=15):
            raise HTTPException(status_code=400, detail="Invalid phone number format.")
        pres = await db.execute(select(Payment).where(Payment.order_id == order.id))
        payment = pres.scalar_one_or_none()
        ref = f"MPESA-{order.order_number}"
        if payment:
            payment.reference = ref
            payment.method = "m-pesa"
            payment.phone = phone
            await db.commit()
        return {
            "order_id": order.id,
            "order_number": order.order_number,
            "status": order.status,
            "total": float(order.total),
            "checkout_url": f"/account/orders/{order.id}?pending=1&mpesa=1",
            "mode": "m-pesa",
            "reference": ref,
            "phone": phone,
            "message": f"Send KES/ZAR {float(order.total)} to Paybill {settings.MPESA_PAYBILL or 'XXXXXX'} "
                       f"with reference {ref}.",
        }

    # Fallback: manual / mock
    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "total": float(order.total),
        "checkout_url": f"/account/orders/{order.id}?pending=1",
        "mode": "manual",
        "message": "Order created as pending. Complete sandbox payment or await seller reconciliation.",
    }


@router.post("/mock-pay/{order_id}")
async def mock_pay(
    order_id: int,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Sandbox payment simulation available only when STRIPE_SECRET is unset."""
    if settings.STRIPE_SECRET:
        raise HTTPException(status_code=403, detail="Mock payment disabled when live Stripe is configured.")
    res = await db.execute(select(Order).where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if not user or order.customer_id is None or order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    updated = await OrderService.mark_paid(db, order_id, stripe_id=f"mock_cs_{order.order_number}", method="mock")
    return {"ok": True, "order_id": updated.id, "status": updated.status}
