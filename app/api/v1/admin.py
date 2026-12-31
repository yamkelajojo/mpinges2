import io
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from PIL import Image
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from app.api.deps import OWNER_ROLES, STAFF_ROLES, require_roles
from app.api.v1.orders import _order_query, serialize_order
from app.config import settings
from app.database import get_db
from app.models.address import Address
from app.models.cart import CartItem
from app.models.chat import ChatMessage
from app.models.delivery import Delivery
from app.models.dispute import Dispute
from app.models.notification import Notification
from app.models.order import Order
from app.models.payment import Payment
from app.models.product import Product, ProductVariant
from app.models.setting import StoreSetting
from app.models.user import User
from app.schemas import (
    ColorAnalysisOut,
    ColorMatchOut,
    DeliveryUpdateIn,
    DetectedColorOut,
    FulfillIn,
    OrderOut,
    PaletteColorOut,
    ProductIn,
    ProductOut,
    ProductUpdateIn,
    SettingsUpdateIn,
    StaffCreateIn,
    StaffUpdateIn,
    UploadOut,
    UserOut,
    VariantIn,
    VariantOut,
    VariantUpdateIn,
)
from app.services.color_detection import PaletteColor, analyze_image
from app.services.delivery import AdapterManager
from app.services.encryption import encryption_service
from app.services.order_service import OrderService
from app.services.security import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])

ROOT_DIR = Path(__file__).resolve().parents[3]
UPLOAD_DIR = ROOT_DIR / settings.UPLOADS_DIR


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "piece"


