import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Banner, BlockStack, Button, Card, InlineStack, Text } from '@shopify/polaris';
import { api, errorMessage } from '../lib/api';
import { useAuthStore } from '../store/auth';

/**
 * Both halves of the password reset flow:
 *   /reset-password                     -> request a reset link by email
 *   /reset-password?token=<token>       -> set a new password
 *
 * The request half always reports the same thing whether or not the address
 * belongs to an account, so the form cannot be used to enumerate customers.
 */
export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get('token');

  return token ? <CompleteReset token={token} /> : <RequestReset />;
}

function RequestReset() {
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.post('/auth/password-reset/request', { email: email.trim() });
      setSent(true);
    } catch (err) {
      setError(errorMessage(err, 'We could not send the reset link.'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mp-container mp-section" style={{ maxWidth: 480 }}>
      <Card>
        <BlockStack gap="400">
          <Text as="h1" variant="headingLg">Reset your password</Text>

          {sent ? (
            <Banner tone="success" title="Check your inbox">
              <p>
                If an account exists for {email.trim()}, a reset link is on its way. The link
                expires in 30 minutes and can be used once.
              </p>
            </Banner>
          ) : (
            <form onSubmit={submit}>
              <BlockStack gap="300">
                <Text as="p" variant="bodySm" tone="subdued">
                  Enter the email address you signed up with and we will send a reset link.
                </Text>
                <input
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  aria-label="Email address"
                  style={{
                    padding: '10px 12px',
                    border: '1px solid var(--mp-line)',
                    borderRadius: 8,
                    font: 'inherit',
                    width: '100%',
                  }}
                />
                {error && <Banner tone="critical"><p>{error}</p></Banner>}
                <Button variant="primary" loading={submitting} fullWidth submit>
                  Send reset link
                </Button>
              </BlockStack>
            </form>
          )}

          <InlineStack gap="300">
            <Link to="/login">Back to sign in</Link>
          </InlineStack>
        </BlockStack>
      </Card>
    </div>
  );
}

function CompleteReset({ token }: { token: string }) {
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (password !== confirm) {
      setError('The passwords do not match.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.post<{ user: { email: string } }>(
        '/auth/password-reset/complete',
        { token, new_password: password, confirm_password: confirm },
      );
      // The server signed the caller in and invalidated every other session.
      useAuthStore.setState({ user: res.user as never, initialized: true });
      setDone(true);
    } catch (err) {
      setError(errorMessage(err, 'That reset link is no longer valid.'));
    } finally {
      setSubmitting(false);
    }
  }

  if (done) {
    return (
      <div className="mp-container mp-section" style={{ maxWidth: 480 }}>
        <Card>
          <BlockStack gap="400">
            <Banner tone="success" title="Password updated">
              <p>
                Your password has been changed and every other session was signed out. You can
                continue shopping now.
              </p>
            </Banner>
            <Link to="/account/orders" className="mp-btn mp-btn--primary mp-btn--sm">
              Go to my orders
            </Link>
          </BlockStack>
        </Card>
      </div>
    );
  }

  return (
    <div className="mp-container mp-section" style={{ maxWidth: 480 }}>
      <Card>
        <BlockStack gap="400">
          <Text as="h1" variant="headingLg">Choose a new password</Text>
          <form onSubmit={submit}>
            <BlockStack gap="300">
              <label htmlFor="new-password">New password</label>
              <input
                id="new-password"
                type="password"
                required
                minLength={8}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                style={fieldStyle}
              />
              <label htmlFor="confirm-password">Confirm new password</label>
              <input
                id="confirm-password"
                type="password"
                required
                minLength={8}
                autoComplete="new-password"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                style={fieldStyle}
              />
              {error && <Banner tone="critical"><p>{error}</p></Banner>}
              <Button submit variant="primary" loading={submitting} fullWidth>
                Update password
              </Button>
            </BlockStack>
          </form>
          <Text as="p" variant="bodyXs" tone="subdued">
            Signing in here ends your other sessions, which is the point: anyone holding an old
            session loses it when the password changes.
          </Text>
          <InlineStack gap="300">
            <Link to="/login">Back to sign in</Link>
          </InlineStack>
        </BlockStack>
      </Card>
    </div>
  );
}

const fieldStyle: React.CSSProperties = {
  padding: '10px 12px',
  border: '1px solid var(--mp-line)',
  borderRadius: 8,
  font: 'inherit',
  width: '100%',
};
