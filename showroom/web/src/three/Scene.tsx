import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { product, products, store } from '../data/api';
import { get, set, useStore } from '../state';
import { applyCamera, calm, floorAt, keys, leaveItem, look, orbit, resize, stick, tap, toItem, toZone, update, wire, zoom } from './player';
import { boot, fillStore, onShot, places, world } from './world';

const V = new THREE.Vector3(), labels = new Map<string, { el: HTMLElement; at: THREE.Vector3 }>();
function projectLabels(c: THREE.Camera, w: number, h: number) {
  for (const { el, at } of labels.values()) {
    V.copy(at).project(c); const ok = V.z < 1 && Math.abs(V.x) < 1.05 && Math.abs(V.y) < 1.05;
    el.style.transform = `translate(${(((V.x + 1) * w) / 2).toFixed(1)}px,${(((1 - V.y) * h) / 2).toFixed(1)}px) translate(-50%,-50%)`; el.style.visibility = ok ? 'visible' : 'hidden';
  }
}
const label = (id: string, at: THREE.Vector3) => (el: HTMLElement | null) => { if (el) labels.set(id, { el, at }); else labels.delete(id); };

function Engine() {
  const { gl, scene, camera, size, invalidate } = useThree(), [dpr, setDpr] = useState(() => Math.min(devicePixelRatio || 1, 2)), low = useStore(s => s.low), rate = useRef({ n: 0, slow: 0, last: 0 }), cam = camera as THREE.PerspectiveCamera;
  useEffect(() => { wire(() => invalidate(2)); resize(size.width, size.height); }, [size, invalidate]);
  useEffect(() => { gl.setPixelRatio(low ? Math.min(1, dpr) : dpr); gl.setSize(size.width, size.height, false); invalidate(2); }, [gl, dpr, low, size, invalidate]);
  useEffect(() => useStore.subscribe(() => invalidate(2)), [invalidate]);
  useEffect(() => {
    onShot(() => { applyCamera(cam); gl.render(scene, cam); });
    boot(gl, scene, () => invalidate(2)).then(() => { set({ mode: 'overview' }); void fillStore(); }).catch(e => { console.error(e); set({ error: 'Do‘kon yuklanmadi. Internetni tekshirib, sahifani yangilang.' }); });
  }, [gl, scene, cam, invalidate]);
  useFrame((_, raw) => {
    if (get().mode === 'load') return; const busy = update(Math.min(0.05, raw)); applyCamera(cam); projectLabels(cam, size.width, size.height); if (!busy) { rate.current.n = rate.current.slow = 0; return; } invalidate();
    // drop resolution when the device cannot keep up, then switch to the light mode
    const r = rate.current; if (raw < 0.25) { r.n++; if (raw > 0.027) r.slow++; if (r.n >= 50) { if (r.slow > 25) { if (dpr > 1) setDpr(Math.max(1, dpr * 0.78)); else if (!get().low) set({ low: true }); else if (dpr > 0.7) setDpr(0.7); } r.n = r.slow = 0; } }
  });
  return <><primitive object={world} /><Dimensions /><Marker /></>;
}