# --- Dashboard (staff; revenue redacted for supervisor) ---
@router.get("/dashboard")
async def admin_dashboard(
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    total_orders = (await db.execute(select(func.count(Order.id)))).scalar() or 0
    pending_orders = (await db.execute(select(func.count(Order.id)).where(Order.status.in_(["pending", "paid"])))).scalar() or 0
    in_transit = (await db.execute(select(func.count(Delivery.id)).where(Delivery.status.in_(["processing", "shipped", "out_for_delivery"])))).scalar() or 0
    open_disputes = (await db.execute(select(func.count(Dispute.id)).where(Dispute.status != "resolved"))).scalar() or 0
    active_products = (await db.execute(select(func.count(Product.id)).where(Product.status == "active"))).scalar() or 0
    low_stock = (await db.execute(select(func.count(ProductVariant.id)).where(ProductVariant.stock <= 3))).scalar() or 0
    total_customers = (await db.execute(select(func.count(User.id)).where(User.role == "customer"))).scalar() or 0
    chat_threads = (await db.execute(select(func.count(func.distinct(ChatMessage.order_id))))).scalar() or 0

    recent_res = await db.execute(_order_query().order_by(Order.created_at.desc()).limit(6))
    recent_orders = [serialize_order(o).model_dump(mode="json") for o in recent_res.scalars().unique().all()]

    status_rows = await db.execute(select(Order.status, func.count(Order.id)).group_by(Order.status))
    orders_by_status = {status: count for status, count in status_rows.all()}
    status_order = ["pending", "paid", "processing", "shipped", "out_for_delivery", "delivered", "cancelled"]
    orders_by_status_chart = [
        {"status": s, "count": orders_by_status.get(s, 0)}
        for s in status_order
        if orders_by_status.get(s, 0) > 0
    ]

    cat_rows = await db.execute(
        select(Product.category, func.count(Product.id))
        .where(Product.status == "active")
        .group_by(Product.category)
        .order_by(func.count(Product.id).desc())
    )
    catalog_by_category = [{"category": c, "count": n} for c, n in cat_rows.all()]

    pal_rows = await db.execute(
        select(
            ProductVariant.color_name,
            ProductVariant.color_hex,
            func.count(ProductVariant.id),
            func.coalesce(func.sum(ProductVariant.stock), 0),
        )
        .group_by(ProductVariant.color_name, ProductVariant.color_hex)
        .order_by(func.count(ProductVariant.id).desc(), ProductVariant.color_name.asc())
    )
    color_palette = [
        {"name": name, "hex": hex_value or "#B87E84", "variants": variants, "stock": int(stock)}
        for name, hex_value, variants, stock in pal_rows.all()
    ][:12]

    low_rows = await db.execute(
        select(ProductVariant, Product.title)
        .join(Product, ProductVariant.product_id == Product.id)
        .where(ProductVariant.stock <= 3, Product.status == "active")
        .order_by(ProductVariant.stock.asc(), ProductVariant.id.asc())
        .limit(6)
    )
    low_stock_items = [
        {
            "variant_id": v.id,
            "title": title,
            "sku": v.sku,
            "size": v.size,
            "color": v.color_name,
            "hex": v.color_hex or "#B87E84",
            "stock": v.stock,
        }
        for v, title in low_rows.all()
    ]

    data: dict = {
        "role": user.role,
        "metrics": {
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "in_transit": in_transit,
            "open_disputes": open_disputes,
            "active_products": active_products,
            "low_stock_variants": low_stock,
            "total_customers": total_customers,
            "active_chat_threads": chat_threads,
        },
        "orders_by_status": orders_by_status_chart,
        "catalog_by_category": catalog_by_category,
        "color_palette": color_palette,
        "low_stock_items": low_stock_items,
        "recent_orders": recent_orders,
    }

    if user.role in OWNER_ROLES:
        gross = (await db.execute(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status.in_(["paid", "partially_refunded"])))).scalar() or 0
        refunded = (await db.execute(select(func.coalesce(func.sum(Payment.refunded_amount), 0)))).scalar() or 0
        data["financials"] = {
            "gross_revenue": round(float(gross), 2),
            "refunded": round(float(refunded), 2),
            "net_revenue": round(float(gross) - float(refunded), 2),
            "currency": "ZAR",
        }

        # Monthly settled revenue for the last 6 months (dialect-independent).
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        months: list[tuple[int, int]] = []
        year, month = now.year, now.month
        for _ in range(6):
            months.append((year, month))
            month -= 1
            if month == 0:
                month = 12
                year -= 1
        months.reverse()

        pay_rows = await db.execute(
            select(Payment.paid_at, Payment.amount, Payment.refunded_amount).where(
                Payment.status.in_(["paid", "partially_refunded", "refunded"])
            )
        )
        bucket = {f"{y:04d}-{m:02d}": 0.0 for y, m in months}
        for paid_at, amount, refunded_amount in pay_rows.all():
            if not paid_at:
                continue
            key = f"{paid_at.year:04d}-{paid_at.month:02d}"
            if key in bucket:
                bucket[key] += float(amount) - float(refunded_amount or 0)
        data["revenue_by_month"] = [
            {"month": f"{y:04d}-{m:02d}", "revenue": round(bucket[f"{y:04d}-{m:02d}"], 2)}
            for y, m in months
        ]
    return data


