from abc import ABC, abstractmethod
from app.models.delivery import Delivery
from app.models.order import Order


class DeliveryAdapter(ABC):
    name: str = "base"

    @abstractmethod
    async def create_shipment(self, order: Order, meta: dict | None = None) -> Delivery:
        ...

    @abstractmethod
    async def advance(self, delivery: Delivery) -> Delivery:
        ...

    @abstractmethod
    def tracking_url(self, delivery: Delivery | None) -> str | None:
        ...