function Dimensions() {
  const on = useStore(s => s.dims), item = useStore(s => s.item), geo = useMemo(() => {
    if (!on || !item) return null; const p = product(item), at = places[item], [w, d, h] = p.size.map(v => v / 100), c = Math.cos(at.face), s = Math.sin(at.face), y0 = at.low + 0.01, o = 0.08, pts: THREE.Vector3[] = [], az = orbit().az - at.face;
    const P = (x: number, y: number, z: number) => new THREE.Vector3(at.c.x + x * c + z * s, y, at.c.z - x * s + z * c), side = Math.sin(az) >= 0 ? 1 : -1, f = Math.cos(az) >= 0 ? 1 : -1, zd = P(0, 0, 1).sub(P(0, 0, 0)), xd = P(1, 0, 0).sub(P(0, 0, 0)), mid: THREE.Vector3[] = [];
    const seg = (a: THREE.Vector3, b: THREE.Vector3, n: THREE.Vector3) => { const k = n.clone().multiplyScalar(0.04); pts.push(a, b, a.clone().add(k), a.clone().sub(k), b.clone().add(k), b.clone().sub(k)); mid.push(a.clone().add(b).multiplyScalar(0.5)); };
    seg(P(-w / 2, y0, f * (d / 2 + o)), P(w / 2, y0, f * (d / 2 + o)), zd); seg(P(side * (w / 2 + o), y0, -d / 2), P(side * (w / 2 + o), y0, d / 2), xd); seg(P(-side * (w / 2 + o), y0, (f * d) / 2), P(-side * (w / 2 + o), y0 + h, (f * d) / 2), xd);
    return { g: new THREE.BufferGeometry().setFromPoints(pts), mid };
  }, [on, item]);
  useEffect(() => { geo?.mid.forEach((m, i) => { const e = labels.get(`dim${i}`); if (e) e.at = m; }); return () => geo?.g.dispose(); }, [geo]);
  return geo ? <lineSegments geometry={geo.g} renderOrder={9} frustumCulled={false}><lineBasicMaterial color="#231f1e" depthTest={false} transparent /></lineSegments> : null;
}
const ring = new THREE.Mesh(new THREE.RingGeometry(0.15, 0.19, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#00737d', transparent: true, opacity: 0.8, depthWrite: false })); ring.visible = false;
const Marker = () => <primitive object={ring} />;

/** Mouse, touch and keyboard for the whole view. */
function useControls(box: React.RefObject<HTMLDivElement | null>, cam: React.RefObject<THREE.Camera | null>) {
  useEffect(() => {
    const el = box.current!, ptr = new Map<number, [number, number]>(); let down: { x: number; y: number; t: number } | null = null, pinch = 0;
    const redraw = () => look(0, 0), hide = () => { if (ring.visible) { ring.visible = false; redraw(); } };
    const pd = (e: PointerEvent) => { el.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); down = ptr.size === 1 ? { x: e.clientX, y: e.clientY, t: e.timeStamp } : null; pinch = 0; };
    const pm = (e: PointerEvent) => {
      const q = ptr.get(e.pointerId), s = get();
      if (!q) { if (s.mode === 'walk' && !s.moving && e.pointerType === 'mouse' && cam.current) { const f = floorAt(e.clientX, e.clientY, cam.current); if (f) ring.position.set(f.x, 0.03, f.z); if (f || ring.visible) { ring.visible = !!f; redraw(); } } else hide(); return; }
      const dx = e.clientX - q[0], dy = e.clientY - q[1]; ptr.set(e.pointerId, [e.clientX, e.clientY]); if (down && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 8) down = null;
      if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(pinch / d); pinch = d; return; } ring.visible = false; look(dx, dy);
    };
    const pu = (e: PointerEvent) => { if (!ptr.delete(e.pointerId)) return; pinch = 0; if (!down || e.type === 'pointercancel' || e.timeStamp - down.t > 500) return; down = null; if (cam.current) tap(e.clientX, e.clientY, cam.current); };
    const wh = (e: WheelEvent) => { e.preventDefault(); zoom(Math.exp(Math.max(-120, Math.min(120, e.deltaY * (e.deltaMode ? 30 : 1))) * 0.0014)); };
    const kd = (e: KeyboardEvent) => {
      if (document.querySelector('dialog[open]') || e.ctrlKey || e.metaKey || e.altKey || (e.target as HTMLElement).closest?.('input,textarea,select')) return; if (e.key === 'Escape') return leaveItem();
      const byCode: Record<string, string> = { KeyW: 'w', KeyA: 'a', KeyS: 's', KeyD: 'd' }, k = byCode[e.code] ?? e.key.toLowerCase(); if (!/^(w|a|s|d|arrow.*)$/.test(k)) return; if (get().mode === 'focus') leaveItem(); if (get().mode === 'walk') { keys[k] = true; redraw(); e.preventDefault(); }
    };
    const ku = (e: KeyboardEvent) => { const byCode: Record<string, string> = { KeyW: 'w', KeyA: 'a', KeyS: 's', KeyD: 'd' }; keys[byCode[e.code] ?? e.key.toLowerCase()] = false; }, clear = () => { for (const k in keys) keys[k] = false; stick.x = stick.y = 0; };
    el.addEventListener('pointerdown', pd); el.addEventListener('pointermove', pm); el.addEventListener('pointerup', pu); el.addEventListener('pointercancel', pu); el.addEventListener('pointerleave', hide); el.addEventListener('wheel', wh, { passive: false }); addEventListener('keydown', kd); addEventListener('keyup', ku); addEventListener('blur', clear);
    return () => { el.removeEventListener('pointerdown', pd); el.removeEventListener('pointermove', pm); el.removeEventListener('pointerup', pu); el.removeEventListener('pointercancel', pu); el.removeEventListener('pointerleave', hide); el.removeEventListener('wheel', wh); removeEventListener('keydown', kd); removeEventListener('keyup', ku); removeEventListener('blur', clear); };
  }, [box, cam]);
}

const KEY_ZONES = ['zal', 'kitchen', 'bed', 'tumba', 'cash', 'store'];   // a phone has no room for every label
function Labels() {
  const mode = useStore(s => s.mode), moving = useStore(s => s.moving), zone = useStore(s => s.zone), dims = useStore(s => s.dims), item = useStore(s => s.item);
  const small = innerWidth < 760;
  return <div className="labels">
    {mode === 'overview' && !moving && store.zones.filter(z => !['komod', 'kirish'].includes(z.id) && (!small || KEY_ZONES.includes(z.id))).map(z => <button key={z.id} className="tag" ref={label(z.id, new THREE.Vector3(Math.min(16, Math.max(-9, z.look[0])), 2.3, Math.min(5.9, z.look[2])))} onClick={() => toZone(z.id)}>{z.name}</button>)}
    {mode === 'walk' && !moving && products.filter(p => p.zone === zone).map(p => { const a = places[p.id]; return <button key={p.id} className="dot" aria-label={p.name} ref={label(p.id, new THREE.Vector3(a.c.x, p.id === 'rug' ? 0.05 : p.id === 'pend' ? a.low + 0.25 : a.low + (a.top - a.low) * 0.62, a.c.z + (p.id === 'rug' ? 0.95 : 0)))} onClick={() => void toItem(p.id)}><i /><span>{p.name}</span></button>; })}
    {dims && item && product(item).size.map((v, i) => <b key={i} className="dim" ref={label(`dim${i}`, new THREE.Vector3(0, -99, 0))}>{v} sm</b>)}
  </div>;
}

export default function Scene() {
  const box = useRef<HTMLDivElement>(null), cam = useRef<THREE.Camera>(null); useControls(box, cam);
  return <><div ref={box} className="view" aria-label="3D mebel do‘koni">
    <Canvas frameloop="demand" dpr={1} gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }} camera={{ near: 0.08, far: 130 }}
      onCreated={({ gl, camera }) => { gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.04; gl.setClearColor(0, 0); cam.current = camera; if (calm) camera.userData.calm = true; }}
      fallback={<p className="boot">Qurilmangiz 3D (WebGL) ni qo‘llamaydi. Boshqa brauzerda ochib ko‘ring.</p>}><Engine /></Canvas>
  </div><Labels /></>;
}
