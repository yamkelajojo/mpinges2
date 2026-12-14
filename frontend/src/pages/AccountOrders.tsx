import { useEffect, useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { Card, Badge, Button, BlockStack, InlineStack, Text, Thumbnail } from '@shopify/polaris';
import { Package, MessageCircle, LogOut, Bell, Shield, ArrowRight } from 'react-feather';
import { api } from '../lib/api';
import { formatDate, formatZAR } from '../lib/format';
import { imageSrc } from '../lib/images';
import { statusLabel, statusTone } from '../lib/delivery';
import { isStaff } from '../lib/nav';
import { useAuthStore } from '../store/auth';
import type { Order } from '../types';

export function AccountOrdersPage() {
  const { user, initialized, logout } = useAuthStore();
  const navigate = useNavigate();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) return;
    api
      .get<Order[]>('/orders')
      .then(setOrders)
      .finally(() => setLoading(false));
  }, [user]);

  if (!initialized) return null;
  if (!user) return <Navigate to="/login?next=/account/orders" replace />;

  return (
    <div>
      <section className="mp-page-banner">
        <div className="mp-container">
          <InlineStack align="space-between" blockAlign="end" gap="400">
            <div>
              <div className="mp-eyebrow">My Account · {user.role}</div>
              <h1 className="mp-section-title">Welcome, {user.name}</h1>
              <p style={{ color: 'var(--mp-ink-muted)', margin: '0.35rem 0 0', fontSize: '0.9rem' }}>{user.email}</p>
            </div>
            <InlineStack gap="200">
              {isStaff(user.role) && (
                <Link to="/admin">
                  <Button variant="primary" icon={<Shield size={14} />}>Atelier Admin</Button>
                </Link>
              )}
              <Link to="/account/notifications">
                <Button icon={<Bell size={14} />}>Notifications</Button>
              </Link>
              <Button
                icon={<LogOut size={14} />}
                onClick={() => {
                  logout();
                  navigate('/');
                }}
              >
                Sign Out
              </Button>
            </InlineStack>
          </InlineStack>
        </div>
      </section>

      <section className="mp-section" style={{ paddingTop: '2.5rem' }}>
        <div className="mp-container">
          {loading ? (
            <BlockStack gap="400" aria-busy="true" aria-label="Loading orders">
              {[0, 1, 2].map((n) => (
                <Card key={n}>
                  <div className="mp-skel-card">
                    <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
                    <div className="mp-skeleton mp-skel-line mp-skel-line--lg" />
                    <div className="mp-skeleton" style={{ height: 58, borderRadius: 4 }} />
                  </div>
                </Card>
              ))}
            </BlockStack>
          ) : orders.length === 0 ? (
            <Card>
              <div className="mp-state-swap" style={{ textAlign: 'center', padding: '4rem 1rem' }}>
                <div className="mp-pillar-icon" style={{ margin: '0 auto 1rem' }}>
                  <Package size={18} />
                </div>
                <h2 className="mp-serif" style={{ fontSize: '1.9rem', margin: '0 0 0.5rem' }}>No orders yet</h2>
                <p style={{ color: 'var(--mp-ink-muted)', marginBottom: '1.5rem' }}>
                  Your curated parcels, PEP PAXI tracking, and encrypted concierge threads will appear here.
                </p>
                <Link to="/shop" className="mp-btn mp-btn--primary">Start Shopping</Link>
              </div>
            </Card>
          ) : (
            <div className="mp-state-swap">
            <BlockStack gap="400">
              {orders.map((order) => (
                <Card key={order.id}>
                  <BlockStack gap="300">
                    <InlineStack align="space-between" blockAlign="center" gap="300">
                      <div>
                        <InlineStack gap="200" blockAlign="center">
                          <Text as="h3" variant="headingMd">{order.order_number}</Text>
                          <Badge tone={statusTone(order.status)}>{statusLabel(order.status)}</Badge>
                          {order.chat_count > 0 && (
                            <Badge tone="info">{`${order.chat_count} encrypted msg${order.chat_count > 1 ? 's' : ''}`}</Badge>
                          )}
                        </InlineStack>
                        <Text as="p" variant="bodyXs" tone="subdued">
                          Placed {formatDate(order.created_at)}
                          {order.pep_reference ? ` · Ref ${order.pep_reference}` : ''}
                          {isStaff(user.role) && order.customer_name ? ` · ${order.customer_name}` : ''}
                        </Text>
                      </div>
                      <InlineStack gap="300" blockAlign="center">
                        <span style={{ fontSize: '1.15rem' }}>{formatZAR(order.total)}</span>
                        <Link to={`/account/orders/${order.id}`}>
                          <Button variant="primary" size="slim" icon={<ArrowRight size={13} />}>
                            Track &amp; Chat
                          </Button>
                        </Link>
                      </InlineStack>
                    </InlineStack>

                    <InlineStack gap="300">
                      {order.items.map((item) => (
                        <InlineStack key={item.id} gap="200" blockAlign="center">
                          <Thumbnail
                            source={imageSrc(item.image_snapshot || '/images/prod-silk-dress.jpg')}
                            alt={item.title_snapshot}
                            size="small"
                          />
                          <div style={{ fontSize: '0.82rem' }}>
                            <div>{item.title_snapshot}</div>
                            <div style={{ color: 'var(--mp-ink-muted)', fontSize: '0.72rem' }}>
                              {item.color_snapshot} · {item.size_snapshot} × {item.quantity}
                            </div>
                          </div>
                        </InlineStack>
                      ))}
                    </InlineStack>

                    {order.disputes.length > 0 && (
                      <InlineStack gap="200" blockAlign="center">
                        <MessageCircle size={13} color="var(--mp-rose)" />
                        <Text as="span" variant="bodyXs" tone="subdued">
                          Dispute: {order.disputes[0].reason} ({order.disputes[0].status})
                        </Text>
                      </InlineStack>
                    )}
                  </BlockStack>
                </Card>
              ))}
            </BlockStack>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
