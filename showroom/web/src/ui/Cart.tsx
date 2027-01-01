import { useState } from 'react';
import { colour, money, product, store, submitOrder } from '../data/api';
import type { CartLine } from '../data/types';
import { get, set, setCount, totals, useStore } from '../state';
import { toZone } from '../three/player';
import { Dialog } from './Dialog';
import { Picture } from './Picture';

const colours = (c: CartLine) => product(c.id).options.map((_, i) => colour(product(c.id), i, c.sel[i])[0]).join(', ');
function Sums() { const cart = useStore(s => s.cart), promo = useStore(s => s.promo), t = totals(cart, promo); return <div className="space-y-1">{t.off > 0 && <><p className="flex justify-between"><span>Mahsulotlar</span><span>{money(t.sub)}</span></p><p className="flex justify-between text-[#00737d]"><span>Chegirma {store.promos[promo]}%</span><span>−{money(t.off)}</span></p></>}<p className="flex items-baseline justify-between"><span>Jami</span><strong className="text-2xl">{money(t.total)}</strong></p></div>; }

export function Cart() {
  const cart = useStore(s => s.cart), promo = useStore(s => s.promo), [code, setCode] = useState(''), [bad, setBad] = useState(false);
  const apply = (e: React.FormEvent) => { e.preventDefault(); const c = code.trim().toUpperCase(), ok = c in store.promos; setBad(!ok); set({ promo: ok ? c : '' }); };
  const order = () => { if (get().mode === 'load' || get().mode === 'overview') return set({ panel: 'checkout' }); set({ panel: null }); toZone(store.checkoutZone, () => set({ panel: 'checkout' })); };
  return <Dialog id="cart" title="Savat">
    <div className="min-h-0 flex-1 overflow-auto px-5">{cart.length ? cart.map((c, i) => <div key={c.id + c.sel.join()} className="grid grid-cols-[84px_1fr] gap-3 border-b border-stone-200 py-4">
      <Picture id={c.id} sel={c.sel} className="h-21 w-21 rounded-xl" /><div><b className="block font-semibold leading-snug">{product(c.id).name}</b><span className="text-sm text-stone-600">{colours(c)}</span>
        <div className="mt-1 flex flex-wrap items-center justify-between"><div className="flex items-center"><button className="qty" aria-label="Kamaytirish" onClick={() => setCount(i, c.n - 1)}>−</button><output className="w-8 text-center">{c.n}</output><button className="qty" aria-label="Ko‘paytirish" onClick={() => setCount(i, c.n + 1)}>+</button></div><span className="font-medium">{money(product(c.id).price * c.n)}</span></div><button className="link px-0!" onClick={() => setCount(i, 0)}>Olib tashlash</button></div></div>)
      : <p className="py-8 text-stone-600">Savat bo‘sh. Yoqqan mebelni tanlab, «Savatga» tugmasini bosing.</p>}</div>
    {cart.length > 0 && <div className="space-y-4 border-t border-stone-200 p-5"><form onSubmit={apply} className="flex gap-2"><input id="promo" className="field" placeholder="Chegirma kodi" aria-label="Chegirma kodi" value={code} onChange={e => { setCode(e.target.value); setBad(false); }} /><button className="pill h-12! bg-stone-100!">Qo‘llash</button></form>
      {bad && <p role="alert" className="text-sm text-red-800">Bunday kod yo‘q. Yozilishini tekshiring.</p>}{promo && <p className="text-sm text-[#00737d]">{promo} kodi qo‘llandi</p>}<Sums /><button id="order" className="main w-full" onClick={order}>Rasmiylashtirish</button></div>}
  </Dialog>;
}

