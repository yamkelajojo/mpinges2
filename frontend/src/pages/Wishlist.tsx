import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Heart } from 'react-feather';
import { api } from '../lib/api';
import { useWishlistStore } from '../store/wishlist';
import { ProductCard } from '../components/ProductCard';
import { ProductGridSkeleton } from '../components/ProductCardSkeleton';
import type { Product } from '../types';

export function WishlistPage() {
  const slugs = useWishlistStore((s) => s.slugs);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);

    // Fetch the saved pieces by slug rather than downloading the whole catalog
    // and filtering it client-side. A wishlist is a handful of items; the
    // catalog is not.
    Promise.allSettled(slugs.map((slug) => api.get<Product>(`/products/${encodeURIComponent(slug)}`)))
      .then((results) => {
        if (cancelled) return;
        const found = results
          .filter((r): r is PromiseFulfilledResult<Product> => r.status === 'fulfilled')
          .map((r) => r.value);
        setProducts(found);
      })
      .catch(() => {
        if (!cancelled) setProducts([]);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [slugs]);

  return (
    <div>
      <section className="mp-page-banner">
        <div className="mp-container">
          <div className="mp-eyebrow">Personal Archive</div>
          <h1 className="mp-section-title">Saved Wishlist</h1>
        </div>
      </section>
      <section className="mp-section">
        <div className="mp-container">
          {loading ? (
            <ProductGridSkeleton count={2} />
          ) : products.length === 0 ? (
            <div className="mp-state-swap" style={{ textAlign: 'center', padding: '4rem 1rem' }}>
              <div className="mp-pillar-icon" style={{ margin: '0 auto 1rem' }}>
                <Heart size={18} />
              </div>
              <h2 className="mp-serif" style={{ fontSize: '1.9rem', margin: '0 0 0.5rem' }}>
                No saved silhouettes yet
              </h2>
              <p style={{ color: 'var(--mp-ink-muted)', marginBottom: '1.75rem' }}>
                Tap the heart on any garment to curate your private shortlist.
              </p>
              <Link to="/shop" className="mp-btn mp-btn--primary">
                Explore Collection
              </Link>
            </div>
          ) : (
            <div className="mp-product-grid mp-state-swap">
              {products.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
