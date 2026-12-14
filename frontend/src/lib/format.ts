export function formatZAR(amount: number): string {
  const num = Number(amount || 0);
  return `R${num.toLocaleString('en-ZA', {
    minimumFractionDigits: num % 1 === 0 ? 0 : 2,
    maximumFractionDigits: 2,
  })}`;
}

/**
 * The API serialises naive UTC timestamps (no trailing Z). Browsers would
 * otherwise interpret them as local time, shifting every displayed date by
 * the visitor's timezone offset.
 */
function parseApiDate(iso: string): Date {
  const value = iso.trim().replace(' ', 'T');
  const hasZone = /([zZ]|[+-]\d{2}:?\d{2})$/.test(value);
  return new Date(hasZone ? value : `${value}Z`);
}

export function formatDate(iso?: string | null): string {
  if (!iso) return '';
  const d = parseApiDate(iso);
  return d.toLocaleDateString('en-ZA', { day: 'numeric', month: 'short', year: 'numeric' });
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return '';
  const d = parseApiDate(iso);
  return d.toLocaleString('en-ZA', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export const SA_PROVINCES = [
  'Gauteng',
  'Western Cape',
  'KwaZulu-Natal',
  'Eastern Cape',
  'Free State',
  'Limpopo',
  'Mpumalanga',
  'North West',
  'Northern Cape',
];
