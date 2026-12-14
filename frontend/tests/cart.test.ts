import { describe, it, expect, beforeEach } from 'vitest';
import { useCartStore } from '../src/store/cart';
import type { CartItem } from '../src/types';

const sampleItem: CartItem = {
  id: 1,
  product_variant_id: 10,
  product_id: 1,
  product_title: 'Rosebank Silk Twill Scarf',
  product_slug: 'rosebank-silk-twill-scarf',
  sku: 'MP-RSB-BL-OS',
  size: 'OS',
  color_name: 'Blush Mist',
  color_hex: '#E5C8CE',
  image: '/images/prod-silk-scarf.jpg',
  unit_price: 690,
  quantity: 1,
  line_total: 690,
  stock: 10,
};

describe('cart Zustand store', () => {
  beforeEach(() => {
    useCartStore.getState().resetLocal();
  });

  it('adds items and computes subtotal, shipping, and total', () => {
    useCartStore.getState().localAdd(sampleItem);
    const { cart } = useCartStore.getState();
    expect(cart.item_count).toBe(1);
    expect(cart.subtotal).toBe(690);
    expect(cart.shipping).toBe(95);
    expect(cart.total).toBe(785);
  });

  it('unlocks free shipping at R1,500 and removes items cleanly', () => {
    useCartStore.getState().localAdd({ ...sampleItem, quantity: 3, line_total: 2070 });
    expect(useCartStore.getState().cart.shipping).toBe(0);
    expect(useCartStore.getState().cart.total).toBe(2070);

    useCartStore.getState().localRemove(1);
    expect(useCartStore.getState().cart.item_count).toBe(0);
    expect(useCartStore.getState().cart.total).toBe(0);
  });
});
