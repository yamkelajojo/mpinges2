import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { TextField, Button, BlockStack, Banner, FormLayout, Badge } from '@shopify/polaris';
import { ArrowRight } from 'react-feather';
import { useAuthStore } from '../store/auth';
import { isStaff } from '../lib/nav';

const DEMO_ACCOUNTS = [
  { label: 'Customer', email: 'customer@mpinge.test', note: 'Orders, tracking, chat, disputes' },
  { label: 'Seller / Owner', email: 'seller@mpinge.test', note: 'Full admin, catalog, payouts, staff' },
  { label: 'Supervisor', email: 'supervisor@mpinge.test', note: 'Orders, delivery, chat only (RBAC)' },
  { label: 'Developer', email: 'developer@mpinge.test', note: 'Full system & admin access' },
];

export function LoginPage() {
  const login = useAuthStore((s) => s.login);
  const loading = useAuthStore((s) => s.loading);
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const requestedNext = params.get('next');
  // Only allow in-app paths; never navigate to an external or protocol-relative URL.
  const next = requestedNext && requestedNext.startsWith('/') && !requestedNext.startsWith('//') ? requestedNext : null;

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function doLogin(e: string, p: string) {
    setError(null);
    try {
      const user = await login(e, p);
      if (next) navigate(next);
      else if (isStaff(user.role)) navigate('/admin');
      else navigate('/account/orders');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign in failed');
    }
  }

  return (
    <div className="mp-auth-split">
      <div className="mp-auth-visual">
        <img src="/images/prod-knit-cardigan.jpg?v=1" alt="Mpinge's Fashion Boutique" />
        <div className="mp-auth-visual-overlay">
          <div className="mp-eyebrow mp-eyebrow--light">Mpinge's Fashion Boutique</div>
          <h2 className="mp-serif" style={{ fontSize: '2.6rem', lineHeight: 1.08, margin: '0.5rem 0 0' }}>
            Welcome back to the atelier.
          </h2>
        </div>
      </div>

      <div className="mp-auth-panel">
        <div className="mp-auth-box">
          <BlockStack gap="400">
            <div>
              <div className="mp-eyebrow">Client &amp; Staff Portal</div>
              <h1 className="mp-section-title" style={{ fontSize: '2.4rem' }}>Sign In</h1>
            </div>

            {error && <Banner tone="critical"><p>{error}</p></Banner>}

            <form
              onSubmit={(e) => {
                e.preventDefault();
                doLogin(email, password);
              }}
            >
              <FormLayout>
                <TextField label="Email" type="email" value={email} onChange={setEmail} autoComplete="email" />
                <TextField label="Password" type="password" value={password} onChange={setPassword} autoComplete="current-password" />
                <Button submit variant="primary" size="large" fullWidth loading={loading} icon={<ArrowRight size={14} />}>
                  Sign In
                </Button>
              </FormLayout>
            </form>

            <div style={{ fontSize: '0.85rem', color: 'var(--mp-ink-muted)', textAlign: 'center' }}>
              New to Mpinge&apos;s?{' '}
              <Link to="/register" style={{ color: 'var(--mp-rose)', borderBottom: '1px solid var(--mp-rose)' }}>
                Create a client account
              </Link>
            </div>

            <div style={{ borderTop: '1px solid var(--mp-border)', paddingTop: '1.25rem' }}>
              <div className="mp-eyebrow" style={{ marginBottom: '0.7rem' }}>
                One-Click Demo Accounts (password: password)
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.55rem' }}>
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    className="mp-demo-pill"
                    onClick={() => {
                      setEmail(acc.email);
                      setPassword('password');
                      doLogin(acc.email, 'password');
                    }}
                  >
                    <div>
                      <div style={{ marginBottom: 2 }}>
                        <Badge tone={acc.label === 'Supervisor' ? 'attention' : 'info'}>{acc.label}</Badge>
                      </div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--mp-ink-muted)' }}>{acc.note}</div>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </BlockStack>
        </div>
      </div>
    </div>
  );
}
