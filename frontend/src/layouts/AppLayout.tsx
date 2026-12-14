import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  ShoppingBag,
  User,
  Menu,
  Search,
  Heart,
  Bell,
  X,
  LogOut,
  Shield,
  Check,
  MapPin,
} from 'react-feather';
import { useAuthStore } from '../store/auth';
import { useCartStore } from '../store/cart';
import { useWishlistStore } from '../store/wishlist';
import { isStaff } from '../lib/nav';
import { api } from '../lib/api';
import { CartDrawer } from '../components/CartDrawer';
import { usePresence } from '../lib/motion';
import type { NotificationItem } from '../types';

export function AppLayout() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const { cart, openDrawer, toast } = useCartStore();
  const wishCount = useWishlistStore((s) => s.slugs.length);
  const navigate = useNavigate();
  const location = useLocation();

  const [menuOpen, setMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [unread, setUnread] = useState(0);
  const [newsletterEmail, setNewsletterEmail] = useState('');
  const [subscribed, setSubscribed] = useState(false);
  const lastToast = useRef('');
  const menuPresent = usePresence(menuOpen);
  const searchPresent = usePresence(searchOpen);
  const toastPresent = usePresence(Boolean(toast), 200);
  if (toast) lastToast.current = toast;

  useEffect(() => {
    if (!user) {
      setUnread(0);
      return;
    }
    api
      .get<NotificationItem[]>('/notifications')
      .then((list) => setUnread(list.filter((n) => !n.is_read).length))
      .catch(() => {});
  }, [user, location.pathname]);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [location.pathname]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    navigate(`/shop?search=${encodeURIComponent(searchQuery.trim())}`);
    setSearchOpen(false);
    setSearchQuery('');
  }

  const marqueeItems = [
    "Autumn / Winter '26 Collection Now Live",
    'Complimentary PEP PAXI Delivery Over R1,500',
    'Hand-Finished in Rosebank, Johannesburg',
    'Private AES-256 Encrypted Order Concierge',
  ];

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Announcement Marquee */}
      <div className="mp-announcement" aria-label="Store announcements">
        <div className="mp-marquee-track">
          {[...marqueeItems, ...marqueeItems].map((text, idx) => (
            <span key={idx}>
              <i className="mp-marquee-dot" />
              {text}
            </span>
          ))}
        </div>
      </div>

      {/* Sticky Editorial Header */}
      <header className="mp-header">
        <div className="mp-container mp-header-inner">
          <div className="mp-nav-left">
            <button
              type="button"
              className="mp-icon-btn mp-mobile-only"
              onClick={() => setMenuOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={20} />
            </button>
            <NavLink to="/shop?category=women" className="mp-nav-link mp-desktop-only">
              Women
            </NavLink>
            <NavLink to="/shop?category=men" className="mp-nav-link mp-desktop-only">
              Men
            </NavLink>
            <NavLink to="/shop?category=accessories" className="mp-nav-link mp-desktop-only">
              Objects
            </NavLink>
            <NavLink to="/lookbook" className="mp-nav-link mp-desktop-only">
              Lookbook
            </NavLink>
          </div>

          <Link to="/" className="mp-brand" aria-label="Mpinge's Fashion Boutique home">
            <span className="mp-brand-wordmark">Mpinge&apos;s</span>
            <span className="mp-brand-sub">Fashion Boutique</span>
          </Link>

          <div className="mp-nav-right">
            <button
              type="button"
              className="mp-icon-btn"
              onClick={() => setSearchOpen((v) => !v)}
              aria-label="Search boutique"
            >
              <Search size={18} />
            </button>

            <Link to="/wishlist" className="mp-icon-btn mp-desktop-only" aria-label="Wishlist">
              <Heart size={18} />
              {wishCount > 0 && (
                <span key={wishCount} className="mp-badge-count mp-value-pop">{wishCount}</span>
              )}
            </Link>

            {user && (
              <Link to="/account/notifications" className="mp-icon-btn" aria-label="Notifications">
                <Bell size={18} />
                {unread > 0 && (
                  <span key={unread} className="mp-badge-count mp-value-pop">{unread}</span>
                )}
              </Link>
            )}

            {user && isStaff(user.role) && (
              <Link to="/admin" className="mp-icon-btn" title="Atelier Admin" aria-label="Admin console">
                <Shield size={18} />
              </Link>
            )}

            <Link
              to={user ? '/account/orders' : '/login'}
              className="mp-icon-btn"
              title={user ? `${user.name} (${user.role})` : 'Sign in'}
              aria-label="Account"
            >
              <User size={18} />
            </Link>

            <button type="button" className="mp-icon-btn" onClick={openDrawer} aria-label="Open shopping bag">
              <ShoppingBag size={18} />
              {cart.item_count > 0 && (
                <span key={cart.item_count} className="mp-badge-count mp-value-pop">{cart.item_count}</span>
              )}
            </button>
          </div>
        </div>

        {searchPresent && (
          <div
            className={`mp-search-panel ${searchOpen ? '' : 'is-closing'}`}
            style={{ borderTop: '1px solid var(--mp-border)', background: 'var(--mp-surface)' }}
          >
            <form
              onSubmit={handleSearch}
              className="mp-container"
              style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '0.9rem clamp(1.25rem,4vw,3.5rem)' }}
            >
              <Search size={16} color="var(--mp-ink-muted)" />
              <input
                autoFocus
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search silk dresses, velvet tailoring, cashmere, leather bags..."
                style={{
                  flex: 1,
                  border: 'none',
                  outline: 'none',
                  background: 'transparent',
                  fontFamily: 'var(--mp-font-sans)',
                  fontSize: '0.95rem',
                  color: 'var(--mp-ink)',
                }}
              />
              <button type="submit" className="mp-btn mp-btn--primary mp-btn--sm">
                Search
              </button>
              <button type="button" className="mp-icon-btn" onClick={() => setSearchOpen(false)} aria-label="Close search">
                <X size={16} />
              </button>
            </form>
          </div>
        )}
      </header>

      {/* Mobile Navigation Drawer */}
      {menuPresent && (
        <>
          <div className={`mp-drawer-backdrop ${menuOpen ? '' : 'is-closing'}`} onClick={() => setMenuOpen(false)} />
          <nav className={`mp-drawer mp-drawer--left ${menuOpen ? '' : 'is-closing'}`} aria-label="Mobile navigation">
            <div className="mp-drawer-head">
              <span className="mp-brand-wordmark" style={{ fontSize: '1.3rem' }}>
                Mpinge&apos;s
              </span>
              <button type="button" className="mp-icon-btn" onClick={() => setMenuOpen(false)} aria-label="Close menu">
                <X size={18} />
              </button>
            </div>
            <div className="mp-drawer-body" style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
              {[
                ['The Collection', '/shop'],
                ['Women', '/shop?category=women'],
                ['Men', '/shop?category=men'],
                ['Unisex', '/shop?category=unisex'],
                ['Petit Mpinge (Kids)', '/shop?category=kids'],
                ['Objects & Accessories', '/shop?category=accessories'],
                ['The Lookbook', '/lookbook'],
                ['Wishlist', '/wishlist'],
                ['My Orders', '/account/orders'],
              ].map(([label, href]) => (
                <Link
                  key={href}
                  to={href}
                  onClick={() => setMenuOpen(false)}
                  className="mp-serif"
                  style={{ fontSize: '1.5rem', borderBottom: '1px solid var(--mp-border)', paddingBottom: '0.6rem' }}
                >
                  {label}
                </Link>
              ))}
              {user && isStaff(user.role) && (
                <Link to="/admin" onClick={() => setMenuOpen(false)} className="mp-btn mp-btn--primary">
                  Atelier Admin ({user.role})
                </Link>
              )}
              {user ? (
                <button
                  type="button"
                  className="mp-btn mp-btn--outline"
                  onClick={() => {
                    logout();
                    setMenuOpen(false);
                    navigate('/');
                  }}
                >
                  <LogOut size={14} /> Sign Out ({user.name})
                </button>
              ) : (
                <Link to="/login" onClick={() => setMenuOpen(false)} className="mp-btn mp-btn--outline">
                  Sign In / Demo Roles
                </Link>
              )}
            </div>
          </nav>
        </>
      )}

      {/* Main Content */}
      <main style={{ flex: 1 }}>
        {location.pathname.startsWith('/admin') ? (
          <Outlet />
        ) : (
          <div key={location.pathname} className="mp-page-enter">
            <Outlet />
          </div>
        )}
      </main>

      {/* Slide-over Cart Drawer */}
      <CartDrawer />

      {/* Global Toast */}
      {toastPresent && (
        <div className={`mp-toast ${toast ? '' : 'is-closing'}`} role="status">
          <Check size={15} color="#f0a6c8" />
          <span>{toast ?? lastToast.current}</span>
        </div>
      )}

      {/* Rich Atelier Footer */}
      <footer className="mp-footer">
        <div className="mp-container">
          <div className="mp-footer-grid">
            <div>
              <div className="mp-brand-wordmark" style={{ color: '#fff', fontSize: '1.8rem' }}>
                Mpinge&apos;s
              </div>
              <div className="mp-brand-sub" style={{ color: '#e4b6c8', marginBottom: '1.25rem' }}>
                Fashion Boutique · Est. Johannesburg
              </div>
              <p style={{ fontSize: '0.88rem', color: 'rgba(232,220,226,0.72)', maxWidth: 320, margin: 0 }}>
                Quiet luxury tailored in small batches across South Africa. Every garment is wrapped in blush tissue and
                dispatched nationwide via PEP PAXI with encrypted per-order concierge care.
              </p>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1.25rem', fontSize: '0.78rem', color: '#e4b6c8' }}>
                <MapPin size={14} /> 14 Tyrwhitt Ave, Rosebank, Johannesburg
              </div>
            </div>

            <div>
              <h4 className="mp-footer-heading">The House</h4>
              <ul className="mp-footer-links">
                <li><Link to="/shop">All Silhouettes</Link></li>
                <li><Link to="/shop?category=women">Women</Link></li>
                <li><Link to="/shop?category=men">Mpinge&apos;s Homme</Link></li>
                <li><Link to="/shop?category=kids">Petit Mpinge</Link></li>
                <li><Link to="/shop?category=accessories">Objects</Link></li>
                <li><Link to="/lookbook">AW &apos;26 Lookbook</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="mp-footer-heading">Client Care</h4>
              <ul className="mp-footer-links">
                <li><Link to="/account/orders">Track Your Parcel</Link></li>
                <li><Link to="/account/notifications">Notifications</Link></li>
                <li><Link to="/wishlist">Saved Wishlist</Link></li>
                <li><Link to="/cart">Shopping Bag</Link></li>
                <li><Link to="/login">Sign In / Demo Accounts</Link></li>
                {user && isStaff(user.role) && <li><Link to="/admin">Atelier Console</Link></li>}
              </ul>
            </div>

            <div>
              <h4 className="mp-footer-heading">Private Dispatches</h4>
              <p style={{ fontSize: '0.84rem', color: 'rgba(232,220,226,0.72)', margin: '0 0 1rem' }}>
                Receive early invitations to seasonal drops, private fittings, and archive editions.
              </p>
              {subscribed ? (
                <div style={{ color: '#f0c2d5', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <Check size={15} /> Welcome to the Maison list.
                </div>
              ) : (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (newsletterEmail.includes('@')) setSubscribed(true);
                  }}
                  style={{ display: 'flex', borderBottom: '1px solid rgba(255,255,255,0.35)', paddingBottom: '0.4rem' }}
                >
                  <input
                    type="email"
                    required
                    value={newsletterEmail}
                    onChange={(e) => setNewsletterEmail(e.target.value)}
                    placeholder="your@email.com"
                    style={{
                      flex: 1,
                      background: 'transparent',
                      border: 'none',
                      outline: 'none',
                      color: '#fff',
                      fontFamily: 'var(--mp-font-sans)',
                      fontSize: '0.85rem',
                    }}
                  />
                  <button
                    type="submit"
                    style={{
                      background: 'none',
                      border: 'none',
                      color: '#e4b6c8',
                      letterSpacing: '0.2em',
                      fontSize: '0.68rem',
                      textTransform: 'uppercase',
                      cursor: 'pointer',
                    }}
                  >
                    Join
                  </button>
                </form>
              )}
            </div>
          </div>

          <div className="mp-footer-bottom">
            <span>© {new Date().getFullYear()} Mpinge&apos;s Fashion Boutique · Currency: ZAR (R)</span>
            <span>Python 3.12 · FastAPI · Shopify Polaris 13 · AES-256-GCM</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
