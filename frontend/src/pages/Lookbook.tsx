import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'react-feather';
import { api } from '../lib/api';
import { formatZAR } from '../lib/format';
import type { Product } from '../types';

const CHAPTERS = [
  {
    num: '01',
    title: 'First Light in Rosebank',
    note: 'Warm limestone arches meet liquid mulberry silk. Bias-cut drapery designed to catch the low Highveld sun.',
    image: '/images/hero-campaign.jpg?v=1',
    slug: 'amara-draped-silk-gown',
    piece: 'Amara Draped Silk Gown',
  },
  {
    num: '02',
    title: 'Nocturne in Plum Velvet',
    note: 'Tailoring softened with a darkish rose undertone. Double-breasted structure built to carry from studio to supper.',
    image: '/images/prod-velvet-blazer.jpg?v=1',
    slug: 'zola-tailored-velvet-blazer',
    piece: 'Zola Tailored Velvet Blazer',
  },
  {
    num: '03',
    title: 'Quiet Coastal Linen',
    note: 'Unbleached ivory flax washed to whisper softness. Effortless proportion for Camps Bay and Stellenbosch mornings.',
    image: '/images/prod-linen-set.jpg?v=1',
    slug: 'lindiwe-ivory-linen-resort-set',
    piece: 'Lindiwe Ivory Linen Resort Set',
  },
  {
    num: '04',
    title: 'The Evening Column',
    note: 'Obsidian matte crepe sculpted with invisible boning — restraint taken to its most luminous conclusion.',
    image: '/images/prod-evening-gown.jpg?v=1',
    slug: 'kaya-sculpted-crepe-gown',
    piece: 'Kaya Sculpted Crepe Gown',
  },
  {
    num: '05',
    title: 'Objects on Travertine',
    note: 'Vegetable-tanned calfskin curved after the unfolding king protea, paired with hand-rolled blush silk twill.',
    image: '/images/prod-accessories-bag.jpg?v=1',
    slug: 'protea-sculpted-calfskin-bag',
    piece: 'Protea Sculpted Calfskin Bag',
  },
];

export function LookbookPage() {
  // Prices are read from the catalog: the editorial copy used to carry hardcoded
  // prices that drifted from the store, so a reader could be quoted one figure
  // and charged another.
  const [prices, setPrices] = useState<Record<string, number>>({});

  useEffect(() => {
    let cancelled = false;
    Promise.allSettled(
      CHAPTERS.map((ch) => api.get<Product>(`/products/${encodeURIComponent(ch.slug)}`)),
    )
      .then((results) => {
        if (cancelled) return;
        const next: Record<string, number> = {};
        results.forEach((result, index) => {
          if (result.status === 'fulfilled') {
            next[CHAPTERS[index].slug] = result.value.base_price;
          }
        });
        setPrices(next);
      })
      .catch(() => {
        // Without prices the page still renders the editorial; the price is
        // omitted rather than guessed.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div>
      <section className="mp-section--velvet" style={{ padding: 'clamp(4rem, 8vw, 7rem) 0', textAlign: 'center' }}>
        <div className="mp-container">
          <div className="mp-eyebrow mp-eyebrow--light">Editorial Journal · AW &apos;26</div>
          <h1 className="mp-display" style={{ fontSize: 'clamp(3rem, 6vw, 5rem)', color: '#fff', margin: '0.75rem 0 1rem' }}>
            Dusk Over <em style={{ fontStyle: 'italic', color: '#f0c2d5' }}>Stone</em>
          </h1>
          <p style={{ maxWidth: 540, margin: '0 auto', color: 'rgba(246,239,242,0.75)' }}>
            Five visual chapters photographed inside our imagined sanctuary of warm travertine, quiet shadows, and
            muted darkish rose.
          </p>
        </div>
      </section>

      {CHAPTERS.map((ch, idx) => (
        <section
          key={ch.num}
          className={`mp-section ${idx % 2 === 1 ? 'mp-section--stone' : ''}`}
        >
          <div className="mp-container">
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
                gap: 'clamp(2rem, 5vw, 4.5rem)',
                alignItems: 'center',
              }}
            >
              <div style={{ order: idx % 2 === 1 ? 2 : 1 }}>
                <div style={{ aspectRatio: idx === 0 ? '16/10' : '3/4', borderRadius: 4, overflow: 'hidden', background: 'var(--mp-stone-deep)' }}>
                  <img
                    src={ch.image}
                    alt={ch.title}
                    style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center 20%' }}
                    loading="lazy"
                  />
                </div>
              </div>
              <div style={{ order: idx % 2 === 1 ? 1 : 2, maxWidth: 460 }}>
                <div className="mp-eyebrow">Chapter {ch.num}</div>
                <h2 className="mp-section-title" style={{ marginBottom: '1rem' }}>{ch.title}</h2>
                <p style={{ color: 'var(--mp-ink-soft)', fontSize: '1rem', marginBottom: '1.75rem' }}>{ch.note}</p>
                <div style={{ fontSize: '0.78rem', letterSpacing: '0.14em', textTransform: 'uppercase', color: 'var(--mp-ink-muted)', marginBottom: '1rem' }}>
                  Featured: {ch.piece}
                  {prices[ch.slug] !== undefined && ` — ${formatZAR(prices[ch.slug])}`}
                </div>
                <Link to={`/product/${ch.slug}`} className="mp-btn mp-btn--primary mp-btn--sm">
                  Shop This Look <ArrowRight size={14} />
                </Link>
              </div>
            </div>
          </div>
        </section>
      ))}
    </div>
  );
}
