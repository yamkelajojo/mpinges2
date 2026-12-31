import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Banner, BlockStack, Button, Card, InlineStack, Text } from '@shopify/polaris';
import { Lock, CheckCircle } from 'react-feather';
import { api } from '../lib/api';
import { errorMessage } from '../lib/api';

interface Completion {
  order_id: number;
  order_number: string;
  status: string;
}

/**
 * The simulated Ozow hosted-payment page.
 *
 * Ozow is a redirect rail: the buyer is sent to the bank and comes back. This
 * page stands in for that redirect in the prototype. It is only ever served by
 * the backend when the simulation is active (sandbox + no Ozow credentials), so
 * reaching it in production is not possible.
 */
export function OzowCheckoutPage() {
  const { reference = '' } = useParams<{ reference: string }>();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Completion | null>(null);

  useEffect(() => {
    if (!reference) navigate('/', { replace: true });
  }, [reference, navigate]);

  async function complete() {
    setSubmitting(true);
    setError(null);
    try {
      const data = await api.post<Completion>(`/checkout/ozow/${reference}/complete`, {
        reference,
        status: 'success',
      });
      setResult(data);
    } catch (err) {
      setError(errorMessage(err, 'The payment could not be completed.'));
    } finally {
      setSubmitting(false);
    }
  }

  async function cancel() {
    setSubmitting(true);
    setError(null);
    try {
      const data = await api.post<Completion>(`/checkout/ozow/${reference}/cancel`, {});
      navigate(`/account/orders/${data.order_id}?pending=1`);
    } catch (err) {
      setError(errorMessage(err, 'The payment could not be cancelled.'));
    } finally {
      setSubmitting(false);
    }
  }

  if (result) {
    return (
      <div className="mp-container mp-section" style={{ maxWidth: 640 }}>
        <Card>
          <BlockStack gap="400">
            <div className="mp-eyebrow">Payment received</div>
            <h1 className="mp-section-title">Thank you — your order is confirmed</h1>
            <Banner tone="success" title={`Order ${result.order_number}`}>
              <p>
                Your instant EFT payment was received. Order status: <strong>{result.status}</strong>.
              </p>
            </Banner>
            <InlineStack gap="300">
              <Link to={`/account/orders/${result.order_id}`} className="mp-btn mp-btn--primary mp-btn--sm">
                View order
              </Link>
              <Link to="/shop" className="mp-btn mp-btn--outline mp-btn--sm">
                Continue shopping
              </Link>
            </InlineStack>
          </BlockStack>
        </Card>
      </div>
    );
  }

  return (
    <div className="mp-container mp-section" style={{ maxWidth: 560 }}>
      <Card>
        <BlockStack gap="400">
          <InlineStack gap="200" blockAlign="center">
            <CheckCircle size={18} color="var(--mp-rose)" />
            <Text as="h2" variant="headingMd">Ozow · Instant EFT</Text>
          </InlineStack>

          <Banner tone="info" title="Sandbox simulation">
            <p>
              This is a prototype of the Ozow hosted payment page. No money moves and no bank
              connection is made. Completing it marks the order paid so the rest of the
              lifecycle can be exercised.
            </p>
          </Banner>

          {error && <Banner tone="critical"><p>{error}</p></Banner>}

          <BlockStack gap="150">
            <Text as="p" variant="bodySm" tone="subdued">Payment reference</Text>
            <Text as="p" variant="headingSm">{reference}</Text>
          </BlockStack>

          <BlockStack gap="200">
            <Button
              variant="primary"
              size="large"
              fullWidth
              loading={submitting}
              onClick={complete}
              icon={<Lock size={15} />}
            >
              Complete payment
            </Button>
            <Button fullWidth disabled={submitting} onClick={cancel}>
              Cancel and return
            </Button>
          </BlockStack>

          <Text as="p" variant="bodyXs" tone="subdued">
            Your order stays pending until the payment is confirmed.
          </Text>
        </BlockStack>
      </Card>
    </div>
  );
}
