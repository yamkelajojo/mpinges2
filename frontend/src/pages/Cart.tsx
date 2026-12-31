import { Link } from 'react-router-dom';
import { Card, Button, Thumbnail, BlockStack, InlineStack, Text, Divider } from '@shopify/polaris';
import { Plus, Minus, Trash2, ShoppingBag, ArrowRight, Lock } from 'react-feather';
import { useCartStore, getShippingPolicy } from '../store/cart';
import { formatZAR } from '../lib/format';
import { imageSrc } from '../lib/images';
import { AnimatedValue } from '../components/AnimatedValue';

export function CartPage() {
  const { cart, updateItem, removeItem, loading, initialized } = useCartStore();
  const threshold = cart.free_shipping_threshold || getShippingPolicy().threshold;
  const remaining = Math.max(0, threshold - cart.subtotal);
  const progress = Math.min(100, (cart.subtotal / threshold) * 100);

  return (
    <div>
      <section className="mp-page-banner">
        <div className="mp-container">
          <div className="mp-eyebrow">Your Selection</div>
          <h1 className="mp-section-title">Shopping Bag ({cart.item_count})</h1>
        </div>
      </section>

      <section className="mp-section" style={{ paddingTop: '2.5rem' }}>
        <div className="mp-container">
          {!initialized ? (
            <div className="mp-two-col" aria-busy="true" aria-label="Loading shopping bag">
              <Card>
                <div className="mp-skel-card">
                  <div className="mp-skeleton" style={{ height: 128, borderRadius: 4 }} />
                  <div className="mp-skeleton mp-skel-line mp-skel-line--lg" />
                  <div className="mp-skeleton mp-skel-line mp-skel-line--md" />
                </div>
              </Card>
              <Card>
                <div className="mp-skel-card">
                  <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
                  <div className="mp-skeleton mp-skel-line mp-skel-line--lg" />
                  <div className="mp-skeleton mp-skel-line mp-skel-line--md" />
                  <div className="mp-skeleton" style={{ height: 38, borderRadius: 4 }} />
                </div>
              </Card>
            </div>
          ) : cart.items.length === 0 ? (
            <Card>
              <div style={{ textAlign: 'center', padding: '4.5rem 1rem' }}>
                <div className="mp-pillar-icon" style={{ margin: '0 auto 1rem' }}>
                  <ShoppingBag size={20} />
                </div>
                <h2 className="mp-serif" style={{ fontSize: '2rem', margin: '0 0 0.5rem' }}>
                  Your shopping bag is empty
                </h2>
                <p style={{ color: 'var(--mp-ink-muted)', marginBottom: '1.75rem' }}>
                  Discover our small-batch silk dresses, tailored outerwear, and sculpted leather objects.
                </p>
                <Link to="/shop" className="mp-btn mp-btn--primary">
                  Browse the Boutique
                </Link>
              </div>
            </Card>
          ) : (
            <div className="mp-two-col mp-state-swap">
              <BlockStack gap="400">
                <div className="mp-ship-bar">
                  <Text as="p" variant="bodySm">
                    {remaining === 0
                      ? 'Complimentary nationwide PEP PAXI delivery unlocked.'
                      : `Add ${formatZAR(remaining)} more to unlock complimentary PEP PAXI delivery.`}
                  </Text>
                  <div className="mp-ship-track">
                    <div className="mp-ship-fill" style={{ width: `${progress}%` }} />
                  </div>
                </div>

                <Card>
                  <BlockStack gap="400">
                    {cart.items.map((item, idx) => (
                      <div key={item.id}>
                        {idx > 0 && <div style={{ marginBottom: '1rem' }}><Divider /></div>}
                        <div
                          style={{
                            display: 'grid',
                            gridTemplateColumns: '92px 1fr auto',
                            gap: '1.25rem',
                            alignItems: 'center',
                          }}
                        >
                          <Link to={`/product/${item.product_slug}`}>
                            <Thumbnail
                              source={imageSrc(item.image || '/images/prod-silk-dress.jpg')}
                              alt={item.product_title}
                              size="large"
                            />
                          </Link>
                          <div>
                            <Link to={`/product/${item.product_slug}`} className="mp-serif" style={{ fontSize: '1.3rem' }}>
                              {item.product_title}
                            </Link>
                            <div style={{ fontSize: '0.8rem', color: 'var(--mp-ink-muted)', margin: '0.2rem 0 0.6rem' }}>
                              {item.color_name} · Size {item.size} · SKU {item.sku}
                            </div>
                            <InlineStack gap="200" blockAlign="center">
                              <Button
                                size="micro"
                                disabled={loading || item.quantity <= 1}
                                onClick={() => updateItem(item.id, item.quantity - 1)}
                                icon={<Minus size={12} />}
                              />
                              <Text as="span" variant="bodyMd">
                                <AnimatedValue value={item.quantity} live />
                              </Text>
                              <Button
                                size="micro"
                                disabled={loading || item.quantity >= item.stock}
                                onClick={() => updateItem(item.id, item.quantity + 1)}
                                icon={<Plus size={12} />}
                              />
                              <Button
                                size="micro"
                                variant="tertiary"
                                tone="critical"
                                onClick={() => removeItem(item.id)}
                                icon={<Trash2 size={12} />}
                              >
                                Remove
                              </Button>
                            </InlineStack>
                          </div>
                          <div style={{ textAlign: 'right' }}>
                            <div style={{ fontSize: '1rem' }}>
                              <AnimatedValue value={formatZAR(item.line_total)} />
                            </div>
                            <div style={{ fontSize: '0.74rem', color: 'var(--mp-ink-muted)' }}>
                              {formatZAR(item.unit_price)} each
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </BlockStack>
                </Card>
              </BlockStack>

              <Card>
                <BlockStack gap="300">
                  <div className="mp-eyebrow">Order Summary</div>
                  <InlineStack align="space-between">
                    <Text as="span" tone="subdued">Subtotal</Text>
                    <Text as="span"><AnimatedValue value={formatZAR(cart.subtotal)} /></Text>
                  </InlineStack>
                  <InlineStack align="space-between">
                    <Text as="span" tone="subdued">PEP PAXI Delivery</Text>
                    <Text as="span"><AnimatedValue value={cart.shipping === 0 ? 'Complimentary' : formatZAR(cart.shipping)} /></Text>
                  </InlineStack>
                  <Divider />
                  <InlineStack align="space-between">
                    <Text as="span" variant="headingMd">Total (ZAR)</Text>
                    <Text as="span" variant="headingLg"><AnimatedValue value={formatZAR(cart.total)} live /></Text>
                  </InlineStack>
                  <div style={{ marginTop: '0.5rem' }}>
                    <Link to="/checkout">
                      <Button fullWidth size="large" variant="primary" icon={<ArrowRight size={15} />}>
                        Proceed to Checkout
                      </Button>
                    </Link>
                  </div>
                  <InlineStack gap="150" blockAlign="center" align="center">
                    <Lock size={12} color="var(--mp-ink-muted)" />
                    <Text as="span" variant="bodyXs" tone="subdued">
                      Secure Stripe checkout · Guest checkout supported
                    </Text>
                  </InlineStack>
                </BlockStack>
              </Card>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
