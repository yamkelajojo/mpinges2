import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Banner, BlockStack, Button, Card, InlineStack, Text } from '@shopify/polaris';
import { api, errorMessage } from '../lib/api';
import { formatZAR } from '../lib/format';

interface Order {
  id: number;
  order_number: string;
  status: string;
  total: number;
  currency: string;
}

/**
 * Guest order tracking.
 *
 * A guest has no account to sign in with, so the order reference printed on the
 * confirmation plus the email address used at checkout is the credential. Both
 * must match, and a miss returns the same "not found" as a wrong reference.
 */
export function TrackOrderPage() {
  const [reference, setReference] = useState('');
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [order, setOrder] = useState<Order | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setOrder(null);
    try {
      const found = await api.get<Order>(
        `/orders/lookup?reference=${encodeURIComponent(reference.trim())}&email=${encodeURIComponent(email.trim())}`,
      );
      setOrder(found);
    } catch (err) {
      setError(errorMessage(err, 'No order found for that reference and email address.'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mp-container mp-section" style={{ maxWidth: 520 }}>
      <Card>
        <BlockStack gap="400">
          <Text as="h1" variant="headingLg">Track your order</Text>
          <Text as="p" variant="bodySm" tone="subdued">
            Enter the order reference from your confirmation email and the email address you
            checked out with. No account needed.
          </Text>

          <form onSubmit={submit}>
            <BlockStack gap="300">
              <div>
                <label htmlFor="reference">Order reference</label>
                <input
                  id="reference"
                  required
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                  placeholder="MP-2026-000123"
                  style={fieldStyle}
                />
              </div>
              <div>
                <label htmlFor="email">Email address</label>
                <input
                  id="email"
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  style={fieldStyle}
                />
              </div>
              {error && <Banner tone="critical"><p>{error}</p></Banner>}
              <Button submit variant="primary" loading={submitting} fullWidth>
                Find my order
              </Button>
            </BlockStack>
          </form>

          {order && (
            <Banner tone="success" title={`Order ${order.order_number}`}>
              <p>
                Status: <strong>{order.status}</strong>. Total {formatZAR(order.total)}.
              </p>
              <p style={{ marginTop: 8 }}>
                <Link to={`/account/orders/${order.id}`}>View the full order</Link>
              </p>
            </Banner>
          )}

          <InlineStack gap="300">
            <Link to="/login">Have an account? Sign in</Link>
          </InlineStack>
        </BlockStack>
      </Card>
    </div>
  );
}

const fieldStyle: React.CSSProperties = {
  padding: '10px 12px',
  border: '1px solid var(--mp-line)',
  borderRadius: 8,
  font: 'inherit',
  width: '100%',
  marginTop: 6,
};
