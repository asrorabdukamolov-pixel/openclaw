import { useEffect, useRef } from 'react';
import { colour, money, product, products, store, zone as zoneOf } from '../data/api';
import { addToCart, chosen, set, totals, useStore } from '../state';
import { calm, centre, frameCard, leaveItem, stick, toItem, toOverview, toZone, touch } from '../three/player';
import { picture } from '../three/world';

export function Header() {
  const mode = useStore(s => s.mode), zone = useStore(s => s.zone), cart = useStore(s => s.cart), promo = useStore(s => s.promo), nav = useRef<HTMLElement>(null), inside = mode === 'walk' || mode === 'focus', n = totals(cart, promo).count;
  useEffect(() => { const b = nav.current?.querySelector<HTMLElement>('[aria-current=true]'); if (b && nav.current) nav.current.scrollTo({ left: b.offsetLeft - nav.current.clientWidth / 2 + b.offsetWidth / 2, behavior: calm ? 'auto' : 'smooth' }); }, [zone, inside]);
  return <header>
    <button className="logo" onClick={toOverview} aria-label="Do‘konni tepadan ko‘rish">{store.name}</button>
    <div className="flex gap-2"><button id="open-shop" className="pill" onClick={() => set({ panel: 'shop' })}><svg viewBox="0 0 20 20" width="18" aria-hidden><circle cx="9" cy="9" r="6" fill="none" stroke="currentColor" strokeWidth="2" /><path d="m13.5 13.5 4 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>Katalog</button>
      <button id="open-cart" className="pill" onClick={() => set({ panel: 'cart' })}>Savat <b className="badge">{n}</b></button></div>
    {inside && <nav ref={nav} aria-label="Bo‘limlar" className={mode === 'focus' ? 'max-md:hidden' : ''}>{store.zones.map(z => <button key={z.id} aria-current={z.id === zone} onClick={() => toZone(z.id)}>{z.name}</button>)}</nav>}
  </header>;
}

export function Intro() {
  const mode = useStore(s => s.mode), p = useStore(s => s.progress), error = useStore(s => s.error);
  return <section className="intro">
    <h1>Ichiga kirib ko‘riladigan mebel do‘koni</h1><p>Yo‘laklar bo‘ylab yuring, mebelni aylantiring, rangini tanlang va buyurtma bering.</p>
    {error ? <p role="alert" className="font-semibold text-red-800">{error}</p> : mode === 'load' ? <div role="status"><span>Do‘kon ochilmoqda</span><div className="bar"><i style={{ transform: `scaleX(${p})` }} /></div></div>
      : <div className="flex flex-wrap gap-2"><button id="enter" className="main" onClick={() => toZone(store.start)}>Do‘konga kirish</button><button id="quick" className="pill h-12! bg-stone-100!" onClick={() => set({ panel: 'shop' })}>Tezkor katalog</button></div>}
    <small>Namuna: mahsulotlar, narxlar va qoldiq misol uchun berilgan.</small>
  </section>;
}

export function Hint() { const t = useStore(s => s.hint); return t ? <p className="hint">{t}</p> : null; }

export function Joystick() {
  const knob = useRef<HTMLElement>(null), base = useRef<HTMLDivElement>(null); useEffect(() => () => { stick.x = stick.y = 0; }, []); if (!touch) return null;
  const at = (e: React.PointerEvent | null) => { let x = 0, y = 0; if (e) { const b = base.current!.getBoundingClientRect(), r = b.width / 2; x = (e.clientX - b.x - r) / (r * 0.7); y = (e.clientY - b.y - r) / (r * 0.7); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } } stick.x = x; stick.y = y; knob.current!.style.transform = `translate(${x * 34}px,${y * 34}px)`; set({ hint: '' }); };
  return <div ref={base} className="stick" role="application" aria-label="Yurish dastagi" onPointerDown={e => { e.currentTarget.setPointerCapture(e.pointerId); at(e); }} onPointerMove={e => { if (e.currentTarget.hasPointerCapture(e.pointerId)) at(e); }} onPointerUp={() => at(null)} onPointerCancel={() => at(null)}><i ref={knob} /></div>;
}

