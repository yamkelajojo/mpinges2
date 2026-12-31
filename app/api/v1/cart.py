from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_optional_user, get_or_create_session_id, read_session_id
from app.database import get_db
from app.models.cart import Cart, CartItem
from app.models.product import ProductVariant
from app.models.user import User
from app.schemas import CartItemAddIn, CartItemOut, CartItemUpdateIn, CartOut
from app.services.order_service import OrderService

router = APIRouter(prefix="/cart", tags=["cart"])


async def resolve_cart(
    db: AsyncSession,
    user: User | None,
    session_id: str | None,
    create: bool = False,
) -> Cart | None:
    cart: Cart | None = None
    if user:
        res = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.variant).selectinload(ProductVariant.product))
            .execution_options(populate_existing=True)
            .where(Cart.user_id == user.id)
            .order_by(Cart.id)
            .limit(1)
        )
        cart = res.scalar_one_or_none()
    elif session_id:
        res = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.variant).selectinload(ProductVariant.product))
            .execution_options(populate_existing=True)
            .where(Cart.session_id == session_id, Cart.user_id.is_(None))
            .order_by(Cart.id)
            .limit(1)
        )
        cart = res.scalar_one_or_none()

    if not cart and create:
        cart = Cart(user_id=user.id if user else None, session_id=None if user else session_id)
        db.add(cart)
        try:
            await db.commit()
        except IntegrityError:
            # Two requests raced to create the cart for this session. Adopt the
            # one that committed rather than failing the request.
            await db.rollback()
            return await resolve_cart(db, user, session_id, create=False)
        res = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.variant).selectinload(ProductVariant.product))
            .where(Cart.id == cart.id)
        )
        cart = res.scalar_one()
    return cart


async def serialize_cart(cart: Cart | None, db: AsyncSession) -> CartOut:
    threshold, fee = await OrderService.get_shipping_config(db)
    if not cart:
        return CartOut(free_shipping_threshold=float(threshold))
    items_out: list[CartItemOut] = []
    subtotal = Decimal("0.00")
    count = 0
    for ci in cart.items:
        v = ci.variant
        if not v or not v.product:
            continue
        unit = Decimal(str(v.price)).quantize(Decimal("0.01"))
        line = (unit * ci.quantity).quantize(Decimal("0.01"))
        subtotal += line
        count += ci.quantity
        img = v.image or ((v.product.images or [None])[0] if v.product.images else None)
        items_out.append(
            CartItemOut(
                id=ci.id,
                product_variant_id=v.id,
                product_id=v.product.id,
                product_title=v.product.title,
                product_slug=v.product.slug,
                sku=v.sku,
                size=v.size,
                color_name=v.color_name,
                color_hex=v.color_hex,
                image=img,
                unit_price=float(unit),
                quantity=ci.quantity,
                line_total=float(line),
                stock=v.stock,
            )
        )
    shipping = OrderService.calculate_shipping(subtotal, threshold=threshold, fee=fee)
    total = (subtotal + shipping).quantize(Decimal("0.01"))
    return CartOut(
        id=cart.id,
        items=items_out,
        item_count=count,
        subtotal=float(subtotal),
        shipping=float(shipping),
        total=float(total),
        free_shipping_threshold=float(threshold),
        currency="ZAR",
    )


@router.get("", response_model=CartOut)
async def get_cart(
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    sid = read_session_id(request)
    cart = await resolve_cart(db, user, sid, create=False)
    return await serialize_cart(cart, db)


@router.post("/items", response_model=CartOut, status_code=201)
async def add_cart_item(
    payload: CartItemAddIn,
    request: Request,
    response: Response,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    vres = await db.execute(
        select(ProductVariant).options(selectinload(ProductVariant.product)).where(ProductVariant.id == payload.product_variant_id)
    )
    variant = vres.scalar_one_or_none()
    if not variant or not variant.product or variant.product.status != "active":
        raise HTTPException(status_code=404, detail="Product variant not found.")
    if variant.stock <= 0:
        raise HTTPException(status_code=422, detail="This variant is currently out of stock.")

    sid = None if user else get_or_create_session_id(request, response)
    cart = await resolve_cart(db, user, sid, create=True)
    assert cart is not None

    existing = next((i for i in cart.items if i.product_variant_id == variant.id), None)
    new_qty = (existing.quantity if existing else 0) + payload.quantity
    if new_qty > variant.stock:
        raise HTTPException(status_code=422, detail=f"Only {variant.stock} available in stock.")

    if existing:
        existing.quantity = new_qty
    else:
        db.add(CartItem(cart_id=cart.id, product_variant_id=variant.id, quantity=payload.quantity))

    try:
        await db.commit()
    except IntegrityError:
        # A concurrent request added the same variant between the check above
        # and this insert (two tabs, a double tap). The unique constraint is the
        # authority: merge into the row that won instead of returning a 500.
        await db.rollback()
        await db.refresh(variant)
        cart = await resolve_cart(db, user, sid, create=False)
        existing = next((i for i in cart.items if i.product_variant_id == variant.id), None)
        if existing is None:
            raise HTTPException(status_code=409, detail="Could not update your bag; please retry.")
        merged = existing.quantity + payload.quantity
        if merged > variant.stock:
            raise HTTPException(status_code=422, detail=f"Only {variant.stock} available in stock.")
        existing.quantity = merged
        await db.commit()

    cart = await resolve_cart(db, user, sid, create=False)
    return await serialize_cart(cart, db)


@router.patch("/items/{item_id}", response_model=CartOut)
async def update_cart_item(
    item_id: int,
    payload: CartItemUpdateIn,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    sid = read_session_id(request)
    cart = await resolve_cart(db, user, sid, create=False)
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found.")
    item = next((i for i in cart.items if i.id == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found.")
    if item.variant and payload.quantity > item.variant.stock:
        raise HTTPException(status_code=422, detail=f"Only {item.variant.stock} available in stock.")
    item.quantity = payload.quantity
    await db.commit()
    cart = await resolve_cart(db, user, sid, create=False)
    return await serialize_cart(cart, db)


@router.delete("/items/{item_id}", response_model=CartOut)
async def remove_cart_item(
    item_id: int,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    sid = read_session_id(request)
    cart = await resolve_cart(db, user, sid, create=False)
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found.")
    item = next((i for i in cart.items if i.id == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found.")
    await db.delete(item)
    await db.commit()
    cart = await resolve_cart(db, user, sid, create=False)
    return await serialize_cart(cart, db)


@router.delete("", response_model=CartOut)
async def clear_cart(
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    sid = read_session_id(request)
    cart = await resolve_cart(db, user, sid, create=False)
    if cart:
        for ci in list(cart.items):
            await db.delete(ci)
        await db.commit()
    return await serialize_cart(None, db)
