import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card, Badge, Button, BlockStack, InlineStack, Select, Banner } from '@shopify/polaris';
import { Package, CheckCircle, Truck } from 'react-feather';
import { api } from '../../lib/api';
import { formatDate, formatZAR } from '../../lib/format';
import { isTerminalStatus, statusLabel, statusTone } from '../../lib/delivery';
import { canAccessPayouts } from '../../lib/nav';
import { useAuthStore } from '../../store/auth';
import { useCartStore } from '../../store/cart';
import type { Order } from '../../types';

export function AdminOrdersPage() {
  const user = useAuthStore((s) => s.user)!;
  const showToast = useCartStore((s) => s.showToast);
  const [orders, setOrders] = useState<Order[]>([]);
  const [filter, setFilter] = useState('all');
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const qs = filter !== 'all' ? `?status=${filter}` : '';
      const data = await api.get<Order[]>(`/admin/orders${qs}`);
      setOrders(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load orders');
    }
  }

  useEffect(() => {
    load();
  }, [filter]);

  async function runAction(id: number, fn: () => Promise<unknown>, msg: string) {
    setBusyId(id);
    setError(null);
    try {
      await fn();
      showToast(msg);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Action failed');
    } finally {
      setBusyId(null);
    }
  }

  const isOwner = canAccessPayouts(user.role);

  return (
    <BlockStack gap="400">
      <InlineStack align="space-between" blockAlign="end">
        <div>
          <div className="mp-eyebrow">Operations</div>
          <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Orders &amp; Fulfillment</h1>
        </div>
        <div style={{ width: 200 }}>
          <Select
            label="Status"
            labelInline
            value={filter}
            onChange={setFilter}
            options={[
              { label: 'All', value: 'all' },
              { label: 'Pending', value: 'pending' },
              { label: 'Paid', value: 'paid' },
              { label: 'Processing', value: 'processing' },
              { label: 'Shipped', value: 'shipped' },
              { label: 'Out for Delivery', value: 'out_for_delivery' },
              { label: 'Delivered', value: 'delivered' },
              { label: 'Cancelled', value: 'cancelled' },
            ]}
          />
        </div>
      </InlineStack>

      {error && <Banner tone="critical" onDismiss={() => setError(null)}><p>{error}</p></Banner>}

      <Card>
        <div className="mp-table-wrap">
          <table className="mp-table">
            <thead>
              <tr>
                <th>Order</th>
                <th>Client</th>
                <th>Destination</th>
                <th>Status</th>
                <th>Total</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {orders.length === 0 && (
                <tr><td colSpan={6} style={{ color: 'var(--mp-ink-muted)' }}>No orders in this view.</td></tr>
              )}
              {orders.map((o) => (
                <tr key={o.id}>
                  <td>
                    <Link to={`/account/orders/${o.id}`} style={{ color: 'var(--mp-rose)' }}>
                      {o.order_number}
                    </Link>
                    <div style={{ fontSize: '0.72rem', color: 'var(--mp-ink-muted)' }}>{formatDate(o.created_at)}</div>
                  </td>
                  <td>
                    <div>{o.customer_name || o.guest_name || 'Guest'}</div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--mp-ink-muted)' }}>{o.customer_email || o.guest_email}</div>
                  </td>
                  <td style={{ fontSize: '0.8rem' }}>
                    {o.shipping_snapshot?.city || '—'}, {o.shipping_snapshot?.state || ''}
                    {o.pep_reference && (
                      <div style={{ fontSize: '0.7rem', color: 'var(--mp-rose)' }}>{o.pep_reference}</div>
                    )}
                  </td>
                  <td><Badge tone={statusTone(o.status)}>{statusLabel(o.status)}</Badge></td>
                  <td>{formatZAR(o.total)}</td>
                  <td>
                    <InlineStack gap="150">
                      {o.status === 'pending' && isOwner && (
                        <Button
                          size="slim"
                          loading={busyId === o.id}
                          icon={<CheckCircle size={13} />}
                          onClick={() => runAction(o.id, () => api.post(`/admin/orders/${o.id}/paid`), 'Marked as paid')}
                        >
                          Mark Paid
                        </Button>
                      )}
                      {!o.delivery && o.status !== 'cancelled' && o.status !== 'pending' && (
                        <Button
                          size="slim"
                          variant="primary"
                          loading={busyId === o.id}
                          icon={<Package size={13} />}
                          onClick={() => runAction(o.id, () => api.post(`/admin/orders/${o.id}/fulfill`, {}), 'Shipment created')}
                        >
                          Fulfill
                        </Button>
                      )}
                      {o.delivery && !isTerminalStatus(o.delivery.status) && (
                        <Button
                          size="slim"
                          loading={busyId === o.id}
                          icon={<Truck size={13} />}
                          onClick={() =>
                            runAction(
                              o.id,
                              () => api.post(`/admin/orders/${o.id}/delivery`, { action: 'advance' }),
                              'Delivery status advanced',
                            )
                          }
                        >
                          Advance
                        </Button>
                      )}
                      <Link to={`/account/orders/${o.id}`}>
                        <Button size="slim" variant="tertiary">View</Button>
                      </Link>
                    </InlineStack>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </BlockStack>
  );
}
