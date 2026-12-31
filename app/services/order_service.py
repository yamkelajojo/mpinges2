import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models.address import Address
from app.models.cart import Cart, CartItem
from app.models.notification import Notification
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.product import ProductVariant
from app.models.setting import StoreSetting
from app.models.user import User
from app.services.geocoder import geocode_address



async def _send_order_confirmation(db: AsyncSession, order: Order) -> None:
    """Email the order confirmation once payment clears.

    Best-effort by design: the order is already paid at this point, and a mail
    outage must never turn that into a failed checkout. The email service
    swallows and logs its own failures.
    """
    from app.models.user import User
    from app.services.email import send_order_confirmation

    recipient_email = order.guest_email
    recipient_name = order.guest_name
    if order.customer_id:
        user = await db.get(User, order.customer_id)
        if user is not None:
            recipient_email = user.email
            recipient_name = user.name
    if not recipient_email:
        return

    await asyncio.to_thread(
        send_order_confirmation,
        to_address=recipient_email,
        to_name=recipient_name,
        order_number=order.order_number,
        total=float(order.total),
        currency=order.currency,
        item_count=len(order.items or []),
        guest=order.customer_id is None,
    )


class OrderService:
    @staticmethod
    async def get_shipping_config(db: AsyncSession) -> tuple[Decimal, Decimal]:
        """Read shipping rules from the storefront settings, with env fallbacks."""
        threshold_setting = await db.get(StoreSetting, "free_shipping_threshold")
        fee_setting = await db.get(StoreSetting, "flat_shipping_fee")
        try:
            threshold = Decimal(str(threshold_setting.value if threshold_setting else settings.FREE_SHIPPING_THRESHOLD))
        except Exception:
            threshold = Decimal(str(settings.FREE_SHIPPING_THRESHOLD))
        try:
            fee = Decimal(str(fee_setting.value if fee_setting else settings.FLAT_SHIPPING_FEE))
        except Exception:
            fee = Decimal(str(settings.FLAT_SHIPPING_FEE))
        return threshold, fee

    @staticmethod
    def calculate_shipping(
        subtotal: Decimal,
        *,
        threshold: Decimal | None = None,
        fee: Decimal | None = None,
    ) -> Decimal:
        if subtotal <= 0:
            return Decimal("0.00")
        free_threshold = threshold if threshold is not None else Decimal(str(settings.FREE_SHIPPING_THRESHOLD))
        flat_fee = fee if fee is not None else Decimal(str(settings.FLAT_SHIPPING_FEE))
        if subtotal >= free_threshold:
            return Decimal("0.00")
        return flat_fee.quantize(Decimal("0.01"))

    @staticmethod
    async def notify_order_status(
        db: AsyncSession,
        order: Order,
        title: str,
        body: str,
        notif_type: str = "order_status",
    ) -> Notification | None:
        if not order.customer_id:
            return None
        notif = Notification(
            user_id=order.customer_id,
            type=notif_type,
            title=title,
            body=body,
            data={"order_id": order.id, "order_number": order.order_number, "status": order.status},
        )
        db.add(notif)
        return notif

    @staticmethod
    async def create_order_from_cart(
        db: AsyncSession,
        cart: Cart | None,
        user: User | None,
        *,
        address_id: int | None = None,
        new_address: dict | None = None,
        guest_email: str | None = None,
        guest_name: str | None = None,
        guest_phone: str | None = None,
        notes: str | None = None,
        delivery_adapter: str | None = None,
        pep_store_id: str | None = None,
        pep_store_name: str | None = None,
        pep_store_address: str | None = None,
        pep_store_lat: float | None = None,
        pep_store_lng: float | None = None,
        payment_method: str | None = None,
    ) -> Order:
        if not cart or not cart.items:
            raise HTTPException(status_code=422, detail="Your shopping bag is empty.")

        # Resolve shipping address (needed as the order's address anchor).
        # PEP PAXI store delivery uses the store as the drop point instead of
        # a home address.
        address: Address | None = None
        if pep_store_id:
            address = Address(
                user_id=user.id if user else None,
                label="PEP PAXI Point",
                recipient_name=pep_store_name or (user.name if user else guest_name),
                phone=user.phone if user else guest_phone,
                line1=pep_store_address or "",
                line2=None,
                city="",
                state=None,
                postal="",
                country="South Africa",
                lat=pep_store_lat,
                lng=pep_store_lng,
            )
            db.add(address)
            await db.flush()
        elif address_id:
            res = await db.execute(select(Address).where(Address.id == address_id))
            address = res.scalar_one_or_none()
            if not address:
                raise HTTPException(status_code=404, detail="Shipping address not found.")
            # A saved address may only be used by the account that owns it.
            # Guest addresses (user_id NULL) are never reusable by id.
            if not user or address.user_id != user.id:
                raise HTTPException(status_code=403, detail="Address does not belong to you.")
        elif new_address:
            pin_lat, pin_lng = new_address.get("lat"), new_address.get("lng")
            if pin_lat is not None and pin_lng is not None:
                lat, lng = pin_lat, pin_lng
            else:
                lat, lng = geocode_address(
                    city=new_address.get("city"),
                    state=new_address.get("state"),
                    line1=new_address.get("line1"),
                )
            address = Address(
                user_id=user.id if user else None,
                label=new_address.get("label") or "Delivery",
                recipient_name=new_address.get("recipient_name") or (user.name if user else guest_name),
                phone=new_address.get("phone") or (user.phone if user else guest_phone),
                line1=new_address["line1"],
                line2=new_address.get("line2"),
                city=new_address["city"],
                state=new_address.get("state"),
                postal=new_address["postal"],
                country=new_address.get("country") or "South Africa",
                lat=lat,
                lng=lng,
            )
            db.add(address)
            await db.flush()
        else:
            raise HTTPException(status_code=422, detail="Please provide a delivery address.")

        if not user and not guest_email:
            raise HTTPException(status_code=422, detail="Guest checkout requires an email address.")

        # Validate stock & compute totals
        subtotal = Decimal("0.00")
        prepared_items: list[tuple[ProductVariant, int, Decimal, Decimal]] = []

        for item in cart.items:
            vres = await db.execute(
                select(ProductVariant)
                .options(selectinload(ProductVariant.product))
                .where(ProductVariant.id == item.product_variant_id)
                .with_for_update()
            )
            variant = vres.scalar_one_or_none()
            if not variant or not variant.product or variant.product.status != "active":
                raise HTTPException(status_code=422, detail="One or more items are no longer available.")
            if variant.stock < item.quantity:
                raise HTTPException(
                    status_code=422,
                    detail=f"Insufficient stock for {variant.product.title} ({variant.size} / {variant.color_name}). Only {variant.stock} left.",
                )
            unit_price = Decimal(str(variant.price)).quantize(Decimal("0.01"))
            line_total = (unit_price * item.quantity).quantize(Decimal("0.01"))
            subtotal += line_total
            prepared_items.append((variant, item.quantity, unit_price, line_total))

        shipping_threshold, shipping_fee = await OrderService.get_shipping_config(db)
        shipping = OrderService.calculate_shipping(
            subtotal, threshold=shipping_threshold, fee=shipping_fee
        )
        total = (subtotal + shipping).quantize(Decimal("0.01"))

        order_number = f"MP-{datetime.now(timezone.utc).strftime('%y%m')}-{uuid4().hex[:6].upper()}"
        adapter_setting = await db.get(StoreSetting, "delivery_adapter")
        adapter_name = (
            delivery_adapter
            or (adapter_setting.value if adapter_setting else None)
            or settings.DELIVERY_ADAPTER
            or "mock"
        ).lower()

        order = Order(
            order_number=order_number,
            customer_id=user.id if user else None,
            address_id=address.id,
            shipping_snapshot={
                "recipient_name": address.recipient_name or (user.name if user else guest_name),
                "phone": address.phone or (user.phone if user else guest_phone),
                "line1": address.line1,
                "line2": address.line2,
                "city": address.city,
                "state": address.state,
                "postal": address.postal,
                "country": address.country,
                "lat": address.lat,
                "lng": address.lng,
                "formatted": address.formatted(),
                "pep_store_id": pep_store_id,
                "pep_store_name": pep_store_name,
                "pep_store_address": pep_store_address,
                "pep_store_lat": pep_store_lat,
                "pep_store_lng": pep_store_lng,
                "delivery_type": "pep_store" if pep_store_id else "address",
                "payment_method": payment_method,
            },
            guest_email=guest_email if not user else None,
            guest_name=guest_name if not user else None,
            guest_phone=guest_phone if not user else None,
            subtotal=float(subtotal),
            shipping=float(shipping),
            total=float(total),
            currency="ZAR",
            status="pending",
            # A pickup order is fulfilled by the local pickup adapter. It is not
            # forced to the placeholder "pep" adapter, and the mobile app sends
            # pep_store_id on 100% of its orders, so this must be a real adapter.
            delivery_adapter=adapter_name,
            notes=notes,
        )
        db.add(order)
        await db.flush()

        for variant, qty, unit_price, line_total in prepared_items:
            variant.stock -= qty
            img = variant.image or ((variant.product.images or [None])[0] if variant.product.images else None)
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_variant_id=variant.id,
                    title_snapshot=variant.product.title,
                    sku_snapshot=variant.sku,
                    size_snapshot=variant.size,
                    color_snapshot=variant.color_name,
                    image_snapshot=img,
                    quantity=qty,
                    unit_price=float(unit_price),
                    line_total=float(line_total),
                )
            )

        payment = Payment(
            order_id=order.id,
            amount=float(total),
            currency="ZAR",
            status="pending",
            method=payment_method or ("stripe" if settings.STRIPE_SECRET else "manual"),
        )
        db.add(payment)

        # Clear cart items
        for ci in list(cart.items):
            await db.delete(ci)

        await OrderService.notify_order_status(
            db,
            order,
            title=f"Order {order.order_number} received",
            body=f"Your boutique order of R{float(total):,.2f} has been created and is awaiting payment.",
            notif_type="order_status",
        )

        await db.commit()
        await db.refresh(order)
        return order

    @staticmethod
    async def restore_stock(db: AsyncSession, order: Order) -> None:
        """Return reserved quantity to inventory when an order is cancelled."""
        for item in order.items:
            if not item.product_variant_id:
                continue
            variant = await db.get(ProductVariant, item.product_variant_id)
            if variant:
                variant.stock += item.quantity

    @staticmethod
    async def mark_paid(
        db: AsyncSession,
        order_id: int,
        *,
        stripe_id: str | None = None,
        method: str | None = None,
    ) -> Order:
        res = await db.execute(
            select(Order)
            .options(selectinload(Order.payment))
            # Eager-load items: the order-confirmation email counts them, and
            # a lazy load inside an async path raises MissingGreenlet.
            .options(selectinload(Order.items))
            .where(Order.id == order_id)
        )
        order = res.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found.")
        if order.status == "cancelled":
            raise HTTPException(status_code=400, detail="Cannot mark a cancelled order as paid.")
        payment_already_paid = bool(order.payment and order.payment.status == "paid")
        if order.status == "paid" and payment_already_paid:
            # Stripe and manual reconciliation can both fire for the same order.
            # Keep the endpoint idempotent instead of duplicating notifications.
            return order
        if order.status == "pending":
            order.status = "paid"
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if order.payment:
            # A refunded payment must not be flipped back to paid by a late webhook.
            if order.payment.status not in ("refunded", "partially_refunded"):
                order.payment.status = "paid"
            order.payment.paid_at = order.payment.paid_at or now
            if stripe_id:
                order.payment.stripe_id = stripe_id
            if method:
                order.payment.method = method
        else:
            db.add(
                Payment(
                    order_id=order.id,
                    stripe_id=stripe_id,
                    amount=float(order.total),
                    currency=order.currency,
                    status="paid",
                    method=method or "stripe",
                    paid_at=now,
                )
            )
        if not payment_already_paid:
            await OrderService.notify_order_status(
                db,
                order,
                title=f"Payment confirmed — {order.order_number}",
                body="Your payment was received. Our atelier is preparing your parcel for PEP PAXI dispatch.",
                notif_type="payment",
            )
            await _send_order_confirmation(db, order)
        await db.commit()
        await db.refresh(order)
        return order
