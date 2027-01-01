import { money, search, store, zone as zoneOf } from '../data/api';
import { addToCart, set, useStore } from '../state';
import { toItem } from '../three/player';
import { Dialog } from './Dialog';
import { Picture } from './Picture';

/** Quick shopping: the whole range without walking, with a way to each product in the store. */
export default function Shop() {
  const q = useStore(s => s.query), dep = useStore(s => s.department), cart = useStore(s => s.cart), open = useStore(s => s.panel === 'shop'), list = open ? search(q, dep) : [], n = (id: string) => cart.filter(c => c.id === id).reduce((t, c) => t + c.n, 0);
  return <Dialog id="shop" title="Tezkor katalog" side="full">
    <div className="px-5 pt-3"><input id="search" type="search" className="field" placeholder="Divan, shkaf, krovat, stol" aria-label="Mahsulot qidirish" value={q} onChange={e => set({ query: e.target.value })} />
      <div className="scroll mt-3 flex gap-2 pb-1">{[{ id: '', name: 'Hammasi' }, ...store.departments].map(d => <button key={d.id} className="chip" aria-pressed={dep === d.id} onClick={() => set({ department: d.id })}>{d.name}</button>)}</div></div>
    <div className="min-h-0 flex-1 overflow-auto p-5">{list.length ? <ul className="grid grid-cols-2 gap-x-4 gap-y-7 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">{list.map(p => <li key={p.id} className="flex flex-col">
      <button className="text-left" onClick={() => { set({ panel: null }); void toItem(p.id); }}><Picture id={p.id} className="aspect-square w-full rounded-2xl" /><b className="mt-2 block leading-snug font-semibold">{p.name}</b></button>
      <span className="text-[15px] text-stone-600">{p.size.join(' × ')} sm</span><span className="mt-1 font-semibold">{money(p.price)}</span>
      <div className="mt-auto flex flex-wrap gap-x-3 pt-2"><button className="link px-0! font-semibold text-[#00737d]!" onClick={() => addToCart(p.id)}>{n(p.id) ? `Savatda: ${n(p.id)}` : 'Savatga'}</button><button className="link px-0!" onClick={() => { set({ panel: null }); void toItem(p.id); }}>Joyi: {zoneOf(p.zone).name}</button></div></li>)}</ul>
      : <p className="py-10 text-stone-600">Hech narsa topilmadi. Boshqa so‘z yozing yoki «Hammasi» bo‘limini tanlang.</p>}</div>
  </Dialog>;
}
