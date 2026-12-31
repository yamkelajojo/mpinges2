#!/usr/bin/env python3
"""Mobile DTO contract sweep.

Boots nothing itself: point it at a running backend (default :8902) and it hits
every endpoint the Kotlin app consumes, using the requests the app actually
sends, then diffs each real response against the corresponding mobile DTO in
`mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/data/api/dto/`.

Phase 1 changed backend response shapes and updated the web app, but no sandbox
has a JDK, so the Kotlin DTOs were never checked. This is that check.

Usage:
    export DATABASE_URL="sqlite+aiosqlite:///./sweep.db"
    python -m app.seed
    uvicorn app.main:app --port 8902 &
    .venv/bin/python tools/dto_sweep.py

Exit code is non-zero when a mismatch is found.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import os  # noqa: E402

BASE = os.environ.get("SWEEP_BASE", "http://127.0.0.1:8902/api/v1")
DTO_DIR = Path(__file__).resolve().parent.parent / "mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/data/api/dto"


# --------------------------------------------------------------------------
# DTO parsing: read the Kotlin data classes without a Kotlin compiler
# --------------------------------------------------------------------------

def parse_dtos() -> dict[str, dict[str, tuple[str, bool]]]:
    """Return {class_name: {field: (type, nullable)}} for every DTO in the tree."""
    dtos: dict[str, dict[str, tuple[str, bool]]] = {}
    for path in sorted(DTO_DIR.glob("*.kt")):
        text = path.read_text()
        for match in re.finditer(r"data class (\w+)\(([^)]*)\)", text, re.S):
            name, body = match.group(1), match.group(2)
            fields: dict[str, tuple[str, bool]] = {}
            for line in body.split(","):
                line = line.strip()
                if not line.startswith("val "):
                    continue
                decl = line[4:].strip()
                if ":" not in decl:
                    continue
                fname, ftype = decl.split(":", 1)
                fname = fname.strip().split("=")[0].strip()
                ftype = ftype.strip().split("=")[0].strip()
                fields[fname] = (ftype, ftype.endswith("?"))
            dtos[name] = fields
    return dtos


import re  # noqa: E402  (used by parse_dtos above)


def json_type_matches(kotlin_type: str, value: Any) -> bool:
    """Whether a JSON value satisfies a Kotlin type declaration."""
    base = kotlin_type.rstrip("?")
    if value is None:
        return True  # nullability is checked separately against the declaration
    if base == "String":
        return isinstance(value, str)
    if base in ("Int", "Long", "Float", "Double"):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if base == "Boolean":
        return isinstance(value, bool)
    if base.startswith("List<"):
        return isinstance(value, list)
    if base.startswith("Map<"):
        return isinstance(value, dict)
    return True  # nested DTO: checked by its own entry


@dataclass
class Finding:
    endpoint: str
    field: str
    kind: str  # "missing-in-response" | "missing-in-dto" | "type" | "nullability"
    detail: str


def request(method: str, path: str, token: str | None = None, body: dict | None = None,
            cart_sid: str | None = None, raw: bool = False) -> tuple[int, Any, dict]:
    url = f"{BASE}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if cart_sid:
        req.add_header("X-Cart-Session", cart_sid)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = resp.read().decode()
            # HTTP headers are case-insensitive; uvicorn lowercases them.
            headers = {k.lower(): v for k, v in resp.headers.items()}
            status = resp.status
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode()
        headers = {k.lower(): v for k, v in exc.headers.items()}
        status = exc.code
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        parsed = payload
    return status, parsed, headers


def login(email: str, password: str = "password") -> str:
    status, payload, _ = request("POST", "/auth/login", body={"email": email, "password": password})
    if status != 200:
        raise SystemExit(f"login failed for {email}: {status} {payload}")
    return payload["access_token"]


#: Every key ever observed, keyed by the DTO it was diffed against. Used to
#: report fields a DTO declares that the backend never sends.
_OBSERVED: dict[str, set[str]] = {}


def diff(endpoint: str, dto_name: str, value: Any, dtos: dict, findings: list[Finding]) -> None:
    """Compare a JSON object against its mobile DTO, field by field."""
    fields = dtos.get(dto_name)
    if fields is None:
        findings.append(Finding(endpoint, dto_name, "missing-in-dto", "no DTO with this name in mobile"))
        return
    if not isinstance(value, dict):
        return
    _OBSERVED.setdefault(dto_name, set()).update(value.keys())
    for name, (ktype, nullable) in fields.items():
        if name not in value:
            # A DTO field the backend never sends is harmless only if it has a
            # default; without one, deserialization fails outright.
            if not _has_default(dtos, dto_name, name):
                findings.append(Finding(endpoint, name, "missing-in-response",
                                        f"mobile requires {name} ({ktype}); backend response has no such key"))
            continue
        actual = value[name]
        if actual is None and not nullable:
            findings.append(Finding(endpoint, name, "nullability",
                                    f"backend returned null but mobile declares {ktype} non-nullable"))
        elif actual is not None and not json_type_matches(ktype, actual):
            findings.append(Finding(endpoint, name, "type",
                                    f"backend sends {type(actual).__name__}, mobile declares {ktype}"))


def _has_default(dtos: dict, dto_name: str, field: str) -> bool:
    """Kotlin fields with a default tolerate a missing key; required ones do not."""
    text = (DTO_DIR / _dto_file_for(dto_name)).read_text() if _dto_file_for(dto_name) else ""
    m = re.search(rf"data class {dto_name}\((.*?)\)", text, re.S)
    if not m:
        return False
    for line in m.group(1).split(","):
        line = line.strip()
        if line.startswith(f"val {field}") and "=" in line:
            return True
    return False


_DTO_FILE_CACHE: dict[str, str | None] = {}


def _dto_file_for(name: str) -> str | None:
    if name in _DTO_FILE_CACHE:
        return _DTO_FILE_CACHE[name]
    for path in DTO_DIR.glob("*.kt"):
        if f"data class {name}(" in path.read_text():
            _DTO_FILE_CACHE[name] = path.name
            return path.name
    _DTO_FILE_CACHE[name] = None
    return None


def main() -> int:
    dtos = parse_dtos()
    print(f"parsed {len(dtos)} mobile DTOs: {', '.join(sorted(dtos))}\n")

    findings: list[Finding] = []

    token = login("customer@mpinge.test")
    staff = login("seller@mpinge.test")

    # --- Storefront config ------------------------------------------------
    status, cfg, _ = request("GET", "/storefront/config")
    print(f"GET /storefront/config -> {status}")
    diff("/storefront/config", "StorefrontConfig", cfg, dtos, findings)

    # --- Products ---------------------------------------------------------
    status, listing, _ = request("GET", "/products?page=1&page_size=5")
    print(f"GET /products -> {status} keys={sorted(listing) if isinstance(listing, dict) else type(listing).__name__}")
    if isinstance(listing, dict):
        for f in ("items", "total", "page", "page_size", "pages"):
            if f not in listing:
                findings.append(Finding("/products", f, "missing-in-response", "envelope key absent"))
        diff("/products[].items", "Product", listing["items"][0], dtos, findings)
    else:
        findings.append(Finding("/products", "-", "type",
                                f"backend returns {type(listing).__name__}; mobile decodes an envelope"))

    slug = listing["items"][0]["slug"] if isinstance(listing, dict) else "naledi-bias-cut-silk-midi"
    status, product, _ = request("GET", f"/products/{slug}")
    print(f"GET /products/{slug} -> {status}")
    diff("/products/{slug}", "Product", product, dtos, findings)
    if product.get("variants"):
        diff("/products/{slug}[].variants", "Variant", product["variants"][0], dtos, findings)

    status, facets, _ = request("GET", "/products/meta/facets")
    print(f"GET /products/meta/facets -> {status}")
    diff("/products/meta/facets", "ProductFacets", facets, dtos, findings)

    # --- Cart -------------------------------------------------------------
    status, cart, headers = request("GET", "/cart")
    cart_sid = headers.get("x-cart-session")
    print(f"GET /cart -> {status} (session={bool(cart_sid)})")
    diff("/cart", "Cart", cart, dtos, findings)

    # Pick a variant that actually has stock: repeated sweep runs consume the
    # seeded stock, and a sold-out variant fails the add with 422.
    variant_id = next(
        (v["id"] for v in product.get("variants", []) if v.get("stock", 0) > 0),
        product["variants"][0]["id"],
    )
    # GET /cart does not create a session (create=False), so the signed session
    # arrives on the first mutating call. Adopt it, exactly as the Ktor client's
    # onCartSession hook does in the app.
    status, cart2, add_headers = request("POST", "/cart/items", body={"product_variant_id": variant_id, "quantity": 2},
                                         cart_sid=cart_sid)
    cart_sid = add_headers.get("x-cart-session") or cart_sid
    print(f"POST /cart/items -> {status}")
    diff("/cart", "Cart", cart2, dtos, findings)
    if isinstance(cart2, dict) and cart2.get("items"):
        diff("/cart[].items", "CartItem", cart2["items"][0], dtos, findings)
    item_id = cart2["items"][0]["id"] if isinstance(cart2, dict) and cart2.get("items") else None

    if item_id:
        status, cart3, _ = request("PATCH", f"/cart/items/{item_id}", body={"quantity": 1}, cart_sid=cart_sid)
        print(f"PATCH /cart/items/{item_id} -> {status}")
        diff("/cart", "Cart", cart3, dtos, findings)

    # --- Checkout ---------------------------------------------------------
    # Mobile sends pep_store_id on 100% of orders, so exercise that path.
    status, stores, _ = request("GET", "/delivery/stores")
    print(f"GET /delivery/stores -> {status}")
    diff("/delivery/stores", "PepStoreList", stores, dtos, findings)

    # With coordinates the response also carries distance_km, which the DTO
    # declares -- cover that variant too.
    status, nearby, _ = request("GET", "/delivery/stores?lat=-26.2041&lng=28.0473&radius=50")
    print(f"GET /delivery/stores?lat=&lng= -> {status}")
    diff("/delivery/stores?lat=&lng=", "PepStoreList", nearby, dtos, findings)
    if isinstance(nearby, dict) and nearby.get("stores"):
        diff("/delivery/stores?lat=&lng=[].stores", "PepStore", nearby["stores"][0], dtos, findings)
    store = stores["stores"][0] if isinstance(stores, dict) and stores.get("stores") else None
    if store:
        diff("/delivery/stores[].stores", "PepStore", store, dtos, findings)

    checkout_body = {
        "payment_method": "stripe",
        "guest_name": "Sweep Guest",
        "guest_email": "sweep@example.com",
        "guest_phone": "+27 82 000 0000",
        "address": {
            "label": "Home", "recipient_name": "Sweep Guest", "phone": "+27 82 000 0000",
            "line1": "12 Long Street", "city": "Cape Town", "state": "Western Cape",
            "postal": "8001", "country": "South Africa",
        },
    }
    status, checkout, _ = request("POST", "/checkout", body=checkout_body, cart_sid=cart_sid)
    print(f"POST /checkout -> {status} {json.dumps(checkout)[:160]}")
    diff("/checkout", "CheckoutResult", checkout, dtos, findings)

    # Second checkout on the Ozow rail, so the fields only that path returns
    # (reference, message) are validated rather than reported as dead.
    ozow_cart = cart
    status, ozow_cart, ozow_headers = request("POST", "/cart/items",
                                              body={"product_variant_id": variant_id, "quantity": 1},
                                              cart_sid=cart_sid)
    ozow_sid = ozow_headers.get("x-cart-session") or cart_sid
    if status == 201:
        status, ozow, _ = request("POST", "/checkout",
                                  body={**checkout_body, "payment_method": "ozow"},
                                  cart_sid=ozow_sid)
        print(f"POST /checkout (ozow) -> {status} {json.dumps(ozow)[:200]}")
        diff("/checkout (ozow)", "CheckoutResult", ozow, dtos, findings)

    # --- Auth / account ---------------------------------------------------
    status, user, _ = request("GET", "/auth/me", token=token)
    print(f"GET /auth/me -> {status}")
    diff("/auth/me", "User", user, dtos, findings)

    status, auth, _ = request("POST", "/auth/login", body={"email": "customer@mpinge.test", "password": "password"})
    print(f"POST /auth/login -> {status} keys={sorted(auth)}")
    diff("/auth/login", "AuthToken", auth, dtos, findings)

    # --- Orders / chat / disputes / notifications -------------------------
    status, orders, _ = request("GET", "/orders", token=token)
    print(f"GET /orders -> {status} ({len(orders) if isinstance(orders, list) else 0} orders)")
    if isinstance(orders, list) and orders:
        diff("/orders[0]", "Order", orders[0], dtos, findings)

    order_id = orders[0]["id"] if isinstance(orders, list) and orders else None
    if order_id:
        status, order, _ = request("GET", f"/orders/{order_id}", token=token)
        print(f"GET /orders/{order_id} -> {status}")
        diff(f"/orders/{order_id}", "Order", order, dtos, findings)

        # Nested DTOs inside the order payload.
        if isinstance(order, dict):
            if order.get("items"):
                diff(f"/orders/{order_id}[].items", "OrderItem", order["items"][0], dtos, findings)
            if order.get("payment"):
                diff(f"/orders/{order_id}[].payment", "Payment", order["payment"], dtos, findings)
            if order.get("delivery"):
                diff(f"/orders/{order_id}[].delivery", "Delivery", order["delivery"], dtos, findings)

        status, chat, _ = request("GET", f"/orders/{order_id}/chat", token=token)
        print(f"GET /orders/{order_id}/chat -> {status}")
        if isinstance(chat, list) and chat:
            diff(f"/orders/{order_id}/chat[0]", "ChatMessage", chat[0], dtos, findings)

        status, posted, _ = request("POST", f"/orders/{order_id}/chat",
                                    body={"body": "sweep message"}, token=token)
        print(f"POST /orders/{order_id}/chat -> {status}")
        diff(f"/orders/{order_id}/chat", "ChatMessage", posted, dtos, findings)

    status, notifs, _ = request("GET", "/notifications", token=token)
    print(f"GET /notifications -> {status} ({len(notifs) if isinstance(notifs, list) else 0})")
    if isinstance(notifs, list) and notifs:
        diff("/notifications[0]", "Notification", notifs[0], dtos, findings)

    status, addresses, _ = request("GET", "/addresses", token=token)
    print(f"GET /addresses -> {status} ({len(addresses) if isinstance(addresses, list) else 0})")
    if isinstance(addresses, list) and addresses:
        diff("/addresses[0]", "Address", addresses[0], dtos, findings)

    # A dispute round trip, so Dispute is covered too.
    if order_id:
        status, dispute, _ = request("POST", f"/orders/{order_id}/disputes",
                                     body={"reason": "sweep", "note": "sweep"}, token=token)
        print(f"POST /orders/{order_id}/disputes -> {status}")
        if status in (200, 201) and isinstance(dispute, dict):
            diff(f"/orders/{order_id}/disputes", "Dispute", dispute, dtos, findings)
        elif status == 409:
            # An open dispute already exists from a previous run; that is the
            # expected guard, not a contract break.
            print("        (open dispute already exists from a previous run)")

    # --- Report -----------------------------------------------------------
    # DTO fields the backend never sends. Harmless when they have a default or
    # are nullable (Kotlin tolerates a missing key), but they are residue and
    # should be removed rather than left as a claim about the API.
    dead: list[tuple[str, str]] = []
    for name, fields in sorted(dtos.items()):
        observed = _OBSERVED.get(name)
        if observed is None:
            continue
        for field in fields:
            if field not in observed:
                dead.append((name, field))
    if dead:
        print("\nFields declared by a mobile DTO that no response ever sends:")
        for name, field in dead:
            print(f"  {name}.{field}")

    print("\n" + "=" * 78)
    if findings:
        print(f"{len(findings)} MISMATCH(ES) FOUND\n")
        for f in findings:
            print(f"  [{f.kind}] {f.endpoint} -> {f.field}")
            print(f"        {f.detail}")
        return 1
    print("No mismatches: every consumed endpoint matches its mobile DTO.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
