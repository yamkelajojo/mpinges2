import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card, Badge, BlockStack, InlineStack, Text, Button, Banner } from '@shopify/polaris';
import { ArrowRight } from 'react-feather';
import { api, errorMessage } from '../../lib/api';
import { formatDate, formatZAR } from '../../lib/format';
import { statusLabel, statusTone } from '../../lib/delivery';
import type { DashboardAggregates, Order } from '../../types';

interface DashboardData extends DashboardAggregates {
  role: string;
  metrics: {
    total_orders: number;
    pending_orders: number;
    in_transit: number;
    open_disputes: number;
    active_products: number;
    low_stock_variants: number;
    total_customers: number;
    active_chat_threads: number;
  };
  financials?: {
    gross_revenue: number;
    refunded: number;
    net_revenue: number;
    currency: string;
  };
  recent_orders: Order[];
}

function BarRow({ label, value, max }: { label: string; value: number; max: number }) {
  const pct = max > 0 ? Math.max(4, Math.round((value / max) * 100)) : 0;
  return (
    <div className="mp-bar-row">
      <span className="mp-bar-label">{label}</span>
      <div className="mp-bar-track">
        <div className="mp-bar-fill" style={{ width: `${pct}%`, maxWidth: '100%' }} />
      </div>
      <span className="mp-bar-value">{value}</span>
    </div>
  );
}

