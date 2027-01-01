import { useEffect, useRef } from 'react';
import { store } from '../data/api';
import { set, useStore } from '../state';
import { cur, toZone } from '../three/player';
import { meta } from '../three/world';
import { Dialog } from './Dialog';

function Plan({ big }: { big?: boolean }) {
  const me = useRef<SVGGElement>(null), zone = useStore(s => s.zone);
  useEffect(() => { let id = 0; const f = () => { me.current?.setAttribute('transform', `translate(${cur.p.x.toFixed(2)} ${cur.p.z.toFixed(2)}) rotate(${((cur.yaw * 180) / Math.PI).toFixed(1)})`); id = requestAnimationFrame(f); }; f(); return () => cancelAnimationFrame(id); }, []);
  return <svg viewBox="-11.4 -7.4 29.8 14.8" className="block w-full" aria-hidden={!big}>
    <rect x="-11" y="-7" width="29" height="14" fill="#fff" stroke="#55504d" strokeWidth=".18" />
    {store.zones.map(z => { const [x0, x1, y0, y1] = z.box, on = z.id === zone; return z.id === 'komod' ? null : <rect key={z.id} x={x0} y={y0} width={x1 - x0} height={y1 - y0} fill={on ? '#bfe3e5' : '#f3f1ee'} onClick={() => { set({ panel: null }); toZone(z.id); }} className={big ? 'cursor-pointer' : ''} />; })}
    {meta.solids.map(([a, b, c, d], i) => <rect key={i} x={a} y={-d} width={c - a} height={d - b} fill={Math.min(c - a, d - b) < 0.12 ? '#55504d' : '#c4beb7'} pointerEvents="none" />)}
    {big && store.zones.filter(z => !['komod', 'kirish'].includes(z.id)).map(z => <text key={z.id} x={(z.box[0] + z.box[1]) / 2} y={z.id === 'cash' ? 5 : (z.box[2] + z.box[3]) / 2 + (z.id === 'puf' ? 2 : 0)} textAnchor="middle" fontSize=".62" fontWeight="600" fill="#231f1e" stroke="#fff" strokeWidth=".16" paintOrder="stroke" pointerEvents="none">{z.name}</text>)}
    <g ref={me}><path d="M0 0 -1.5 -2.9A3.3 3.3 0 0 1 1.5 -2.9Z" fill="#00737d" opacity=".28" /><circle r={big ? 0.38 : 0.55} fill="#00737d" stroke="#fff" strokeWidth=".16" /></g>
  </svg>;
}
export function MiniMap() { const focus = useStore(s => s.mode === 'focus'); return <button id="minimap" className={`minimap ${focus ? 'max-md:hidden' : ''}`} onClick={() => set({ panel: 'map' })} aria-label="Xaritani ochish"><Plan /></button>; }
export function BigMap() { return <Dialog id="map" title="Do‘kon xaritasi" side="centre"><div className="overflow-auto p-5"><div className="min-w-[560px]"><Plan big /></div><div className="mt-4 flex flex-wrap gap-2">{store.zones.map(z => <button key={z.id} className="chip" onClick={() => { set({ panel: null }); toZone(z.id); }}>{z.name}</button>)}</div></div></Dialog>; }
