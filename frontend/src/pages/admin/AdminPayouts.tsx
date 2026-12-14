import { useEffect, useState } from 'react';
import { Card, Badge, BlockStack, Banner } from '@shopify/polaris';
import { api, errorMessage } from '../../lib/api';
import { formatDateTime, formatZAR } from '../../lib/format';
import { statusTone } from '../../lib/delivery';

interface PayoutsResp {
  currency: string;
  stripe_connected: boolean;
  summary: {
    gross: number;
    refunded: number;
    processing_fees: number;
    net_available: number;
    pending_payments: number;
  };
  transactions: {
    id: number;
    order_id: number;
    order_number: string;
    stripe_id?: string | null;
    amount: number;
    refunded_amount: number;
    status: string;
    method: string;
    paid_at?: string | null;
    created_at: string;
  }[];
}

export function AdminPayoutsPage() {
  const [data, setData] = useState<PayoutsResp | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<PayoutsResp>('/admin/payouts')
      .then(setData)
      .catch((err) => setError(errorMessage(err, 'Could not load the ledger.')))
      .finally(() => setLoading(false));
  }, []);

  if (!data) {
    return error ? (
      <Banner tone="critical">
        <p>{error}</p>
      </Banner>
    ) : (
      <p className="mp-eyebrow">{loading ? 'Loading ledger...' : 'No ledger data available.'}</p>
    );
  }

  return (
    <BlockStack gap="400">
      <div>
        <div className="mp-eyebrow">Finance · Owner Only</div>
        <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Payouts &amp; Ledger</h1>
      </div>

      {!data.stripe_connected && (
        <Banner tone="info" title="Stripe sandbox mode">
          <p>Set <code>STRIPE_SECRET</code> and <code>STRIPE_WEBHOOK_SECRET</code> in <code>.env</code> to enable live Stripe Checkout and automated bank payouts.</p>
        </Banner>
      )}

      <div className="mp-kpi-grid">
        <div className="mp-kpi-card" style={{ background: 'var(--mp-velvet)', color: '#fff' }}>
          <span className="mp-eyebrow mp-eyebrow--light">Net Available</span>
          <span className="mp-kpi-value" style={{ color: '#fff' }}>{formatZAR(data.summary.net_available)}</span>
        </div>
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">Gross Settled</span>
          <span className="mp-kpi-value">{formatZAR(data.summary.gross)}</span>
        </div>
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">Est. Fees (2.9%)</span>
          <span className="mp-kpi-value">{formatZAR(data.summary.processing_fees)}</span>
        </div>
        <div className="mp-kpi-card">
          <span className="mp-eyebrow">Pending</span>
          <span className="mp-kpi-value">{formatZAR(data.summary.pending_payments)}</span>
        </div>
      </div>

      <Card>
        <div className="mp-table-wrap">
          <table className="mp-table">
            <thead>
              <tr>
                <th>Order</th>
                <th>Method</th>
                <th>Reference</th>
                <th>Status</th>
                <th>Amount</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody>
              {data.transactions.map((tx) => (
                <tr key={tx.id}>
                  <td>{tx.order_number}</td>
                  <td style={{ textTransform: 'uppercase', fontSize: '0.75rem' }}>{tx.method}</td>
                  <td style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)' }}>{tx.stripe_id || '—'}</td>
                  <td><Badge tone={statusTone(tx.status)}>{tx.status}</Badge></td>
                  <td>{formatZAR(tx.amount)}</td>
                  <td style={{ fontSize: '0.78rem' }}>{formatDateTime(tx.paid_at || tx.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </BlockStack>
  );
}
