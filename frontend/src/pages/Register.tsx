import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { TextField, Button, BlockStack, Banner, FormLayout } from '@shopify/polaris';
import { ArrowRight } from 'react-feather';
import { useAuthStore } from '../store/auth';

export function RegisterPage() {
  const register = useAuthStore((s) => s.register);
  const loading = useAuthStore((s) => s.loading);
  const navigate = useNavigate();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await register(name, email, password, phone || undefined);
      navigate('/account/orders');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    }
  }

  return (
    <div className="mp-auth-split">
      <div className="mp-auth-visual">
        <img src="/images/prod-silk-dress.jpg?v=1" alt="Join Mpinge's" />
        <div className="mp-auth-visual-overlay">
          <div className="mp-eyebrow mp-eyebrow--light">Private Membership</div>
          <h2 className="mp-serif" style={{ fontSize: '2.6rem', lineHeight: 1.08, margin: '0.5rem 0 0' }}>
            Become part of the house.
          </h2>
        </div>
      </div>

      <div className="mp-auth-panel">
        <div className="mp-auth-box">
          <BlockStack gap="400">
            <div>
              <div className="mp-eyebrow">Create Account</div>
              <h1 className="mp-section-title" style={{ fontSize: '2.4rem' }}>Join Mpinge&apos;s</h1>
            </div>

            {error && <Banner tone="critical"><p>{error}</p></Banner>}

            <form onSubmit={handleSubmit}>
              <FormLayout>
                <TextField label="Full name" value={name} onChange={setName} autoComplete="name" requiredIndicator />
                <TextField label="Email" type="email" value={email} onChange={setEmail} autoComplete="email" requiredIndicator />
                <TextField label="Phone (optional)" value={phone} onChange={setPhone} autoComplete="tel" />
                <TextField label="Password (min 10 characters)" type="password" value={password} onChange={setPassword} autoComplete="new-password" requiredIndicator />
                <Button submit variant="primary" size="large" fullWidth loading={loading} icon={<ArrowRight size={14} />}>
                  Create Account
                </Button>
              </FormLayout>
            </form>

            <div style={{ fontSize: '0.85rem', color: 'var(--mp-ink-muted)', textAlign: 'center' }}>
              Already have an account?{' '}
              <Link to="/login" style={{ color: 'var(--mp-rose)', borderBottom: '1px solid var(--mp-rose)' }}>
                Sign in
              </Link>
            </div>
          </BlockStack>
        </div>
      </div>
    </div>
  );
}