# --- Orders & Fulfillment (seller | supervisor | developer) ---
@router.get("/orders", response_model=list[OrderOut])
async def admin_list_orders(
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    stmt = _order_query().order_by(Order.created_at.desc(), Order.id.desc())
    if status_filter and status_filter != "all":
        stmt = stmt.where(Order.status == status_filter)
    res = await db.execute(stmt)
    return [serialize_order(o) for o in res.scalars().unique().all()]


@router.post("/{order_id}/deliver", response_model=OrderOut)
@router.post("/orders/{order_id}/fulfill", response_model=OrderOut)
async def fulfill_order(
    order_id: int,
    payload: FulfillIn | None = None,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(_order_query().where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if order.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot fulfill a cancelled order.")
    # An unpaid order must never be handed to a courier or a pickup point.
    if order.status not in {"paid", "processing", "shipped", "out_for_delivery"}:
        raise HTTPException(
            status_code=409,
            detail=f"Only paid orders can be fulfilled; this order is '{order.status}'.",
        )
    if order.delivery:
        raise HTTPException(status_code=400, detail="Delivery shipment already created for this order.")

    # A PEP PAXI pickup is fulfilled locally by the pickup adapter: PEP PAXI is
    # not a carrier integration (there is no PEP API to call), so a pickup order
    # never needs the placeholder adapter.
    adapter_name = (payload.adapter if payload and payload.adapter else order.delivery_adapter) or settings.DELIVERY_ADAPTER
    if adapter_name == "pep":
        raise HTTPException(status_code=501, detail="PEP PAXI integration not yet configured.")
    adapter = AdapterManager.resolve(adapter_name)
    meta = {}
    if payload:
        if payload.reference:
            meta["reference"] = payload.reference
        if payload.note:
            meta["note"] = payload.note

    try:
        delivery = await adapter.create_shipment(order, meta=meta)
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc))

    db.add(delivery)
    order.status = "processing"
    order.delivery_adapter = adapter.name
    order.pep_reference = delivery.reference

    await OrderService.notify_order_status(
        db,
        order,
        title=f"Parcel prepared — {order.order_number}",
        body=f"Your order is now processing with tracking reference {delivery.reference}.",
    )
    await db.commit()
    res = await db.execute(_order_query().where(Order.id == order_id))
    return serialize_order(res.scalar_one())


@router.post("/orders/{order_id}/delivery", response_model=OrderOut)
async def update_delivery(
    order_id: int,
    payload: DeliveryUpdateIn,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(_order_query().where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if not order.delivery:
        raise HTTPException(status_code=400, detail="Order has no active delivery. Fulfill it first.")

    delivery = order.delivery
    if payload.reference:
        delivery.reference = payload.reference.strip()
        order.pep_reference = delivery.reference

    if payload.action == "advance" or (not payload.status and not payload.reference):
        adapter = AdapterManager.resolve(delivery.adapter)
        try:
            await adapter.advance(delivery)
        except NotImplementedError as exc:
            raise HTTPException(status_code=501, detail=str(exc))
    elif payload.status:
        allowed = {"processing", "shipped", "out_for_delivery", "delivered", "cancelled"}
        if payload.status not in allowed:
            raise HTTPException(status_code=422, detail="Invalid delivery status.")
        if delivery.status in ("delivered", "cancelled") and payload.status != delivery.status:
            raise HTTPException(status_code=400, detail="Cannot change a terminal delivery status.")
        if payload.status == "cancelled" and order.status != "cancelled":
            await OrderService.restore_stock(db, order)
        delivery.status = payload.status
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        delivery.status_updates = list(delivery.status_updates or []) + [
            {
                "status": payload.status,
                "at": now.isoformat(),
                "note": payload.note or f"Updated by {user.name}.",
                "location": "PEP PAXI Network",
            }
        ]

    order.status = delivery.status
    await OrderService.notify_order_status(
        db,
        order,
        title=f"Delivery update — {order.order_number}",
        body=f"Your parcel ({delivery.reference}) is now {delivery.status.replace('_', ' ')}.",
    )
    await db.commit()
    res = await db.execute(_order_query().where(Order.id == order_id))
    return serialize_order(res.scalar_one())


@router.post("/orders/{order_id}/paid", response_model=OrderOut)
async def manual_mark_paid(
    order_id: int,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    await OrderService.mark_paid(db, order_id, method="manual")
    res = await db.execute(_order_query().where(Order.id == order_id))
    return serialize_order(res.scalar_one())


@router.get("/deliveries")
async def list_deliveries(
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        _order_query().where(Order.delivery.has()).order_by(Order.updated_at.desc())
    )
    orders = res.scalars().unique().all()
    return {
        "adapters": AdapterManager.available(),
        "active_adapter": settings.DELIVERY_ADAPTER,
        "orders": [serialize_order(o).model_dump(mode="json") for o in orders],
    }


@router.get("/chats")
async def list_chat_threads(
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Order)
        .options(
            selectinload(Order.customer),
            selectinload(Order.chat_messages).selectinload(ChatMessage.sender),
        )
        .order_by(Order.updated_at.desc())
    )
    orders = res.scalars().unique().all()
    threads = []
    for o in orders:
        msgs = o.chat_messages or []
        last = msgs[-1] if msgs else None
        preview = None
        if last:
            try:
                preview = encryption_service.decrypt(last.ciphertext, last.iv)
            except Exception:
                preview = "[Encrypted message]"
        threads.append(
            {
                "order_id": o.id,
                "order_number": o.order_number,
                "status": o.status,
                "customer_name": o.customer.name if o.customer else o.guest_name or "Guest",
                "customer_email": o.customer.email if o.customer else o.guest_email,
                "message_count": len(msgs),
                "last_message": preview,
                "last_sender_role": last.sender_role if last else None,
                "last_at": last.created_at.isoformat() if last else o.created_at.isoformat(),
            }
        )
    threads.sort(key=lambda t: (t["message_count"] > 0, t["last_at"]), reverse=True)
    return threads


# --- Uploads & colour intelligence (seller | developer ONLY) ---
_PIL_FORMATS = {"JPEG": (".jpg", "image/jpeg"), "PNG": (".png", "image/png"), "WEBP": (".webp", "image/webp"), "GIF": (".gif", "image/gif")}


#: Upload bounds. A 12 MP ceiling keeps a single image from dominating memory
#: during the palette and colour analysis; 400px keeps a product photo usable.
MAX_UPLOAD_PIXELS = 12_000_000
MIN_UPLOAD_PIXELS = 400


def _sanitize_image(data: bytes) -> tuple[bytes, str, str]:
    """Re-encode through PIL: validates the image, sniffs the real format and
    strips EXIF/GPS and any embedded payload. Returns (bytes, ext, mime)."""
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format or ""
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            img.seek(0)
            width, height = img.size
            if width * height > MAX_UPLOAD_PIXELS:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        f"Images must be under {MAX_UPLOAD_PIXELS // 1_000_000} megapixels "
                        f"(this one is {width}x{height})."
                    ),
                )
            if width < MIN_UPLOAD_PIXELS or height < MIN_UPLOAD_PIXELS:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Images must be at least {MIN_UPLOAD_PIXELS}px on the short side "
                        f"(this one is {width}x{height})."
                    ),
                )
            if fmt == "GIF":
                out = img.convert("RGBA")
                buf = io.BytesIO()
                out.save(buf, format="GIF")
            elif fmt == "PNG":
                out = img.convert("RGBA") if "A" in img.getbands() else img.convert("RGB")
                buf = io.BytesIO()
                out.save(buf, format="PNG", optimize=True)
            elif fmt == "WEBP":
                out = img.convert("RGB")
                buf = io.BytesIO()
                out.save(buf, format="WEBP", quality=90)
            else:
                out = img.convert("RGB")
                buf = io.BytesIO()
                out.save(buf, format="JPEG", quality=90)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=422, detail="That file is not a valid image.")
    if fmt not in _PIL_FORMATS:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG, WebP or GIF image.")
    ext, mime = _PIL_FORMATS[fmt]
    return buf.getvalue(), ext, mime


