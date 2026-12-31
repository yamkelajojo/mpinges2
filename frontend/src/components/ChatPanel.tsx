import { useEffect, useRef, useState } from 'react';
import { Card, Scrollable, TextField, Button, BlockStack, InlineStack, Text, Badge } from '@shopify/polaris';
import { Lock, Send } from 'react-feather';
import { api } from '../lib/api';
import { formatDateTime } from '../lib/format';
import { useAuthStore } from '../store/auth';
import type { ChatMessage } from '../types';

interface Props {
  orderId: number;
  title?: string;
  height?: string;
}

export function ChatPanel({ orderId, title = 'Private Order Concierge', height = '320px' }: Props) {
  const user = useAuthStore((s) => s.user);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [connected, setConnected] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const stableKeys = useRef(new Map<number, string>());

  async function load() {
    try {
      const data = await api.get<ChatMessage[]>(`/orders/${orderId}/chat`);
      setMessages(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load messages');
    }
  }

  useEffect(() => {
    load();

    // WebSocket first: live messages arrive without polling. Polling is the
    // fallback for when the socket is unavailable (an older proxy, a closed
    // tab) or drops, and it is only started when the socket is not connected so
    // the two do not race each other.
    let ws: WebSocket | null = null;
    let pollTimer: number | null = null;
    let closed = false;

    const startPolling = () => {
      if (closed || pollTimer !== null) return;
      pollTimer = window.setInterval(load, 6000);
    };
    const stopPolling = () => {
      if (pollTimer !== null) {
        window.clearInterval(pollTimer);
        pollTimer = null;
      }
    };

    try {
      const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
      // No token in the query string: it would land in proxy logs and browser
      // history. The HttpOnly session cookie authenticates the socket.
      ws = new WebSocket(`${proto}://${window.location.host}/api/v1/ws/orders/${orderId}/chat`);
      ws.onopen = () => {
        setConnected(true);
        stopPolling();
      };
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data);
          if (parsed.event === 'chat.message' && parsed.message) {
            setMessages((prev) =>
              prev.some((m) => m.id === parsed.message.id) ? prev : [...prev, parsed.message],
            );
          }
        } catch {
          // ignore
        }
      };
      ws.onerror = () => {
        setConnected(false);
        startPolling();
      };
      ws.onclose = () => {
        if (closed) return;
        setConnected(false);
        // The socket went away; keep the conversation usable by polling.
        startPolling();
      };
    } catch {
      setConnected(false);
      startPolling();
    }

    return () => {
      closed = true;
      stopPolling();
      ws?.close();
    };
  }, [orderId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length]);

  async function handleSend() {
    const text = draft.trim();
    if (!text || !user) return;
    setSending(true);
    setDraft('');
    const optimistic: ChatMessage = {
      id: -Date.now(),
      order_id: orderId,
      sender_id: user.id,
      sender_name: user.name,
      sender_role: user.role,
      body: text,
      encrypted: true,
      created_at: new Date().toISOString(),
    };
    stableKeys.current.set(optimistic.id, `pending-${optimistic.id}`);
    setMessages((prev) => [...prev, optimistic]);
    try {
      const saved = await api.post<ChatMessage>(`/orders/${orderId}/chat`, { body: text });
      const pendingKey = stableKeys.current.get(optimistic.id);
      if (pendingKey) stableKeys.current.set(saved.id, pendingKey);
      stableKeys.current.delete(optimistic.id);
      setMessages((prev) => prev.map((m) => (m.id === optimistic.id ? saved : m)));
    } catch (err) {
      stableKeys.current.delete(optimistic.id);
      setMessages((prev) => prev.filter((m) => m.id !== optimistic.id));
      setDraft(text);
      setError(err instanceof Error ? err.message : 'Failed to send');
    } finally {
      setSending(false);
    }
  }

  return (
    <Card>
      <BlockStack gap="300">
        <InlineStack align="space-between" blockAlign="center">
          <InlineStack gap="200" blockAlign="center">
            <Lock size={14} color="var(--mp-rose)" />
            <Text as="h3" variant="headingSm">
              {title}
            </Text>
          </InlineStack>
          <InlineStack gap="200" blockAlign="center">
            <Badge tone={connected ? "success" : "attention"}>
              {connected ? "Live" : "Polling"}
            </Badge>
            <Badge tone="info">AES-256-GCM</Badge>
          </InlineStack>
        </InlineStack>

        <Text as="p" variant="bodyXs" tone="subdued">
          Messages are encrypted at rest with a unique 96-bit nonce and decrypted only for you and authorised atelier staff.
        </Text>

        {error && (
          <Text as="p" variant="bodySm" tone="critical">
            {error}
          </Text>
        )}

        <Scrollable style={{ height, padding: '0.5rem 0.25rem' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {messages.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '2.5rem 1rem', color: 'var(--mp-ink-muted)', fontSize: '0.85rem' }}>
                No messages yet. Write to our atelier concierge about sizing, gift wrapping, or delivery instructions.
              </div>
            ) : (
              messages.map((m) => {
                const mine = user && m.sender_id === user.id;
                return (
                  <div key={stableKeys.current.get(m.id) ?? m.id} style={{ display: 'flex', flexDirection: 'column' }}>
                    <div className={`mp-chat-bubble ${mine ? 'mp-chat-bubble--mine' : 'mp-chat-bubble--other'}`}>
                      <div className="mp-chat-bubble-text">{m.body}</div>
                    </div>
                    <span
                      style={{
                        fontSize: '0.68rem',
                        color: 'var(--mp-ink-muted)',
                        marginTop: '0.2rem',
                        alignSelf: mine ? 'flex-end' : 'flex-start',
                        letterSpacing: '0.04em',
                      }}
                    >
                      {m.sender_name} ({m.sender_role}) · {formatDateTime(m.created_at)}
                    </span>
                  </div>
                );
              })
            )}
            <div ref={bottomRef} />
          </div>
        </Scrollable>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
        >
          <InlineStack gap="200" blockAlign="end" wrap={false}>
            <div style={{ flex: 1 }}>
              <TextField
                label="Message"
                labelHidden
                placeholder="Write a private encrypted note..."
                value={draft}
                onChange={setDraft}
                autoComplete="off"
              />
            </div>
            <Button variant="primary" submit loading={sending} disabled={!draft.trim()} icon={<Send size={14} />}>
              Send
            </Button>
          </InlineStack>
        </form>
      </BlockStack>
    </Card>
  );
}
