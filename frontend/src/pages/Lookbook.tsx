import { Link } from 'react-router-dom';
import { ArrowRight } from 'react-feather';

const CHAPTERS = [
  {
    num: '01',
    title: 'First Light in Rosebank',
    note: 'Warm limestone arches meet liquid mulberry silk. Bias-cut drapery designed to catch the low Highveld sun.',
    image: '/images/hero-campaign.jpg?v=1',
    slug: 'amara-draped-silk-gown',
    piece: 'Amara Draped Silk Gown — R4,850',
  },
  {
    num: '02',
    title: 'Nocturne in Plum Velvet',
    note: 'Tailoring softened with a darkish rose undertone. Double-breasted structure built to carry from studio to supper.',
    image: '/images/prod-velvet-blazer.jpg?v=1',
    slug: 'zola-tailored-velvet-blazer',
    piece: 'Zola Tailored Velvet Blazer — R3,290',
  },
  {
    num: '03',
    title: 'Quiet Coastal Linen',
    note: 'Unbleached ivory flax washed to whisper softness. Effortless proportion for Camps Bay and Stellenbosch mornings.',
    image: '/images/prod-linen-set.jpg?v=1',
    slug: 'lindiwe-ivory-linen-resort-set',
    piece: 'Lindiwe Ivory Linen Resort Set — R1,890',
  },
  {
    num: '04',
    title: 'The Evening Column',
    note: 'Obsidian matte crepe sculpted with invisible boning — restraint taken to its most luminous conclusion.',
    image: '/images/prod-evening-gown.jpg?v=1',
    slug: 'kaya-sculpted-crepe-gown',
    piece: 'Kaya Sculpted Crepe Gown — R3,950',
  },
  {
    num: '05',
    title: 'Objects on Travertine',
    note: 'Vegetable-tanned calfskin curved after the unfolding king protea, paired with hand-rolled blush silk twill.',
    image: '/images/prod-accessories-bag.jpg?v=1',
    slug: 'protea-sculpted-calfskin-bag',
    piece: 'Protea Sculpted Calfskin Bag — R2,650',
  },
];

export function LookbookPage() {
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
