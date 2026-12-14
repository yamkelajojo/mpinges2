import { useEffect, useState } from 'react';
import { Card, Badge, BlockStack, InlineStack, Text, Banner } from '@shopify/polaris';
import { api, errorMessage } from '../../lib/api';
import { statusLabel, statusTone } from '../../lib/delivery';
import { ChatPanel } from '../../components/ChatPanel';

interface Thread {
  order_id: number;
  order_number: string;
  status: string;
  customer_name: string;
  customer_email?: string;
  message_count: number;
  last_message?: string | null;
  last_at: string;
}

export function AdminChatPage() {
  const [threads, setThreads] = useState<Thread[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<Thread[]>('/admin/chats')
      .then((list) => {
        setThreads(list);
        if (list.length > 0) setActiveId(list[0].order_id);
      })
      .catch((err) => setError(errorMessage(err, 'Could not load conversations.')))
      .finally(() => setLoading(false));
  }, []);

  return (
    <BlockStack gap="400">
      <div>
        <div className="mp-eyebrow">Encrypted Concierge Inbox</div>
        <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Client Conversations</h1>
      </div>

      {error && (
        <Banner tone="critical">
          <p>{error}</p>
        </Banner>
      )}

      <div className="mp-shop-layout">
        <div style={{ minWidth: 0 }}>
          <Card>
          <BlockStack gap="200">
            {loading && threads.length === 0 && <p className="mp-eyebrow">Loading conversations…</p>}
            {!loading && threads.length === 0 && <p className="mp-eyebrow">No conversations yet.</p>}
            {threads.map((t) => (
              <div
                key={t.order_id}
                onClick={() => setActiveId(t.order_id)}
                style={{
                  padding: '0.8rem',
                  borderRadius: 4,
                  border: `1px solid ${activeId === t.order_id ? 'var(--mp-rose)' : 'var(--mp-border)'}`,
                  background: activeId === t.order_id ? 'var(--mp-blush-soft)' : 'var(--mp-surface)',
                  cursor: 'pointer',
                }}
              >
                <InlineStack align="space-between" blockAlign="center">
                  <Text as="span" variant="bodySm">{t.order_number}</Text>
                  <Badge tone={statusTone(t.status)}>{statusLabel(t.status)}</Badge>
                </InlineStack>
                <div style={{ fontSize: '0.82rem', marginTop: 2 }}>{t.customer_name}</div>
                <div
                  style={{
                    fontSize: '0.74rem',
                    color: 'var(--mp-ink-muted)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    marginTop: 4,
                  }}
                >
                  {t.last_message || 'No messages yet'}
                </div>
              </div>
            ))}
          </BlockStack>
        </Card>
        </div>

        <div style={{ minWidth: 0 }}>
          {activeId ? (
            <ChatPanel key={activeId} orderId={activeId} title={`Order #${activeId} — Concierge Thread`} height="440px" />
          ) : (
            <Card><p>Select an order thread to read decrypted messages.</p></Card>
          )}
        </div>
      </div>
    </BlockStack>
  );
}