const WHO = { name: '', phone: '', address: '', payment: 'cash' }; let draft = WHO;   // survives closing the form
export function Checkout() {
  const [f, setF] = useState(draft), cart = useStore(s => s.cart), edit = (k: keyof typeof WHO) => (e: React.ChangeEvent<HTMLInputElement>) => { draft = { ...f, [k]: e.target.value }; setF(draft); };
  const send = async (e: React.FormEvent) => { e.preventDefault(); const s = get(), d = new Date(), order = { id: `EM-${String(d.getTime()).slice(-6)}`, at: d.toISOString(), lines: s.cart, customer: f, promo: s.promo, total: totals(s.cart, s.promo).total }; await submitOrder(order); set({ order, cart: [], promo: '', panel: 'receipt' }); };
  return <Dialog id="checkout" title="Rasmiylashtirish" side="centre"><form onSubmit={send} className="min-h-0 space-y-4 overflow-auto p-5">
    <label className="lab">Ismingiz<input id="c-name" className="field" required autoComplete="name" value={f.name} onChange={edit('name')} /></label>
    <label className="lab">Telefon<input id="c-phone" className="field" required type="tel" autoComplete="tel" pattern="[+0-9 \(\)\-]{7,20}" title="Masalan: +998 90 555 01 23" placeholder="+998" value={f.phone} onChange={edit('phone')} /></label>
    <label className="lab">Manzil<input id="c-address" className="field" required autoComplete="street-address" value={f.address} onChange={edit('address')} /></label>
    <fieldset><legend className="mb-1 font-medium">To‘lov</legend>{store.payments.map(p => <label key={p.id} className="flex min-h-11 items-center gap-3"><input type="radio" name="pay" className="h-5 w-5 accent-[#00737d]" value={p.id} checked={f.payment === p.id} onChange={edit('payment')} />{p.name}</label>)}</fieldset>
    <Sums /><button id="send" className="main w-full" disabled={!cart.length}>Buyurtmani tasdiqlash</button><p className="text-sm text-stone-600">Namuna: buyurtma do‘konga yuborilmaydi, pul yechilmaydi.</p></form></Dialog>;
}
export function Receipt() {
  const o = useStore(s => s.order), [done, setDone] = useState(''); if (!o) return null; const d = new Date(o.at), two = (n: number) => String(n).padStart(2, '0'), when = `${two(d.getDate())}.${two(d.getMonth() + 1)}.${d.getFullYear()} ${two(d.getHours())}:${two(d.getMinutes())}`, pay = store.payments.find(p => p.id === o.customer.payment)?.name;
  const copy = async () => { try { await navigator.clipboard.writeText([`${store.name}, ${o.id}, ${when}`, ...o.lines.map(c => `${product(c.id).name} (${colours(c)}) × ${c.n}: ${money(product(c.id).price * c.n)}`), `Jami: ${money(o.total)}`, `${o.customer.name}, ${o.customer.phone}, ${o.customer.address}`, pay].join('\n')); setDone('Nusxalandi'); } catch { setDone('Nusxalab bo‘lmadi'); } };
  return <Dialog id="receipt" title="Buyurtma tayyor" side="centre"><div className="min-h-0 overflow-auto p-5"><div className="receipt"><p className="text-center text-2xl font-bold text-[#00737d]">{store.name}</p><p className="mb-3 text-center text-sm text-stone-600">{o.id}, {when}</p>
    {o.lines.map(c => <div key={c.id + c.sel.join()} className="row"><span>{product(c.id).name} × {c.n}<small>{colours(c)}</small></span><span className="whitespace-nowrap">{money(product(c.id).price * c.n)}</span></div>)}{o.promo && <div className="row"><span>Chegirma kodi</span><span>{o.promo}</span></div>}<div className="row all"><span>Jami</span><span>{money(o.total)}</span></div>
    <p className="mt-2 text-sm text-stone-600">{o.customer.name}, {o.customer.phone}<br />{o.customer.address}<br />{pay}</p></div>
    <div className="mt-4 flex flex-wrap gap-2"><button id="copy" className="main flex-1" onClick={copy}>{done || 'Nusxalash'}</button><button className="pill h-12! flex-1 bg-stone-100!" onClick={() => set({ panel: null })}>Do‘konga qaytish</button></div></div></Dialog>;
}
