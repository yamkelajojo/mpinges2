import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '@shopify/polaris';
import { Heart, ShoppingBag } from 'react-feather';
import type { Product } from '../types';
import { formatZAR } from '../lib/format';
import { imageSrc } from '../lib/images';
import { useCartStore } from '../store/cart';
import { useWishlistStore } from '../store/wishlist';

interface Props {
  product: Product;
}

export function ProductCard({ product }: Props) {
  const addItem = useCartStore((s) => s.addItem);
  const { toggle, slugs } = useWishlistStore();
  const wished = slugs.includes(product.slug);
  const [adding, setAdding] = useState(false);

  const uniqueColors = Array.from(
    new Map(product.variants.map((v) => [v.color_name, v.color_hex || '#B87E84'])).entries(),
  );
  const [activeColor, setActiveColor] = useState<string>(uniqueColors[0]?.[0] || '');

  const firstAvailable =
    product.variants.find((v) => v.color_name === activeColor && v.stock > 0) ||
    product.variants.find((v) => v.stock > 0);

  const img =
    product.variants.find((v) => v.color_name === activeColor && v.image)?.image ||
    product.images?.[0] ||
    '/images/prod-silk-dress.jpg';

  const [imgLoaded, setImgLoaded] = useState(false);
  useEffect(() => {
    setImgLoaded(false);
  }, [img]);

  const totalStock = product.variants.reduce((acc, v) => acc + v.stock, 0);

  async function handleQuickAdd(e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (!firstAvailable) return;
    setAdding(true);
    try {
      await addItem(firstAvailable.id, 1, true);
    } catch {
      // store surfaces the toast
    } finally {
      setAdding(false);
    }
  }

  return (
    <article className="mp-pcard">
      <div className={`mp-pcard-media ${imgLoaded ? '' : 'is-loading'}`}>
        <Link to={`/product/${product.slug}`} aria-label={product.title}>
          <img
            src={imageSrc(img)}
            alt={product.title}
            loading="lazy"
            className={imgLoaded ? 'is-loaded' : ''}
            onLoad={() => setImgLoaded(true)}
            onError={() => setImgLoaded(true)}
          />
        </Link>
        {totalStock === 0 ? (
          <span className="mp-pcard-tag">Sold Out</span>
        ) : product.is_featured ? (
          <span className="mp-pcard-tag">{product.season || 'Signature'}</span>
        ) : null}
        <button
          type="button"
          className={`mp-pcard-wish ${wished ? 'active' : ''}`}
          aria-label={wished ? 'Remove from wishlist' : 'Save to wishlist'}
          onClick={(e) => {
            e.preventDefault();
            toggle(product.slug);
          }}
        >
          <Heart size={15} fill={wished ? 'currentColor' : 'none'} />
        </button>
        {firstAvailable && (
          <div className="mp-pcard-quick">
            <Button
              fullWidth
              variant="primary"
              loading={adding}
              onClick={handleQuickAdd as unknown as () => void}
              icon={<ShoppingBag size={14} />}
            >
              Quick Add · {firstAvailable.size}
            </Button>
          </div>
        )}
      </div>

      <div>
        <div className="mp-pcard-meta">
          <span className="mp-pcard-cat">
            <span className="mp-pcard-brand">{product.brand || "Mpinge's"} · </span>
            {product.subcategory || product.category}
          </span>
          <span className="mp-pcard-price">{formatZAR(product.base_price)}</span>
        </div>
        <Link to={`/product/${product.slug}`}>
          <h3 className="mp-pcard-title">{product.title}</h3>
        </Link>
        {uniqueColors.length > 0 && (
          <div className="mp-swatches" aria-label="Available colours">
            {uniqueColors.map(([name, hex]) => (
              <button
                key={name}
                type="button"
                title={name}
                aria-label={name}
                className={`mp-swatch ${activeColor === name ? 'active' : ''}`}
                style={{ backgroundColor: hex }}
                onClick={() => setActiveColor(name)}
              />
            ))}
          </div>
        )}
      </div>
    </article>
  );
}
