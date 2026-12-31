import { Link } from 'react-router-dom';
import { Button, Thumbnail, Text, InlineStack, BlockStack } from '@shopify/polaris';
import { X, Plus, Minus, Trash2, ShoppingBag, ArrowRight } from 'react-feather';
import { useCartStore, getShippingPolicy } from '../store/cart';
import { formatZAR } from '../lib/format';
import { imageSrc } from '../lib/images';
import { AnimatedValue } from './AnimatedValue';
import { usePresence } from '../lib/motion';

export function CartDrawer() {
  const { cart, drawerOpen, closeDrawer, updateItem, removeItem, loading } = useCartStore();
  const present = usePresence(drawerOpen);
  if (!present) return null;
  const closing = !drawerOpen;

  const threshold = cart.free_shipping_threshold || getShippingPolicy().threshold;
  const remaining = Math.max(0, threshold - cart.subtotal);
  const progress = Math.min(100, (cart.subtotal / threshold) * 100);

  return (
    <>
      <div className={`mp-drawer-backdrop ${closing ? 'is-closing' : ''}`} onClick={closeDrawer} />
      <aside className={`mp-drawer ${closing ? 'is-closing' : ''}`} aria-label="Shopping bag">
        <div className="mp-drawer-head">
          <div>
            <div className="mp-eyebrow">Your Selection</div>
            <h2 className="mp-serif" style={{ margin: 0, fontSize: '1.55rem' }}>
              Shopping Bag (<AnimatedValue value={cart.item_count} live />)
            </h2>
          </div>
          <button type="button" className="mp-icon-btn" onClick={closeDrawer} aria-label="Close bag">
            <X size={18} />
          </button>
        </div>

        <div className="mp-drawer-body">
          <div className="mp-ship-bar">
            <Text as="p" variant="bodyXs">
              {remaining === 0 && cart.subtotal > 0
                ? 'You have unlocked complimentary nationwide PEP PAXI delivery.'
                : `Add ${formatZAR(remaining)} more for complimentary PEP PAXI delivery.`}
            </Text>
            <div className="mp-ship-track">
              <div className="mp-ship-fill" style={{ width: `${progress}%` }} />
            </div>
          </div>

          {cart.items.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '3.5rem 1rem' }}>
              <div className="mp-pillar-icon" style={{ margin: '0 auto 1rem' }}>
                <ShoppingBag size={18} />
              </div>
              <h3 className="mp-serif" style={{ fontSize: '1.45rem', margin: '0 0 0.4rem' }}>
                Your bag is waiting
              </h3>
              <p style={{ color: 'var(--mp-ink-muted)', fontSize: '0.88rem', marginBottom: '1.5rem' }}>
                Explore our Autumn / Winter ’26 silhouettes, crafted in small batches.
              </p>
              <Link to="/shop" onClick={closeDrawer} className="mp-btn mp-btn--primary mp-btn--sm">
                Explore Collection
              </Link>
            </div>
          ) : (
            <BlockStack gap="400">
              {cart.items.map((item) => (
                <div
                  key={item.id}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '76px 1fr',
                    gap: '1rem',
                    paddingBottom: '1rem',
                    borderBottom: '1px solid var(--mp-border)',
                  }}
                >
                  <Link to={`/product/${item.product_slug}`} onClick={closeDrawer}>
                    <Thumbnail
                      source={imageSrc(item.image || '/images/prod-silk-dress.jpg')}
                      alt={item.product_title}
                      size="large"
                    />
                  </Link>
                  <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                    <div>
                      <InlineStack align="space-between" wrap={false}>
                        <Link
                          to={`/product/${item.product_slug}`}
                          onClick={closeDrawer}
                          className="mp-serif"
                          style={{ fontSize: '1.08rem', lineHeight: 1.2 }}
                        >
                          {item.product_title}
                        </Link>
                        <button
                          type="button"
                          onClick={() => removeItem(item.id)}
                          aria-label="Remove item"
                          style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--mp-ink-muted)' }}
                        >
                          <Trash2 size={14} />
                        </button>
                      </InlineStack>
                      <div style={{ fontSize: '0.74rem', color: 'var(--mp-ink-muted)', marginTop: 2 }}>
                        {item.color_name} · Size {item.size}
                      </div>
                    </div>
                    <InlineStack align="space-between" blockAlign="center">
                      <div
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          border: '1px solid var(--mp-border)',
                          borderRadius: 2,
                        }}
                      >
                        <button
                          type="button"
                          disabled={loading || item.quantity <= 1}
                          onClick={() => updateItem(item.id, item.quantity - 1)}
                          style={{ background: 'none', border: 'none', padding: '0.3rem 0.55rem', cursor: 'pointer' }}
                          aria-label="Decrease quantity"
                        >
                          <Minus size={12} />
                        </button>
                        <span style={{ fontSize: '0.8rem', padding: '0 0.5rem' }}>
                          <AnimatedValue value={item.quantity} live />
                        </span>
                        <button
                          type="button"
                          disabled={loading || item.quantity >= item.stock}
                          onClick={() => updateItem(item.id, item.quantity + 1)}
                          style={{ background: 'none', border: 'none', padding: '0.3rem 0.55rem', cursor: 'pointer' }}
                          aria-label="Increase quantity"
                        >
                          <Plus size={12} />
                        </button>
                      </div>
                      <span style={{ fontSize: '0.9rem' }}>
                        <AnimatedValue value={formatZAR(item.line_total)} />
                      </span>
                    </InlineStack>
                  </div>
                </div>
              ))}
            </BlockStack>
          )}
        </div>

        {cart.items.length > 0 && (
          <div className="mp-drawer-foot">
            <BlockStack gap="200">
              <InlineStack align="space-between">
                <Text as="span" tone="subdued">Subtotal</Text>
                <Text as="span"><AnimatedValue value={formatZAR(cart.subtotal)} /></Text>
              </InlineStack>
              <InlineStack align="space-between">
                <Text as="span" tone="subdued">PEP PAXI Delivery</Text>
                <Text as="span"><AnimatedValue value={cart.shipping === 0 ? 'Complimentary' : formatZAR(cart.shipping)} /></Text>
              </InlineStack>
              <div style={{ borderTop: '1px solid var(--mp-border)', paddingTop: '0.6rem', marginTop: '0.2rem' }}>
                <InlineStack align="space-between">
                  <Text as="span" variant="headingSm">Total</Text>
                  <Text as="span" variant="headingMd"><AnimatedValue value={formatZAR(cart.total)} live /></Text>
                </InlineStack>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.65rem', marginTop: '0.6rem' }}>
                <Link to="/cart" onClick={closeDrawer}>
                  <Button fullWidth>View Bag</Button>
                </Link>
                <Link to="/checkout" onClick={closeDrawer}>
                  <Button fullWidth variant="primary" icon={<ArrowRight size={14} />}>
                    Checkout
                  </Button>
                </Link>
              </div>
            </BlockStack>
          </div>
        )}
      </aside>
    </>
  );
}
