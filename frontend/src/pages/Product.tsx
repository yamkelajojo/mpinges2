import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Button, Badge, BlockStack, InlineStack, Text, Modal, Divider } from '@shopify/polaris';
import { Heart, ShoppingBag, Truck, Lock, Star, ChevronRight, Award } from 'react-feather';
import { api } from '../lib/api';
import { formatZAR } from '../lib/format';
import { imageSrc } from '../lib/images';
import { useCartStore } from '../store/cart';
import { useWishlistStore } from '../store/wishlist';
import { VariantPicker } from '../components/VariantPicker';
import { ProductCard } from '../components/ProductCard';
import { AnimatedValue } from '../components/AnimatedValue';
import type { Product, ProductListOut, ProductVariant } from '../types';

export function ProductPage() {
  const { slug } = useParams<{ slug: string }>();
  const [product, setProduct] = useState<Product | null>(null);
  const [related, setRelated] = useState<Product[]>([]);
  const [selected, setSelected] = useState<ProductVariant | null>(null);
  const [activeImg, setActiveImg] = useState<string>('');
  const [mainImgLoaded, setMainImgLoaded] = useState(false);
  const [loading, setLoading] = useState(true);
  const [adding, setAdding] = useState(false);
  const [sizeGuideOpen, setSizeGuideOpen] = useState(false);

  const addItem = useCartStore((s) => s.addItem);
  const { toggle, slugs } = useWishlistStore();

  useEffect(() => {
    setMainImgLoaded(false);
  }, [activeImg]);

  useEffect(() => {
    if (!slug) return;
    let cancelled = false;
    setLoading(true);
    api
      .get<Product>(`/products/${slug}`)
      .then((p) => {
        if (cancelled) return;
        setProduct(p);
        const firstInStock = p.variants.find((v) => v.stock > 0) || p.variants[0] || null;
        setSelected(firstInStock);
        setActiveImg(p.images?.[0] || firstInStock?.image || '/images/prod-silk-dress.jpg');
        return api.get<ProductListOut>(`/products?category=${p.category}&page_size=8`);
      })
      .then((page) => {
        if (!cancelled && page) setRelated(page.items.filter((r) => r.slug !== slug).slice(0, 4));
      })
      .catch(() => {
        if (!cancelled) {
          setProduct(null);
          setRelated([]);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [slug]);

  if (loading) {
    return (
      <div className="mp-container" style={{ paddingTop: '2.5rem', paddingBottom: '4rem' }} aria-busy="true" aria-label="Loading silhouette">
        <div className="mp-skeleton mp-skel-line" style={{ width: 210, marginBottom: '2rem' }} />
        <div className="mp-pdp">
          <div className="mp-pdp-gallery">
            <div className="mp-pdp-thumbs">
              {[0, 1, 2].map((n) => (
                <div key={n} className="mp-skeleton" style={{ aspectRatio: '3 / 4' }} />
              ))}
            </div>
            <div className="mp-skeleton" style={{ aspectRatio: '3 / 4', borderRadius: 4 }} />
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
            <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
            <div className="mp-skeleton mp-skel-line" style={{ height: '2.1rem', width: '82%' }} />
            <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
            <div className="mp-skeleton mp-skel-line mp-skel-line--lg" style={{ marginTop: '0.6rem' }} />
            <div className="mp-skeleton mp-skel-line mp-skel-line--lg" />
            <div className="mp-skeleton mp-skel-line mp-skel-line--md" />
            <div className="mp-skeleton" style={{ height: 44, marginTop: '0.8rem', borderRadius: 4 }} />
            <div className="mp-skeleton" style={{ height: 44, borderRadius: 4 }} />
          </div>
        </div>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="mp-container mp-section" style={{ textAlign: 'center' }}>
        <h1 className="mp-section-title">Piece not found</h1>
        <Link to="/shop" className="mp-btn mp-btn--primary" style={{ marginTop: '1.5rem' }}>
          Return to Collection
        </Link>
      </div>
    );
  }

  const images = Array.from(new Set([...(product.images || []), ...(selected?.image ? [selected.image] : [])]));
  const wished = slugs.includes(product.slug);
  const price = selected ? selected.price : product.base_price;
  const outOfStock = !selected || selected.stock <= 0;

  async function handleAdd() {
    if (!selected || outOfStock) return;
    setAdding(true);
    try {
      await addItem(selected.id, 1, true);
    } finally {
      setAdding(false);
    }
  }

  return (
    <div>
      <div className="mp-container" style={{ paddingTop: '1.5rem', paddingBottom: '4rem' }}>
        {/* Breadcrumb */}
        <nav
          aria-label="Breadcrumb"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.45rem',
            fontSize: '0.72rem',
            letterSpacing: '0.16em',
            textTransform: 'uppercase',
            color: 'var(--mp-ink-muted)',
            marginBottom: '2rem',
            flexWrap: 'wrap',
          }}
        >
          <Link to="/">Home</Link>
          <ChevronRight size={12} />
          <Link to={`/shop?category=${product.category}`}>{product.category}</Link>
          <ChevronRight size={12} />
          <span style={{ color: 'var(--mp-ink)' }}>{product.title}</span>
        </nav>

        <div className="mp-pdp">
          {/* Gallery */}
          <div className="mp-pdp-gallery">
            <div className="mp-pdp-thumbs">
              {images.map((src) => (
                <button
                  key={src}
                  type="button"
                  className={`mp-pdp-thumb ${activeImg === src ? 'active' : ''}`}
                  onClick={() => setActiveImg(src)}
                >
                  <img src={imageSrc(src)} alt={product.title} />
                </button>
              ))}
            </div>
            <div className={`mp-pdp-main ${mainImgLoaded ? '' : 'is-loading'}`}>
              <img
                src={imageSrc(activeImg)}
                alt={product.title}
                className={mainImgLoaded ? 'is-loaded' : ''}
                onLoad={() => setMainImgLoaded(true)}
                onError={() => setMainImgLoaded(true)}
              />
            </div>
          </div>

          {/* Info */}
          <BlockStack gap="500">
            <div>
              <InlineStack gap="200" blockAlign="center">
                <span className="mp-eyebrow">{product.brand || "Mpinge's Atelier"}</span>
                {product.season && <Badge>{product.season}</Badge>}
              </InlineStack>
              <h1 className="mp-display" style={{ fontSize: 'clamp(2.2rem, 3.6vw, 3.1rem)', margin: '0.45rem 0 0.65rem' }}>
                {product.title}
              </h1>
              <InlineStack align="space-between" blockAlign="center">
                <span style={{ fontSize: '1.35rem', letterSpacing: '0.06em', color: 'var(--mp-ink)' }}>
                  <AnimatedValue value={formatZAR(price)} live />
                </span>
                {product.rating_rate && (
                  <InlineStack gap="100" blockAlign="center">
                    <Star size={14} fill="var(--mp-rose)" color="var(--mp-rose)" />
                    <Text as="span" variant="bodySm">
                      {Number(product.rating_rate).toFixed(1)} ({product.rating_count})
                    </Text>
                  </InlineStack>
                )}
              </InlineStack>
            </div>

            {product.editorial_note && (
              <p
                className="mp-serif"
                style={{
                  fontStyle: 'italic',
                  fontSize: '1.18rem',
                  color: 'var(--mp-rose)',
                  margin: 0,
                  borderLeft: '2px solid var(--mp-rose-dust)',
                  paddingLeft: '1rem',
                }}
              >
                &ldquo;{product.editorial_note}&rdquo;
              </p>
            )}

            <p style={{ color: 'var(--mp-ink-soft)', margin: 0, fontSize: '0.96rem' }}>{product.description}</p>

            <Divider />

            <VariantPicker
              variants={product.variants}
              selectedId={selected?.id ?? null}
              onSelect={(v) => {
                setSelected(v);
                if (v.image) setActiveImg(v.image);
              }}
            />

            <InlineStack align="space-between" blockAlign="center">
              <Text as="span" variant="bodyXs" tone="subdued">
                {selected ? `SKU ${selected.sku} · ${selected.stock > 0 ? `${selected.stock} in atelier` : 'Sold out'}` : ''}
              </Text>
              <button
                type="button"
                onClick={() => setSizeGuideOpen(true)}
                style={{
                  background: 'none',
                  border: 'none',
                  borderBottom: '1px solid var(--mp-rose)',
                  color: 'var(--mp-rose)',
                  fontSize: '0.74rem',
                  letterSpacing: '0.14em',
                  textTransform: 'uppercase',
                  cursor: 'pointer',
                  padding: 0,
                }}
              >
                Size Guide (SA/UK)
              </button>
            </InlineStack>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '0.75rem' }}>
              <Button
                size="large"
                variant="primary"
                fullWidth
                disabled={outOfStock}
                loading={adding}
                onClick={handleAdd}
                icon={<ShoppingBag size={16} />}
              >
                {outOfStock ? 'Currently Sold Out' : `Add to Bag — ${formatZAR(price)}`}
              </Button>
              <button
                type="button"
                className={`mp-btn mp-btn--outline`}
                style={{ padding: '0 1.15rem', color: wished ? 'var(--mp-rose)' : undefined, borderColor: wished ? 'var(--mp-rose)' : undefined }}
                onClick={() => toggle(product.slug)}
                aria-label="Toggle wishlist"
              >
                <Heart size={18} fill={wished ? 'currentColor' : 'none'} />
              </button>
            </div>

            {/* Atelier Details */}
            <div
              style={{
                background: 'var(--mp-stone)',
                border: '1px solid var(--mp-border)',
                borderRadius: 4,
                padding: '1.35rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.9rem',
                fontSize: '0.86rem',
              }}
            >
              {product.material && (
                <div>
                  <div className="mp-eyebrow" style={{ marginBottom: 4 }}>Composition</div>
                  <div style={{ color: 'var(--mp-ink-soft)' }}>{product.material}</div>
                </div>
              )}
              {product.care_instructions && (
                <div>
                  <div className="mp-eyebrow" style={{ marginBottom: 4 }}>Garment Care</div>
                  <div style={{ color: 'var(--mp-ink-soft)' }}>{product.care_instructions}</div>
                </div>
              )}
              <Divider />
              <InlineStack gap="200" blockAlign="center">
                <Truck size={15} color="var(--mp-rose)" />
                <span>PEP PAXI nationwide dispatch · Free over R1,500</span>
              </InlineStack>
              <InlineStack gap="200" blockAlign="center">
                <Lock size={15} color="var(--mp-rose)" />
                <span>Includes private AES-256 encrypted concierge chat after checkout</span>
              </InlineStack>
              <InlineStack gap="200" blockAlign="center">
                <Award size={15} color="var(--mp-rose)" />
                <span>Wrapped in signature blush silk tissue paper</span>
              </InlineStack>
            </div>
          </BlockStack>
        </div>

        {/* Related Pieces */}
        {related.length > 0 && (
          <section style={{ marginTop: '5rem', paddingTop: '3.5rem', borderTop: '1px solid var(--mp-border)' }}>
            <div className="mp-section-head">
              <div>
                <div className="mp-eyebrow">Complete the Silhouette</div>
                <h2 className="mp-section-title">You may also adore</h2>
              </div>
            </div>
            <div className="mp-product-grid">
              {related.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          </section>
        )}
      </div>

      <Modal open={sizeGuideOpen} onClose={() => setSizeGuideOpen(false)} title="Mpinge's Fashion Boutique — Size Guide">
        <Modal.Section>
          <div className="mp-table-wrap">
            <table className="mp-table">
              <thead>
                <tr>
                  <th>Size</th>
                  <th>SA / UK</th>
                  <th>EU</th>
                  <th>Bust (cm)</th>
                  <th>Waist (cm)</th>
                  <th>Hip (cm)</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ['XS', '6', '34', '80–83', '62–65', '88–91'],
                  ['S', '8', '36', '84–88', '66–70', '92–96'],
                  ['M', '10–12', '38–40', '89–94', '71–76', '97–102'],
                  ['L', '14', '42', '95–101', '77–83', '103–109'],
                  ['XL', '16', '44', '102–108', '84–90', '110–116'],
                  ['XXL', '18', '46', '109–116', '91–98', '117–124'],
                ].map((row) => (
                  <tr key={row[0]}>
                    {row.map((cell, i) => (
                      <td key={i}>{cell}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p style={{ fontSize: '0.82rem', color: 'var(--mp-ink-muted)', marginTop: '1rem' }}>
            Between sizes? Place your order and message our atelier inside your encrypted order chat — we will confirm
            exact garment measurements before dispatching your parcel.
          </p>
        </Modal.Section>
      </Modal>
    </div>
  );
}
