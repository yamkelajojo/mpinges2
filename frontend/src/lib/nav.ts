export type Role = 'customer' | 'supervisor' | 'seller' | 'developer';

export interface NavItem {
  label: string;
  href: string;
}

export function adminNavFor(role: Role): NavItem[] {
  const base: NavItem[] = [
    { label: 'Orders', href: '/admin/orders' },
    { label: 'Delivery', href: '/admin/delivery' },
    { label: 'Chat', href: '/admin/chat' },
  ];
  if (role === 'supervisor') return base;
  if (role === 'customer') return [];
  return [
    ...base,
    { label: 'Catalog', href: '/admin/catalog' },
    { label: 'Payouts', href: '/admin/payouts' },
    { label: 'Settings', href: '/admin/settings' },
    { label: 'Staff', href: '/admin/staff' },
  ];
}

export function canAccessPayouts(role: Role): boolean {
  return role === 'seller' || role === 'developer';
}

export function isStaff(role?: Role | null): boolean {
  return role === 'seller' || role === 'supervisor' || role === 'developer';
}
