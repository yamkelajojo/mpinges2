from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.delivery import Delivery
from app.models.order import Order
from .base import DeliveryAdapter


class MockAdapter(DeliveryAdapter):
    name = "mock"
    STATUSES = ["processing", "shipped", "out_for_delivery", "delivered"]
    TERMINAL_STATUSES = {"delivered", "cancelled"}

    async def create_shipment(self, order: Order, meta: dict | None = None) -> Delivery:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        ref = (meta or {}).get("reference") or f"PAXI-{uuid4().hex[:8].upper()}"
        note = (meta or {}).get("note") or "Parcel prepared at Mpinge's Atelier, awaiting courier collection."
        return Delivery(
            order_id=order.id,
            adapter="mock",
            reference=ref,
            status="processing",
            status_updates=[
                {
                    "status": "processing",
                    "at": now.isoformat(),
                    "note": note,
                    "location": "Mpinge's Atelier, Mthwalume, KwaZulu-Natal",
                }
            ],
            label_url=f"/api/v1/orders/{order.id}/label",
            estimated_delivery=now + timedelta(days=4),
        )

    async def advance(self, delivery: Delivery) -> Delivery:
        if delivery.status in self.TERMINAL_STATUSES:
            return delivery
        try:
            idx = self.STATUSES.index(delivery.status)
        except ValueError:
            idx = 0
        next_status = self.STATUSES[min(idx + 1, len(self.STATUSES) - 1)]
        if next_status == delivery.status:
            return delivery
        notes = {
            "shipped": ("Parcel handed to PEP PAXI hub and scanned in transit.", "PEP PAXI Regional Hub, Gauteng"),
            "out_for_delivery": ("Arrived at destination depot and ready for final handover.", "Local PEP PAXI Point"),
            "delivered": ("Parcel signed for and collected. Thank you for wearing Mpinge's.", "Destination"),
        }
        note, location = notes.get(next_status, (f"Status updated to {next_status}.", "In Transit"))
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        delivery.status = next_status
        delivery.status_updates = list(delivery.status_updates or []) + [
            {
                "status": next_status,
                "at": now.isoformat(),
                "note": note,
                "location": location,
            }
        ]
        return delivery

    def tracking_url(self, delivery: Delivery | None) -> str | None:
        return f"/account/orders/{delivery.order_id}" if delivery else None
