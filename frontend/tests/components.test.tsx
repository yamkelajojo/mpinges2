import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AppProvider } from '@shopify/polaris';
import en from '@shopify/polaris/locales/en.json';
import { OrderTimeline } from '../src/components/OrderTimeline';
import { VariantPicker } from '../src/components/VariantPicker';
import type { ProductVariant } from '../src/types';

function wrap(ui: React.ReactElement) {
  return render(<AppProvider i18n={en}>{ui}</AppProvider>);
}

describe('Polaris UI components', () => {
  it('OrderTimeline renders current status badge and steps', () => {
    wrap(<OrderTimeline status="shipped" />);
    expect(screen.getAllByText('In Transit').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('Parcel Journey')).toBeInTheDocument();
  });

  it('VariantPicker disables out-of-stock sizes', () => {
    const variants: ProductVariant[] = [
      { id: 1, product_id: 1, sku: 'S1', size: 'S', color_name: 'Dusty Rose', color_hex: '#B87E84', price: 2450, stock: 5 },
      { id: 2, product_id: 1, sku: 'S2', size: 'XL', color_name: 'Dusty Rose', color_hex: '#B87E84', price: 2450, stock: 0 },
    ];
    wrap(<VariantPicker variants={variants} selectedId={1} onSelect={vi.fn()} />);
    const xlInput = screen.getByLabelText(/XL — Sold out/i) as HTMLInputElement;
    expect(xlInput.disabled).toBe(true);
    const sInput = screen.getByLabelText(/^S$/i) as HTMLInputElement;
    expect(sInput.disabled).toBe(false);
  });
});