async def _read_image_upload(file: UploadFile) -> tuple[bytes, str, str]:
    """Read an upload in bounded chunks.

    `await file.read()` pulls the whole body into memory before the size check,
    so a multi-gigabyte POST is buffered first and rejected afterwards. Reading
    in chunks stops at the limit instead, and never holds more than the limit
    plus one chunk.
    """
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    chunk_size = 256 * 1024
    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise HTTPException(
                status_code=413,
                detail=f"Images must be under {settings.MAX_UPLOAD_MB} MB.",
            )
        chunks.append(chunk)

    data = b"".join(chunks)
    if not data:
        raise HTTPException(status_code=422, detail="The uploaded file is empty.")
    return _sanitize_image(data)


async def _catalog_palette(db: AsyncSession) -> list[PaletteColor]:
    res = await db.execute(
        select(ProductVariant.color_name, ProductVariant.color_hex, func.count(ProductVariant.id))
        .group_by(ProductVariant.color_name, ProductVariant.color_hex)
        .order_by(func.count(ProductVariant.id).desc())
    )
    return [PaletteColor(name=name, hex=hex_value, usage=int(usage)) for name, hex_value, usage in res.all() if hex_value]


@router.post("/uploads", response_model=UploadOut, status_code=201)
async def admin_upload_image(
    file: UploadFile = File(...),
    user: User = Depends(require_roles(*OWNER_ROLES)),
):
    data, ext, mime = await _read_image_upload(file)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{datetime.now(timezone.utc).strftime('%y%m%d')}-{uuid.uuid4().hex[:10]}{ext}"
    (UPLOAD_DIR / filename).write_bytes(data)
    return UploadOut(
        url=f"/uploads/{filename}",
        filename=filename,
        size=len(data),
        content_type=mime,
    )


