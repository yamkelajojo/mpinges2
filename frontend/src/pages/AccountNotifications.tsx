import { useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { Card, Button, BlockStack, InlineStack, Text, Badge, Banner } from '@shopify/polaris';
import { Bell, Check } from 'react-feather';
import { api } from '../lib/api';
import { formatDateTime } from '../lib/format';
import { useAuthStore } from '../store/auth';
import type { NotificationItem } from '../types';

export function AccountNotificationsPage() {
  const { user, initialized } = useAuthStore();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const data = await api.get<NotificationItem[]>('/notifications');
      setItems(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load notifications');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  if (!initialized) return null;
  if (!user) return <Navigate to="/login?next=/account/notifications" replace />;

  async function markRead(id: number) {
    try {
      await api.patch(`/notifications/${id}/read`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to mark notification read');
    }
  }

  async function markAll() {
    try {
      await api.post('/notifications/read-all');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to mark notifications read');
    }
  }

  return (
    <div>
      <section className="mp-page-banner">
        <div className="mp-container">
          <InlineStack align="space-between" blockAlign="end">
            <div>
              <div className="mp-eyebrow">Client Inbox</div>
              <h1 className="mp-section-title">Notifications</h1>
            </div>
            <Button onClick={markAll} icon={<Check size={14} />}>Mark all read</Button>
          </InlineStack>
        </div>
      </section>
      <section className="mp-section" style={{ paddingTop: '2.5rem' }}>
        <div className="mp-container" style={{ maxWidth: 860 }}>
          {error && (
            <div style={{ marginBottom: '1rem' }}>
              <Banner tone="critical"><p>{error}</p></Banner>
            </div>
          )}
          {loading ? (
            <BlockStack gap="300" aria-busy="true" aria-label="Loading notifications">
              {[0, 1, 2].map((n) => (
                <Card key={n}>
                  <div className="mp-skel-card">
                    <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
                    <div className="mp-skeleton mp-skel-line mp-skel-line--lg" />
                    <div className="mp-skeleton mp-skel-line mp-skel-line--md" />
                  </div>
                </Card>
              ))}
            </BlockStack>
          ) : items.length === 0 ? (
            <Card>
              <div className="mp-state-swap" style={{ textAlign: 'center', padding: '3rem' }}>
                <Bell size={20} color="var(--mp-rose)" />
                <p style={{ color: 'var(--mp-ink-muted)' }}>You&apos;re all caught up.</p>
              </div>
            </Card>
          ) : (
            <div className="mp-state-swap">
            <BlockStack gap="300">
              {items.map((n) => {
                const orderId = n.data && typeof n.data.order_id === 'number' ? n.data.order_id : null;
                return (
                  <Card key={n.id}>
                    <InlineStack align="space-between" blockAlign="start" gap="300">
                      <BlockStack gap="100">
                        <InlineStack gap="200" blockAlign="center">
                          <Text as="h3" variant="headingSm">{n.title}</Text>
                          {!n.is_read && <Badge tone="attention">New</Badge>}
                        </InlineStack>
                        <Text as="p" variant="bodySm" tone="subdued">{n.body}</Text>
                        <Text as="p" variant="bodyXs" tone="subdued">{formatDateTime(n.created_at)}</Text>
                      </BlockStack>
                      <InlineStack gap="200">
                        {orderId && (
                          <Link to={`/account/orders/${orderId}`}>
                            <Button size="slim">View Order</Button>
                          </Link>
                        )}
                        {!n.is_read && (
                          <Button size="slim" variant="tertiary" onClick={() => markRead(n.id)}>
                            Mark read
                          </Button>
                        )}
                      </InlineStack>
                    </InlineStack>
                  </Card>
                );
              })}
            </BlockStack>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
