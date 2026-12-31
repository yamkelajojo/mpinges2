"""Ozow (instant EFT) payment provider boundary.

The application needs exactly two things from Ozow:

1. ``create_checkout`` — start a payment and get a URL the buyer is sent to.
2. ``verify_return``   — decide whether a return/notification from Ozow is
   genuine, *before* any order state is touched.

Everything else (signed request building, hash verification, polling) belongs
inside an implementation, never in the routers.

Two implementations ship today:

``SimulatedOzowProvider``
    Active only when Ozow credentials are absent *and* the environment is a
    sandbox (see :attr:`app.config.Settings.is_sandbox`). It creates a pending
    payment and hands back an in-app URL that mimics the hosted bank redirect,
    so the prototype can be exercised end to end. It is unreachable outside a
    sandbox: :func:`resolve_ozow_provider` fails closed there.

``LiveOzowProvider``
    The single plug-in point for going live. Both methods raise
    ``NotImplementedError`` carrying the exact env vars and the two API
    operations to implement. Set ``OZOW_MERCHANT_ID`` and ``OZOW_API_KEY`` and
    :func:`resolve_ozow_provider` selects it; nothing else changes.

See ``docs/ozow-go-live.md`` for the deploy-time runbook.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from app.config import settings

#: Guidance surfaced by the live stub. Kept in one place so the message an
#: operator sees is exactly the message documented in docs/ozow-go-live.md.
LIVE_OZOW_GUIDANCE = (
    "Live Ozow is not implemented yet. This is the single plug-in point: "
    "implement `LiveOzowProvider.create_checkout` and "
    "`LiveOzowProvider.verify_return` against Ozow's published API "
    "(signed payment creation; hash-verified notify/return), set "
    "OZOW_MERCHANT_ID, OZOW_API_KEY and OZOW_NOTIFY_URL, then redeploy. "
    "See docs/ozow-go-live.md."
)


class OzowUnavailable(RuntimeError):
    """Raised when Ozow checkout is requested but cannot be served at all."""


@dataclass(frozen=True)
class OzowCheckout:
    """Result of starting an Ozow payment."""

    reference: str
    checkout_url: str
    mode: str  # "ozow" (live) or "ozow_simulated"
    message: str = ""


@dataclass(frozen=True)
class OzowVerification:
    """Result of checking a return/notification from Ozow."""

    verified: bool
    reference: str
    amount: Decimal | None = None
    message: str = ""


class OzowProvider(ABC):
    """The boundary between the application and Ozow."""

    name: str

    @abstractmethod
    async def create_checkout(
        self,
        *,
        reference: str,
        amount: Decimal,
        return_url: str,
    ) -> OzowCheckout:
        """Start a payment and return where the buyer should be sent."""

    @abstractmethod
    async def verify_return(self, payload: dict) -> OzowVerification:
        """Decide whether a return/notification is genuine.

        Implementations must verify cryptographically (signature/hash) before
        reporting ``verified=True``. Callers must not mutate order state until
        this returns verified.
        """


class SimulatedOzowProvider(OzowProvider):
    """Prototype implementation of the Ozow hosted-payment flow.

    No money moves. The buyer is sent to an in-app page that mimics the bank
    redirect and can complete or cancel; the return path then marks the order
    paid through the normal order-status flow.
    """

    name = "ozow_simulated"

    async def create_checkout(
        self,
        *,
        reference: str,
        amount: Decimal,
        return_url: str,
    ) -> OzowCheckout:
        return OzowCheckout(
            reference=reference,
            # The web app renders this as a route; the mobile app opens it
            # externally, exactly like a real hosted checkout URL.
            checkout_url=f"/checkout/ozow/{reference}",
            mode="ozow_simulated",
            message=(
                "Simulated Ozow payment. No money moves; the order is marked "
                "paid when you complete the sandbox redirect."
            ),
        )

    async def verify_return(self, payload: dict) -> OzowVerification:
        reference = str(payload.get("reference") or "").strip()
        if not reference:
            return OzowVerification(
                verified=False,
                reference=reference,
                message="Simulated Ozow return is missing a reference.",
            )
        status = str(payload.get("status") or "").strip().lower()
        if status not in ("success", "paid", "complete", "completed"):
            return OzowVerification(
                verified=False,
                reference=reference,
                message=f"Simulated Ozow return status {status!r} is not a success.",
            )
        return OzowVerification(
            verified=True,
            reference=reference,
            message="Simulated Ozow return accepted (sandbox only).",
        )


class LiveOzowProvider(OzowProvider):
    """Placeholder for the real Ozow integration.

    Selecting this provider (by setting ``OZOW_MERCHANT_ID`` and
    ``OZOW_API_KEY``) makes Ozow checkout fail loudly rather than silently
    falling back to the simulation — which would be indistinguishable from
    taking a real payment and not settling it.
    """

    name = "ozow"

    async def create_checkout(
        self,
        *,
        reference: str,
        amount: Decimal,
        return_url: str,
    ) -> OzowCheckout:
        raise NotImplementedError(LIVE_OZOW_GUIDANCE)

    async def verify_return(self, payload: dict) -> OzowVerification:
        raise NotImplementedError(LIVE_OZOW_GUIDANCE)


def resolve_ozow_provider() -> OzowProvider:
    """Pick the Ozow implementation for the current configuration.

    Order of precedence:

    1. Ozow credentials present  -> the live provider (a stub until the
       integration is written; it raises rather than pretending).
    2. No credentials, sandbox   -> the simulation.
    3. No credentials, anything else -> fail closed.
    """
    if settings.ozow_configured:
        return LiveOzowProvider()
    if settings.is_sandbox:
        return SimulatedOzowProvider()
    raise OzowUnavailable(
        "Ozow checkout is not available in this environment: OZOW_MERCHANT_ID "
        "and OZOW_API_KEY are unset and the simulation only runs in a sandbox. "
        "See docs/ozow-go-live.md."
    )