@router.get("/colors/palette", response_model=list[PaletteColorOut])
async def admin_color_palette(
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(
            ProductVariant.color_name,
            ProductVariant.color_hex,
            func.count(ProductVariant.id),
            func.coalesce(func.sum(ProductVariant.stock), 0),
        )
        .group_by(ProductVariant.color_name, ProductVariant.color_hex)
        .order_by(func.count(ProductVariant.id).desc())
    )
    return [
        PaletteColorOut(name=name, hex=hex_value or "#B87E84", usage=int(usage), stock=int(stock))
        for name, hex_value, usage, stock in res.all()
    ]


@router.post("/colors/analyze", response_model=ColorAnalysisOut)
async def admin_analyze_image(
    file: UploadFile = File(...),
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    data, _, _ = await _read_image_upload(file)
    palette = await _catalog_palette(db)
    try:
        analysis = await run_in_threadpool(analyze_image, data, palette)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not analyse that image: {exc}")

    def _match_out(match) -> ColorMatchOut:
        return ColorMatchOut(
            name=match.name,
            hex=match.hex,
            delta_e=match.delta_e,
            confidence=match.confidence,
            source=match.source,
        )

    suggested = _match_out(analysis.suggested) if analysis.suggested else None
    return ColorAnalysisOut(
        method=analysis.method,
        background_hex=analysis.background_hex,
        is_multicolor=analysis.is_multicolor,
        palette_size=analysis.palette_size,
        suggested=suggested,
        dominant=[
            DetectedColorOut(hex=c.hex, share=c.share, matches=[_match_out(m) for m in c.matches])
            for c in analysis.dominant
        ],
    )


# --- Catalog CRUD (seller | developer ONLY — supervisor blocked) ---
@router.get("/catalog", response_model=list[ProductOut])
async def admin_list_catalog(
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Product).options(selectinload(Product.variants)).order_by(Product.id.desc())
    )
    return [ProductOut.model_validate(p) for p in res.scalars().unique().all()]


async def _unique_slug(db: AsyncSession, base: str) -> str:
    """Return a slug that is free, appending -2, -3, ... until it is.

    Deterministic: the same title yields the same slug on the same database, so
    a retry after a failure lands on the same row instead of creating a second
    product with a random suffix. The previous version used a timestamp modulo
    10000, which is not stable and collides again within the same second.
    """
    candidate = base or "product"
    suffix = 1
    while True:
        res = await db.execute(select(Product.id).where(Product.slug == candidate).limit(1))
        if res.scalar_one_or_none() is None:
            return candidate
        suffix += 1
        candidate = f"{base}-{suffix}"

