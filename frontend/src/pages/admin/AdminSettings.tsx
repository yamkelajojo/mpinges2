import { useEffect, useState } from 'react';
import { Card, Button, BlockStack, TextField, Select, FormLayout, Badge, InlineStack, Banner } from '@shopify/polaris';
import { api, errorMessage } from '../../lib/api';
import { useCartStore } from '../../store/cart';

export function AdminSettingsPage() {
  const showToast = useCartStore((s) => s.showToast);
  const [form, setForm] = useState<Record<string, string>>({});
  const [meta, setMeta] = useState<{ stripe_configured: boolean; webhook_configured: boolean } | null>(null);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<{ settings: Record<string, string>; stripe_configured: boolean; webhook_configured: boolean }>('/admin/settings')
      .then((res) => {
        setForm(res.settings);
        setMeta({ stripe_configured: res.stripe_configured, webhook_configured: res.webhook_configured });
      })
      .catch((err) => setError(errorMessage(err, 'Could not load settings.')))
      .finally(() => setLoading(false));
  }, []);

  async function handleSave() {
    setSaving(true);
    setError('');
    try {
      const res = await api.patch<{ settings: Record<string, string> }>('/admin/settings', { settings: form });
      setForm(res.settings);
      showToast('Atelier settings saved');
    } catch (err) {
      setError(errorMessage(err, 'Could not save settings.'));
    } finally {
      setSaving(false);
    }
  }

  const set = (k: string) => (v: string) => setForm((prev) => ({ ...prev, [k]: v }));

  return (
    <BlockStack gap="400">
      <div>
        <div className="mp-eyebrow">Configuration · Owner Only</div>
        <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Store Settings</h1>
      </div>

      {error && (
        <Banner tone="critical" onDismiss={() => setError('')}>
          <p>{error}</p>
        </Banner>
      )}

      {meta && (
        <InlineStack gap="200">
          <Badge tone={meta.stripe_configured ? 'success' : 'attention'}>
            {meta.stripe_configured ? 'Stripe Connected' : 'Stripe Sandbox (Unset)'}
          </Badge>
          <Badge tone={meta.webhook_configured ? 'success' : 'attention'}>
            {meta.webhook_configured ? 'Webhook Secret Active' : 'Webhook Secret Unset'}
          </Badge>
        </InlineStack>
      )}

      <Card>
        <FormLayout>
          <FormLayout.Group>
            <TextField label="Boutique name" value={form.store_name || ''} onChange={set('store_name')} autoComplete="off" />
            <TextField label="Tagline" value={form.tagline || ''} onChange={set('tagline')} autoComplete="off" />
          </FormLayout.Group>
          <FormLayout.Group>
            <TextField label="Concierge email" value={form.support_email || ''} onChange={set('support_email')} autoComplete="off" />
            <TextField label="Concierge phone" value={form.support_phone || ''} onChange={set('support_phone')} autoComplete="off" />
          </FormLayout.Group>
          <TextField label="Atelier address" value={form.atelier_address || ''} onChange={set('atelier_address')} autoComplete="off" />
          <FormLayout.Group>
            <TextField label="Free shipping threshold (ZAR)" value={form.free_shipping_threshold || ''} onChange={set('free_shipping_threshold')} autoComplete="off" />
            <TextField label="Flat shipping fee (ZAR)" value={form.flat_shipping_fee || ''} onChange={set('flat_shipping_fee')} autoComplete="off" />
            <Select
              label="Delivery adapter"
              value={form.delivery_adapter || 'mock'}
              onChange={set('delivery_adapter')}
              options={[
                // PEP PAXI is a pickup network, not a carrier integration: there
                // is no PEP API to fulfil against. The pickup adapter is chosen
                // automatically by the delivery method, so it is not offered
                // here as a global setting.
                { label: 'Mock (PEP PAXI Sandbox)', value: 'mock' },
              ]}
            />
          </FormLayout.Group>
          <TextField label="Announcement bar" value={form.announcement || ''} onChange={set('announcement')} autoComplete="off" />
          <Button variant="primary" loading={saving} disabled={loading} onClick={handleSave}>
            Save Settings
          </Button>
        </FormLayout>
      </Card>
    </BlockStack>
  );
}
