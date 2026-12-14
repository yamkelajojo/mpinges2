from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import STAFF_ROLES, get_current_user
from app.database import get_db
from app.models.order import Order
from app.models.user import User
from app.schemas import DeliveryOut, DisputeOut, OrderItemOut, OrderOut, PaymentOut
from app.services.delivery import AdapterManager
from app.services.maps import google_maps_url, osm_url
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


def serialize_order(order: Order) -> OrderOut:
    snap = order.shipping_snapshot or {}
    lat = snap.get("lat")
    lng = snap.get("lng")
    formatted = snap.get("formatted")
    delivery_out = None
    if order.delivery:
        adapter = AdapterManager.resolve(order.delivery.adapter) if order.delivery.adapter in ("mock", "pep") else None
        delivery_out = DeliveryOut(
            id=order.delivery.id,
            order_id=order.delivery.order_id,
            adapter=order.delivery.adapter,
            reference=order.delivery.reference,
            status=order.delivery.status,
            status_updates=order.delivery.status_updates,
            label_url=order.delivery.label_url,
            estimated_delivery=order.delivery.estimated_delivery,
            tracking_url=adapter.tracking_url(order.delivery) if adapter else None,
        )
    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        customer_id=order.customer_id,
        customer_name=order.customer.name if order.customer else order.guest_name,
        customer_email=order.customer.email if order.customer else order.guest_email,
        guest_email=order.guest_email,
        guest_name=order.guest_name,
        guest_phone=order.guest_phone,
        shipping_snapshot=snap,
        subtotal=float(order.subtotal),
        shipping=float(order.shipping),
        total=float(order.total),
        currency=order.currency,
        status=order.status,
        delivery_adapter=order.delivery_adapter,
        pep_reference=order.pep_reference,
        notes=order.notes,
        created_at=order.created_at,
        items=[OrderItemOut.model_validate(i) for i in order.items],
        delivery=delivery_out,
        payment=PaymentOut.model_validate(order.payment) if order.payment else None,
        disputes=[DisputeOut.model_validate(d) for d in order.disputes],
        chat_count=len(order.chat_messages) if order.chat_messages is not None else 0,
        google_maps_url=google_maps_url(formatted, lat, lng) if (formatted or lat is not None) else None,
        osm_url=osm_url(lat, lng) if (lat is not None and lng is not None) else None,
    )


def _order_query():
    return (
        select(Order)
        .options(
            selectinload(Order.customer),
            selectinload(Order.items),
            selectinload(Order.delivery),
            selectinload(Order.payment),
            selectinload(Order.disputes),
            selectinload(Order.chat_messages),
        )
        .execution_options(populate_existing=True)
    )


@router.get("", response_model=list[OrderOut])
async def list_orders(
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = _order_query().order_by(Order.created_at.desc(), Order.id.desc())
    if user.role not in STAFF_ROLES:
        stmt = stmt.where(Order.customer_id == user.id)
    if status_filter and status_filter != "all":
        stmt = stmt.where(Order.status == status_filter)
    res = await db.execute(stmt)
    orders = res.scalars().unique().all()
    return [serialize_order(o) for o in orders]


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(_order_query().where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if user.role not in STAFF_ROLES and order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return serialize_order(order)


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(_order_query().where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if user.role not in STAFF_ROLES and order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if order.status not in ("pending", "paid"):
        raise HTTPException(status_code=400, detail="Only pending or paid orders can be cancelled.")
    order.status = "cancelled"
    if order.delivery:
        order.delivery.status = "cancelled"
    await OrderService.restore_stock(db, order)
    await OrderService.notify_order_status(
        db,
        order,
        title=f"Order {order.order_number} cancelled",
        body="Your order has been cancelled. Reach out via order concierge if you need assistance.",
    )
    await db.commit()
    res = await db.execute(_order_query().where(Order.id == order_id))
    return serialize_order(res.scalar_one())


@router.get("/{order_id}/label")
async def get_shipping_label(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(_order_query().where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if user.role not in STAFF_ROLES and order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "order_number": order.order_number,
        "reference": order.delivery.reference if order.delivery else order.pep_reference,
        "adapter": order.delivery.adapter if order.delivery else order.delivery_adapter,
        "recipient": order.shipping_snapshot,
        "sender": "Mpinge's Fashion Boutique, 14 Tyrwhitt Ave, Rosebank, Johannesburg, 2196",
    }
