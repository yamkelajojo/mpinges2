import { useEffect, useState } from 'react';
import { Link, Navigate, useParams, useSearchParams } from 'react-router-dom';
import {
  Card,
  Badge,
  Button,
  BlockStack,
  InlineStack,
  Text,
  Banner,
  Divider,
  Thumbnail,
  Modal,
  TextField,
  Select,
} from '@shopify/polaris';
import { ArrowLeft, CreditCard, AlertTriangle, MapPin } from 'react-feather';
import { api, errorMessage } from '../lib/api';
import { formatDate, formatZAR } from '../lib/format';
import { imageSrc } from '../lib/images';
import { statusLabel, statusTone } from '../lib/delivery';
import { isStaff } from '../lib/nav';
import { useAuthStore } from '../store/auth';
import { useCartStore } from '../store/cart';
import { OrderTimeline } from '../components/OrderTimeline';
import { DeliveryMap } from '../components/DeliveryMap';
import { ChatPanel } from '../components/ChatPanel';
import { PaymentOverlay } from '../components/PaymentOverlay';
import type { Order } from '../types';

export function AccountOrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [params] = useSearchParams();
  const { user, initialized } = useAuthStore();
  const showToast = useCartStore((s) => s.showToast);

  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [paying, setPaying] = useState(false);
  const [disputeOpen, setDisputeOpen] = useState(false);
  const [reason, setReason] = useState('Size exchange requested');
  const [note, setNote] = useState('');
  const [submittingDispute, setSubmittingDispute] = useState(false);

  const [loadError, setLoadError] = useState<string | null>(null);
  const [pollCount, setPollCount] = useState(0);
  const POLL_INTERVAL_MS = 4000;
  const MAX_POLLS = 15;

  async function load() {
    if (!id) return;
    try {
      const data = await api.get<Order>(`/orders/${id}`);
      setOrder(data);
      setLoadError(null);
    } catch (err) {
      // A failed refresh must not silently leave the page showing stale state
      // (or a blank screen). Surface it and let the next poll retry.
      setLoadError(errorMessage(err, 'Could not load this order.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (user) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, user]);

  // Poll for a pending order's payment to clear, but not forever: an order that
  // is still pending after a minute has not been paid, and the page should stop
  // asking rather than hammer the API from an open tab.
  useEffect(() => {
    if (params.get('paid') !== '1' || !order || order.status !== 'pending') return;
    if (pollCount >= MAX_POLLS) return;
    const timer = window.setTimeout(() => {
      setPollCount((n) => n + 1);
      load();
    }, POLL_INTERVAL_MS);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params, order?.status, id, user, pollCount]);

  if (!initialized) return null;
  if (!user) return <Navigate to={`/login?next=/account/orders/${id}`} replace />;

  if (loadError && !order) {
    return (
      <div className="mp-container mp-section">
        <div className="mp-empty-state" role="alert">
          <h1 className="mp-section-title">We could not load this order</h1>
          <p>{loadError}</p>
          <button type="button" className="mp-btn mp-btn--primary mp-btn--sm" onClick={() => load()}>
            Try again
          </button>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="mp-container mp-section" aria-busy="true" aria-label="Loading order">
        <div className="mp-skel-card" style={{ maxWidth: 820 }}>
          <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
          <div className="mp-skeleton mp-skel-line" style={{ height: '2rem', width: '46%' }} />
          <div className="mp-skeleton" style={{ height: 132, marginTop: '0.6rem', borderRadius: 4 }} />
          <div className="mp-skeleton" style={{ height: 210, borderRadius: 4 }} />
        </div>
      </div>
    );
  }
  if (!order) {
    return <div className="mp-container mp-section"><p>Order not found.</p></div>;
  }

  async function handleMockPay() {
    setPaying(true);
    try {
      await api.post(`/checkout/mock-pay/${order!.id}`);
      showToast('Sandbox payment confirmed');
      await load();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Payment failed');
    } finally {
      setPaying(false);
    }
  }

  async function handleOpenDispute() {
    setSubmittingDispute(true);
    try {
      await api.post(`/orders/${order!.id}/disputes`, { reason, note });
      setDisputeOpen(false);
      setNote('');
      showToast('Dispute submitted to our atelier');
      await load();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not open dispute');
    } finally {
      setSubmittingDispute(false);
    }
  }

  const snap = order.shipping_snapshot;
  const isOwnOrder = order.customer_id === user.id;
  const justPaid = params.get('paid') === '1';

  return (
    <div className="mp-state-swap">
      <PaymentOverlay active={paying} total={order.total} mode="sandbox" />
      <section className="mp-page-banner">
        <div className="mp-container">
          <Link
            to={isStaff(user.role) ? '/admin/orders' : '/account/orders'}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.74rem', letterSpacing: '0.16em', textTransform: 'uppercase', color: 'var(--mp-rose)', marginBottom: '0.85rem' }}
          >
            <ArrowLeft size={13} /> {isStaff(user.role) ? 'Atelier Orders' : 'All Orders'}
          </Link>
          <InlineStack align="space-between" blockAlign="end" gap="300">
            <div>
              <InlineStack gap="200" blockAlign="center">
                <h1 className="mp-section-title" style={{ margin: 0 }}>{order.order_number}</h1>
                <Badge tone={statusTone(order.status)}>{statusLabel(order.status)}</Badge>
              </InlineStack>
              <p style={{ color: 'var(--mp-ink-muted)', margin: '0.35rem 0 0', fontSize: '0.88rem' }}>
                Placed {formatDate(order.created_at)}
                {order.delivery ? ` · Tracking ${order.delivery.reference}` : ''}
              </p>
            </div>
            <InlineStack gap="200">
              {order.status === 'pending' && isOwnOrder && (
                <Button variant="primary" loading={paying} onClick={handleMockPay} icon={<CreditCard size={14} />}>
                  Simulate Card Payment
                </Button>
              )}
              {isOwnOrder && (
                <Button onClick={() => setDisputeOpen(true)} icon={<AlertTriangle size={14} />}>
                  Raise Dispute / Exchange
                </Button>
              )}
            </InlineStack>
          </InlineStack>
        </div>
      </section>

      <section className="mp-section" style={{ paddingTop: '2.5rem' }}>
        <div className="mp-container">
          {justPaid && order.status === 'pending' && (
            <div className="mp-state-swap" style={{ marginBottom: '1.5rem' }}>
              <Banner tone="info" title="Confirming your payment">
                <p>Stripe is finalising your payment. This page refreshes automatically the moment it clears.</p>
              </Banner>
            </div>
          )}
          {justPaid && order.status !== 'pending' && (
            <div className="mp-state-swap" style={{ marginBottom: '1.5rem' }}>
              <Banner tone="success" title="Payment received — thank you">
                <p>Your payment has been confirmed and the atelier is preparing your parcel.</p>
              </Banner>
            </div>
          )}
          {params.get('created') && (
            <div style={{ marginBottom: '1.5rem' }}>
              <Banner tone="success" title="Your order has been received">
                <p>
                  {order.status === 'pending'
                    ? 'Live Stripe keys are not set in this sandbox, so your order is saved as pending. Click "Simulate Card Payment" above or let the seller mark it paid.'
                    : 'Thank you for shopping with Mpinge’s Fashion Boutique.'}
                </p>
              </Banner>
            </div>
          )}

          <div className="mp-two-col">
            <BlockStack gap="400">
              <Card>
                <OrderTimeline status={order.status} updates={order.delivery?.status_updates} />
              </Card>

              <Card>
                <BlockStack gap="300">
                  <InlineStack gap="200" blockAlign="center">
                    <MapPin size={15} color="var(--mp-rose)" />
                    <Text as="h3" variant="headingSm">Delivery Destination &amp; Map</Text>
                  </InlineStack>
                  <DeliveryMap
                    lat={snap?.lat}
                    lng={snap?.lng}
                    address={snap?.formatted}
                    label={snap?.recipient_name || order.customer_name || 'Recipient'}
                  />
                </BlockStack>
              </Card>

              <ChatPanel orderId={order.id} />
            </BlockStack>

            <BlockStack gap="400">
              <Card>
                <BlockStack gap="300">
                  <div className="mp-eyebrow">Garments</div>
                  {order.items.map((item) => (
                    <InlineStack key={item.id} align="space-between" blockAlign="center" wrap={false}>
                      <InlineStack gap="200" blockAlign="center" wrap={false}>
                        <Thumbnail source={imageSrc(item.image_snapshot || '/images/prod-silk-dress.jpg')} alt={item.title_snapshot} size="small" />
                        <div>
                          <div style={{ fontSize: '0.9rem' }}>{item.title_snapshot}</div>
                          <div style={{ fontSize: '0.74rem', color: 'var(--mp-ink-muted)' }}>
                            {item.color_snapshot} · {item.size_snapshot} × {item.quantity}
                          </div>
                        </div>
                      </InlineStack>
                      <span>{formatZAR(item.line_total)}</span>
                    </InlineStack>
                  ))}
                  <Divider />
                  <InlineStack align="space-between">
                    <Text as="span" tone="subdued">Subtotal</Text>
                    <Text as="span">{formatZAR(order.subtotal)}</Text>
                  </InlineStack>
                  <InlineStack align="space-between">
                    <Text as="span" tone="subdued">PEP PAXI Delivery</Text>
                    <Text as="span">{order.shipping === 0 ? 'Complimentary' : formatZAR(order.shipping)}</Text>
                  </InlineStack>
                  <Divider />
                  <InlineStack align="space-between">
                    <Text as="span" variant="headingMd">Total</Text>
                    <Text as="span" variant="headingLg">{formatZAR(order.total)}</Text>
                  </InlineStack>
                </BlockStack>
              </Card>

              {order.payment && (
                <Card>
                  <BlockStack gap="200">
                    <div className="mp-eyebrow">Payment</div>
                    <InlineStack align="space-between">
                      <Text as="span" tone="subdued">Status</Text>
                      <Badge tone={statusTone(order.payment.status)}>{order.payment.status}</Badge>
                    </InlineStack>
                    <InlineStack align="space-between">
                      <Text as="span" tone="subdued">Method</Text>
                      <Text as="span">{order.payment.method.toUpperCase()}</Text>
                    </InlineStack>
                    {order.payment.refunded_amount > 0 && (
                      <InlineStack align="space-between">
                        <Text as="span" tone="subdued">Refunded</Text>
                        <Text as="span">{formatZAR(order.payment.refunded_amount)}</Text>
                      </InlineStack>
                    )}
                  </BlockStack>
                </Card>
              )}

              {order.notes && (
                <Card>
                  <BlockStack gap="150">
                    <div className="mp-eyebrow">Atelier Note</div>
                    <Text as="p" variant="bodySm">{order.notes}</Text>
                  </BlockStack>
                </Card>
              )}

              {order.disputes.length > 0 && (
                <Card>
                  <BlockStack gap="300">
                    <div className="mp-eyebrow">Disputes &amp; Exchanges</div>
                    {order.disputes.map((d) => (
                      <div key={d.id} style={{ borderTop: '1px solid var(--mp-border)', paddingTop: '0.6rem' }}>
                        <InlineStack align="space-between">
                          <Text as="span" variant="bodySm">{d.reason}</Text>
                          <Badge tone={statusTone(d.status)}>{d.status}</Badge>
                        </InlineStack>
                        {d.note && <Text as="p" variant="bodyXs" tone="subdued">{d.note}</Text>}
                        {d.resolution && (
                          <Text as="p" variant="bodyXs">
                            Resolution: {d.resolution}
                            {d.refund_amount ? ` (${formatZAR(d.refund_amount)})` : ''}
                            {d.resolution_note ? ` — ${d.resolution_note}` : ''}
                          </Text>
                        )}
                      </div>
                    ))}
                  </BlockStack>
                </Card>
              )}
            </BlockStack>
          </div>
        </div>
      </section>

      <Modal
        open={disputeOpen}
        onClose={() => setDisputeOpen(false)}
        title="Open Dispute or Exchange Request"
        primaryAction={{ content: 'Submit Request', onAction: handleOpenDispute, loading: submittingDispute }}
        secondaryActions={[{ content: 'Cancel', onAction: () => setDisputeOpen(false) }]}
      >
        <Modal.Section>
          <BlockStack gap="300">
            <Select
              label="Reason"
              value={reason}
              onChange={setReason}
              options={[
                'Size exchange requested',
                'Garment defect or damage',
                'Wrong item received',
                'Parcel delayed or missing',
                'Other enquiry',
              ]}
            />
            <TextField
              label="Details"
              value={note}
              onChange={setNote}
              multiline={3}
              placeholder="Tell us how we can make this right..."
              autoComplete="off"
            />
          </BlockStack>
        </Modal.Section>
      </Modal>
    </div>
  );
}
