import * as THREE from 'three';
import { product, products, store, zone as zoneOf } from '../data/api';
import type { Zone } from '../data/types';
import { get, say, set } from '../state';
import { detail, meta, need, part, places, setDoor, setEye, stepFades } from './world';

const { PI, sin, cos, min, max, abs, hypot, atan2 } = Math, V3 = THREE.Vector3;
const clamp = (v: number, a: number, b: number) => min(b, max(a, v)), wrap = (a: number) => a - 2 * PI * Math.round(a / (2 * PI));
const ease = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2), smooth = (a: number, b: number, t: number) => { t = clamp((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const damp = (a: number, b: number, k: number, dt: number) => (abs(b - a) < 1e-4 ? b : a + (b - a) * (1 - Math.exp(-k * dt)));
export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const touch = matchMedia('(pointer: coarse)').matches;
const EYE = 1.55, SPEED = 1.9, BODY = 0.27, LIMIT = { x0: -10.72, x1: 17.72, z: 6.72 };
type Pose = { p: THREE.Vector3; yaw: number; pitch: number; fov: number };
type Move = { from: Pose; pts: THREE.Vector3[]; t: number; sec: number; done?: () => void; curve?: THREE.CatmullRomCurve3 };

let W = 1, H = 1, move: Move | null = null, door = 0, doorTo = 0, poke = () => {};
const over = { az: 0.4, el: 0.72, k: 1, taz: 0.4, tel: 0.72, tk: 1 }, walk = { x: 0, z: 6, yaw: 0, pitch: -0.05, tyaw: 0, tpitch: -0.05, vx: 0, vz: 0 };
let target: { x: number; z: number } | null = null;
const orb = { az: 0, el: 0.3, r: 3, taz: 0, tel: 0.3, tr: 3, base: 0, r0: 3 }, view = { x: 0, y: 0, tx: 0, ty: 0 };
export const cur: Pose = { p: new V3(8, 15, 18), yaw: 0, pitch: 0, fov: 40 };
export const keys: Record<string, boolean> = {}, stick = { x: 0, y: 0 };
export const wire = (f: () => void) => { poke = f; };
export const resize = (w: number, h: number) => { W = w; H = h; frameCard(); poke(); };
/** Moves the picture aside so the open product card never covers the product. */
export function frameCard(el = document.getElementById('card')) { const wide = W > 760; view.tx = el && wide ? 190 : 0; view.ty = el && !wide ? el.offsetHeight / 2 - 24 : 0; poke(); }
export const centre = () => ({ x: W / 2 - view.tx, y: H / 2 - view.ty });

export const blocked = (x: number, z: number) => x < LIMIT.x0 || x > LIMIT.x1 || abs(z) > LIMIT.z || meta.solids.some(([a, b, c, d]) => x > a - BODY && x < c + BODY && -z > b - BODY && -z < d + BODY);
const clear = (a: THREE.Vector3, b: THREE.Vector3) => { const n = Math.ceil(hypot(b.x - a.x, b.z - a.z) / 0.15); for (let i = 1; i < n; i++) if (blocked(a.x + ((b.x - a.x) * i) / n, a.z + ((b.z - a.z) * i) / n)) return false; return true; };
/** Shortest way along the aisles, pulled straight wherever nothing stands in between. */
function route(a: THREE.Vector3, b: THREE.Vector3): THREE.Vector3[] {
  if (clear(a, b)) return []; const { nodes, links } = store.route, N = nodes.map(([x, z]) => new V3(x, EYE, z));
  const near = (p: THREE.Vector3) => N.reduce<[number, number]>((m, n, i) => { const d = hypot(p.x - n.x, p.z - n.z) + (clear(p, n) ? 0 : 8); return d < m[0] ? [d, i] : m; }, [1e9, 0])[1];
  const s = near(a), t = near(b), D = N.map(() => 1e9), P: (number | undefined)[] = [], Q = new Set(N.keys()); D[s] = 0;
  while (Q.size) { const u = [...Q].reduce((m, i) => (D[i] < D[m] ? i : m)); Q.delete(u); for (const [i, j] of links) { const v = i === u ? j : j === u ? i : -1; if (v < 0) continue; const d = D[u] + N[u].distanceTo(N[v]); if (d < D[v]) { D[v] = d; P[v] = u; } } }
  const way = [b]; for (let i: number | undefined = t; i !== undefined; i = P[i]) way.unshift(N[i]); way.unshift(a);
  const out: THREE.Vector3[] = []; let i = 0; while (i < way.length - 1) { let j = way.length - 1; while (j > i + 1 && !clear(way[i], way[j])) j--; i = j; out.push(way[i]); } return out.slice(0, -1);
}
const aim = (p: THREE.Vector3, t: THREE.Vector3) => { const d = t.clone().sub(p); return { p, yaw: atan2(d.x, -d.z), pitch: atan2(d.y, hypot(d.x, d.z)) }; };
function pose(): Pose {
  const s = get();
  if (s.mode === 'focus' && s.item) {
    const at = places[s.item], t = at.c.clone(), d = new V3(sin(orb.az) * cos(orb.el), sin(orb.el), cos(orb.az) * cos(orb.el)), [x0, x1, z0, z1] = zoneOf(product(s.item).zone).box; let r = orb.r;
    if (d.x) r = min(r, ((d.x > 0 ? x1 : x0) - t.x) / d.x); if (d.z) r = min(r, ((d.z > 0 ? z1 : z0) - t.z) / d.z); if (d.y > 0) r = min(r, (3.5 - t.y) / d.y); else if (d.y < 0) r = min(r, (0.15 - t.y) / d.y);
    return { ...aim(t.clone().addScaledVector(d, max(0.4, r)), t), fov: 42 };
  }
  if (s.mode === 'walk') return { p: new V3(walk.x, EYE, walk.z), yaw: walk.yaw, pitch: walk.pitch, fov: clamp((2 * Math.atan(Math.tan(0.625) / (W / H)) * 180) / PI, 46, 74) };
  const wide = W > 760, r = (wide ? max(37, 63 / (W / H)) : (46 / max(0.6, W / H)) * 0.84) * over.k, t = new V3(wide ? 1.4 : 3.5, 0, wide ? 1.6 : 4), p = new V3(sin(over.az) * cos(over.el), sin(over.el), cos(over.az) * cos(over.el)).multiplyScalar(r).add(t);
  return { ...aim(p, t), fov: wide ? 34 : 44 };
}
function go(pts: THREE.Vector3[], sec: number, done?: () => void) {
  target = null; walk.vx = walk.vz = 0; if (calm) { move = null; set({ moving: false }); done?.(); poke(); return; }
  move = { from: { p: cur.p.clone(), yaw: cur.yaw, pitch: cur.pitch, fov: cur.fov }, pts, t: 0, sec, done }; set({ moving: true }); poke();
}
const length = (...p: THREE.Vector3[]) => p.reduce((s, q, i) => (i ? s + q.distanceTo(p[i - 1]) : 0), 0);
const IN = new V3(0, EYE, 6.2), GATE = new V3(0, EYE, 8.8);
export function toZone(id: string, done?: () => void) {
  const z = zoneOf(id), e = new V3(z.eye[0], EYE, z.eye[1]), a = aim(e, new V3(...z.look)), outside = get().mode === 'overview';
  if (meta.chunks[id]) void need(id).catch(() => {});
  const pts = outside ? [new V3(1.2, 2.2, 14), GATE, IN, ...route(IN, e)] : route(cur.p, e); doorTo = 1;
  Object.assign(walk, { x: e.x, z: e.z, yaw: a.yaw, pitch: a.pitch, tyaw: a.yaw, tpitch: a.pitch }); set({ mode: 'walk', zone: id, item: null, dims: false, spin: false, hint: '' });
  const len = length(cur.p, ...pts, e);
  go(pts, outside ? 4.4 : clamp(1 + len * 0.17, 1.2, 4.6), () => { if (outside) say(touch ? 'Chapdagi dastak bilan yuring, ekranni surib atrofga qarang, mebelga bosing' : 'W A S D bilan yuring, sichqonchani bosib surib qarang, mebelga bosing'); done?.(); });
}
export function toOverview() {
  if (get().mode === 'overview') return; const pts = [...route(cur.p, IN), IN, GATE, new V3(1.4, 3, 14)]; doorTo = 1; set({ mode: 'overview', item: null, dims: false, spin: false, panel: null, hint: '' }); go(pts, 3.8, () => { doorTo = 0; });
}
export async function toItem(id: string) {
  const p = product(id), at = places[id]; await need(p.zone).catch(() => {});
  if (get().mode === 'overview') return toZone(p.zone, () => void toItem(id));
  const s = p.size.map(v => v / 100), big = hypot(s[0], s[1] * 0.7, s[2]), mob = W <= 760, half = (mob ? min(1, W / (H * 0.5)) : clamp((W - 400) / H, 0.5, 1)) * Math.tan((21 * PI) / 180);
  orb.r0 = clamp((big * 0.6) / half + 0.2, 0.95, 7) * (mob ? 1.55 : 1); orb.base = at.face; orb.az = orb.taz = at.face + (p.view.angle * PI) / 180; orb.el = orb.tel = id === 'pend' ? -0.08 : id === 'rug' ? 0.75 : clamp(0.34 - s[2] * 0.08, 0.12, 0.34) + (s[2] < 0.8 ? 0.1 : 0); orb.r = orb.tr = orb.r0;
  set({ mode: 'focus', item: id, zone: p.zone, dims: false, spin: false, hint: '' }); const end = pose().p, pts = route(cur.p, end); go(pts, clamp(0.9 + length(cur.p, ...pts, end) * 0.16, 1, 4.4));
}
export function leaveItem() {
  const s = get(); if (s.mode !== 'focus') return; const z = zoneOf(s.zone), at = places[s.item!].c; let p = new V3(cur.p.x, EYE, cur.p.z);
  if (blocked(p.x, p.z)) p = new V3(z.eye[0], EYE, z.eye[1]); const a = aim(p, new V3(at.x, EYE - 0.25, at.z));
  Object.assign(walk, { x: p.x, z: p.z, yaw: a.yaw, pitch: a.pitch, tyaw: a.yaw, tpitch: a.pitch }); set({ mode: 'walk', item: null, dims: false, spin: false }); go([], 0.9);
}
export const orbit = () => orb;

// ---------- each frame ----------
export function update(dt: number): boolean {
  const s = get(); let busy = false; const d = (o: Record<string, number>, k: string, sp: number) => { const v = damp(o[k], o['t' + k], sp, dt); if (v !== o[k]) { busy = true; o[k] = v; } };
  if (s.spin && s.mode === 'focus' && !move) { orb.taz += dt * 0.8; if (!product(s.item!).view.free) orb.taz = orb.base + sin((performance.now() / 1000) * 0.7) * 1.1; busy = true; }
  d(over, 'az', 7); d(over, 'el', 7); d(over, 'k', 7); d(orb, 'az', 9); d(orb, 'el', 9); d(orb, 'r', 8); d(walk, 'yaw', 14); d(walk, 'pitch', 14); d(view, 'x', 5); d(view, 'y', 5);
  if (s.mode === 'walk' && !move && !s.panel) {
    let f = (keys.w || keys.arrowup ? 1 : 0) - (keys.s || keys.arrowdown ? 1 : 0) - stick.y, r = (keys.d ? 1 : 0) - (keys.a ? 1 : 0) + stick.x; const turn = (keys.arrowright ? 1 : 0) - (keys.arrowleft ? 1 : 0), l = hypot(f, r); if (l > 1) { f /= l; r /= l; }
    if (turn) { walk.tyaw += turn * 1.7 * dt; busy = true; }
    let wx = (sin(walk.yaw) * f + cos(walk.yaw) * r) * SPEED, wz = (-cos(walk.yaw) * f + sin(walk.yaw) * r) * SPEED;
    if (l > 0.05) target = null; else if (target) { const dx = target.x - walk.x, dz = target.z - walk.z, L = hypot(dx, dz); if (L < 0.06) target = null; else { const v = min(SPEED, L * 2.6); wx = (dx / L) * v; wz = (dz / L) * v; } }
    walk.vx = damp(walk.vx, wx, 9, dt); walk.vz = damp(walk.vz, wz, 9, dt);
    if (hypot(walk.vx, walk.vz) > 0.01) {
      busy = true; const nx = walk.x + walk.vx * dt, nz = walk.z + walk.vz * dt;   // slide along whatever is in the way
      if (!blocked(nx, nz)) { walk.x = nx; walk.z = nz; } else if (!blocked(nx, walk.z)) { walk.x = nx; walk.vz = 0; if (target && abs(target.x - nx) < 0.1) target = null; } else if (!blocked(walk.x, nz)) { walk.z = nz; walk.vx = 0; if (target && abs(target.z - nz) < 0.1) target = null; } else { walk.vx = walk.vz = 0; target = null; }
      const hx = walk.x + sin(walk.yaw) * 1.6, hz = walk.z - cos(walk.yaw) * 1.6, far = (q: Zone) => hypot(hx - clamp(hx, q.box[0], q.box[1]), hz - clamp(hz, q.box[2], q.box[3])) + 0.25 * hypot(hx - q.look[0], hz - q.look[2]), now = zoneOf(s.zone), best = store.zones.reduce((m, q) => (far(q) < far(m) - (m === now ? 0.9 : 0) ? q : m), now);
      if (best !== now) set({ zone: best.id });
    } else walk.vx = walk.vz = 0;
  }
  const to = pose();
  if (move) {
    busy = true; const m = move; m.t = min(1, m.t + dt / m.sec); const e = ease(m.t), a = m.from, over_ = s.mode === 'overview';
    if (m.pts.length) {
      m.curve ||= new THREE.CatmullRomCurve3([a.p, ...m.pts, to.p], false, 'centripetal', 0.5); m.curve.getPointAt(e, cur.p); const g = m.curve.getTangentAt(clamp(e, 0.001, 0.999)), w = over_ ? 0 : smooth(0, 0.3, e) * (1 - smooth(0.5, 0.97, e)), base = a.yaw + wrap(to.yaw - a.yaw) * smooth(0.15, 1, e);
      cur.yaw = base + wrap(atan2(g.x, -g.z) - base) * w; cur.pitch = a.pitch + (to.pitch - a.pitch) * smooth(0, over_ ? 1 : 0.6, e);
    } else { cur.p.lerpVectors(a.p, to.p, e); cur.yaw = a.yaw + wrap(to.yaw - a.yaw) * e; cur.pitch = a.pitch + (to.pitch - a.pitch) * e; }
    cur.fov = a.fov + (to.fov - a.fov) * e; if (m.t >= 1) { move = null; set({ moving: false }); m.done?.(); }
  } else { cur.p.copy(to.p); cur.yaw = to.yaw; cur.pitch = to.pitch; cur.fov = to.fov; }
  const dn = damp(door, doorTo, 3.2, dt); if (dn !== door) { door = dn; setDoor(door); busy = true; }
  if (stepFades(dt)) busy = true; setEye(cur.p); detail(); return busy;
}
const E = new THREE.Euler(0, 0, 0, 'YXZ');
export function applyCamera(c: THREE.PerspectiveCamera) {
  c.position.copy(cur.p); c.quaternion.setFromEuler(E.set(cur.pitch, -cur.yaw, 0)); c.fov = cur.fov; c.aspect = W / H;
  if (abs(view.x) + abs(view.y) > 0.3) c.setViewOffset(W, H, view.x, view.y, W, H); else c.clearViewOffset(); c.updateProjectionMatrix(); c.updateMatrixWorld();
}

// ---------- pointer ----------
const ray = new THREE.Raycaster();
export function floorAt(x: number, y: number, c: THREE.Camera) {
  ray.setFromCamera(new THREE.Vector2((x / W) * 2 - 1, 1 - (y / H) * 2), c); const { origin: o, direction: v } = ray.ray; if (v.y > -0.02) return null; const t = -o.y / v.y; if (t > 14) return null;
  const p = o.clone().addScaledVector(v, t); return blocked(p.x, p.z) ? null : p;
}
export function look(dx: number, dy: number) {
  const s = get(), k = 3.4 / max(600, min(W, H)); if (move) return;
  if (s.mode === 'overview') { over.taz = clamp(over.taz - dx * k, -1.15, 1.15); over.tel = clamp(over.tel + dy * k, 0.3, 1.3); }
  else if (s.mode === 'focus') { if (s.spin) set({ spin: false }); const l = product(s.item!).view.free ? 9e9 : 1.25; orb.taz = orb.base + clamp(orb.taz - orb.base - dx * k * 1.5, -l, l); orb.tel = clamp(orb.tel + dy * k * 1.2, s.item === 'pend' ? -0.5 : 0.04, 1.15); }
  else if (s.mode === 'walk') { walk.tyaw -= dx * k; walk.tpitch = clamp(walk.tpitch + dy * k, -0.9, 0.7); } poke();
}
export function zoom(f: number) {
  const s = get(); if (move) return; if (s.mode === 'overview') over.tk = clamp(over.tk * f, 0.55, 1.15); else if (s.mode === 'focus') orb.tr = clamp(orb.tr * f, orb.r0 * 0.5, orb.r0 * 1.35);
  else if (s.mode === 'walk') { const q = (1 - f) * 5, t = target ?? { x: walk.x, z: walk.z }, n = { x: t.x + sin(walk.yaw) * q, z: t.z - cos(walk.yaw) * q }; if (!blocked(n.x, n.z)) target = n; } poke();
}
export function tap(x: number, y: number, c: THREE.Camera) {
  const s = get(); if (move) return; if (s.mode === 'overview') return toZone(store.start); if (s.mode !== 'walk' && s.mode !== 'focus') return;
  ray.setFromCamera(new THREE.Vector2((x / W) * 2 - 1, 1 - (y / H) * 2), c); let best: string | null = null, d = 9;
  for (const p of products) { if (s.mode === 'focus' && p.zone !== s.zone) continue; const o = part(p.id); if (!o || p.id === 'rug') continue; const h = ray.intersectObject(o, true)[0]; if (h && h.distance < d) { d = h.distance; best = p.id; } }
  if (best) { if (best !== s.item) void toItem(best); return; } if (s.mode === 'focus') return;
  const f = floorAt(x, y, c); if (f) { target = { x: f.x, z: f.z }; say(''); poke(); } else { const r = part('rug') && ray.intersectObject(part('rug')!, true)[0]; if (r && r.distance < 7) void toItem('rug'); }
}
