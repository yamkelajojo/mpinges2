import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from './layouts/AppLayout';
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
import { AdminDashboardPage } from './pages/admin/AdminDashboard';
import { AdminOrdersPage } from './pages/admin/AdminOrders';
import { AdminDeliveryPage } from './pages/admin/AdminDelivery';
import { AdminChatPage } from './pages/admin/AdminChat';
import { AdminDisputesPage } from './pages/admin/AdminDisputes';
import { AdminCatalogPage } from './pages/admin/AdminCatalog';
import { AdminPayoutsPage } from './pages/admin/AdminPayouts';
import { AdminSettingsPage } from './pages/admin/AdminSettings';
import { AdminStaffPage } from './pages/admin/AdminStaff';
import { useAuthStore } from './store/auth';
import { useCartStore } from './store/cart';

export function App() {
  const hydrate = useAuthStore((s) => s.hydrate);
  const fetchCart = useCartStore((s) => s.fetchCart);

  useEffect(() => {
    hydrate();
    fetchCart();
  }, [hydrate, fetchCart]);

  return (
    <BrowserRouter>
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

          <Route path="/admin" element={<AdminLayout />}>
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
    </BrowserRouter>
  );
}
