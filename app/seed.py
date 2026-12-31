"""Idempotent seed script for Mpinge's Fashion Boutique.

Creates the 4 role-scoped demo accounts (password: `password`),
14 curated luxury fashion pieces with size × color variants,
addresses, sample orders, deliveries, encrypted chat messages,
a sample dispute, notifications, and store settings.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, Base, engine
from app.models import (
    Address,
    ChatMessage,
    Delivery,
    Dispute,
    Notification,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductVariant,
    StoreSetting,
    User,
)
from app.services.encryption import encryption_service
from app.services.security import hash_password


CATALOG = [
    {
        "title": "Naledi Bias-Cut Silk Midi",
        "slug": "naledi-bias-cut-silk-midi",
        "category": "women",
        "subcategory": "Dresses",
        "base_price": 2450.00,
        "images": ["/images/prod-silk-dress.jpg", "/images/hero-campaign.jpg"],
        "material": "100% 22-momme mulberry silk satin",
        "brand": "Mpinge's Atelier",
        "season": "AW26",
        "rating_rate": 4.9,
        "rating_count": 38,
        "is_featured": True,
        "description": "Cut on the true bias to skim the silhouette effortlessly, the Naledi Midi features a softly draped cowl neckline, delicate rouleau straps, and a whisper-quiet side slit. Finished with French seams in our Rosebank studio.",
        "editorial_note": "Inspired by late-afternoon Highveld light against dusty-rose limestone walls.",
        "care_instructions": "Dry clean only. Steam gently on low from the reverse side. Store on a padded hanger.",
        "variants": [
            ("MP-NAL-DR-XS", "XS", "Dusty Rose", "#B87E84", 2450.00, 6),
            ("MP-NAL-DR-S", "S", "Dusty Rose", "#B87E84", 2450.00, 9),
            ("MP-NAL-DR-M", "M", "Dusty Rose", "#B87E84", 2450.00, 7),
            ("MP-NAL-DR-L", "L", "Dusty Rose", "#B87E84", 2450.00, 4),
            ("MP-NAL-DR-XL", "XL", "Dusty Rose", "#B87E84", 2450.00, 0),
            ("MP-NAL-PL-S", "S", "Deep Plum", "#5D253E", 2450.00, 5),
            ("MP-NAL-PL-M", "M", "Deep Plum", "#5D253E", 2450.00, 3),
        ],
    },
    {
        "title": "Zola Tailored Velvet Blazer",
        "slug": "zola-tailored-velvet-blazer",
        "category": "women",
        "subcategory": "Tailoring",
        "base_price": 3290.00,
        "images": ["/images/prod-velvet-blazer.jpg", "/images/atelier-mood.jpg"],
        "material": "Italian cotton-silk velvet, cupro lining",
        "brand": "Mpinge's Atelier",
        "season": "AW26",
        "rating_rate": 4.95,
        "rating_count": 24,
        "is_featured": True,
        "description": "Sharp architectural shoulders meet a softly nipped double-breasted waist. Tailored in luminous plum-rose velvet with horn buttons and tonal satin-bound interior pockets.",
        "editorial_note": "Our signature evening-to-boardroom piece, cut to command a room without raising its voice.",
        "care_instructions": "Specialist dry clean. Brush pile lightly with a soft garment brush after wear.",
        "variants": [
            ("MP-ZOL-PL-XS", "XS", "Plum Rose", "#6B2746", 3290.00, 3),
            ("MP-ZOL-PL-S", "S", "Plum Rose", "#6B2746", 3290.00, 8),
            ("MP-ZOL-PL-M", "M", "Plum Rose", "#6B2746", 3290.00, 6),
            ("MP-ZOL-PL-L", "L", "Plum Rose", "#6B2746", 3290.00, 5),
            ("MP-ZOL-OB-M", "M", "Obsidian", "#1F151A", 3290.00, 4),
            ("MP-ZOL-OB-L", "L", "Obsidian", "#1F151A", 3290.00, 0),
        ],
    },
    {
        "title": "Amara Draped Silk Gown",
        "slug": "amara-draped-silk-gown",
        "category": "women",
        "subcategory": "Evening",
        "base_price": 4850.00,
        "images": ["/images/hero-campaign.jpg", "/images/prod-silk-dress.jpg"],
        "material": "100% heavy silk charmeuse",
        "brand": "Mpinge's Couture",
        "season": "AW26",
        "rating_rate": 5.0,
        "rating_count": 16,
        "is_featured": True,
        "description": "Our campaign centerpiece. An asymmetric one-shoulder column gown with hand-pleated waist gathers and a cascading floor-length drape that moves like liquid stone.",
        "editorial_note": "Photographed inside the sunlit arches of our Autumn/Winter '26 campaign.",
        "care_instructions": "Specialist couture dry clean only. Delivered in a breathable cotton garment bag.",
        "variants": [
            ("MP-AMA-MR-XS", "XS", "Mauve Rose", "#A86C76", 4850.00, 2),
            ("MP-AMA-MR-S", "S", "Mauve Rose", "#A86C76", 4850.00, 4),
            ("MP-AMA-MR-M", "M", "Mauve Rose", "#A86C76", 4850.00, 3),
            ("MP-AMA-MR-L", "L", "Mauve Rose", "#A86C76", 4850.00, 2),
        ],
    },
    {
        "title": "Lindiwe Ivory Linen Resort Set",
        "slug": "lindiwe-ivory-linen-resort-set",
        "category": "women",
        "subcategory": "Sets",
        "base_price": 1890.00,
        "images": ["/images/prod-linen-set.jpg"],
        "material": "100% European stonewashed flax linen",
        "brand": "Mpinge's Atelier",
        "season": "Resort",
        "rating_rate": 4.8,
        "rating_count": 42,
        "is_featured": True,
        "description": "A relaxed two-piece pairing an oversized mother-of-pearl button shirt with fluid high-waisted wide-leg trousers. Pre-washed for lived-in softness from the very first wear.",
        "editorial_note": "Made for coastal mornings in Camps Bay and unhurried Sunday lunches in Stellenbosch.",
        "care_instructions": "Gentle cold machine wash or hand wash. Line dry in shade; warm iron while damp.",
        "variants": [
            ("MP-LIN-IV-XS", "XS", "Warm Ivory", "#F0E9DF", 1890.00, 7),
            ("MP-LIN-IV-S", "S", "Warm Ivory", "#F0E9DF", 1890.00, 10),
            ("MP-LIN-IV-M", "M", "Warm Ivory", "#F0E9DF", 1890.00, 12),
            ("MP-LIN-IV-L", "L", "Warm Ivory", "#F0E9DF", 1890.00, 6),
            ("MP-LIN-IV-XL", "XL", "Warm Ivory", "#F0E9DF", 1890.00, 4),
            ("MP-LIN-BL-M", "M", "Blush Clay", "#D9B6B9", 1890.00, 5),
        ],
    },
    {
        "title": "Kaya Sculpted Crepe Gown",
        "slug": "kaya-sculpted-crepe-gown",
        "category": "women",
        "subcategory": "Evening",
        "base_price": 3950.00,
        "images": ["/images/prod-evening-gown.jpg"],
        "material": "Double-faced matte triacetate crepe",
        "brand": "Mpinge's Couture",
        "season": "AW26",
        "rating_rate": 4.9,
        "rating_count": 19,
        "is_featured": True,
        "description": "An off-the-shoulder nocturnal silhouette sculpted with concealed internal boning and a fluid sweeping train. Minimalist restraint designed for candlelit evenings.",
        "editorial_note": "Pair with brushed gold sculpture earrings and nothing else.",
        "care_instructions": "Dry clean only. Cool steam from inside.",
        "variants": [
            ("MP-KAY-OB-XS", "XS", "Obsidian", "#1C1418", 3950.00, 3),
            ("MP-KAY-OB-S", "S", "Obsidian", "#1C1418", 3950.00, 5),
            ("MP-KAY-OB-M", "M", "Obsidian", "#1C1418", 3950.00, 4),
            ("MP-KAY-OB-L", "L", "Obsidian", "#1C1418", 3950.00, 0),
        ],
    },
    {
        "title": "Thandi Cashmere Wrap Cardigan",
        "slug": "thandi-cashmere-wrap-cardigan",
        "category": "women",
        "subcategory": "Knitwear",
        "base_price": 2150.00,
        "images": ["/images/prod-knit-cardigan.jpg"],
        "material": "70% Grade-A cashmere, 30% merino wool",
        "brand": "Mpinge's Atelier",
        "season": "AW26",
        "rating_rate": 4.85,
        "rating_count": 31,
        "is_featured": True,
        "description": "Feather-light yet deeply insulating, the Thandi wrap cardigan is knitted in a fine vertical rib with elongated cuffs and a self-tie waist belt in muted blush mauve.",
        "editorial_note": "The quiet embrace of a winter morning in the Karoo.",
        "care_instructions": "Hand wash cold with wool detergent. Reshape and dry flat on a towel.",
        "variants": [
            ("MP-THA-BM-S", "S", "Blush Mauve", "#C998A3", 2150.00, 8),
            ("MP-THA-BM-M", "M", "Blush Mauve", "#C998A3", 2150.00, 9),
            ("MP-THA-BM-L", "L", "Blush Mauve", "#C998A3", 2150.00, 5),
            ("MP-THA-OA-S", "S", "Oatmeal", "#DDD1C4", 2150.00, 6),
            ("MP-THA-OA-M", "M", "Oatmeal", "#DDD1C4", 2150.00, 4),
        ],
    },
    {
        "title": "Karoo Belted Wool Trench",
        "slug": "karoo-belted-wool-trench",
        "category": "women",
        "subcategory": "Outerwear",
        "base_price": 3450.00,
        "images": ["/images/prod-trench.jpg"],
        "material": "80% virgin wool, 20% recycled cashmere",
        "brand": "Mpinge's Atelier",
        "season": "AW26",
        "rating_rate": 4.75,
        "rating_count": 22,
        "is_featured": False,
        "description": "A timeless storm-flap trench reimagined in brushed warm-sand wool. Generous lapels, deep welt pockets, and a long self-fabric belt for effortless layering.",
        "editorial_note": "Tailored for crisp Johannesburg dusk walks.",
        "care_instructions": "Dry clean only.",
        "variants": [
            ("MP-KAR-SD-S", "S", "Warm Sand", "#CBB79F", 3450.00, 5),
            ("MP-KAR-SD-M", "M", "Warm Sand", "#CBB79F", 3450.00, 6),
            ("MP-KAR-SD-L", "L", "Warm Sand", "#CBB79F", 3450.00, 3),
            ("MP-KAR-SD-XL", "XL", "Warm Sand", "#CBB79F", 3450.00, 2),
        ],
    },
    {
        "title": "Sipho Double-Breasted Overcoat",
        "slug": "sipho-double-breasted-overcoat",
        "category": "men",
        "subcategory": "Outerwear",
        "base_price": 3890.00,
        "images": ["/images/prod-mens-coat.jpg"],
        "material": "90% South African merino wool, 10% cashmere",
        "brand": "Mpinge's Homme",
        "season": "AW26",
        "rating_rate": 4.9,
        "rating_count": 18,
        "is_featured": True,
        "description": "Precision-cut full-length overcoat in deep charcoal-espresso wool. Features peak lapels, matte horn buttons, a breathable satin lining, and a structured shoulder line.",
        "editorial_note": "Sourced from Eastern Cape merino flocks and tailored for generations.",
        "care_instructions": "Dry clean only. Air between wears.",
        "variants": [
            ("MP-SIP-ES-S", "S", "Espresso Charcoal", "#33292C", 3890.00, 4),
            ("MP-SIP-ES-M", "M", "Espresso Charcoal", "#33292C", 3890.00, 7),
            ("MP-SIP-ES-L", "L", "Espresso Charcoal", "#33292C", 3890.00, 6),
            ("MP-SIP-ES-XL", "XL", "Espresso Charcoal", "#33292C", 3890.00, 3),
            ("MP-SIP-ES-XXL", "XXL", "Espresso Charcoal", "#33292C", 3890.00, 0),
        ],
    },
    {
        "title": "Bantu Raw Silk Camp Shirt",
        "slug": "bantu-raw-silk-camp-shirt",
        "category": "men",
        "subcategory": "Shirts",
        "base_price": 1390.00,
        "images": ["/images/prod-mens-shirt.jpg"],
        "material": "100% textured raw noil silk",
        "brand": "Mpinge's Homme",
        "season": "Resort",
        "rating_rate": 4.8,
        "rating_count": 27,
        "is_featured": False,
        "description": "Relaxed boxy camp-collar shirt crafted from subtly slubbed raw silk in sunlit sand-taupe. Finished with corozo nut buttons and a straight split hem.",
        "editorial_note": "Effortless refinement from Durban boardwalks to rooftop evenings.",
        "care_instructions": "Dry clean or cold hand wash gently.",
        "variants": [
            ("MP-BAN-ST-S", "S", "Sand Taupe", "#C2AE99", 1390.00, 8),
            ("MP-BAN-ST-M", "M", "Sand Taupe", "#C2AE99", 1390.00, 11),
            ("MP-BAN-ST-L", "L", "Sand Taupe", "#C2AE99", 1390.00, 9),
            ("MP-BAN-ST-XL", "XL", "Sand Taupe", "#C2AE99", 1390.00, 5),
            ("MP-BAN-OB-L", "L", "Obsidian", "#1F151A", 1390.00, 4),
        ],
    },
    {
        "title": "Highveld Atelier Duster Coat",
        "slug": "highveld-atelier-duster-coat",
        "category": "unisex",
        "subcategory": "Outerwear",
        "base_price": 2750.00,
        "images": ["/images/prod-unisex-coat.jpg"],
        "material": "Organic cotton gabardine, water-repellent finish",
        "brand": "Mpinge's Studio",
        "season": "AW26",
        "rating_rate": 4.85,
        "rating_count": 15,
        "is_featured": False,
        "description": "A gender-fluid elongated duster with dropped shoulders, concealed placket, and generous movement. Designed to be shared across wardrobes and seasons.",
        "editorial_note": "Cut loose, meant to be lived in.",
        "care_instructions": "Spot clean or gentle dry clean.",
        "variants": [
            ("MP-HIG-CM-XS", "XS", "Camel Stone", "#BFA68A", 2750.00, 5),
            ("MP-HIG-CM-S", "S", "Camel Stone", "#BFA68A", 2750.00, 7),
            ("MP-HIG-CM-M", "M", "Camel Stone", "#BFA68A", 2750.00, 6),
            ("MP-HIG-CM-L", "L", "Camel Stone", "#BFA68A", 2750.00, 4),
            ("MP-HIG-CM-XL", "XL", "Camel Stone", "#BFA68A", 2750.00, 3),
        ],
    },
    {
        "title": "Lethabo Heirloom Linen Dress",
        "slug": "lethabo-heirloom-linen-dress",
        "category": "kids",
        "subcategory": "Dresses",
        "base_price": 780.00,
        "images": ["/images/prod-kids-dress.jpg"],
        "material": "100% OEKO-TEX soft-washed organic linen",
        "brand": "Petit Mpinge",
        "season": "All Season",
        "rating_rate": 4.95,
        "rating_count": 21,
        "is_featured": False,
        "description": "Gentle on delicate skin and made for joyful movement. Features wooden back buttons, a gathered empire waist, and breathable heirloom linen meant to be passed down.",
        "editorial_note": "Small-batch celebration wear for the youngest members of the house.",
        "care_instructions": "Machine wash cold on delicate cycle. Hang dry.",
        "variants": [
            ("MP-LET-CR-23", "2-3Y", "Cream Linen", "#EFE8DE", 780.00, 6),
            ("MP-LET-CR-45", "4-5Y", "Cream Linen", "#EFE8DE", 780.00, 8),
            ("MP-LET-CR-67", "6-7Y", "Cream Linen", "#EFE8DE", 780.00, 5),
            ("MP-LET-CR-89", "8-9Y", "Cream Linen", "#EFE8DE", 780.00, 4),
            ("MP-LET-PR-45", "4-5Y", "Petal Rose", "#E2BFC5", 780.00, 5),
        ],
    },
    {
        "title": "Protea Sculpted Calfskin Bag",
        "slug": "protea-sculpted-calfskin-bag",
        "category": "accessories",
        "subcategory": "Bags",
        "base_price": 2650.00,
        "images": ["/images/prod-accessories-bag.jpg"],
        "material": "Full-grain vegetable-tanned calfskin, suede lining",
        "brand": "Mpinge's Objects",
        "season": "AW26",
        "rating_rate": 4.95,
        "rating_count": 34,
        "is_featured": True,
        "description": "Hand-stitched curved mini top-handle bag in our signature muted deep-rose leather. Includes a detachable crossbody strap, magnetic concealed clasp, and brushed brass hardware.",
        "editorial_note": "Shaped after the unfolding petals of the South African king protea.",
        "care_instructions": "Store stuffed in the included cotton dust bag. Condition twice yearly with neutral balm.",
        "variants": [
            ("MP-PRO-DR-OS", "OS", "Deep Rose", "#8F2D56", 2650.00, 7),
            ("MP-PRO-OB-OS", "OS", "Obsidian", "#1F151A", 2650.00, 5),
            ("MP-PRO-IV-OS", "OS", "Warm Ivory", "#EFE8DF", 2650.00, 0),
        ],
    },
    {
        "title": "Rosebank Silk Twill Scarf",
        "slug": "rosebank-silk-twill-scarf",
        "category": "accessories",
        "subcategory": "Scarves",
        "base_price": 690.00,
        "images": ["/images/prod-silk-scarf.jpg"],
        "material": "100% hand-rolled mulberry silk twill (90 × 90 cm)",
        "brand": "Mpinge's Objects",
        "season": "All Season",
        "rating_rate": 4.85,
        "rating_count": 29,
        "is_featured": False,
        "description": "A luminous square silk scarf finished with hand-rolled edges. Tie at the neck, weave through your hair, or knot delicately around the handle of the Protea bag.",
        "editorial_note": "A soft blush accent for every season.",
        "care_instructions": "Dry clean only.",
        "variants": [
            ("MP-RSB-BL-OS", "OS", "Blush Mist", "#E5C8CE", 690.00, 14),
            ("MP-RSB-PL-OS", "OS", "Plum Rose", "#7A3050", 690.00, 9),
        ],
    },
    {
        "title": "Soli Sculptural Gold Chain",
        "slug": "soli-sculptural-gold-chain",
        "category": "accessories",
        "subcategory": "Jewellery",
        "base_price": 980.00,
        "images": ["/images/prod-gold-necklace.jpg"],
        "material": "18k recycled gold vermeil over sterling silver",
        "brand": "Mpinge's Objects",
        "season": "All Season",
        "rating_rate": 4.9,
        "rating_count": 20,
        "is_featured": False,
        "description": "A tactile statement link necklace with an organic satin-brushed finish and signature toggle clasp. Hypoallergenic, tarnish-resistant, and crafted to layer.",
        "editorial_note": "Warmth against bare collarbones and high-neck cashmere alike.",
        "care_instructions": "Avoid perfume and water. Wipe with the enclosed polishing cloth after wear.",
        "variants": [
            ("MP-SOL-GD-OS", "OS", "Brushed Gold", "#C9A86A", 980.00, 11),
        ],
    },
]


#: Product fields the seed owns. Editing the catalog changes these on an
#: existing database; anything a human set in the admin UI (status) is left alone.
_SEEDED_PRODUCT_FIELDS = (
    "title",
    "category",
    "subcategory",
    "base_price",
    "images",
    "material",
    "brand",
    "season",
    "rating_rate",
    "rating_count",
    "is_featured",
    "description",
    "editorial_note",
    "care_instructions",
)


async def _seed_catalog(db: AsyncSession) -> None:
    """Seed the catalog, and update rows that already exist.

    Idempotent and convergent: running it twice changes nothing, and changing the
    catalog in code updates an existing database instead of being ignored. The
    previous version only inserted, so a catalog edit never reached an
    already-seeded database.
    """
    for item in CATALOG:
        pres = await db.execute(select(Product).where(Product.slug == item["slug"]))
        prod = pres.scalar_one_or_none()
        if prod is None:
            prod = Product(slug=item["slug"], status="active")
            db.add(prod)

        for field in _SEEDED_PRODUCT_FIELDS:
            setattr(prod, field, item[field])
        await db.flush()

        existing_variants = {
            v.sku: v
            for v in (
                await db.execute(select(ProductVariant).where(ProductVariant.product_id == prod.id))
            ).scalars().all()
        }
        for sku, size, color_name, color_hex, price, stock in item["variants"]:
            variant = existing_variants.get(sku)
            if variant is None:
                variant = ProductVariant(product_id=prod.id, sku=sku)
                db.add(variant)
            variant.size = size
            variant.color_name = color_name
            variant.color_hex = color_hex
            variant.price = price
            # Stock is the one field an operator may have adjusted, so it is
            # only written for a variant the seed is creating.
            if variant.stock is None:
                variant.stock = stock
            variant.image = item["images"][0]
            await db.flush()
    await db.commit()


async def seed_database(db: AsyncSession, include_demo_users: bool = True) -> None:
    if not include_demo_users:
        # Non-local environments: seed the catalog only. Demo accounts share a
        # known password and must never exist outside local dev.
        await _seed_catalog(db)
        return

    # 1. Demo users (4 roles)
    demo_users = [
        ("Nomsa Mpinge", "seller@mpinge.test", "+27 82 401 1100", "seller"),
        ("Thabo Khumalo", "supervisor@mpinge.test", "+27 82 401 2200", "supervisor"),
        ("Yamkela Jojo", "developer@mpinge.test", "+27 82 401 3300", "developer"),
        ("Zanele Dlamini", "customer@mpinge.test", "+27 83 550 7788", "customer"),
    ]
    users_by_email: dict[str, User] = {}
    for name, email, phone, role in demo_users:
        res = await db.execute(select(User).where(User.email == email))
        u = res.scalar_one_or_none()
        if not u:
            u = User(
                name=name,
                email=email,
                phone=phone,
                password_hash=hash_password("password"),
                role=role,
                email_verified_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
            db.add(u)
            await db.flush()
        users_by_email[email] = u

    # 2. Customer addresses
    customer = users_by_email["customer@mpinge.test"]
    seller = users_by_email["seller@mpinge.test"]
    supervisor = users_by_email["supervisor@mpinge.test"]

    ares = await db.execute(select(Address).where(Address.user_id == customer.id))
    addresses = ares.scalars().all()
    if not addresses:
        addr1 = Address(
            user_id=customer.id,
            label="Home — Sandton",
            recipient_name="Zanele Dlamini",
            phone="+27 83 550 7788",
            line1="42 Rivonia Road",
            line2="Apartment 8B, The Regency",
            city="Sandton",
            state="Gauteng",
            postal="2196",
            country="South Africa",
            lat=-26.1076,
            lng=28.0567,
            is_default=True,
        )
        addr2 = Address(
            user_id=customer.id,
            label="Studio — Cape Town",
            recipient_name="Zanele Dlamini",
            phone="+27 83 550 7788",
            line1="118 Bree Street",
            city="Cape Town",
            state="Western Cape",
            postal="8001",
            country="South Africa",
            lat=-33.9249,
            lng=18.4241,
            is_default=False,
        )
        db.add_all([addr1, addr2])
        await db.flush()
        addresses = [addr1, addr2]

    # 3. Catalog (14 products + variants)
    await _seed_catalog(db)

    # 4. Sample orders, deliveries, payments, encrypted chat, dispute, notifications
    variants_by_sku: dict[str, ProductVariant] = {}
    for v in (await db.execute(select(ProductVariant))).scalars().all():
        variants_by_sku[v.sku] = v
    existing_orders = (await db.execute(select(Order))).scalars().first()
    if not existing_orders and addresses:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        addr_jhb = addresses[0]
        addr_cpt = addresses[1] if len(addresses) > 1 else addresses[0]

        def snap(a: Address) -> dict:
            return {
                "recipient_name": a.recipient_name,
                "phone": a.phone,
                "line1": a.line1,
                "line2": a.line2,
                "city": a.city,
                "state": a.state,
                "postal": a.postal,
                "country": a.country,
                "lat": a.lat,
                "lng": a.lng,
                "formatted": a.formatted(),
            }

        # Order 1: Shipped (with active tracking + encrypted chat)
        v1 = variants_by_sku["MP-NAL-DR-M"]
        v2 = variants_by_sku["MP-RSB-BL-OS"]
        o1 = Order(
            order_number="MP-2604-8A41F2",
            customer_id=customer.id,
            address_id=addr_jhb.id,
            shipping_snapshot=snap(addr_jhb),
            subtotal=3140.00,
            shipping=0.00,
            total=3140.00,
            status="shipped",
            delivery_adapter="mock",
            pep_reference="PAXI-884129ZA",
            notes="Please wrap in blush tissue paper — birthday gift to myself.",
            created_at=now - timedelta(days=2),
        )
        db.add(o1)
        await db.flush()
        db.add_all([
            OrderItem(order_id=o1.id, product_variant_id=v1.id, title_snapshot="Naledi Bias-Cut Silk Midi", sku_snapshot=v1.sku, size_snapshot=v1.size, color_snapshot=v1.color_name, image_snapshot=v1.image, quantity=1, unit_price=2450.00, line_total=2450.00),
            OrderItem(order_id=o1.id, product_variant_id=v2.id, title_snapshot="Rosebank Silk Twill Scarf", sku_snapshot=v2.sku, size_snapshot=v2.size, color_snapshot=v2.color_name, image_snapshot=v2.image, quantity=1, unit_price=690.00, line_total=690.00),
            Payment(order_id=o1.id, stripe_id="cs_live_demo_8a41f2", amount=3140.00, status="paid", method="stripe", paid_at=now - timedelta(days=2)),
            Delivery(
                order_id=o1.id,
                adapter="mock",
                reference="PAXI-884129ZA",
                status="shipped",
                label_url=f"/api/v1/orders/{o1.id}/label",
                estimated_delivery=now + timedelta(days=2),
                status_updates=[
                    {"status": "processing", "at": (now - timedelta(days=2)).isoformat(), "note": "Wrapped in blush silk tissue at Mpinge's Rosebank Atelier.", "location": "Rosebank, Johannesburg"},
                    {"status": "shipped", "at": (now - timedelta(days=1)).isoformat(), "note": "Scanned at PEP PAXI Gauteng Regional Hub.", "location": "PEP PAXI Hub, Johannesburg"},
                ],
            ),
        ])

        # Encrypted chat messages on Order 1
        chat_lines = [
            (customer, "Hello Nomsa! Could you confirm if the Naledi Midi runs true to size for a SA 10?", now - timedelta(days=2, hours=-1)),
            (seller, "Hi Zanele — yes, the M drapes effortlessly on a SA 10/12. I also tucked a handwritten birthday card inside your blush tissue wrap.", now - timedelta(days=2, hours=-2)),
            (supervisor, "Your parcel PAXI-884129ZA has just cleared the Gauteng hub and is on its way to Sandton.", now - timedelta(days=1, hours=-3)),
        ]
        for sender, text, ts in chat_lines:
            ct, iv = encryption_service.encrypt(text)
            db.add(ChatMessage(order_id=o1.id, sender_id=sender.id, sender_role=sender.role, ciphertext=ct, iv=iv, created_at=ts))

        # Order 2: Delivered (with an open dispute for demo)
        v3 = variants_by_sku["MP-ZOL-PL-S"]
        o2 = Order(
            order_number="MP-2603-5C19B0",
            customer_id=customer.id,
            address_id=addr_cpt.id,
            shipping_snapshot=snap(addr_cpt),
            subtotal=3290.00,
            shipping=0.00,
            total=3290.00,
            status="delivered",
            delivery_adapter="mock",
            pep_reference="PAXI-771042ZA",
            created_at=now - timedelta(days=9),
        )
        db.add(o2)
        await db.flush()
        db.add_all([
            OrderItem(order_id=o2.id, product_variant_id=v3.id, title_snapshot="Zola Tailored Velvet Blazer", sku_snapshot=v3.sku, size_snapshot=v3.size, color_snapshot=v3.color_name, image_snapshot=v3.image, quantity=1, unit_price=3290.00, line_total=3290.00),
            Payment(order_id=o2.id, stripe_id="cs_live_demo_5c19b0", amount=3290.00, status="paid", method="stripe", paid_at=now - timedelta(days=9)),
            Delivery(
                order_id=o2.id,
                adapter="mock",
                reference="PAXI-771042ZA",
                status="delivered",
                label_url=f"/api/v1/orders/{o2.id}/label",
                estimated_delivery=now - timedelta(days=5),
                status_updates=[
                    {"status": "processing", "at": (now - timedelta(days=9)).isoformat(), "note": "Prepared at atelier.", "location": "Rosebank, Johannesburg"},
                    {"status": "shipped", "at": (now - timedelta(days=8)).isoformat(), "note": "In transit to Western Cape.", "location": "PEP PAXI Hub, Gauteng"},
                    {"status": "out_for_delivery", "at": (now - timedelta(days=6)).isoformat(), "note": "Ready at Bree Street PEP PAXI point.", "location": "Cape Town CBD"},
                    {"status": "delivered", "at": (now - timedelta(days=5)).isoformat(), "note": "Collected and signed by recipient.", "location": "118 Bree Street, Cape Town"},
                ],
            ),
            Dispute(
                order_id=o2.id,
                customer_id=customer.id,
                reason="Size exchange requested",
                note="The blazer is exquisite, I would just love to exchange S for M for slightly looser layering over knitwear.",
                status="open",
            ),
        ])

        # Order 3: Paid (ready for admin to fulfill!)
        v4 = variants_by_sku["MP-PRO-DR-OS"]
        o3 = Order(
            order_number="MP-2604-9D02E7",
            customer_id=customer.id,
            address_id=addr_jhb.id,
            shipping_snapshot=snap(addr_jhb),
            subtotal=2650.00,
            shipping=0.00,
            total=2650.00,
            status="paid",
            delivery_adapter="mock",
            created_at=now - timedelta(hours=8),
        )
        db.add(o3)
        await db.flush()
        db.add_all([
            OrderItem(order_id=o3.id, product_variant_id=v4.id, title_snapshot="Protea Sculpted Calfskin Bag", sku_snapshot=v4.sku, size_snapshot=v4.size, color_snapshot=v4.color_name, image_snapshot=v4.image, quantity=1, unit_price=2650.00, line_total=2650.00),
            Payment(order_id=o3.id, stripe_id="cs_live_demo_9d02e7", amount=2650.00, status="paid", method="stripe", paid_at=now - timedelta(hours=8)),
        ])

        # Order 4: Pending payment (guest/customer manual reconciliation demo)
        v5 = variants_by_sku["MP-SOL-GD-OS"]
        o4 = Order(
            order_number="MP-2604-2F77A1",
            customer_id=customer.id,
            address_id=addr_jhb.id,
            shipping_snapshot=snap(addr_jhb),
            subtotal=980.00,
            shipping=95.00,
            total=1075.00,
            status="pending",
            delivery_adapter="mock",
            created_at=now - timedelta(hours=2),
        )
        db.add(o4)
        await db.flush()
        db.add_all([
            OrderItem(order_id=o4.id, product_variant_id=v5.id, title_snapshot="Soli Sculptural Gold Chain", sku_snapshot=v5.sku, size_snapshot=v5.size, color_snapshot=v5.color_name, image_snapshot=v5.image, quantity=1, unit_price=980.00, line_total=980.00),
            Payment(order_id=o4.id, amount=1075.00, status="pending", method="stripe"),
        ])

        # Notifications for customer
        db.add_all([
            Notification(
                user_id=customer.id,
                type="order_status",
                title="Delivery update — MP-2604-8A41F2",
                body="Your parcel (PAXI-884129ZA) is now shipped and heading to Sandton.",
                data={"order_id": o1.id, "order_number": o1.order_number, "status": "shipped"},
                is_read=False,
                created_at=now - timedelta(days=1),
            ),
            Notification(
                user_id=customer.id,
                type="chat_message",
                title="New concierge note — MP-2604-8A41F2",
                body="Thabo Khumalo sent you an encrypted message regarding your order.",
                data={"order_id": o1.id, "order_number": o1.order_number},
                is_read=False,
                created_at=now - timedelta(hours=20),
            ),
            Notification(
                user_id=customer.id,
                type="payment",
                title="Payment confirmed — MP-2604-9D02E7",
                body="Your payment of R2,650.00 was received. Our atelier is preparing your Protea bag.",
                data={"order_id": o3.id, "order_number": o3.order_number, "status": "paid"},
                is_read=True,
                read_at=now - timedelta(hours=7),
                created_at=now - timedelta(hours=8),
            ),
        ])

    # 5. Default store settings
    defaults = {
        "store_name": "Mpinge's Fashion Boutique",
        "tagline": "Quiet luxury, tailored in South Africa.",
        "support_email": "concierge@mpinge.test",
        "support_phone": "+27 11 447 0192",
        "atelier_address": "14 Tyrwhitt Avenue, Rosebank, Johannesburg, 2196",
        "currency": "ZAR",
        "free_shipping_threshold": "1500",
        "flat_shipping_fee": "95",
        "delivery_adapter": "mock",
        "announcement": "Autumn / Winter '26 — Complimentary PEP PAXI shipping on orders over R1,500",
    }
    for k, v in defaults.items():
        if not await db.get(StoreSetting, k):
            db.add(StoreSetting(key=k, value=v))

    await db.commit()


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_database(db)
    print("Seeded Mpinge's Fashion Boutique (4 roles, 14 products, sample orders, encrypted chat).")


if __name__ == "__main__":
    asyncio.run(main())
