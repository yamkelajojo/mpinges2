import { create } from 'zustand';
import { api, setStoredToken } from '../lib/api';
import type { User } from '../types';
import { useCartStore } from './cart';

interface AuthState {
  user: User | null;
  initialized: boolean;
  loading: boolean;
  hydrate: () => Promise<void>;
  login: (email: string, password: string) => Promise<User>;
  register: (name: string, email: string, password: string, phone?: string) => Promise<User>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  initialized: false,
  loading: false,
  hydrate: async () => {
    try {
      const user = await api.get<User>('/auth/me');
      set({ user, initialized: true });
    } catch {
      setStoredToken(null);
      set({ user: null, initialized: true });
    }
  },
  login: async (email, password) => {
    set({ loading: true });
    try {
      const res = await api.post<{ access_token: string; user: User }>('/auth/login', { email, password });
      setStoredToken(res.access_token);
      set({ user: res.user, loading: false, initialized: true });
      await useCartStore.getState().fetchCart();
      return res.user;
    } catch (err) {
      set({ loading: false });
      throw err;
    }
  },
  register: async (name, email, password, phone) => {
    set({ loading: true });
    try {
      const res = await api.post<{ access_token: string; user: User }>('/auth/register', {
        name,
        email,
        password,
        phone,
      });
      setStoredToken(res.access_token);
      set({ user: res.user, loading: false, initialized: true });
      await useCartStore.getState().fetchCart();
      return res.user;
    } catch (err) {
      set({ loading: false });
      throw err;
    }
  },
  logout: async () => {
    try {
      await api.post('/auth/logout');
    } catch {
      // ignore
    }
    setStoredToken(null);
    set({ user: null });
    await useCartStore.getState().fetchCart();
  },
}));
