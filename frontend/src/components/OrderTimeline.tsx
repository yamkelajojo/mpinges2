import { Badge, BlockStack, Text, InlineStack } from '@shopify/polaris';
import { Check, Clock, Package, Truck, MapPin, XCircle } from 'react-feather';
import type { DeliveryUpdate } from '../types';
import { statusLabel, statusTone } from '../lib/delivery';
import { formatDateTime } from '../lib/format';

interface Props {
  status: string;
  updates?: DeliveryUpdate[] | null;
}

const STEPS = [
  { key: 'pending', label: 'Ordered', icon: Clock },
  { key: 'paid', label: 'Paid', icon: Check },
  { key: 'processing', label: 'Atelier', icon: Package },
  { key: 'shipped', label: 'In Transit', icon: Truck },
  { key: 'out_for_delivery', label: 'Out for Delivery', icon: MapPin },
  { key: 'delivered', label: 'Delivered', icon: Check },
];

export function OrderTimeline({ status, updates }: Props) {
  if (status === 'cancelled') {
    return (
      <InlineStack gap="200" blockAlign="center">
        <XCircle size={18} color="#9e2a2b" />
        <Badge tone="critical">Cancelled</Badge>
        <Text as="span" tone="subdued">
          This order has been cancelled.
        </Text>
      </InlineStack>
    );
  }

  const currentIdx = Math.max(
    0,
    STEPS.findIndex((s) => s.key === status),
  );

  return (
    <BlockStack gap="400">
      <InlineStack align="space-between" blockAlign="center">
        <Text as="h3" variant="headingSm">
          Parcel Journey
        </Text>
        <Badge tone={statusTone(status)}>{statusLabel(status)}</Badge>
      </InlineStack>

      <div className="mp-timeline" role="list" aria-label="Order delivery progress">
        {STEPS.map((step, idx) => {
          const Icon = step.icon;
          const done = idx < currentIdx || (status === 'delivered' && idx === currentIdx);
          const current = idx === currentIdx && status !== 'delivered';
          return (
            <div
              key={step.key}
              role="listitem"
              className={`mp-timeline-step ${done ? 'done' : ''} ${current ? 'current' : ''}`}
            >
              <div className="mp-timeline-dot">
                <Icon size={13} />
              </div>
              <span
                style={{
                  fontSize: '0.68rem',
                  letterSpacing: '0.12em',
                  textTransform: 'uppercase',
                  color: done || current ? 'var(--mp-ink)' : 'var(--mp-ink-muted)',
                }}
              >
                {step.label}
              </span>
            </div>
          );
        })}
      </div>

      {updates && updates.length > 0 && (
        <div
          style={{
            borderTop: '1px solid var(--mp-border)',
            paddingTop: '1rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.75rem',
          }}
        >
          {[...updates].reverse().map((u, i) => (
            <div
              key={`${u.status}-${i}`}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                gap: '1rem',
                fontSize: '0.84rem',
                flexWrap: 'wrap',
              }}
            >
              <div>
                <Badge tone={statusTone(u.status)}>{statusLabel(u.status)}</Badge>
                {u.note && (
                  <span style={{ marginLeft: '0.6rem', color: 'var(--mp-ink-soft)' }}>{u.note}</span>
                )}
                {u.location && (
                  <div style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)', marginTop: '0.2rem' }}>
                    {u.location}
                  </div>
                )}
              </div>
              <span style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)', whiteSpace: 'nowrap' }}>
                {formatDateTime(u.at)}
              </span>
            </div>
          ))}
        </div>
      )}
    </BlockStack>
  );
}
