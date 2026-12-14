from app.models.delivery import Delivery
from app.models.order import Order
from .base import DeliveryAdapter


class PepAdapter(DeliveryAdapter):
    """PEP PAXI delivery adapter placeholder.

    The interface matches `DeliveryAdapter` so swapping from `mock` to `pep`
    is purely a configuration change once PEP PAXI API credentials are issued.
    """
    name = "pep"

    def __init__(self, base_url: str = "", api_key: str = ""):
        self.base_url = base_url
        self.api_key = api_key

    async def create_shipment(self, order: Order, meta: dict | None = None) -> Delivery:
        raise NotImplementedError(
            "PEP PAXI live API adapter is not yet enabled. Configure PEP_API_BASE_URL / PEP_API_KEY "
            "or set DELIVERY_ADAPTER=mock for sandbox fulfillment."
        )

    async def advance(self, delivery: Delivery) -> Delivery:
        raise NotImplementedError("PEP PAXI live status polling is not yet implemented.")

    def tracking_url(self, delivery: Delivery | None) -> str | None:
        if not delivery:
            return None
        return f"https://www.paxi.co.za/track?ref={delivery.reference}"
