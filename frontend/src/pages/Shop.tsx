import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Card, Select, TextField, Button, BlockStack, InlineStack, Text, Badge } from '@shopify/polaris';
import { Sliders, X } from 'react-feather';
import { api } from '../lib/api';
import { ProductCard } from '../components/ProductCard';
import { ProductGridSkeleton } from '../components/ProductCardSkeleton';
import { AnimatedValue } from '../components/AnimatedValue';
import { transitionLayout } from '../lib/motion';
import type { Product, ProductListOut } from '../types';

interface Facets {
  categories: { name: string; count: number }[];
  sizes: string[];
  colors: { name: string; hex?: string | null }[];
  seasons: string[];
}

const CATEGORY_COPY: Record<string, { title: string; subtitle: string }> = {
  all: {
    title: 'The Complete Collection',
    subtitle: 'Every silhouette, garment, and object crafted in our Rosebank atelier.',
  },
  women: {
    title: 'Women',
    subtitle: 'Fluid bias-cut silks, structured velvet tailoring, and serene resort linen.',
  },
  men: {
    title: "Mpinge's Homme",
    subtitle: 'Architectural Eastern Cape merino outerwear and relaxed raw-silk shirting.',
  },
  unisex: {
    title: 'Unisex Studio',
    subtitle: 'Gender-fluid silhouettes proportioned to move seamlessly across wardrobes.',
  },
  kids: {
    title: 'Petit Mpinge',
    subtitle: 'Soft-washed organic heirloom linen made for joyful movement.',
  },
  accessories: {
    title: 'Objects & Accessories',
    subtitle: 'Sculpted calfskin leather, hand-rolled silk twill, and brushed gold vermeil.',
  },
};

