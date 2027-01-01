import type { Order, Product, StoreData } from './types';

/** The only place that knows where data lives. A Supabase version replaces these functions, nothing else changes. */
export let store: StoreData;
export let products: Product[] = [];
const byId = new Map<string, Product>();
export const product = (id: string) => byId.get(id)!;
export const hasProduct = (id: string) => byId.has(id);
export const zone = (id: string) => store.zones.find(z => z.id === id)!;
export const colour = (p: Product, i: number, k: number) => store.palettes[p.options[i].palette][k];

async function json<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}
export async function loadData() {
  [store, products] = await Promise.all([json<StoreData>('./data/store.json'), json<Product[]>('./data/products.json')]);
  for (const p of products) byId.set(p.id, p);
}

const ORDERS = 'express-market-3d-orders';
export async function submitOrder(order: Order) {
  try { const list = JSON.parse(localStorage.getItem(ORDERS) ?? '[]'); localStorage.setItem(ORDERS, JSON.stringify([...list, order].slice(-50))); } catch { /* private mode: the receipt still works */ }
}

const plain = (s: string) => s.toLowerCase().replace(/[‘’'`ʻ]/g, '');
export function search(q: string, department = ''): Product[] {
  const words = plain(q).split(/\s+/).filter(Boolean);
  const dep = (p: Product) => store.departments.find(d => d.id === p.department)?.name ?? '';
  return products.filter(p => (!department || p.department === department) && words.every(w => plain([p.name, p.text, p.material, p.sku, p.keywords ?? '', dep(p), zone(p.zone).name].join(' ')).includes(w)));
}
export const money = (n: number) => String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ' ') + ' so‘m';
