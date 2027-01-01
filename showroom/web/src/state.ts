import { create } from 'zustand';
import { hasProduct, product, store } from './data/api';
import type { CartLine, Order } from './data/types';

export type Mode = 'load' | 'overview' | 'walk' | 'focus';
export type Panel = null | 'cart' | 'shop' | 'checkout' | 'receipt' | 'map';
type State = {
  mode: Mode; progress: number; error: string; zone: string; item: string | null; moving: boolean; panel: Panel; dims: boolean; spin: boolean; low: boolean; hint: string;
  sel: Record<string, number[]>; cart: CartLine[]; promo: string; order: Order | null; query: string; department: string; defaults: Record<string, number[]>;
};
const KEY = 'express-market-3d-cart-2';
export const useStore = create<State>(() => ({
  mode: 'load', progress: 0, error: '', zone: '', item: null, moving: false, panel: null, dims: false, spin: false, low: false, hint: '', sel: {}, cart: [], promo: '', order: null, query: '', department: '', defaults: {},
}));
export const set = useStore.setState, get = useStore.getState;
export const chosen = (s: State, id: string) => s.sel[id] ?? s.defaults[id] ?? product(id).options.map(() => 0);

export function restoreCart() {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? '[]') as CartLine[];
    set({ cart: raw.filter(c => hasProduct(c.id) && c.n > 0 && product(c.id).options.every((o, i) => store.palettes[o.palette][c.sel?.[i]])) });
  } catch { /* empty cart */ }
  useStore.subscribe((s, p) => { if (s.cart !== p.cart) try { localStorage.setItem(KEY, JSON.stringify(s.cart)); } catch { /* private mode */ } });
}
export function addToCart(id: string) {
  const s = get(), sel = chosen(s, id), i = s.cart.findIndex(c => c.id === id && c.sel.join() === sel.join());
  set({ cart: i < 0 ? [...s.cart, { id, sel, n: 1 }] : s.cart.map((c, k) => (k === i ? { ...c, n: c.n + 1 } : c)) });
}
export const setCount = (i: number, n: number) => set(s => ({ cart: n < 1 ? s.cart.filter((_, k) => k !== i) : s.cart.map((c, k) => (k === i ? { ...c, n } : c)) }));
export function totals(cart: CartLine[], promo: string) {
  const sub = cart.reduce((t, c) => t + product(c.id).price * c.n, 0), off = Math.round((sub * (store.promos[promo] ?? 0)) / 100);
  return { sub, off, total: sub - off, count: cart.reduce((t, c) => t + c.n, 0) };
}
let timer = 0;
export function say(hint: string) { set({ hint }); clearTimeout(timer); if (hint) timer = window.setTimeout(() => set({ hint: '' }), 7000); }
