export const DELIVERY_STATUSES = [
  'pending',
  'paid',
  'processing',
  'shipped',
  'out_for_delivery',
  'delivered',
  'cancelled',
] as const;

export type DeliveryStatus = (typeof DELIVERY_STATUSES)[number];

const PROGRESSION: DeliveryStatus[] = ['processing', 'shipped', 'out_for_delivery', 'delivered'];
const TERMINAL = new Set<string>(['delivered', 'cancelled']);

export function nextStatus(current: string): string {
  if (TERMINAL.has(current)) return current;
  const idx = PROGRESSION.indexOf(current as DeliveryStatus);
  if (idx === -1) return 'processing';
  return PROGRESSION[Math.min(idx + 1, PROGRESSION.length - 1)];
}

export function isTerminalStatus(status: string): boolean {
  return TERMINAL.has(status);
}

export function statusLabel(status: string): string {
  const map: Record<string, string> = {
    pending: 'Awaiting Payment',
    paid: 'Paid',
    processing: 'Preparing Parcel',
    shipped: 'In Transit',
    out_for_delivery: 'Out for Delivery',
    delivered: 'Delivered',
    cancelled: 'Cancelled',
  };
  return map[status] || status.replace(/_/g, ' ');
}

export function statusTone(
  status: string,
): 'info' | 'success' | 'warning' | 'critical' | 'attention' | 'new' | undefined {
  switch (status) {
    case 'delivered':
    case 'paid':
    case 'resolved':
      return 'success';
    case 'shipped':
    case 'out_for_delivery':
      return 'info';
    case 'processing':
    case 'review':
      return 'attention';
    case 'pending':
    case 'open':
      return 'warning';
    case 'cancelled':
    case 'failed':
    case 'reject':
      return 'critical';
    default:
      return undefined;
  }
}
