import { useEffect, useState } from 'react';
import { Card, Badge, Button, BlockStack, InlineStack, Text, TextField, Banner } from '@shopify/polaris';
import { Truck } from 'react-feather';
import { api, errorMessage } from '../../lib/api';
import { isTerminalStatus, statusLabel, statusTone } from '../../lib/delivery';
import { useCartStore } from '../../store/cart';
import { DeliveryMap } from '../../components/DeliveryMap';
import { OrderTimeline } from '../../components/OrderTimeline';
import type { Order } from '../../types';

interface DeliveriesResp {
  adapters: { key: string; label: string; ready: boolean; description: string }[];
  active_adapter: string;
  orders: Order[];
}

export function AdminDeliveryPage() {
  const showToast = useCartStore((s) => s.showToast);
  const [data, setData] = useState<DeliveriesResp | null>(null);
  const [selected, setSelected] = useState<Order | null>(null);
  const [refInput, setRefInput] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get<DeliveriesResp>('/admin/deliveries');
      setData(res);
      setError('');
      if (res.orders.length > 0) {
        const match = selected ? res.orders.find((o) => o.id === selected.id) : res.orders[0];
        const next = match || res.orders[0];
        setSelected(next);
        setRefInput(next.delivery?.reference || '');
      }
    } catch (err) {
      setError(errorMessage(err, 'Could not load deliveries.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function advance(orderId: number) {
    setError('');
    try {
      await api.post(`/admin/orders/${orderId}/delivery`, { action: 'advance' });
      showToast('Parcel advanced to next stage');
      await load();
    } catch (err) {
      setError(errorMessage(err, 'Could not advance the parcel.'));
    }
  }

  async function saveRef(orderId: number) {
    if (!refInput.trim()) return;
    setError('');
    try {
      await api.post(`/admin/orders/${orderId}/delivery`, { reference: refInput.trim() });
      showToast('PEP PAXI reference updated');
      await load();
    } catch (err) {
      setError(errorMessage(err, 'Could not update the reference.'));
    }
  }

  if (!data) return <p className="mp-eyebrow">{loading ? 'Loading dispatches...' : 'No dispatch data available.'}</p>;

  return (
    <BlockStack gap="400">
      <div>
        <div className="mp-eyebrow">Logistics · PEP PAXI Adapter</div>
        <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Delivery &amp; Tracking</h1>
      </div>

      {error && (
        <Banner tone="critical" onDismiss={() => setError('')}>
          <p>{error}</p>
        </Banner>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
        {data.adapters.map((a) => (
          <Card key={a.key}>
            <BlockStack gap="150">
              <InlineStack align="space-between" blockAlign="center">
                <Text as="h3" variant="headingSm">{a.label}</Text>
                <Badge tone={a.ready ? 'success' : 'attention'}>
                  {a.key === data.active_adapter ? 'Active' : a.ready ? 'Ready' : 'Placeholder'}
                </Badge>
              </InlineStack>
              <Text as="p" variant="bodyXs" tone="subdued">{a.description}</Text>
            </BlockStack>
          </Card>
        ))}
      </div>

      <div className="mp-two-col">
        <Card>
          <BlockStack gap="300">
            <Text as="h2" variant="headingMd">Active Shipments ({data.orders.length})</Text>
            {data.orders.map((o) => (
              <div
                key={o.id}
                onClick={() => {
                  setSelected(o);
                  setRefInput(o.delivery?.reference || '');
                }}
                style={{
                  padding: '0.9rem',
                  borderRadius: 4,
                  border: `1px solid ${selected?.id === o.id ? 'var(--mp-rose)' : 'var(--mp-border)'}`,
                  background: selected?.id === o.id ? 'var(--mp-blush-soft)' : 'var(--mp-surface)',
                  cursor: 'pointer',
                }}
              >
                <InlineStack align="space-between" blockAlign="center">
                  <div>
                    <div style={{ fontSize: '0.9rem' }}>{o.order_number} · {o.delivery?.reference}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>
                      {o.customer_name} — {o.shipping_snapshot?.city}
                    </div>
                  </div>
                  <Badge tone={statusTone(o.delivery?.status || o.status)}>
                    {statusLabel(o.delivery?.status || o.status)}
                  </Badge>
                </InlineStack>
              </div>
            ))}
          </BlockStack>
        </Card>

        {selected && selected.delivery && (
          <BlockStack gap="400">
            <Card>
              <BlockStack gap="300">
                <InlineStack align="space-between" blockAlign="center">
                  <Text as="h3" variant="headingMd">{selected.order_number}</Text>
                  {!isTerminalStatus(selected.delivery.status) && (
                    <Button variant="primary" size="slim" icon={<Truck size={13} />} onClick={() => advance(selected.id)}>
                      Advance Status
                    </Button>
                  )}
                </InlineStack>
                <InlineStack gap="200" blockAlign="end">
                  <div style={{ flex: 1 }}>
                    <TextField
                      label="PEP PAXI Reference"
                      value={refInput}
                      onChange={setRefInput}
                      autoComplete="off"
                    />
                  </div>
                  <Button onClick={() => saveRef(selected.id)}>Save</Button>
                </InlineStack>
                <OrderTimeline status={selected.delivery.status} updates={selected.delivery.status_updates} />
              </BlockStack>
            </Card>
            <Card>
              <DeliveryMap
                lat={selected.shipping_snapshot?.lat}
                lng={selected.shipping_snapshot?.lng}
                address={selected.shipping_snapshot?.formatted}
                label={selected.customer_name || 'Recipient'}
              />
            </Card>
          </BlockStack>
        )}
      </div>
    </BlockStack>
  );
}