export function AdminDashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<DashboardData>('/admin/dashboard')
      .then(setData)
      .catch((err) => setError(errorMessage(err, 'Could not load the overview.')))
      .finally(() => setLoading(false));
  }, []);

  if (!data) {
    return error ? (
      <Banner tone="critical">
        <p>{error}</p>
      </Banner>
    ) : (
      <p className="mp-eyebrow">{loading ? 'Loading overview...' : 'No overview data available.'}</p>
    );
  }

  const m = data.metrics;
  const statusMax = Math.max(...data.orders_by_status.map((s) => s.count), 1);
  const categoryMax = Math.max(...data.catalog_by_category.map((c) => c.count), 1);
  const revenueMax = Math.max(...(data.revenue_by_month || []).map((r) => r.revenue), 1);

  return (
    <BlockStack gap="500">
      <div>
        <div className="mp-eyebrow">Mpinge's Fashion Boutique · {data.role} view</div>
        <h1 className="mp-section-title" style={{ fontSize: '2.4rem' }}>Atelier Overview</h1>
      </div>

      {data.financials && (
        <div className="mp-kpi-grid" style={{ gridTemplateColumns: 'repeat(3, minmax(0, 1fr))' }}>
          <div className="mp-kpi-card" style={{ background: 'var(--mp-velvet)', color: '#fff', borderColor: 'var(--mp-velvet)' }}>
            <span className="mp-eyebrow mp-eyebrow--light">Net Revenue</span>
            <span className="mp-kpi-value" style={{ color: '#fff' }}>{formatZAR(data.financials.net_revenue)}</span>
            <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.65)' }}>After refunds · ZAR</span>
          </div>
          <div className="mp-kpi-card">
            <span className="mp-eyebrow">Gross Settled</span>
            <span className="mp-kpi-value">{formatZAR(data.financials.gross_revenue)}</span>
            <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>Paid &amp; partially refunded</span>
          </div>
          <div className="mp-kpi-card">
            <span className="mp-eyebrow">Refunded</span>
            <span className="mp-kpi-value">{formatZAR(data.financials.refunded)}</span>
            <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>Dispute adjustments</span>
          </div>
        </div>
      )}

      <div className="mp-kpi-grid">
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">Total Orders</span>
          <span className="mp-kpi-value">{m.total_orders}</span>
          <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>{m.pending_orders} awaiting action</span>
        </div>
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">In Transit</span>
          <span className="mp-kpi-value">{m.in_transit}</span>
          <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>PEP PAXI parcels</span>
        </div>
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">Chat Threads</span>
          <span className="mp-kpi-value">{m.active_chat_threads}</span>
          <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>AES-256 encrypted</span>
        </div>
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">Open Disputes</span>
          <span className="mp-kpi-value">{m.open_disputes}</span>
          <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>{m.low_stock_variants} low-stock SKUs</span>
        </div>
      </div>

      <div className="mp-chart-grid">
        <Card>
          <BlockStack gap="300">
            <Text as="h2" variant="headingMd">Orders by Status</Text>
            <BlockStack gap="200">
              {data.orders_by_status.length ? (
                data.orders_by_status.map((s) => (
                  <BarRow key={s.status} label={statusLabel(s.status)} value={s.count} max={statusMax} />
                ))
              ) : (
                <span style={{ fontSize: '0.8rem', color: 'var(--mp-ink-muted)' }}>No orders yet.</span>
              )}
            </BlockStack>
          </BlockStack>
        </Card>

        <Card>
          <BlockStack gap="300">
            <Text as="h2" variant="headingMd">Active Catalog by Category</Text>
            <BlockStack gap="200">
              {data.catalog_by_category.length ? (
                data.catalog_by_category.map((c) => (
                  <BarRow key={c.category} label={c.category} value={c.count} max={categoryMax} />
                ))
              ) : (
                <span style={{ fontSize: '0.8rem', color: 'var(--mp-ink-muted)' }}>No active products.</span>
              )}
            </BlockStack>
          </BlockStack>
        </Card>
      </div>

      {data.revenue_by_month && (
        <Card>
          <BlockStack gap="300">
            <InlineStack align="space-between" blockAlign="center">
              <Text as="h2" variant="headingMd">Settled Revenue · Last 6 Months</Text>
              <Badge tone="info">ZAR</Badge>
            </InlineStack>
            <BlockStack gap="200">
              {data.revenue_by_month.map((r) => (
                <BarRow key={r.month} label={r.month} value={Math.round(r.revenue)} max={revenueMax} />
              ))}
            </BlockStack>
          </BlockStack>
        </Card>
      )}

      <div className="mp-chart-grid">
        <Card>
          <BlockStack gap="300">
            <Text as="h2" variant="headingMd">Colour Palette</Text>
            <div className="mp-palette-card">
              {data.color_palette.length ? (
                data.color_palette.map((c) => (
                  <div className="mp-palette-row" key={`${c.name}-${c.hex}`}>
                    <span className="mp-palette-dot" style={{ background: c.hex }} />
                    <span>{c.name}</span>
                    <span className="mp-bar-value">{c.variants} SKUs · {c.stock} units</span>
                  </div>
                ))
              ) : (
                <span style={{ fontSize: '0.8rem', color: 'var(--mp-ink-muted)' }}>No colourways recorded.</span>
              )}
            </div>
          </BlockStack>
        </Card>

        <Card>
          <BlockStack gap="300">
            <Text as="h2" variant="headingMd">Low Stock</Text>
            <BlockStack gap="200">
              {data.low_stock_items.length ? (
                data.low_stock_items.map((v) => (
                  <InlineStack key={v.variant_id} align="space-between" blockAlign="center" wrap={false}>
                    <InlineStack gap="200" blockAlign="center" wrap={false}>
                      <span className="mp-palette-dot" style={{ background: v.hex, width: 12, height: 12 }} />
                      <span style={{ fontSize: '0.8rem' }}>
                        {v.title} · {v.size} · {v.color}
                      </span>
                    </InlineStack>
                    <Badge tone={v.stock === 0 ? 'critical' : 'warning'}>{`${v.stock} left`}</Badge>
                  </InlineStack>
                ))
              ) : (
                <span style={{ fontSize: '0.8rem', color: 'var(--mp-ink-muted)' }}>Every SKU is well stocked.</span>
              )}
            </BlockStack>
          </BlockStack>
        </Card>
      </div>

      <Card>
        <BlockStack gap="300">
          <InlineStack align="space-between" blockAlign="center">
            <Text as="h2" variant="headingMd">Recent Orders</Text>
            <Link to="/admin/orders">
              <Button size="slim" icon={<ArrowRight size={13} />}>Manage Orders</Button>
            </Link>
          </InlineStack>
          <div className="mp-table-wrap">
            <table className="mp-table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Client</th>
                  <th>Date</th>
                  <th>Status</th>
                  <th>Total</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_orders.map((o) => (
                  <tr key={o.id}>
                    <td>
                      <Link to={`/admin/orders`} style={{ color: 'var(--mp-rose)' }}>
                        {o.order_number}
                      </Link>
                    </td>
                    <td>{o.customer_name || o.guest_name || 'Guest'}</td>
                    <td>{formatDate(o.created_at)}</td>
                    <td><Badge tone={statusTone(o.status)}>{statusLabel(o.status)}</Badge></td>
                    <td>{formatZAR(o.total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </BlockStack>
      </Card>
    </BlockStack>
  );
}