@router.post("/catalog", response_model=ProductOut, status_code=201)
async def admin_create_product(
    payload: ProductIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    slug = payload.slug or _slugify(payload.title)
    slug = await _unique_slug(db, slug)
    product = Product(
        title=payload.title.strip(),
        slug=slug,
        description=payload.description,
        editorial_note=payload.editorial_note,
        care_instructions=payload.care_instructions,
        category=payload.category,
        subcategory=payload.subcategory,
        base_price=payload.base_price,
        images=payload.images or ["/images/prod-silk-dress.jpg"],
        material=payload.material,
        brand=payload.brand,
        season=payload.season,
        attributes=payload.attributes,
        is_featured=payload.is_featured,
        status=payload.status,
    )
    db.add(product)
    await db.flush()
    for v in payload.variants:
        db.add(
            ProductVariant(
                product_id=product.id,
                sku=v.sku,
                size=v.size,
                color_name=v.color_name,
                color_hex=v.color_hex,
                price=v.price,
                stock=v.stock,
                image=v.image,
            )
        )
    await db.commit()
    res = await db.execute(select(Product).options(selectinload(Product.variants)).where(Product.id == product.id))
    return ProductOut.model_validate(res.scalar_one())


@router.patch("/catalog/{product_id}", response_model=ProductOut)
async def admin_update_product(
    product_id: int,
    payload: ProductUpdateIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Product).options(selectinload(Product.variants)).where(Product.id == product_id))
    product = res.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(product, k, v)
    await db.commit()
    res = await db.execute(select(Product).options(selectinload(Product.variants)).where(Product.id == product_id))
    return ProductOut.model_validate(res.scalar_one())


@router.delete("/catalog/{product_id}")
async def admin_archive_product(
    product_id: int,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    product.status = "archived"
    await db.commit()
    return {"ok": True, "status": "archived"}


@router.post("/catalog/{product_id}/variants", response_model=VariantOut, status_code=201)
async def admin_add_variant(
    product_id: int,
    payload: VariantIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    dup = await db.execute(select(ProductVariant).where(ProductVariant.sku == payload.sku))
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="SKU already exists.")
    variant = ProductVariant(product_id=product_id, **payload.model_dump())
    db.add(variant)
    await db.commit()
    await db.refresh(variant)
    return VariantOut.model_validate(variant)


@router.patch("/catalog/{product_id}/variants/{variant_id}", response_model=VariantOut)
async def admin_update_variant(
    product_id: int,
    variant_id: int,
    payload: VariantUpdateIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
    )
    variant = res.scalar_one_or_none()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(variant, k, v)
    await db.commit()
    await db.refresh(variant)
    return VariantOut.model_validate(variant)


@router.delete("/catalog/{product_id}/variants/{variant_id}")
async def admin_delete_variant(
    product_id: int,
    variant_id: int,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
    )
    variant = res.scalar_one_or_none()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found.")
    # SQLite does not enforce ON DELETE CASCADE, so remove dangling cart lines here.
    await db.execute(delete(CartItem).where(CartItem.product_variant_id == variant.id))
    await db.delete(variant)
    await db.commit()
    return {"ok": True}


# --- Payouts (seller | developer ONLY — supervisor gets 403) ---
#: Indicative processing fees per rail, used to label an *estimate*. These are
#: not reconciled against provider statements; the response says so.
_FEE_RATES = {"stripe": 0.029, "ozow": 0.015}


def _estimated_fee(payment) -> float:
    if payment.status not in ("paid", "partially_refunded"):
        return 0.0
    rate = _FEE_RATES.get(payment.method, 0.029)
    return float(payment.amount) * rate


@router.get("/payouts")
async def admin_payouts(
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Payment).options(selectinload(Payment.order)).order_by(Payment.created_at.desc())
    )
    payments = res.scalars().all()
    gross = sum(float(p.amount) for p in payments if p.status in ("paid", "partially_refunded"))
    refunded = sum(float(p.refunded_amount or 0) for p in payments)
    pending = sum(float(p.amount) for p in payments if p.status == "pending")
    # Per-rail estimates, labelled as estimates. Nothing here moves money:
    # this endpoint reports, it does not pay out.
    fees = round(sum(_estimated_fee(p) for p in payments), 2)
    net = round(gross - refunded - fees, 2)
    return {
        "currency": "ZAR",
        "stripe_connected": bool(settings.STRIPE_SECRET),
        # Explicit so the UI cannot imply a payout was executed.
        "estimate_only": True,
        "payouts_executed": False,
        "summary": {
            "gross": round(gross, 2),
            "refunded": round(refunded, 2),
            "estimated_processing_fees": fees,
            "estimated_net_available": max(net, 0.0),
            "pending_payments": round(pending, 2),
        },
        "transactions": [
            {
                "id": p.id,
                "order_id": p.order_id,
                "order_number": p.order.order_number if p.order else f"#{p.order_id}",
                "stripe_id": p.stripe_id,
                "amount": float(p.amount),
                "refunded_amount": float(p.refunded_amount or 0),
                "status": p.status,
                "method": p.method,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
                "created_at": p.created_at.isoformat(),
            }
            for p in payments
        ],
    }


