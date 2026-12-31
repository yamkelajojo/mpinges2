import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '@shopify/polaris';
import { Heart, ShoppingBag } from 'react-feather';
import type { Product } from '../types';
import { formatZAR } from '../lib/format';
import { imageProps } from '../lib/images';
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
  const [chooseSize, setChooseSize] = useState(false);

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

  // Quick add used to silently pick the first in-stock variant, so a shopper who
  // wanted a Medium could receive a Small. When the piece comes in several
  // sizes, the choice is now made explicitly.
  const sizes = product.variants
    .filter((v) => v.stock > 0 && v.color_name === activeColor)
    .sort((a, b) => (a.size || '').localeCompare(b.size || ''));

  async function addSize(variantId: number) {
    setAdding(true);
    try {
      await addItem(variantId, 1, true);
      setChooseSize(false);
    } catch {
      // store surfaces the toast
    } finally {
      setAdding(false);
    }
  }

  async function handleQuickAdd(e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (sizes.length === 0) return;
    if (sizes.length > 1) {
      setChooseSize(true);
      return;
    }
    await addSize(sizes[0].id);
  }

  return (
    <article className="mp-pcard">
      <div className={`mp-pcard-media ${imgLoaded ? '' : 'is-loading'}`}>
        <Link to={`/product/${product.slug}`} aria-label={product.title}>
          <img
            {...imageProps(img, 600, 750)}
            alt={product.title}
            decoding="async"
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
        {sizes.length > 0 && (
          <div className="mp-pcard-quick">
            {chooseSize ? (
              <div className="mp-pcard-sizes" role="group" aria-label={`Choose a size for ${product.title}`}>
                {sizes.map((size) => (
                  <button
                    key={size.size}
                    type="button"
                    className="mp-pcard-size"
                    disabled={adding}
                    onClick={() => addSize(size.id)}
                  >
                    {size.size}
                  </button>
                ))}
              </div>
            ) : (
              <Button
                fullWidth
                variant="primary"
                loading={adding}
                onClick={handleQuickAdd as unknown as () => void}
                icon={<ShoppingBag size={14} />}
              >
                {sizes.length === 1 ? `Quick Add · ${sizes[0].size}` : 'Quick Add'}
              </Button>
            )}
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
