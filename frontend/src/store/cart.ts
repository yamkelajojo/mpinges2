import { create } from 'zustand';
import { api } from '../lib/api';
import type { Cart, CartItem } from '../types';

const EMPTY_CART: Cart = {
  id: null,
  items: [],
  item_count: 0,
  subtotal: 0,
  shipping: 0,
  total: 0,
  free_shipping_threshold: 1500,
  currency: 'ZAR',
};

interface CartState {
  cart: Cart;
  loading: boolean;
  initialized: boolean;
  drawerOpen: boolean;
  toast: string | null;
  openDrawer: () => void;
  closeDrawer: () => void;
  showToast: (msg: string) => void;
  clearToast: () => void;
  fetchCart: () => Promise<void>;
  addItem: (variantId: number, quantity?: number, openAfter?: boolean) => Promise<void>;
  updateItem: (itemId: number, quantity: number) => Promise<void>;
  removeItem: (itemId: number) => Promise<void>;
  setCart: (cart: Cart) => void;
  // Pure local helpers for deterministic unit testing
  localAdd: (item: CartItem) => void;
  localRemove: (itemId: number) => void;
  resetLocal: () => void;
}

function recompute(items: CartItem[]): Cart {
  const subtotal = items.reduce((acc, i) => acc + i.unit_price * i.quantity, 0);
  const item_count = items.reduce((acc, i) => acc + i.quantity, 0);
  const shipping = subtotal === 0 || subtotal >= 1500 ? 0 : 95;
  return {
    ...EMPTY_CART,
    items,
    item_count,
    subtotal,
    shipping,
    total: subtotal + shipping,
  };
}

let toastTimer: ReturnType<typeof setTimeout> | null = null;

export const useCartStore = create<CartState>((set, get) => ({
  cart: EMPTY_CART,
  loading: false,
  initialized: false,
  drawerOpen: false,
  toast: null,
  openDrawer: () => set({ drawerOpen: true }),
  closeDrawer: () => set({ drawerOpen: false }),
  showToast: (msg) => {
    if (toastTimer) clearTimeout(toastTimer);
    set({ toast: msg });
    toastTimer = setTimeout(() => set({ toast: null }), 3200);
  },
  clearToast: () => set({ toast: null }),
  setCart: (cart) => set({ cart }),
  fetchCart: async () => {
    try {
      const cart = await api.get<Cart>('/cart');
      set({ cart });
    } catch {
      // ignore offline
    } finally {
      set({ initialized: true });
    }
  },
  addItem: async (variantId, quantity = 1, openAfter = true) => {
    set({ loading: true });
    try {
      const cart = await api.post<Cart>('/cart/items', {
        product_variant_id: variantId,
        quantity,
      });
      set({ cart, loading: false, drawerOpen: openAfter ? true : get().drawerOpen });
      get().showToast('Added to your shopping bag');
    } catch (err) {
      set({ loading: false });
      get().showToast(err instanceof Error ? err.message : 'Could not add item');
      throw err;
    }
  },
  updateItem: async (itemId, quantity) => {
    set({ loading: true });
    try {
      const cart = await api.patch<Cart>(`/cart/items/${itemId}`, { quantity });
      set({ cart, loading: false });
    } catch (err) {
      set({ loading: false });
      get().showToast(err instanceof Error ? err.message : 'Could not update item');
    }
  },
  removeItem: async (itemId) => {
    set({ loading: true });
    try {
      const cart = await api.delete<Cart>(`/cart/items/${itemId}`);
      set({ cart, loading: false });
      get().showToast('Removed from bag');
    } catch (err) {
      set({ loading: false });
      get().showToast(err instanceof Error ? err.message : 'Could not remove item');
    }
  },
  localAdd: (item) => {
    const existing = get().cart.items.find((i) => i.product_variant_id === item.product_variant_id);
    const items = existing
      ? get().cart.items.map((i) =>
          i.product_variant_id === item.product_variant_id
            ? { ...i, quantity: i.quantity + item.quantity, line_total: (i.quantity + item.quantity) * i.unit_price }
            : i,
        )
      : [...get().cart.items, item];
    set({ cart: recompute(items) });
  },
  localRemove: (itemId) => {
    set({ cart: recompute(get().cart.items.filter((i) => i.id !== itemId)) });
  },
  resetLocal: () => set({ cart: EMPTY_CART }),
}));