# --- Settings (seller | developer ONLY — supervisor gets 403) ---
DEFAULT_SETTINGS = {
    "store_name": "Mpinge's Fashion Boutique",
    "tagline": "Quiet luxury, tailored in South Africa.",
    "support_email": "concierge@mpinge.test",
    "support_phone": "+27 11 447 0192",
    "atelier_address": "Main Road, Mthwalume, KwaZulu-Natal, 4185",
    "currency": "ZAR",
    "free_shipping_threshold": "1500",
    "flat_shipping_fee": "95",
    "delivery_adapter": "mock",
    "announcement": "Autumn / Winter '26 — Complimentary PEP PAXI shipping on orders over R1,500",
}


@router.get("/settings")
async def admin_get_settings(
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(StoreSetting))
    stored = {s.key: s.value for s in res.scalars().all()}
    merged = {**DEFAULT_SETTINGS, **stored}
    return {
        "settings": merged,
        "stripe_configured": bool(settings.STRIPE_SECRET),
        "webhook_configured": bool(settings.STRIPE_WEBHOOK_SECRET),
        "adapters": AdapterManager.available(),
    }


@router.patch("/settings")
async def admin_update_settings(
    payload: SettingsUpdateIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    for k, v in payload.settings.items():
        if k not in DEFAULT_SETTINGS:
            continue
        existing = await db.get(StoreSetting, k)
        if existing:
            existing.value = str(v)
        else:
            db.add(StoreSetting(key=k, value=str(v)))
    await db.commit()
    return await admin_get_settings(user=user, db=db)


# --- Staff (seller | developer ONLY — supervisor gets 403) ---
@router.get("/staff", response_model=list[UserOut])
async def admin_list_staff(
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(User).where(User.role.in_(STAFF_ROLES)).order_by(User.id.asc())
    )
    return [UserOut.model_validate(u) for u in res.scalars().all()]


@router.post("/staff", response_model=UserOut, status_code=201)
async def admin_create_staff(
    payload: StaffCreateIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower().strip()
    dup = await db.execute(select(User).where(User.email == email))
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already in use.")
    member = User(
        name=payload.name.strip(),
        email=email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(member)
    await db.commit()
    await db.refresh(member)
    return UserOut.model_validate(member)


@router.patch("/staff/{member_id}", response_model=UserOut)
async def admin_update_staff(
    member_id: int,
    payload: StaffUpdateIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    member = await db.get(User, member_id)
    if not member or member.role not in STAFF_ROLES:
        raise HTTPException(status_code=404, detail="Staff member not found.")
    if payload.name is not None:
        member.name = payload.name.strip()
    if payload.role is not None:
        if member.id == user.id and payload.role != user.role:
            raise HTTPException(status_code=400, detail="You cannot change your own role.")
        member.role = payload.role
    if payload.is_active is not None:
        if member.id == user.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
        member.is_active = payload.is_active
    await db.commit()
    await db.refresh(member)
    return UserOut.model_validate(member)


@router.delete("/staff/{member_id}")
async def admin_delete_staff(
    member_id: int,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    if member_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot remove your own account.")
    member = await db.get(User, member_id)
    if not member or member.role not in STAFF_ROLES:
        raise HTTPException(status_code=404, detail="Staff member not found.")
    # SQLite foreign keys are not enforced by default, so clear rows that
    # reference this account before deleting it. Orders keep their snapshots.
    await db.execute(delete(ChatMessage).where(ChatMessage.sender_id == member.id))
    await db.execute(delete(Notification).where(Notification.user_id == member.id))
    await db.execute(delete(Address).where(Address.user_id == member.id))
    await db.delete(member)
    await db.commit()
    return {"ok": True}
