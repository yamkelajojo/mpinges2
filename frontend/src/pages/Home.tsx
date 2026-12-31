import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Truck, Lock, Feather, Shield, Compass } from 'react-feather';
import { api } from '../lib/api';
import { ProductCard } from '../components/ProductCard';
import { ProductGridSkeleton } from '../components/ProductCardSkeleton';
import type { Product, ProductListOut } from '../types';

export function HomePage() {
  const [featured, setFeatured] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<ProductListOut>('/products?featured=true&page_size=8')
      .then((page) => setFeatured(page.items))
      .catch(() => setFeatured([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      {/* 1. Full-bleed Cinematic Campaign Hero */}
      <section className="mp-hero">
        <img
          src="/images/hero-campaign.jpg?v=1"
          alt="Mpinge's Autumn Winter 2026 campaign — draped dusty rose silk gown in a sunlit stone atelier"
          className="mp-hero-media"
        />
        <div className="mp-hero-scrim" />
        <div className="mp-container">
          <div className="mp-hero-content">
            <div className="mp-eyebrow mp-eyebrow--light">Autumn / Winter &apos;26 · Chapter I</div>
            <h1 className="mp-hero-title">
              Draped in <em>quiet</em> rose &amp; stone.
            </h1>
            <p className="mp-hero-lead">
              Small-batch silhouettes cut from mulberry silk, Eastern Cape merino, and plum-toned velvet —
              finished by hand in our Rosebank atelier and carried nationwide via PEP PAXI.
            </p>
            <div className="mp-hero-actions">
              <Link to="/shop" className="mp-btn mp-btn--light">
                Explore Collection <ArrowRight size={15} />
              </Link>
              <Link to="/lookbook" className="mp-btn mp-btn--ghost-light">
                Enter the Lookbook
              </Link>
            </div>
          </div>
        </div>
        <div className="mp-hero-meta mp-desktop-only">
          <div>Look 01 — Amara Draped Silk Gown</div>
          <div style={{ opacity: 0.65, marginTop: 4 }}>Johannesburg · 26.1456° S, 28.0419° E</div>
        </div>
      </section>

      {/* 2. Curated Worlds Mosaic */}
      <section className="mp-section">
        <div className="mp-container">
          <div className="mp-section-head">
            <div>
              <div className="mp-eyebrow">Enter the House</div>
              <h2 className="mp-section-title">Five curated worlds</h2>
            </div>
            <Link to="/shop" className="mp-btn mp-btn--outline mp-btn--sm">
              View All Pieces <ArrowRight size={13} />
            </Link>
          </div>

          <div className="mp-worlds-grid">
            <Link to="/shop?category=women" className="mp-world-card mp-world-card--wide">
              <img src="/images/prod-velvet-blazer.jpg?v=1" alt="Women's collection" loading="lazy" />
              <div className="mp-world-scrim" />
              <div className="mp-world-body">
                <div>
                  <div className="mp-eyebrow mp-eyebrow--light">Mpinge's Fashion Boutique · Signature</div>
                  <h3 className="mp-world-title">Women</h3>
                </div>
                <ArrowRight size={20} />
              </div>
            </Link>

            <Link to="/shop?category=men" className="mp-world-card mp-world-card--tall">
              <img src="/images/prod-mens-coat.jpg?v=1" alt="Mpinge's Homme" loading="lazy" />
              <div className="mp-world-scrim" />
              <div className="mp-world-body">
                <div>
                  <div className="mp-eyebrow mp-eyebrow--light">Tailoring &amp; Silk</div>
                  <h3 className="mp-world-title">Homme</h3>
                </div>
                <ArrowRight size={20} />
              </div>
            </Link>

            <Link to="/shop?category=accessories" className="mp-world-card mp-world-card--third">
              <img src="/images/prod-accessories-bag.jpg?v=1" alt="Objects and accessories" loading="lazy" />
              <div className="mp-world-scrim" />
              <div className="mp-world-body">
                <div>
                  <div className="mp-eyebrow mp-eyebrow--light">Leather &amp; Gold</div>
                  <h3 className="mp-world-title">Objects</h3>
                </div>
                <ArrowRight size={18} />
              </div>
            </Link>

            <Link to="/shop?category=unisex" className="mp-world-card mp-world-card--third">
              <img src="/images/prod-unisex-coat.jpg?v=1" alt="Unisex studio pieces" loading="lazy" />
              <div className="mp-world-scrim" />
              <div className="mp-world-body">
                <div>
                  <div className="mp-eyebrow mp-eyebrow--light">Shared Wardrobe</div>
                  <h3 className="mp-world-title">Unisex</h3>
                </div>
                <ArrowRight size={18} />
              </div>
            </Link>

            <Link to="/shop?category=kids" className="mp-world-card mp-world-card--third">
              <img src="/images/prod-kids-dress.jpg?v=1" alt="Petit Mpinge kids collection" loading="lazy" />
              <div className="mp-world-scrim" />
              <div className="mp-world-body">
                <div>
                  <div className="mp-eyebrow mp-eyebrow--light">Heirloom Linen</div>
                  <h3 className="mp-world-title">Petit Mpinge</h3>
                </div>
                <ArrowRight size={18} />
              </div>
            </Link>
          </div>
        </div>
      </section>

      {/* 3. Signature Edit — Featured Pieces */}
      <section className="mp-section mp-section--stone">
        <div className="mp-container">
          <div className="mp-section-head">
            <div>
              <div className="mp-eyebrow">The Signature Edit</div>
              <h2 className="mp-section-title">Pieces defining the season</h2>
            </div>
            <Link to="/shop?sort=featured" className="mp-btn mp-btn--outline mp-btn--sm">
              Shop the Edit <ArrowRight size={13} />
            </Link>
          </div>

          {loading ? (
            <ProductGridSkeleton count={4} />
          ) : (
            <div className="mp-product-grid mp-state-swap">
              {featured.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* 4. Dark Velvet Atelier Story Diptych */}
      <section className="mp-section--velvet">
        <div className="mp-diptych">
          <div className="mp-diptych-media">
            <img src="/images/atelier-mood.jpg?v=1" alt="Inside Mpinge's Rosebank atelier" loading="lazy" />
          </div>
          <div className="mp-diptych-body">
            <div className="mp-eyebrow mp-eyebrow--light">Inside the Atelier</div>
            <h2 className="mp-section-title mp-section-title--light" style={{ fontSize: 'clamp(2.2rem, 3.8vw, 3.4rem)' }}>
              A boutique where every parcel carries a <em style={{ fontStyle: 'italic', color: '#f0c2d5' }}>private note</em>.
            </h2>
            <p style={{ color: 'rgba(246, 239, 242, 0.78)', fontSize: '0.98rem', maxWidth: 480, margin: 0 }}>
              From the moment you choose your silhouette, our Rosebank team prepares, steams, and wraps your order in
              blush tissue before handing it directly to PEP PAXI. Every order opens an AES-256-GCM encrypted thread
              between you and the house — for fit advice, gift notes, or tracking updates.
            </p>
            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
              <Link to="/lookbook" className="mp-btn mp-btn--light mp-btn--sm">
                Read the Journal <Compass size={14} />
              </Link>
              <Link to="/account/orders" className="mp-btn mp-btn--ghost-light mp-btn--sm">
                Track an Order
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Founder Craft Diptych */}
      <section className="mp-section">
        <div className="mp-container">
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
              gap: '3.5rem',
              alignItems: 'center',
            }}
          >
            <div>
              <div className="mp-eyebrow">The Founder&apos;s Note</div>
              <blockquote
                className="mp-serif"
                style={{
                  fontSize: 'clamp(1.7rem, 2.7vw, 2.35rem)',
                  lineHeight: 1.28,
                  margin: '1rem 0 1.5rem',
                  color: 'var(--mp-ink)',
                  fontStyle: 'italic',
                }}
              >
                &ldquo;We wanted pink to feel architectural, grounded, and quietly commanding — the colour of dusk
                settling across South African stone.&rdquo;
              </blockquote>
              <div style={{ fontSize: '0.78rem', letterSpacing: '0.2em', textTransform: 'uppercase', color: 'var(--mp-ink-muted)' }}>
                — Nomsa Mpinge, Creative Director
              </div>
            </div>
            <div style={{ aspectRatio: '4 / 5', borderRadius: 4, overflow: 'hidden', background: 'var(--mp-stone)' }}>
              <img
                src="/images/founder-atelier.jpg?v=1"
                alt="Founder in the Mpinge's studio"
                style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center 20%' }}
                loading="lazy"
              />
            </div>
          </div>
        </div>
      </section>

      {/* 6. The Mpinge Promise */}
      <section className="mp-section" style={{ paddingTop: 0 }}>
        <div className="mp-container">
          <div className="mp-pillars">
            <div className="mp-pillar">
              <div className="mp-pillar-icon"><Truck size={18} /></div>
              <h3 className="mp-serif" style={{ fontSize: '1.25rem', margin: 0 }}>PEP PAXI Nationwide</h3>
              <p style={{ fontSize: '0.84rem', color: 'var(--mp-ink-muted)', margin: 0 }}>
                Tracked parcel delivery to every province. Complimentary on orders over R1,500.
              </p>
            </div>
            <div className="mp-pillar">
              <div className="mp-pillar-icon"><Lock size={18} /></div>
              <h3 className="mp-serif" style={{ fontSize: '1.25rem', margin: 0 }}>Encrypted Concierge</h3>
              <p style={{ fontSize: '0.84rem', color: 'var(--mp-ink-muted)', margin: 0 }}>
                Every order includes a private AES-256-GCM encrypted chat directly with our atelier.
              </p>
            </div>
            <div className="mp-pillar">
              <div className="mp-pillar-icon"><Feather size={18} /></div>
              <h3 className="mp-serif" style={{ fontSize: '1.25rem', margin: 0 }}>Small-Batch Craft</h3>
              <p style={{ fontSize: '0.84rem', color: 'var(--mp-ink-muted)', margin: 0 }}>
                Natural mulberry silk, flax linen, and Eastern Cape merino wool cut in numbered runs.
              </p>
            </div>
            <div className="mp-pillar">
              <div className="mp-pillar-icon"><Shield size={18} /></div>
              <h3 className="mp-serif" style={{ fontSize: '1.25rem', margin: 0 }}>Protected Checkout</h3>
              <p style={{ fontSize: '0.84rem', color: 'var(--mp-ink-muted)', margin: 0 }}>
                Stripe-secured ZAR payments with transparent dispute &amp; exchange resolution.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
