from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.product import Product, ProductVariant
from app.schemas import ProductListOut, ProductOut

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=ProductListOut)
async def list_products(
    category: str | None = Query(default=None),
    subcategory: str | None = Query(default=None),
    size: str | None = Query(default=None),
    color: str | None = Query(default=None),
    season: str | None = Query(default=None),
    search: str | None = Query(default=None),
    featured: bool | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    sort: str = Query(default="featured"),
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=24, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Product)
        .options(selectinload(Product.variants))
        .where(Product.status == "active")
    )
    if category and category.lower() != "all":
        stmt = stmt.where(Product.category == category.lower())
    if subcategory:
        stmt = stmt.where(Product.subcategory.ilike(subcategory))
    if season:
        stmt = stmt.where(Product.season.ilike(season))
    if featured is not None:
        stmt = stmt.where(Product.is_featured == featured)
    if min_price is not None:
        stmt = stmt.where(Product.base_price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.base_price <= max_price)
    if search:
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Product.title.ilike(q),
                Product.description.ilike(q),
                Product.material.ilike(q),
                Product.subcategory.ilike(q),
                Product.brand.ilike(q),
            )
        )
    if size or color:
        sub = select(ProductVariant.product_id)
        if size:
            sub = sub.where(ProductVariant.size.ilike(size))
        if color:
            sub = sub.where(ProductVariant.color_name.ilike(f"%{color}%"))
        stmt = stmt.where(Product.id.in_(sub))

    if sort == "price_asc":
        stmt = stmt.order_by(Product.base_price.asc(), Product.id.asc())
    elif sort == "price_desc":
        stmt = stmt.order_by(Product.base_price.desc(), Product.id.asc())
    elif sort == "newest":
        stmt = stmt.order_by(Product.created_at.desc(), Product.id.desc())
    elif sort == "rating":
        stmt = stmt.order_by(Product.rating_rate.desc().nullslast(), Product.id.asc())
    else:
        stmt = stmt.order_by(Product.is_featured.desc(), Product.id.asc())

    # Count the same rows before slicing, so the client can render "page 2 of N"
    # without fetching the whole catalog. The filters are reused rather than
    # re-derived, so the total cannot drift from the page.
    count_stmt = select(func.count(func.distinct(Product.id))).select_from(Product)
    if stmt.whereclause is not None:
        count_stmt = count_stmt.where(stmt.whereclause)
    total = (await db.execute(count_stmt)).scalar() or 0

    res = await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    products = res.scalars().unique().all()

    return ProductListOut(
        items=[ProductOut.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, (total + page_size - 1) // page_size),
    )


@router.get("/meta/facets")
async def product_facets(
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    base = select(Product).where(Product.status == "active")
    if search:
        q = f"%{search.strip()}%"
        base = base.where(
            or_(
                Product.title.ilike(q),
                Product.description.ilike(q),
                Product.material.ilike(q),
                Product.subcategory.ilike(q),
                Product.brand.ilike(q),
            )
        )

    # Category counts stay available while browsing one category; the other
    # facets narrow to the selected category so sizes never bleed across
    # departments (e.g. kids sizes under Women).
    cat_res = await db.execute(base)
    category_products = cat_res.scalars().all()
    categories: dict[str, int] = {}
    for p in category_products:
        categories[p.category] = categories.get(p.category, 0) + 1

    stmt = base.options(selectinload(Product.variants))
    if category and category.lower() != "all":
        stmt = stmt.where(Product.category == category.lower())
    res = await db.execute(stmt)
    products = res.scalars().unique().all()
    sizes: set[str] = set()
    colors: dict[str, str | None] = {}
    seasons: set[str] = set()
    for p in products:
        if p.season:
            seasons.add(p.season)
        for v in p.variants:
            sizes.add(v.size)
            colors[v.color_name] = v.color_hex
    size_order = ["XS", "S", "M", "L", "XL", "XXL", "2-3Y", "4-5Y", "6-7Y", "8-9Y", "OS"]
    sorted_sizes = sorted(sizes, key=lambda s: size_order.index(s) if s in size_order else 99)
    return {
        "categories": [{"name": k, "count": v} for k, v in sorted(categories.items())],
        "sizes": sorted_sizes,
        "colors": [{"name": k, "hex": v} for k, v in sorted(colors.items())],
        "seasons": sorted(seasons),
    }


@router.get("/{slug}", response_model=ProductOut)
async def get_product(slug: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(Product).options(selectinload(Product.variants)).where(Product.slug == slug)
    )
    product = res.scalar_one_or_none()
    if not product or product.status != "active":
        raise HTTPException(status_code=404, detail="Product not found.")
    return ProductOut.model_validate(product)
