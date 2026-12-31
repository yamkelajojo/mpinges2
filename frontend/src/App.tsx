import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from './layouts/AppLayout';
import { ErrorBoundary } from './components/ErrorBoundary';
import { AdminLayout } from './layouts/AdminLayout';
import { HomePage } from './pages/Home';
import { ShopPage } from './pages/Shop';
import { ProductPage } from './pages/Product';
import { LookbookPage } from './pages/Lookbook';
import { WishlistPage } from './pages/Wishlist';
import { CartPage } from './pages/Cart';
import { CheckoutPage } from './pages/Checkout';
import { OzowCheckoutPage } from './pages/OzowCheckout';
import { ResetPasswordPage } from './pages/ResetPassword';
import { TrackOrderPage } from './pages/TrackOrder';
import { LoginPage } from './pages/Login';
import { RegisterPage } from './pages/Register';
import { AccountOrdersPage } from './pages/AccountOrders';
import { AccountOrderDetailPage } from './pages/AccountOrderDetail';
import { AccountNotificationsPage } from './pages/AccountNotifications';
const AdminDashboardPage = lazy(() => import('./pages/admin/AdminDashboard').then((m) => ({ default: m.AdminDashboardPage })));
const AdminOrdersPage = lazy(() => import('./pages/admin/AdminOrders').then((m) => ({ default: m.AdminOrdersPage })));
const AdminDeliveryPage = lazy(() => import('./pages/admin/AdminDelivery').then((m) => ({ default: m.AdminDeliveryPage })));
const AdminChatPage = lazy(() => import('./pages/admin/AdminChat').then((m) => ({ default: m.AdminChatPage })));
const AdminDisputesPage = lazy(() => import('./pages/admin/AdminDisputes').then((m) => ({ default: m.AdminDisputesPage })));
const AdminCatalogPage = lazy(() => import('./pages/admin/AdminCatalog').then((m) => ({ default: m.AdminCatalogPage })));
const AdminPayoutsPage = lazy(() => import('./pages/admin/AdminPayouts').then((m) => ({ default: m.AdminPayoutsPage })));
const AdminSettingsPage = lazy(() => import('./pages/admin/AdminSettings').then((m) => ({ default: m.AdminSettingsPage })));
const AdminStaffPage = lazy(() => import('./pages/admin/AdminStaff').then((m) => ({ default: m.AdminStaffPage })));
import { useAuthStore } from './store/auth';
import { loadStorefrontConfig, useCartStore } from './store/cart';

export function App() {
  const hydrate = useAuthStore((s) => s.hydrate);
  const fetchCart = useCartStore((s) => s.fetchCart);

  useEffect(() => {
    // The shipping policy comes from the server, so the cart, the drawer and
    // checkout all quote the same numbers the admin configured.
    loadStorefrontConfig().then(() => {
      hydrate();
      fetchCart();
    });
  }, [hydrate, fetchCart]);

  return (
    <BrowserRouter>
      <ErrorBoundary area="the site">
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/shop" element={<ShopPage />} />
          <Route path="/product/:slug" element={<ProductPage />} />
          <Route path="/lookbook" element={<LookbookPage />} />
          <Route path="/wishlist" element={<WishlistPage />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/checkout" element={<CheckoutPage />} />
          <Route path="/checkout/ozow/:reference" element={<OzowCheckoutPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/track-order" element={<TrackOrderPage />} />
          <Route path="/account/orders" element={<AccountOrdersPage />} />
          <Route path="/account/orders/:id" element={<AccountOrderDetailPage />} />
          <Route path="/account/notifications" element={<AccountNotificationsPage />} />

          {/* The admin is a separate audience with a large bundle: every screen is
              code-split, so a shopper never downloads it. */}
          <Route
            path="/admin"
            element={
              <Suspense fallback={<AdminLoading />}>
                <AdminLayout />
              </Suspense>
            }
          >
            <Route index element={<AdminDashboardPage />} />
            <Route path="orders" element={<AdminOrdersPage />} />
            <Route path="delivery" element={<AdminDeliveryPage />} />
            <Route path="chat" element={<AdminChatPage />} />
            <Route path="disputes" element={<AdminDisputesPage />} />
            <Route path="catalog" element={<AdminCatalogPage />} />
            <Route path="payouts" element={<AdminPayoutsPage />} />
            <Route path="settings" element={<AdminSettingsPage />} />
            <Route path="staff" element={<AdminStaffPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
      </ErrorBoundary>
    </BrowserRouter>
  );
}


function AdminLoading() {
  return (
    <div className="mp-admin-shell" style={{ padding: 40, opacity: 0.6 }}>
      Loading the atelier console…
    </div>
  );
}
