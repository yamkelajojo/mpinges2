import { create } from 'zustand';

const WISH_KEY = 'mpinges_wishlist_slugs';

function load(): string[] {
  try {
    return JSON.parse(localStorage.getItem(WISH_KEY) || '[]');
  } catch {
    return [];
  }
}

interface WishlistState {
  slugs: string[];
  toggle: (slug: string) => void;
  has: (slug: string) => boolean;
}

export const useWishlistStore = create<WishlistState>((set, get) => ({
  slugs: load(),
  toggle: (slug) => {
    const cur = get().slugs;
    const next = cur.includes(slug) ? cur.filter((s) => s !== slug) : [...cur, slug];
    try {
      localStorage.setItem(WISH_KEY, JSON.stringify(next));
    } catch {
      // ignore
    }
    set({ slugs: next });
  },
  has: (slug) => get().slugs.includes(slug),
}));
