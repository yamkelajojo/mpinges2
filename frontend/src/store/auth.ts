import { create } from 'zustand';
import { api, ApiError } from '../lib/api';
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
    } catch (err) {
      // Only a 401 means "signed out". A network blip or a 500 must not log the
      // visitor out of the app, which used to be what happened.
      if (err instanceof ApiError && err.status === 401) {
        set({ user: null });
      }
      set({ initialized: true });
    }
  },
  login: async (email, password) => {
    set({ loading: true });
    try {
      const res = await api.post<{ access_token: string; user: User }>('/auth/login', { email, password });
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
    set({ user: null });
    await useCartStore.getState().fetchCart();
  },
}));
