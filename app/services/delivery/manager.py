from app.config import settings
from .base import DeliveryAdapter
from .mock import MockAdapter
from .pep import PepAdapter


class AdapterManager:
    """Factory/registry for delivery adapters (mock, pep)."""

    @staticmethod
    def resolve(name: str | None = None) -> DeliveryAdapter:
        key = (name or settings.DELIVERY_ADAPTER or "mock").lower().strip()
        if key == "mock":
            return MockAdapter()
        if key == "pep":
            return PepAdapter(
                base_url=settings.PEP_API_BASE_URL,
                api_key=settings.PEP_API_KEY,
            )
        raise ValueError(f"Unknown delivery adapter: {key}")

    @staticmethod
    def available() -> list[dict]:
        return [
            {
                "key": "mock",
                "label": "PEP PAXI (Mock Sandbox)",
                "ready": True,
                "description": "Simulated nationwide PEP PAXI parcel lifecycle for testing and manual handoff.",
            },
            {
                "key": "pep",
                "label": "PEP PAXI Live API",
                "ready": False,
                "description": "Pluggable live integration (raises NotImplementedError until API credentials are wired).",
            },
        ]
