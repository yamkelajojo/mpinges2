import { describe, it, expect } from 'vitest';
import { nextStatus, isTerminalStatus, statusLabel } from '../src/lib/delivery';

describe('delivery status helpers', () => {
  it('advances processing -> shipped -> out_for_delivery -> delivered', () => {
    expect(nextStatus('processing')).toBe('shipped');
    expect(nextStatus('shipped')).toBe('out_for_delivery');
    expect(nextStatus('out_for_delivery')).toBe('delivered');
  });

  it('never advances terminal states', () => {
    expect(nextStatus('delivered')).toBe('delivered');
    expect(nextStatus('cancelled')).toBe('cancelled');
    expect(isTerminalStatus('delivered')).toBe(true);
    expect(isTerminalStatus('cancelled')).toBe(true);
    expect(isTerminalStatus('shipped')).toBe(false);
    expect(statusLabel('out_for_delivery')).toBe('Out for Delivery');
  });
});