export function ShopPage() {
  const [params, setParams] = useSearchParams();
  const [products, setProducts] = useState<Product[]>([]);
  const [facets, setFacets] = useState<Facets | null>(null);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [showFilters, setShowFilters] = useState(() =>
    typeof window === 'undefined' ? true : window.matchMedia('(min-width: 981px)').matches,
  );
  const [searchInput, setSearchInput] = useState(params.get('search') || '');
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const category = params.get('category') || 'all';
  const size = params.get('size') || '';
  const color = params.get('color') || '';
  const season = params.get('season') || '';
  const search = params.get('search') || '';
  const sort = params.get('sort') || 'featured';

  useEffect(() => {
    let cancelled = false;
    const qs = new URLSearchParams();
    if (category && category !== 'all') qs.set('category', category);
    if (search) qs.set('search', search);
    api
      .get<Facets>(`/products/meta/facets?${qs.toString()}`)
      .then((next) => {
        if (!cancelled) setFacets(next);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [category, search]);

  useEffect(() => {
    setSearchInput(search);
  }, [search]);

  useEffect(() => {
    if (searchInput === search) return;
    const timer = window.setTimeout(() => {
      const next = new URLSearchParams(params);
      if (searchInput.trim()) next.set('search', searchInput.trim());
      else next.delete('search');
      transitionLayout(() => setParams(next, { replace: true }));
    }, 320);
    return () => window.clearTimeout(timer);
  }, [searchInput, search, params, setParams]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setLoadError(null);
    const qs = new URLSearchParams();
    if (category && category !== 'all') qs.set('category', category);
    if (size) qs.set('size', size);
    if (color) qs.set('color', color);
    if (season) qs.set('season', season);
    if (search) qs.set('search', search);
    if (sort) qs.set('sort', sort);
    qs.set('page', String(page));
    qs.set('page_size', '24');
    api
      .get<ProductListOut>(`/products?${qs.toString()}`)
      .then((data) => {
        if (!cancelled) {
          setProducts(data.items);
          setTotal(data.total);
          setPages(data.pages);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setProducts([]);
        setLoadError(err instanceof Error ? err.message : 'Unable to load the collection');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [category, size, color, season, search, sort, reloadKey]);

  function updateParam(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (!value || value === 'all') next.delete(key);
    else next.set(key, value);
    transitionLayout(() => setParams(next));
  }

  function clearAll() {
    setSearchInput('');
    transitionLayout(() => setParams({}));
  }

  const copy = CATEGORY_COPY[category] || CATEGORY_COPY.all;
  const hasActiveFilters = Boolean(size || color || season || search || searchInput || category !== 'all');

  return (
    <div>
      <section className="mp-page-banner">
        <div className="mp-container">
          <div className="mp-eyebrow">Mpinge's Fashion Boutique · Catalogue</div>
          <h1 className="mp-section-title" style={{ fontSize: 'clamp(2.4rem, 4.5vw, 3.6rem)' }}>
            {copy.title}
          </h1>
          <p style={{ color: 'var(--mp-ink-soft)', maxWidth: 560, margin: '0.65rem 0 0' }}>{copy.subtitle}</p>
        </div>
      </section>

      <section className="mp-section" style={{ paddingTop: '2.5rem' }}>
        <div className="mp-container">
          {/* Top bar */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '1rem',
              marginBottom: '2rem',
              paddingBottom: '1rem',
              borderBottom: '1px solid var(--mp-border)',
            }}
          >
            <InlineStack gap="200" blockAlign="center">
              <Button size="slim" icon={<Sliders size={13} />} onClick={() => setShowFilters((v) => !v)}>
                {showFilters ? 'Hide Filters' : 'Show Filters'}
              </Button>
              <Text as="span" variant="bodySm" tone="subdued">
                {loading ? (
                  'Curating pieces…'
                ) : (
                  <>
                    <AnimatedValue value={products.length} /> {products.length === 1 ? 'piece' : 'pieces'}
                  </>
                )}
              </Text>
              {hasActiveFilters && (
                <Button size="slim" variant="tertiary" icon={<X size={13} />} onClick={clearAll}>
                  Reset
                </Button>
              )}
            </InlineStack>

            <div style={{ width: 210 }}>
              <Select
                label="Sort by"
                labelInline
                value={sort}
                onChange={(v) => updateParam('sort', v)}
                options={[
                  { label: 'Curated', value: 'featured' },
                  { label: 'Newest', value: 'newest' },
                  { label: 'Price: Low → High', value: 'price_asc' },
                  { label: 'Price: High → Low', value: 'price_desc' },
                  { label: 'Highest Rated', value: 'rating' },
                ]}
              />
            </div>
          </div>

          <div className={showFilters ? 'mp-shop-layout' : ''}>
            {showFilters && (
              <aside>
                <Card>
                  <BlockStack gap="400">
                    <TextField
                      label="Search"
                      value={searchInput}
                      onChange={setSearchInput}
                      placeholder="Silk, blazer, linen..."
                      autoComplete="off"
                      clearButton
                      onClearButtonClick={() => {
                        setSearchInput('');
                        updateParam('search', '');
                      }}
                    />

                    <div>
                      <Text as="p" variant="bodySm" tone="subdued">CATEGORY</Text>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', marginTop: '0.5rem' }}>
                        {['all', 'women', 'men', 'unisex', 'kids', 'accessories'].map((cat) => (
                          <button
                            key={cat}
                            type="button"
                            onClick={() => updateParam('category', cat)}
                            style={{
                              display: 'flex',
                              justifyContent: 'space-between',
                              alignItems: 'center',
                              padding: '0.45rem 0.65rem',
                              border: 'none',
                              borderRadius: 3,
                              background: category === cat ? 'var(--mp-blush)' : 'transparent',
                              color: category === cat ? 'var(--mp-rose)' : 'var(--mp-ink-soft)',
                              cursor: 'pointer',
                              fontFamily: 'var(--mp-font-sans)',
                              fontSize: '0.84rem',
                              textTransform: 'capitalize',
                              letterSpacing: '0.06em',
                            }}
                          >
                            <span>{cat === 'all' ? 'All Pieces' : cat}</span>
                            {cat !== 'all' && facets && (
                              <span style={{ fontSize: '0.72rem', opacity: 0.7 }}>
                                {facets.categories.find((c) => c.name === cat)?.count || 0}
                              </span>
                            )}
                          </button>
                        ))}
                      </div>
                    </div>

                    {facets && facets.sizes.length > 0 && (
                      <div>
                        <Text as="p" variant="bodySm" tone="subdued">SIZE</Text>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginTop: '0.5rem' }}>
                          {facets.sizes.map((s) => (
                            <button
                              key={s}
                              type="button"
                              onClick={() => updateParam('size', size === s ? '' : s)}
                              style={{
                                padding: '0.35rem 0.65rem',
                                fontSize: '0.72rem',
                                letterSpacing: '0.1em',
                                border: `1px solid ${size === s ? 'var(--mp-rose)' : 'var(--mp-border)'}`,
                                background: size === s ? 'var(--mp-rose)' : 'var(--mp-surface)',
                                color: size === s ? '#fff' : 'var(--mp-ink)',
                                borderRadius: 2,
                                cursor: 'pointer',
                              }}
                            >
                              {s}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    {facets && facets.colors.length > 0 && (
                      <div>
                        <Text as="p" variant="bodySm" tone="subdued">
                          COLOUR {color && <Badge>{color}</Badge>}
                        </Text>
                        <div className="mp-swatches" style={{ marginTop: '0.6rem', gap: '0.6rem' }}>
                          {facets.colors.map((c) => (
                            <button
                              key={c.name}
                              type="button"
                              title={c.name}
                              aria-label={c.name}
                              className={`mp-swatch ${color === c.name ? 'active' : ''}`}
                              style={{ backgroundColor: c.hex || '#B87E84', width: 20, height: 20 }}
                              onClick={() => updateParam('color', color === c.name ? '' : c.name)}
                            />
                          ))}
                        </div>
                      </div>
                    )}

                    {facets && facets.seasons.length > 0 && (
                      <Select
                        label="Season"
                        value={season}
                        onChange={(v) => updateParam('season', v)}
                        options={[
                          { label: 'All seasons', value: '' },
                          ...facets.seasons.map((s) => ({ label: s, value: s })),
                        ]}
                      />
                    )}
                  </BlockStack>
                </Card>
              </aside>
            )}

            <div>
              {loading ? (
                <ProductGridSkeleton count={6} />
              ) : loadError ? (
                <Card>
                  <div className="mp-state-swap" style={{ textAlign: 'center', padding: '3.5rem 1rem' }}>
                    <h3 className="mp-serif" style={{ fontSize: '1.8rem', margin: '0 0 0.5rem' }}>
                      The collection could not be retrieved
                    </h3>
                    <p style={{ color: 'var(--mp-ink-muted)', marginBottom: '1.5rem' }}>{loadError}</p>
                    <Button variant="primary" onClick={() => setReloadKey((k) => k + 1)}>
                      Try Again
                    </Button>
                  </div>
                </Card>
              ) : products.length === 0 ? (
                <Card>
                  <div className="mp-state-swap" style={{ textAlign: 'center', padding: '4rem 1rem' }}>
                    <h3 className="mp-serif" style={{ fontSize: '1.8rem', margin: '0 0 0.5rem' }}>
                      No silhouettes match those filters
                    </h3>
                    <p style={{ color: 'var(--mp-ink-muted)', marginBottom: '1.5rem' }}>
                      Try clearing a size or colour filter to view more of the collection.
                    </p>
                    <Button variant="primary" onClick={clearAll}>
                      Show All Pieces
                    </Button>
                  </div>
                </Card>
              ) : (
                <div className="mp-product-grid mp-state-swap">
                  {products.map((p) => (
                    <ProductCard key={p.id} product={p} />
                  ))}
                </div>
              )}

              {pages > 1 && (
                <InlineStack gap="300" align="center" blockAlign="center">
                  <Button
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    Previous
                  </Button>
                  <Text as="p" variant="bodySm" tone="subdued">
                    Page {page} of {pages} · {total} pieces
                  </Text>
                  <Button
                    disabled={page >= pages}
                    onClick={() => setPage((p) => Math.min(pages, p + 1))}
                  >
                    Next
                  </Button>
                </InlineStack>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
