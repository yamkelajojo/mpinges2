import { describe, it, expect } from 'vitest';
import { adminNavFor, canAccessPayouts } from '../src/lib/nav';

describe('role-scoped admin navigation', () => {
  it('restricts supervisor nav to Orders, Delivery, Chat', () => {
    const labels = adminNavFor('supervisor').map((i) => i.label);
    expect(labels).toEqual(['Orders', 'Delivery', 'Chat']);
    expect(labels).not.toContain('Payouts');
    expect(labels).not.toContain('Settings');
    expect(labels).not.toContain('Staff');
    expect(labels).not.toContain('Catalog');
    expect(canAccessPayouts('supervisor')).toBe(false);
  });

  it('grants seller and developer full admin nav', () => {
    for (const role of ['seller', 'developer'] as const) {
      const labels = adminNavFor(role).map((i) => i.label);
      expect(labels).toContain('Catalog');
      expect(labels).toContain('Payouts');
      expect(labels).toContain('Settings');
      expect(labels).toContain('Staff');
      expect(canAccessPayouts(role)).toBe(true);
    }
  });
});
