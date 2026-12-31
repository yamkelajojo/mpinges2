"""P3.2: how the chat WebSocket authenticates.

Three transports are in play and they must not be conflated:

* the HttpOnly cookie — what a browser sends automatically;
* an ``Authorization: Bearer`` header — what a native app with no cookie jar
  sends;
* a ``?token=`` query string — accepted by neither, because a token in a URL
  lands in proxy access logs, browser history and Referer headers.

The WebSocket handler touches the database before it accepts a socket, so the
session is replaced with one that resolves to known objects. That keeps the test
about the authentication contract rather than about fixtures, and it means the
session never crosses event loops.
"""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from app.main import app
from app.services.security import create_access_token

WS_PATH = "/api/v1/ws/orders/{order_id}/chat"
ORDER_ID = 4242


class _FakeResult:
    """What a `select()` execution returns: one row, or none."""

    def __init__(self, row):
        self._row = row

    def scalar_one_or_none(self):
        return self._row


class _FakeSession:
    """Stands in for AsyncSessionLocal: resolves the ids the handler asks for.

    The handler looks the user up with `select(User).where(...)` inside
    `_load_user` and the order up with `db.get`, so both entry points are
    covered. Nothing is written, so nothing else is needed.
    """

    def __init__(self, user=None, order=None):
        self.user = _USER if user is None else user
        self.order = _ORDER if order is None else order

    async def __aenter__(self) -> "_FakeSession":
        return self

    async def __aexit__(self, *exc_info) -> bool:
        return False

    async def get(self, model, ident):
        return self.user if model.__name__ == "User" else self.order

    async def execute(self, statement, *args, **kwargs):
        # The only select the handler runs is the user lookup.
        return _FakeResult(self.user)


def _user():
    from app.models.user import User

    return User(id=1, name="Sweep Customer", email="sweep@example.com",
                role="customer", is_active=True, token_version=0)


def _order():
    from app.models.order import Order

    return Order(id=ORDER_ID, order_number="MP-SWEEP-0001", customer_id=1, status="paid")


_USER = _user()
_ORDER = _order()


@pytest.fixture
def fake_session(monkeypatch):
    """Route the handler's AsyncSessionLocal at the fake, not a database."""
    session = _FakeSession()
    monkeypatch.setattr("app.api.v1.chat.AsyncSessionLocal", lambda: session)
    return session


def _client() -> TestClient:
    # Not used as a context manager: that would run the app lifespan and touch
    # a real database. The socket handlers do not need it.
    #
    # A fresh client per test matters: TestClient carries cookies, so a client
    # that had authenticated once would keep the session in later tests and
    # make the rejection cases pass for the wrong reason.
    return TestClient(app)


def _token() -> str:
    return create_access_token(_USER.id, _USER.role, token_version=_USER.token_version)


def test_bearer_header_is_accepted_without_a_cookie(fake_session):
    """The native-app path: no cookie jar, so the token rides in a header."""
    client = _client()
    with client.websocket_connect(
        WS_PATH.format(order_id=ORDER_ID),
        headers={"Authorization": f"Bearer {_token()}"},
    ) as ws:
        # The socket was accepted: sending a message must not raise.
        ws.send_text("ping")


def test_cookie_is_still_accepted(fake_session):
    """The browser path is unchanged by the header addition."""
    client = _client()
    client.cookies.set("mpinges_token", _token())
    with client.websocket_connect(WS_PATH.format(order_id=ORDER_ID)) as ws:
        ws.send_text("ping")


def _expect_close_code(connect, expected: int):
    """Assert a socket is refused with a specific application close code.

    The handler runs *after* the HTTP upgrade has already completed, so the
    WebSocket handshake always succeeds and the refusal arrives as a close
    frame. That is how a real client observes it too: it connects, then learns
    it was rejected. Reading once therefore raises WebSocketDisconnect carrying
    the code as an attribute.

    The read has to happen *inside* the session context manager: on exit the
    session is closed and the disconnect surfaces as an exit-time exception,
    which would defeat the assertion.
    """
    with pytest.raises(Exception) as excinfo:
        with connect():
            pass
    assert getattr(excinfo.value, "code", None) == expected, (
        f"expected close code {expected}, got {getattr(excinfo.value, 'code', None)}"
    )


def test_no_credentials_is_closed_with_4401():
    client = _client()
    _expect_close_code(
        lambda: client.websocket_connect(WS_PATH.format(order_id=ORDER_ID)), 4401
    )


def test_query_string_token_is_rejected():
    """The old mobile pattern must not work: ?token= is the leak phase 1 removed."""
    client = _client()
    _expect_close_code(
        lambda: client.websocket_connect(
            f"{WS_PATH.format(order_id=ORDER_ID)}?token={_token()}"
        ),
        4401,
    )


def test_stale_token_version_is_rejected(fake_session):
    """A token minted before a password change must not open a socket."""
    stale = create_access_token(_USER.id, _USER.role, token_version=_USER.token_version + 1)
    client = _client()
    _expect_close_code(
        lambda: client.websocket_connect(
            WS_PATH.format(order_id=ORDER_ID),
            headers={"Authorization": f"Bearer {stale}"},
        ),
        4403,
    )


def test_malformed_bearer_header_is_rejected():
    client = _client()
    _expect_close_code(
        lambda: client.websocket_connect(
            WS_PATH.format(order_id=ORDER_ID),
            headers={"Authorization": "Basic dXNlcjpwYXNz"},
        ),
        4401,
    )
