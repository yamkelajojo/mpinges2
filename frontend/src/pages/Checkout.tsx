import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Card,
  Select,
  TextField,
  Button,
  BlockStack,
  InlineStack,
  Text,
  Banner,
  Divider,
  Thumbnail,
  FormLayout,
} from '@shopify/polaris';
import { Lock, Truck, MapPin, Home } from 'react-feather';
import { api } from '../lib/api';
import { formatZAR, SA_PROVINCES } from '../lib/format';
import { imageSrc } from '../lib/images';
import { useAuthStore } from '../store/auth';
import { useCartStore } from '../store/cart';
import { PaymentOverlay } from '../components/PaymentOverlay';
import { PepStorePicker } from '../components/PepStorePicker';
import type { Address, PepStore } from '../types';

export function CheckoutPage() {
  const user = useAuthStore((s) => s.user);
  const { cart, initialized, fetchCart, showToast } = useCartStore();
  const navigate = useNavigate();

  const [addresses, setAddresses] = useState<Address[]>([]);
  const [selectedAddressId, setSelectedAddressId] = useState<string>('new');
  const [guestName, setGuestName] = useState('');
  const [guestEmail, setGuestEmail] = useState('');
  const [guestPhone, setGuestPhone] = useState('');
  const [line1, setLine1] = useState('');
  const [line2, setLine2] = useState('');
  const [city, setCity] = useState('Johannesburg');
  const [state, setState] = useState('Gauteng');
  const [postal, setPostal] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [guestOrder, setGuestOrder] = useState<{ order_number: string; total: number; order_id: number } | null>(null);
  const [deliveryMethod, setDeliveryMethod] = useState<'address' | 'pep_store'>('address');
  const [selectedPepStore, setSelectedPepStore] = useState<PepStore | null>(null);
  // Exactly two rails: card via Stripe, instant EFT via Ozow.
  const [paymentMethod, setPaymentMethod] = useState<'stripe' | 'ozow'>('stripe');

  useEffect(() => {
    if (!user) return;
    api.get<Address[]>('/addresses').then((list) => {
      setAddresses(list);
      if (list.length > 0) setSelectedAddressId(String(list[0].id));
    });
  }, [user]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const body: Record<string, unknown> = {
        notes: notes.trim() || undefined,
        delivery_adapter: deliveryMethod === 'pep_store' ? 'pep' : 'mock',
        payment_method: paymentMethod,
      };
      if (deliveryMethod === 'pep_store' && selectedPepStore) {
        body.pep_store_id = selectedPepStore.id;
        body.pep_store_name = selectedPepStore.name;
        body.pep_store_address = `${selectedPepStore.line1}${selectedPepStore.line2 ? ', ' + selectedPepStore.line2 : ''}`;
        body.pep_store_lat = selectedPepStore.lat;
        body.pep_store_lng = selectedPepStore.lng;
      } else if (user && selectedAddressId !== 'new') {
        body.address_id = Number(selectedAddressId);
      } else {
        body.address = {
          label: 'Delivery',
          recipient_name: user ? user.name : guestName,
          phone: user ? user.phone : guestPhone,
          line1,
          line2: line2 || undefined,
          city,
          state,
          postal,
          country: 'South Africa',
        };
      }

      if (!user) {
        body.guest_name = guestName;
        body.guest_email = guestEmail;
        body.guest_phone = guestPhone;
      }

      const res = await api.post<{
        order_id: number;
        order_number: string;
        total: number;
        checkout_url: string;
        mode: string;
      }>('/checkout', body);

      await fetchCart();
      showToast(`Order ${res.order_number} created`);

      // Both rails hand back a URL the buyer must be sent to: Stripe's hosted
      // Checkout, or the Ozow (simulated) redirect page.
      const isHosted = res.mode === 'stripe' || res.mode.startsWith('ozow');
      if (isHosted && res.checkout_url) {
        if (res.checkout_url.startsWith('http')) {
          window.location.href = res.checkout_url;
        } else {
          navigate(res.checkout_url);
        }
        return;
      }
      if (user) {
        navigate(`/account/orders/${res.order_id}?created=1`);
      } else {
        setGuestOrder({ order_id: res.order_id, order_number: res.order_number, total: res.total });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Checkout failed');
    } finally {
      setSubmitting(false);
    }
  }

  if (guestOrder) {
    return (
      <div className="mp-container mp-section" style={{ maxWidth: 680 }}>
        <Card>
          <BlockStack gap="400">
            <div className="mp-eyebrow">Order Confirmed</div>
            <h1 className="mp-section-title">Thank you for your order</h1>
            <Banner tone="success" title={`Reference ${guestOrder.order_number}`}>
              <p>
                Your pending order of {formatZAR(guestOrder.total)} has been recorded. Keep your order reference
                {' '}<strong>{guestOrder.order_number}</strong> — you can track it with the email address you entered,
                or sign in to follow it in your account.
              </p>
            </Banner>
            <InlineStack gap="300">
              <Link to="/shop" className="mp-btn mp-btn--primary mp-btn--sm">Continue Shopping</Link>
              <Link to="/login" className="mp-btn mp-btn--outline mp-btn--sm">Sign In</Link>
            </InlineStack>
          </BlockStack>
        </Card>
      </div>
    );
  }

  if (!initialized) {
    return (
      <div className="mp-container mp-section" aria-busy="true" aria-label="Preparing checkout">
        <div className="mp-skel-card" style={{ maxWidth: 720 }}>
          <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
          <div className="mp-skeleton mp-skel-line" style={{ height: '2.2rem', width: '58%' }} />
          <div className="mp-skeleton" style={{ height: 210, marginTop: '0.75rem', borderRadius: 4 }} />
          <div className="mp-skeleton" style={{ height: 120, borderRadius: 4 }} />
        </div>
      </div>
    );
  }

  if (cart.items.length === 0) {
    return (
      <div className="mp-container mp-section mp-state-swap" style={{ textAlign: 'center' }}>
        <h1 className="mp-section-title">Your bag is empty</h1>
        <Link to="/shop" className="mp-btn mp-btn--primary" style={{ marginTop: '1.5rem' }}>
          Explore Collection
        </Link>
      </div>
    );
  }

  return (
    <div>
      <PaymentOverlay active={submitting} total={cart.total} />
      <section className="mp-page-banner">
        <div className="mp-container">
          <div className="mp-eyebrow">Mpinge's Fashion Boutique · Checkout</div>
          <h1 className="mp-section-title">Complete your order</h1>
        </div>
      </section>

      <section className="mp-section" style={{ paddingTop: '2.5rem' }}>
        <div className="mp-container">
          <form onSubmit={handleSubmit}>
            <div className="mp-two-col">
              <BlockStack gap="400">
                {error && <Banner tone="critical" title="Unable to place order"><p>{error}</p></Banner>}

                {!user && (
                  <Card>
                    <BlockStack gap="300">
                      <InlineStack align="space-between" blockAlign="center">
                        <Text as="h2" variant="headingMd">Guest Details</Text>
                        <Link to="/login?next=/checkout" style={{ fontSize: '0.8rem', color: 'var(--mp-rose)' }}>
                          Have an account? Sign in
                        </Link>
                      </InlineStack>
                      <FormLayout>
                        <TextField label="Full name" value={guestName} onChange={setGuestName} autoComplete="name" requiredIndicator />
                        <FormLayout.Group>
                          <TextField label="Email" type="email" value={guestEmail} onChange={setGuestEmail} autoComplete="email" requiredIndicator />
                          <TextField label="Phone (for PEP PAXI SMS)" value={guestPhone} onChange={setGuestPhone} autoComplete="tel" />
                        </FormLayout.Group>
                      </FormLayout>
                    </BlockStack>
                  </Card>
                )}

                <Card>
                  <BlockStack gap="300">
                    <InlineStack gap="200" blockAlign="center">
                      <MapPin size={16} color="var(--mp-rose)" />
                      <Text as="h2" variant="headingMd">Delivery Destination</Text>
                    </InlineStack>

                    <div
                      style={{
                        display: 'flex',
                        border: '1px solid var(--mp-border)',
                        borderRadius: 6,
                        overflow: 'hidden',
                        marginBottom: '1rem',
                      }}
                    >
                      <button
                        type="button"
                        onClick={() => setDeliveryMethod('address')}
                        className={`mp-delivery-method-btn${deliveryMethod === 'address' ? ' is-active' : ''}`}
                        style={{
                          flex: 1,
                          padding: '0.85rem 1rem',
                          border: 0,
                          background: deliveryMethod === 'address' ? 'var(--mp-blush-soft)' : 'transparent',
                          color: 'var(--mp-ink)',
                          cursor: 'pointer',
                          fontSize: '0.88rem',
                          fontWeight: 500,
                          textAlign: 'left',
                        }}
                      >
                        <MapPin size={14} style={{ marginRight: '0.5rem' }} />
                        Deliver to my address
                      </button>
                      <button
                        type="button"
                        onClick={() => setDeliveryMethod('pep_store')}
                        className={`mp-delivery-method-btn${deliveryMethod === 'pep_store' ? ' is-active' : ''}`}
                        style={{
                          flex: 1,
                          padding: '0.85rem 1rem',
                          border: 0,
                          background: deliveryMethod === 'pep_store' ? 'var(--mp-blush-soft)' : 'transparent',
                          color: 'var(--mp-ink)',
                          cursor: 'pointer',
                          fontSize: '0.88rem',
                          fontWeight: 500,
                          textAlign: 'left',
                        }}
                      >
                        <Home size={14} style={{ marginRight: '0.5rem' }} />
                        Collect from PEP PAXI store
                      </button>
                    </div>

                    {deliveryMethod === 'address' && (
                      <>
                        {user && addresses.length > 0 && (
                          <Select
                            label="Saved addresses"
                            value={selectedAddressId}
                            onChange={setSelectedAddressId}
                            options={[
                              ...addresses.map((a) => ({
                                label: `${a.label || 'Address'} — ${a.line1}, ${a.city} (${a.postal})`,
                                value: String(a.id),
                              })),
                              { label: '+ Deliver to a new address', value: 'new' },
                            ]}
                          />
                        )}

                        {(!user || selectedAddressId === 'new') && (
                          <FormLayout>
                            <TextField label="Street address" value={line1} onChange={setLine1} autoComplete="address-line1" requiredIndicator />
                            <TextField label="Apartment, suite, or complex (optional)" value={line2} onChange={setLine2} autoComplete="address-line2" />
                            <FormLayout.Group>
                              <TextField label="City / Suburb" value={city} onChange={setCity} autoComplete="address-level2" requiredIndicator />
                              <Select
                                label="Province"
                                value={state}
                                onChange={setState}
                                options={SA_PROVINCES.map((p) => ({ label: p, value: p }))}
                              />
                              <TextField label="Postal code" value={postal} onChange={setPostal} autoComplete="postal-code" requiredIndicator />
                            </FormLayout.Group>
                          </FormLayout>
                        )}
                      </>
                    )}

                    {deliveryMethod === 'pep_store' && (
                      <PepStorePicker onSelect={setSelectedPepStore} selectedId={selectedPepStore?.id ?? null} />
                    )}
                  </BlockStack>
                </Card>

                <Card>
                  <BlockStack gap="300">
                    <InlineStack gap="200" blockAlign="center">
                      <Truck size={16} color="var(--mp-rose)" />
                      <Text as="h2" variant="headingMd">Shipping</Text>
                    </InlineStack>
                    <div
                      style={{
                        border: '1px solid var(--mp-rose)',
                        background: 'var(--mp-blush-soft)',
                        borderRadius: 4,
                        padding: '1rem',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <div style={{ fontSize: '0.92rem' }}>
                          {deliveryMethod === 'pep_store'
                            ? 'Collect from your PEP PAXI point'
                            : 'Courier to your address'}
                        </div>
                        <div style={{ fontSize: '0.78rem', color: 'var(--mp-ink-muted)' }}>
                          {deliveryMethod === 'pep_store'
                            ? '3–5 business days · We notify you when it is ready'
                            : '3–5 business days · Tracking on your order page'}
                        </div>
                      </div>
                      <span>{cart.shipping === 0 ? 'Free' : formatZAR(cart.shipping)}</span>
                    </div>
                    <TextField
                      label="Atelier / gift note (optional)"
                      value={notes}
                      onChange={setNotes}
                      multiline={2}
                      placeholder="Gift wrap request, gate note, or sizing question..."
                      autoComplete="off"
                    />
                  </BlockStack>
                </Card>
              </BlockStack>

              <Card>
                <BlockStack gap="300">
                  <div className="mp-eyebrow">Your Bag ({cart.item_count})</div>
                  {cart.items.map((item) => (
                    <InlineStack key={item.id} align="space-between" blockAlign="center" wrap={false}>
                      <InlineStack gap="200" blockAlign="center" wrap={false}>
                        <Thumbnail source={imageSrc(item.image || '/images/prod-silk-dress.jpg')} alt={item.product_title} size="small" />
                        <div>
                          <div style={{ fontSize: '0.88rem' }}>{item.product_title}</div>
                          <div style={{ fontSize: '0.74rem', color: 'var(--mp-ink-muted)' }}>
                            {item.color_name} · {item.size} × {item.quantity}
                          </div>
                        </div>
                      </InlineStack>
                      <span style={{ fontSize: '0.88rem', whiteSpace: 'nowrap' }}>{formatZAR(item.line_total)}</span>
                    </InlineStack>
                  ))}
                  <Divider />
                  <InlineStack align="space-between">
                    <Text as="span" tone="subdued">Subtotal</Text>
                    <Text as="span">{formatZAR(cart.subtotal)}</Text>
                  </InlineStack>
                  <InlineStack align="space-between">
                    <Text as="span" tone="subdued">Shipping</Text>
                    <Text as="span">{cart.shipping === 0 ? 'Complimentary' : formatZAR(cart.shipping)}</Text>
                  </InlineStack>
                  <Divider />
                  <BlockStack gap="200">
                    <div className="mp-eyebrow">Payment method</div>
                    <div className="mp-payment-methods">
                      {([
                        { key: 'stripe', label: 'Card (Stripe)' },
                        { key: 'ozow', label: 'Ozow Instant EFT' },
                      ] as const).map((pm) => (
                        <button
                          key={pm.key}
                          type="button"
                          onClick={() => setPaymentMethod(pm.key)}
                          className={`mp-delivery-method-btn${paymentMethod === pm.key ? ' is-active' : ''}`}
                          style={{
                            cursor: 'pointer',
                            border: '1px solid var(--mp-border)',
                            borderRadius: 8,
                            padding: '8px 10px',
                            fontSize: '0.82rem',
                            textAlign: 'left',
                            background: paymentMethod === pm.key ? 'var(--mp-blush-soft)' : 'transparent',
                          }}
                        >
                          {pm.label}
                        </button>
                      ))}
                    </div>
                  </BlockStack>
                  <Divider />
                  <InlineStack align="space-between">
                    <Text as="span" variant="headingMd">Total (ZAR)</Text>
                    <Text as="span" variant="headingLg">{formatZAR(cart.total)}</Text>
                  </InlineStack>
                  <Button submit size="large" variant="primary" fullWidth loading={submitting} icon={<Lock size={15} />}>
                    Place Order &amp; Pay {formatZAR(cart.total)}
                  </Button>
                  <Text as="p" variant="bodyXs" tone="subdued">
                    Pay by card via Stripe, or instant EFT via Ozow. Delivery to your
                    address or collection from a PEP PAXI point.
                  </Text>
                  <a
                    href="https://wa.me/27785709290"
                    target="_blank"
                    rel="noreferrer"
                    style={{ fontSize: '0.78rem', color: 'var(--mp-rose)' }}
                  >
                    Need help? Chat with the atelier on WhatsApp (078 570 9290)
                  </a>
                </BlockStack>
              </Card>
            </div>
          </form>
        </div>
      </section>
    </div>
  );
}
