"""Transactional email for order confirmations and password resets.

Two drivers, chosen by environment:

* ``console`` (default in local/test) writes the message to the log, so the
  prototype can be exercised end to end with no mail infrastructure.
* ``smtp`` uses the standard library ``smtplib`` with the settings below. There
  is deliberately no third-party mail dependency.

The public entry points are ``send_order_confirmation`` and
``send_password_reset``; callers never talk to a driver directly. Failures are
logged and swallowed by the notification paths — a mail outage must not fail a
checkout — and raised by the explicit ``send`` helper used by the tests.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr
from typing import Protocol

from app.config import settings

logger = logging.getLogger(__name__)

#: Where password-reset links point.
RESET_TOKEN_TTL_MINUTES = 30


@dataclass(frozen=True)
class EmailMessageContent:
    """A rendered email, ready to hand to a driver."""

    to_address: str
    to_name: str | None
    subject: str
    text_body: str
    html_body: str | None = None


class EmailDriver(Protocol):
    def send(self, message: EmailMessageContent) -> None: ...


class ConsoleEmailDriver:
    """Writes the message to the log instead of sending it."""

    def send(self, message: EmailMessageContent) -> None:
        recipient = f"{message.to_name} <{message.to_address}>" if message.to_name else message.to_address
        logger.info("[email:console] to=%s subject=%s\n%s", recipient, message.subject, message.text_body)
        if settings.APP_ENV in ("local", "test"):
            print(f"[email:console] to={recipient} subject={message.subject}\n{message.text_body}")


class SmtpEmailDriver:
    """Standard-library SMTP. No dependency beyond the runtime."""

    def __init__(self) -> None:
        if not settings.SMTP_HOST:
            raise ValueError(
                "SMTP_HOST must be set when the smtp email driver is used. "
                "Set EMAIL_DRIVER=console to log mail instead."
            )
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.username = settings.SMTP_USERNAME or None
        self.password = settings.SMTP_PASSWORD or None
        self.use_tls = settings.SMTP_TLS
        self.from_address = settings.SMTP_FROM_ADDRESS
        self.from_name = settings.SMTP_FROM_NAME

    def send(self, message: EmailMessageContent) -> None:
        email = EmailMessage()
        email["From"] = formataddr((self.from_name, self.from_address))
        email["To"] = formataddr((message.to_name, message.to_address)) if message.to_name else message.to_address
        email["Subject"] = message.subject
        email.set_content(message.text_body)
        if message.html_body:
            email.add_alternative(message.html_body, subtype="html")

        context = ssl.create_default_context()
        with smtplib.SMTP(self.host, self.port, timeout=20) as server:
            if self.use_tls:
                server.starttls(context=context)
            if self.username:
                server.login(self.username, self.password or "")
            server.send_message(email)


def resolve_driver() -> EmailDriver:
    driver = settings.EMAIL_DRIVER.lower()
    if driver == "smtp":
        return SmtpEmailDriver()
    if driver == "console":
        return ConsoleEmailDriver()
    raise ValueError(f"EMAIL_DRIVER must be 'console' or 'smtp', got {settings.EMAIL_DRIVER!r}.")


def send(message: EmailMessageContent) -> bool:
    """Send through the configured driver. Returns False on failure."""
    try:
        resolve_driver().send(message)
        return True
    except Exception:
        # A mail outage must not take down an order, but it must be visible.
        logger.exception("Failed to send email to %s", message.to_address)
        return False


# --- Message builders ------------------------------------------------------


def order_confirmation_email(
    *, to_address: str, to_name: str | None, order_number: str, total: float,
    currency: str, item_count: int, guest: bool = False,
) -> EmailMessageContent:
    subject = f"Order {order_number} confirmed"
    text = (
        f"Hello {to_name or 'there'},\n\n"
        f"Thank you for shopping at Mpinge's Fashion Boutique.\n\n"
        f"Order: {order_number}\n"
        f"Items: {item_count}\n"
        f"Total: {currency} {total:,.2f}\n\n"
        "We will email you again when your order ships.\n\n"
        "— Mpinge's Fashion Boutique\n"
    )
    if guest:
        text += (
            "\nYou can track this order with the reference above and the email "
            "address you checked out with, at /account/orders/lookup.\n"
        )
    return EmailMessageContent(
        to_address=to_address,
        to_name=to_name,
        subject=subject,
        text_body=text,
    )


def password_reset_email(*, to_address: str, to_name: str | None, reset_url: str) -> EmailMessageContent:
    subject = "Reset your Mpinge password"
    text = (
        f"Hello {to_name or 'there'},\n\n"
        "We received a request to reset the password for your account.\n\n"
        f"Reset your password: {reset_url}\n\n"
        f"This link expires in {RESET_TOKEN_TTL_MINUTES} minutes. If you did not "
        "ask for this, you can ignore this email; your password has not changed.\n\n"
        "— Mpinge's Fashion Boutique\n"
    )
    return EmailMessageContent(
        to_address=to_address,
        to_name=to_name,
        subject=subject,
        text_body=text,
    )


def send_order_confirmation(**kwargs) -> bool:
    return send(order_confirmation_email(**kwargs))


def send_password_reset(**kwargs) -> bool:
    return send(password_reset_email(**kwargs))