/** The picture flies into the cart button. */
export async function fly(id: string) {
  if (calm) return; const im = new Image(), t = document.getElementById('open-cart')!.getBoundingClientRect(), c = centre(), x = c.x - 60, y = c.y - 60; im.src = await picture(id); im.className = 'fly'; im.alt = ''; document.body.append(im);
  im.animate([{ transform: `translate(${x}px,${y}px)`, opacity: 0.2 }, { transform: `translate(${x}px,${y - 20}px)`, opacity: 1, offset: 0.25 }, { transform: `translate(${t.x - 20}px,${t.y - 30}px) scale(.2)`, opacity: 0.9 }], { duration: 850, easing: 'cubic-bezier(.5,0,.3,1)' }).onfinish = () => im.remove();
}
export const delivery = (id: string) => { const p = product(id); return p.stock ? `Yetkazish ${p.deliveryDays} kunda` : `Buyurtma asosida, ${p.deliveryDays} kunda`; };
export function Options({ id }: { id: string }) {
  const p = product(id), sel = useStore(s => chosen(s, id));
  return <>{p.options.map((o, i) => <div key={o.slot} className="mt-3"><p className="text-[15px]">{o.label}: <b className="font-semibold">{colour(p, i, sel[i])[0]}</b></p>
    <div className="swatches" role="radiogroup" aria-label={o.label}>{store.palettes[o.palette].map(([n, c], k) => <button key={n} role="radio" aria-checked={k === sel[i]} aria-label={n} title={n} onClick={() => set(s => ({ sel: { ...s.sel, [id]: sel.map((v, j) => (j === i ? k : v)) } }))}><i style={{ background: `#${c}` }} /></button>)}</div></div>)}</>;
}
export function Card({ id }: { id: string }) {
  const p = product(id), dims = useStore(s => s.dims), spin = useStore(s => s.spin), ref = useRef<HTMLElement>(null), list = products.filter(q => q.zone === p.zone), step = (n: number) => void toItem(list[(list.indexOf(p) + n + list.length) % list.length].id);
  useEffect(() => { frameCard(ref.current); const ro = new ResizeObserver(() => frameCard(ref.current)); ro.observe(ref.current!); return () => { ro.disconnect(); frameCard(null); }; }, []);
  return <aside id="card" ref={ref} aria-label={p.name}>
    <button className="x absolute right-2 top-2" onClick={leaveItem} aria-label="Yopish">×</button>
    <h2>{p.name}</h2><p className="mt-1 text-stone-600">{p.text}</p>
    <div className="mt-3 flex items-baseline justify-between gap-3"><strong className="text-[22px] whitespace-nowrap">{money(p.price)}</strong><span className={`text-[15px] font-medium ${p.stock ? 'text-[#00737d]' : 'text-stone-600'}`}>{p.stock ? `Omborda ${p.stock} ta` : 'Omborda yo‘q'}</span></div>
    <div className="mt-3 flex gap-2"><button id="buy" className="main flex-1 px-3!" onClick={() => { addToCart(id); set({ panel: 'cart' }); }}>Hoziroq olish</button><button id="add" className="pill flex-1 h-12! bg-stone-100!" onClick={() => { addToCart(id); void fly(id); }}>Savatga</button></div>
    <Options id={id} />
    <div className="mt-3 flex gap-2"><button className="tool" aria-pressed={spin} onClick={() => set({ spin: !spin })}>360° aylantirish</button><button id="dims" className="tool" aria-pressed={dims} onClick={() => set({ dims: !dims })}>O‘lchamini ko‘rsatish</button></div>
    <details className="mt-3"><summary>Batafsil</summary><dl><dt>O‘lcham</dt><dd>{p.size.join(' × ')} sm</dd><dt>Material</dt><dd>{p.material}</dd><dt>Yetkazish</dt><dd>{delivery(id)}</dd><dt>Artikul</dt><dd>{p.sku}</dd><dt>Joyi</dt><dd>{zoneOf(p.zone).name}</dd></dl></details>
    <div className="-mx-2 mt-1 flex justify-between"><button className="link" onClick={() => step(-1)}>Oldingisi</button><button className="link" onClick={() => step(1)}>Keyingisi</button></div>
  </aside>;
}
