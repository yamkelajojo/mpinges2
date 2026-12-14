import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { Banner, Card, Page } from '@shopify/polaris';
import { useAuthStore } from '../store/auth';
import { canAccessPayouts, isStaff } from '../lib/nav';
import { RoleScopedNav } from '../components/RoleScopedNav';

const OWNER_ONLY_PREFIXES = ['/admin/catalog', '/admin/payouts', '/admin/settings', '/admin/staff'];

export function AdminLayout() {
  const { user, initialized } = useAuthStore();
  const location = useLocation();

  if (!initialized) {
    return (
      <div className="mp-container mp-section" style={{ textAlign: 'center' }}>
        <p className="mp-eyebrow">Entering Atelier Console...</p>
      </div>
    );
  }

  if (!user) {
    return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  }

  if (!isStaff(user.role)) {
    return (
      <Page title="Restricted Area">
        <Card>
          <Banner tone="critical" title="403 — Staff access required">
            <p>Your account ({user.role}) does not have access to the Atelier Admin console.</p>
          </Banner>
        </Card>
      </Page>
    );
  }

  const blockedForSupervisor =
    !canAccessPayouts(user.role) &&
    OWNER_ONLY_PREFIXES.some((p) => location.pathname.startsWith(p));

  return (
    <div className="mp-admin-shell">
      <aside className="mp-admin-sidebar">
        <RoleScopedNav role={user.role} userName={user.name} />
      </aside>
      <div className="mp-admin-main">
        {blockedForSupervisor ? (
          <Card>
            <Banner tone="critical" title="403 — Forbidden for Supervisor role">
              <p>
                Payouts, Catalog, Settings, and Staff management are restricted to the Seller/Owner and Developer roles.
                You may continue managing Orders, Delivery, and encrypted Chat.
              </p>
            </Banner>
          </Card>
        ) : (
          <div key={location.pathname} className="mp-page-enter">
            <Outlet />
          </div>
        )}
      </div>
    </div>
  );
}
