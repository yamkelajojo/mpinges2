import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card, Badge, Button, BlockStack, InlineStack, Text, Banner, Modal, Select, TextField } from '@shopify/polaris';
import { api, errorMessage } from '../../lib/api';
import { formatDate, formatZAR } from '../../lib/format';
import { statusTone } from '../../lib/delivery';
import { canAccessPayouts } from '../../lib/nav';
import { useAuthStore } from '../../store/auth';
import { useCartStore } from '../../store/cart';
import type { Dispute } from '../../types';

export function AdminDisputesPage() {
  const user = useAuthStore((s) => s.user)!;
  const showToast = useCartStore((s) => s.showToast);
  const [disputes, setDisputes] = useState<Dispute[]>([]);
  const [active, setActive] = useState<Dispute | null>(null);
  const [resolution, setResolution] = useState<'refund' | 'partial' | 'reject'>('partial');
  const [refundAmount, setRefundAmount] = useState('250');
  const [resNote, setResNote] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const canResolve = canAccessPayouts(user.role);

  async function load() {
    setLoading(true);
    try {
      setDisputes(await api.get<Dispute[]>('/disputes'));
      setError('');
    } catch (err) {
      setError(errorMessage(err, 'Could not load disputes.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleResolve() {
    if (!active) return;
    setError('');
    try {
      await api.patch(`/disputes/${active.id}`, {
        resolution,
        refund_amount: resolution === 'partial' ? Number(refundAmount) : undefined,
        resolution_note: resNote || undefined,
      });
      setActive(null);
      setResNote('');
      showToast('Dispute resolved');
      await load();
    } catch (err) {
      setError(errorMessage(err, 'Could not resolve the dispute.'));
    }
  }

  return (
    <BlockStack gap="400">
      <div>
        <div className="mp-eyebrow">Client Care</div>
        <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Disputes &amp; Exchanges</h1>
      </div>

      {error && (
        <Banner tone="critical" onDismiss={() => setError('')}>
          <p>{error}</p>
        </Banner>
      )}

      {!canResolve && (
        <Banner tone="info" title="Read-only for Supervisors">
          <p>Only the Seller/Owner or Developer can issue refunds or resolve disputes.</p>
        </Banner>
      )}

      <BlockStack gap="300">
        {loading && disputes.length === 0 && <p className="mp-eyebrow">Loading disputes…</p>}
        {disputes.map((d) => (
          <Card key={d.id}>
            <InlineStack align="space-between" blockAlign="start" gap="300">
              <BlockStack gap="100">
                <InlineStack gap="200" blockAlign="center">
                  <Text as="h3" variant="headingSm">{d.reason}</Text>
                  <Badge tone={statusTone(d.status)}>{d.status}</Badge>
                  {d.resolution && <Badge>{d.resolution}</Badge>}
                </InlineStack>
                <Text as="p" variant="bodySm" tone="subdued">{d.note}</Text>
                <Text as="p" variant="bodyXs" tone="subdued">
                  Order #{d.order_id} · Opened {formatDate(d.created_at)}
                  {d.refund_amount ? ` · Refunded ${formatZAR(d.refund_amount)}` : ''}
                </Text>
              </BlockStack>
              <InlineStack gap="200">
                <Link to={`/account/orders/${d.order_id}`}>
                  <Button size="slim">View Order</Button>
                </Link>
                {canResolve && d.status !== 'resolved' && (
                  <Button size="slim" variant="primary" onClick={() => setActive(d)}>
                    Resolve
                  </Button>
                )}
              </InlineStack>
            </InlineStack>
          </Card>
        ))}
      </BlockStack>

      <Modal
        open={Boolean(active)}
        onClose={() => setActive(null)}
        title="Resolve Dispute"
        primaryAction={{ content: 'Confirm Resolution', onAction: handleResolve }}
        secondaryActions={[{ content: 'Cancel', onAction: () => setActive(null) }]}
      >
        <Modal.Section>
          <BlockStack gap="300">
            <Select
              label="Outcome"
              value={resolution}
              onChange={(v) => setResolution(v as 'refund' | 'partial' | 'reject')}
              options={[
                { label: 'Full refund', value: 'refund' },
                { label: 'Partial refund / credit', value: 'partial' },
                { label: 'Reject request', value: 'reject' },
              ]}
            />
            {resolution === 'partial' && (
              <TextField
                label="Refund amount (ZAR)"
                type="number"
                value={refundAmount}
                onChange={setRefundAmount}
                autoComplete="off"
              />
            )}
            <TextField
              label="Resolution note to client"
              value={resNote}
              onChange={setResNote}
              multiline={3}
              autoComplete="off"
            />
          </BlockStack>
        </Modal.Section>
      </Modal>
    </BlockStack>
  );
}
