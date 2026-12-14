import { useEffect, useState } from 'react';
import { Card, Badge, Button, BlockStack, InlineStack, Modal, TextField, Select, FormLayout, Banner } from '@shopify/polaris';
import { Plus, Trash2 } from 'react-feather';
import { api, errorMessage } from '../../lib/api';
import { useAuthStore } from '../../store/auth';
import { useCartStore } from '../../store/cart';
import type { User } from '../../types';

export function AdminStaffPage() {
  const me = useAuthStore((s) => s.user)!;
  const showToast = useCartStore((s) => s.showToast);
  const [staff, setStaff] = useState<User[]>([]);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('supervisor');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      setStaff(await api.get<User[]>('/admin/staff'));
      setError('');
    } catch (err) {
      setError(errorMessage(err, 'Could not load staff.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCreate() {
    setError('');
    try {
      await api.post('/admin/staff', { name, email, password, role });
      setOpen(false);
      setName('');
      setEmail('');
      setPassword('');
      showToast('Staff member added');
      await load();
    } catch (err) {
      setError(errorMessage(err, 'Could not add the staff member.'));
    }
  }

  async function remove(id: number) {
    setError('');
    try {
      await api.delete(`/admin/staff/${id}`);
      showToast('Staff member removed');
      await load();
    } catch (err) {
      setError(errorMessage(err, 'Could not remove the staff member.'));
    }
  }

  return (
    <BlockStack gap="400">
      <InlineStack align="space-between" blockAlign="end">
        <div>
          <div className="mp-eyebrow">Team &amp; RBAC · Owner Only</div>
          <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Staff Management</h1>
        </div>
        <Button variant="primary" icon={<Plus size={14} />} onClick={() => setOpen(true)}>
          Invite Staff
        </Button>
      </InlineStack>

      {error && (
        <Banner tone="critical" onDismiss={() => setError('')}>
          <p>{error}</p>
        </Banner>
      )}

      <Card>
        <div className="mp-table-wrap">
          <table className="mp-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {loading && staff.length === 0 && (
                <tr><td colSpan={5} style={{ color: 'var(--mp-ink-muted)' }}>Loading team…</td></tr>
              )}
              {staff.map((u) => (
                <tr key={u.id}>
                  <td>{u.name}</td>
                  <td>{u.email}</td>
                  <td>
                    <Badge tone={u.role === 'supervisor' ? 'attention' : 'info'}>{u.role}</Badge>
                  </td>
                  <td><Badge tone={u.is_active ? 'success' : 'critical'}>{u.is_active ? 'Active' : 'Disabled'}</Badge></td>
                  <td>
                    {u.id !== me.id && (
                      <Button size="slim" variant="tertiary" tone="critical" icon={<Trash2 size={13} />} onClick={() => remove(u.id)}>
                        Remove
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Add Atelier Staff Member"
        primaryAction={{ content: 'Create Account', onAction: handleCreate, disabled: !name || !email || password.length < 10 }}
        secondaryActions={[{ content: 'Cancel', onAction: () => setOpen(false) }]}
      >
        <Modal.Section>
          <FormLayout>
            <TextField label="Full name" value={name} onChange={setName} autoComplete="off" />
            <TextField label="Email" type="email" value={email} onChange={setEmail} autoComplete="off" />
            <TextField label="Temporary password" type="password" value={password} onChange={setPassword} autoComplete="new-password" helpText="At least 10 characters." />
            <Select
              label="Role"
              value={role}
              onChange={setRole}
              options={[
                { label: 'Supervisor (Orders, Delivery, Chat only)', value: 'supervisor' },
                { label: 'Seller / Owner (Full admin)', value: 'seller' },
                { label: 'Developer (Full system access)', value: 'developer' },
              ]}
            />
          </FormLayout>
        </Modal.Section>
      </Modal>
    </BlockStack>
  );
}
