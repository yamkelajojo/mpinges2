import { useLocation, useNavigate } from 'react-router-dom';
import { Badge, BlockStack, Text } from '@shopify/polaris';
import {
  Grid,
  ShoppingBag,
  Truck,
  MessageCircle,
  Tag,
  CreditCard,
  Settings,
  Users,
  AlertTriangle,
  ArrowLeft,
  type Icon as FeatherIcon,
} from 'react-feather';
import { adminNavFor, type Role } from '../lib/nav';

interface Props {
  role: Role;
  userName: string;
}

const ICONS: Record<string, FeatherIcon> = {
  Orders: ShoppingBag,
  Delivery: Truck,
  Chat: MessageCircle,
  Catalog: Tag,
  Payouts: CreditCard,
  Settings: Settings,
  Staff: Users,
};

export function RoleScopedNav({ role, userName }: Props) {
  const location = useLocation();
  const navigate = useNavigate();
  const items = adminNavFor(role);
  const entries = [
    { label: 'Overview', href: '/admin', icon: Grid },
    ...items.map((item) => ({ label: item.label, href: item.href, icon: ICONS[item.label] || Grid })),
    { label: 'Disputes', href: '/admin/disputes', icon: AlertTriangle },
  ];

  return (
    <BlockStack gap="400">
      <div style={{ padding: '0 0.75rem' }}>
        <div className="mp-eyebrow">Atelier Console</div>
        <Text as="p" variant="bodyMd">
          {userName}
        </Text>
        <div style={{ marginTop: '0.35rem' }}>
          <Badge tone={role === 'supervisor' ? 'attention' : 'info'}>
            {role.toUpperCase()}
          </Badge>
        </div>
      </div>

      <nav className="mp-admin-nav" aria-label="Atelier console">
        <div className="mp-admin-nav-title">Workspace</div>
        {entries.map(({ label, href, icon: Icon }) => {
          const selected = href === '/admin' ? location.pathname === '/admin' : location.pathname.startsWith(href);
          return (
            <button
              key={href}
              type="button"
              className={`mp-admin-nav-link${selected ? ' is-selected' : ''}`}
              aria-current={selected ? 'page' : undefined}
              onClick={() => navigate(href)}
            >
              <Icon size={16} />
              <span>{label}</span>
            </button>
          );
        })}
        <div className="mp-admin-nav-sep" />
        <button type="button" className="mp-admin-nav-link" onClick={() => navigate('/')}>
          <ArrowLeft size={16} />
          <span>Back to Boutique</span>
        </button>
      </nav>
    </BlockStack>
  );
}
