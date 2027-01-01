import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import './shader';
import { products, store } from '../data/api';
import { chosen, get, set, useStore } from '../state';

type Box3 = { min: number[]; max: number[]; face: number };
type Meta = { products: Record<string, Box3>; solids: number[][]; mats: Record<string, { c: string; r: number; m: number; t: string }>; range: number; envRange: number; lm: string[]; chunks: Record<string, string[]>; size: Record<string, number> };
export type Place = { c: THREE.Vector3; low: number; top: number; face: number };

const A = './assets/', PI = Math.PI;
const REPEAT: Record<string, [number, number]> = { wood: [0.83, 1.66], floor: [1 / 2.4, 1 / 1.6], weave: [15, 15], boucle: [5, 5], rug: [3.2, 3.2], marble: [0.8, 0.8], tile: [0.42, 0.42] };
const MEAN: Record<string, number> = { wood: 0.6, floor: 0.59, weave: 0.47, boucle: 0.53, rug: 0.5, marble: 0.66, tile: 0.6 };  // average linear value of each texture
const BUMP: Record<string, number> = { weave: 0.3, boucle: 0.8, wood: 0.12, rug: 0.7, tile: 0.5 };

export const world = new THREE.Group();
export let meta: Meta;
export const places: Record<string, Place> = {};
const tex: Record<string, THREE.Texture> = {}, lightmaps: Record<string, THREE.Texture> = {}, materials: Record<string, THREE.Material> = {};
const slots: Record<string, THREE.MeshStandardMaterial[]> = {};
const parts: Record<string, { low?: THREE.Object3D; high?: THREE.Object3D }> = {};       // by product / group name
let gl: THREE.WebGLRenderer, scene: THREE.Scene, redraw = () => {};
let aniso = 4;

async function blob(name: string, tick?: (n: number) => void) {
  const r = await fetch(A + name); if (!r.ok || !r.body) throw new Error(`${name} ${r.status}`);
  const rd = r.body.getReader(), out: Uint8Array<ArrayBuffer>[] = [];
  for (;;) { const { done, value } = await rd.read(); if (done) break; out.push(value as Uint8Array<ArrayBuffer>); tick?.(value.length); }
  return new Blob(out);
}
async function texture(name: string, srgb: boolean, setup: (t: THREE.Texture) => void, tick?: (n: number) => void) {
  const t = new THREE.Texture(await createImageBitmap(await blob(name, tick), { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
  t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; setup(t); t.needsUpdate = true; return t;
}
function fadeMap() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!, g = x.createRadialGradient(128, 128, 56, 128, 128, 126);
  g.addColorStop(0, '#fff'); g.addColorStop(1, '#000'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); const t = new THREE.CanvasTexture(c); t.channel = 1; return t;
}
function material(name: string, group: string) {
  const key = `${name}|${group}`; if (materials[key]) return materials[key];
  const d = meta.mats[name];
  if (name === 'glow' || name === 'bulb') return (materials[key] = new THREE.MeshBasicMaterial({ color: name === 'glow' ? '#fffdf8' : '#ffe9c4', toneMapped: false }));
  if (name === 'glass') return (materials[key] = new THREE.MeshStandardMaterial({ color: '#dfe9ee', roughness: 0.04, transparent: true, opacity: 0.1, depthWrite: false }));
  const m = new THREE.MeshStandardMaterial({ color: `#${d.c}`, roughness: d.r, metalness: d.m });
  if (d.t) {
    m.map = tex[d.t]; m.userData.k = 1 / MEAN[d.t]; m.color.multiplyScalar(m.userData.k);
    const n = tex[`${d.t}_n`]; if (n && !get().low) { m.normalMap = n; m.normalScale.setScalar(BUMP[d.t]); }
  }
  if (lightmaps[group]) { m.lightMap = lightmaps[group]; m.lightMapIntensity = meta.range * PI; }
  if (/leaf|paper|lamp|pend/.test(name)) m.side = THREE.DoubleSide;
  if (name === 'pave') { m.alphaMap = fadeMap(); m.transparent = true; m.depthWrite = false; }
  (slots[name] ||= []).push(m); return (materials[key] = m);
}
async function chunk(file: string, level: 'low' | 'high', tick?: (n: number) => void) {
  const g = await new GLTFLoader().parseAsync(await (await blob(file, tick)).arrayBuffer(), '');
  for (const o of [...g.scene.children]) {
    o.traverse(c => { const m = c as THREE.Mesh; if (m.isMesh) { m.material = material((m.material as THREE.Material).name, o.name); m.matrixAutoUpdate = false; m.updateMatrix(); if (o.name === 'ground') m.renderOrder = -1; } });
    const p = (parts[o.name] ||= {}); p[level] = o; world.add(o);
  }
}
export const part = (id: string) => parts[id]?.high?.visible ? parts[id].high : parts[id]?.low ?? parts[id]?.high;

const loadingLow: Record<string, Promise<void>> = {}, loadingHigh: Record<string, Promise<void>> = {};
const isReady: Record<string, 0 | 1 | 2> = {};
const lmSetup = (t: THREE.Texture) => { t.channel = 1; t.anisotropy = 2; };
/** Light models plus their baked light: enough to see a department from anywhere. */
export const need = (z: string) => (loadingLow[z] ||= (async () => {
  await Promise.all(meta.chunks[z].map(async n => { lightmaps[n] = await texture(`lm_${n}.webp`, true, lmSetup); }));
  await chunk(`${z}.low.glb`, 'low'); isReady[z] = 1;
  for (const p of products) if (p.zone === z) paint(p.id, true); redraw();
})().catch(e => { delete loadingLow[z]; throw e; }));
/** Full-detail models, fetched only for the department the visitor is close to. */
export const needHigh = (z: string) => (loadingHigh[z] ||= (async () => { await need(z); await chunk(`${z}.glb`, 'high'); isReady[z] = 2; detail(true); redraw(); })().catch(e => { delete loadingHigh[z]; throw e; }));

const eye = new THREE.Vector3(); let lastDetail = -1e9;
/** Level of detail: full models nearby, light ones further away. */
export function detail(force = false, now = performance.now()) {
  if (!meta || (!force && now - lastDetail < 250)) return; lastDetail = now; const s = get(), inside = s.mode === 'walk' || s.mode === 'focus';
  for (const z of store.zones) {
    if (!meta.chunks[z.id]) continue; const dx = Math.max(z.box[0] - eye.x, 0, eye.x - z.box[1]), dz = Math.max(z.box[2] - eye.z, 0, eye.z - z.box[3]), d = Math.hypot(dx, dz);
    const near = inside && !s.low && (d < 2.5 || z.id === s.zone); if (near && !s.moving) void needHigh(z.id).catch(() => {});
    const high = isReady[z.id] === 2 && inside && !s.low && d < 5;
    for (const n of meta.chunks[z.id]) { const p = parts[n]; if (!p) continue; if (p.high) p.high.visible = high; if (p.low) p.low.visible = !high; }
  }
}
export const setEye = (v: THREE.Vector3) => eye.copy(v);

// ---------- colours ----------
const fades = new Map<THREE.MeshStandardMaterial, { a: THREE.Color; b: THREE.Color; t: number }>();
export function paint(id: string, instant = false, sel = chosen(get(), id)) {
  const p = products.find(q => q.id === id)!;
  p.options.forEach((o, i) => {
    const to = new THREE.Color(`#${store.palettes[o.palette][sel[i]][1]}`);
    for (const m of slots[o.slot] ?? []) { const b = to.clone().multiplyScalar(m.userData.k ?? 1); if (instant) { m.color.copy(b); fades.delete(m); } else fades.set(m, { a: m.color.clone(), b, t: 0 }); }
  }); redraw();
}
export function stepFades(dt: number) {
  for (const [m, f] of fades) { f.t = Math.min(1, f.t + dt / 0.35); m.color.lerpColors(f.a, f.b, f.t * f.t * (3 - 2 * f.t)); if (f.t >= 1) fades.delete(m); } return fades.size > 0;
}

// ---------- boot ----------
export async function boot(renderer: THREE.WebGLRenderer, sc: THREE.Scene, invalidate: () => void) {
  gl = renderer; scene = sc; redraw = invalidate; aniso = Math.min(8, gl.capabilities.getMaxAnisotropy());
  meta = await (await fetch(`${A}scene.json`)).json();
  const defaults: Record<string, number[]> = {};
  for (const p of products) {
    const b = meta.products[p.id]; places[p.id] = { c: new THREE.Vector3((b.min[0] + b.max[0]) / 2, (b.min[2] + b.max[2]) / 2, -(b.min[1] + b.max[1]) / 2), low: b.min[2], top: b.max[2], face: b.face };
    defaults[p.id] = p.options.map(o => Math.max(0, store.palettes[o.palette].findIndex(c => c[1] === meta.mats[o.slot].c)));
  }
  set({ defaults });
  const shell = meta.chunks.shell.filter(n => meta.lm.includes(n)), names = ['wood', 'wood_n', 'floor', 'weave', 'weave_n', 'boucle', 'boucle_n', 'rug', 'rug_n', 'marble', 'tile', 'tile_n'];
  const files = [...names.map(n => `${n}.webp`), ...shell.map(n => `lm_${n}.webp`), 'shell.glb', 'env.webp'], all = files.reduce((s, f) => s + (meta.size[f] ?? 0), 0); let got = 0;
  const tick = (n: number) => { got += n; set({ progress: Math.min(1, got / all) }); };
  await Promise.all([
    ...names.map(async n => { const k = n.replace('_n', ''); tex[n] = await texture(`${n}.webp`, !n.endsWith('_n'), t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...REPEAT[k]); t.anisotropy = aniso; if (k === 'floor') t.rotation = PI / 2; }, tick); }),
    ...shell.map(async n => { lightmaps[n] = await texture(`lm_${n}.webp`, true, lmSetup, tick); }),
    texture('env.webp', true, t => { t.mapping = THREE.EquirectangularReflectionMapping; }, tick).then(t => { const p = new THREE.PMREMGenerator(gl); scene.environment = p.fromEquirectangular(t).texture; scene.environmentIntensity = meta.envRange; p.dispose(); t.dispose(); }),
  ]);
  await chunk('shell.glb', 'high', tick); for (const n of ['doorL', 'doorR']) if (parts[n]?.high) parts[n].high!.userData.x = parts[n].high!.position.x;
}
/** Remaining departments arrive one by one in the background, nearest to the start first. */
export async function fillStore() {
  const s = store.zones.find(z => z.id === store.start)!, order = store.zones.filter(z => meta.chunks[z.id]).sort((a, b) => Math.hypot(a.look[0] - s.look[0], a.look[2] - s.look[2]) - Math.hypot(b.look[0] - s.look[0], b.look[2] - s.look[2]));
  const queue = [...order]; await Promise.all([0, 1, 2].map(async () => { for (let z; (z = queue.shift()); ) await need(z.id).catch(() => {}); }));
}
export function setDoor(k: number) { for (const [n, s] of [['doorL', -1], ['doorR', 1]] as const) { const o = parts[n]?.high; if (o) o.position.x = o.userData.x + s * k * 1.02; } }
useStore.subscribe((s, p) => { if (s.sel !== p.sel) for (const id in s.sel) if (s.sel[id] !== p.sel[id]) paint(id); if (s.low !== p.low) { for (const k in materials) { const m = materials[k] as THREE.MeshStandardMaterial, t = meta?.mats[k.split('|')[0]]?.t; if (t && tex[`${t}_n`]) { m.normalMap = s.low ? null : tex[`${t}_n`]; m.normalScale.setScalar(BUMP[t]); m.needsUpdate = true; } } detail(true); redraw(); } });

// ---------- product pictures, taken from the same models in the chosen colours ----------
const shots = new Map<string, string>(), cam = new THREE.PerspectiveCamera(30, 1, 0.05, 40);
let pad: HTMLCanvasElement | undefined;
export async function picture(id: string, sel = chosen(get(), id)): Promise<string> {
  const key = `${id}|${sel.join()}`, hit = shots.get(key); if (hit) return hit;
  const p = products.find(q => q.id === id)!; await need(p.zone); const o = part(id)!, at = places[id]; if (shots.has(key)) return shots.get(key)!;
  pad ||= Object.assign(document.createElement('canvas'), { width: 320, height: 320 });
  const s = p.size.map(v => v / 100), a = at.face + (p.view.angle * PI) / 180, el = id === 'rug' ? 0.9 : 0.3, r = (Math.hypot(...s) * 0.5) / Math.sin((15 * PI) / 180) * 0.98;
  cam.position.set(Math.sin(a) * Math.cos(el), Math.sin(el), Math.cos(a) * Math.cos(el)).multiplyScalar(r).add(at.c); cam.lookAt(at.c);
  const vis = world.children.map(c => c.visible), others = scene.children.map(c => c.visible); for (const c of world.children) c.visible = c === o; for (const c of scene.children) c.visible = c === world;
  paint(id, true, sel);
  const el2 = gl.domElement, dpr = gl.getPixelRatio(), px = Math.min(640, el2.width, el2.height), v = new THREE.Vector4(); gl.getViewport(v);
  gl.setViewport(0, 0, px / dpr, px / dpr); gl.setScissor(0, 0, px / dpr, px / dpr); gl.setScissorTest(true); gl.clear(); gl.render(scene, cam);
  const x = pad.getContext('2d')!; x.fillStyle = '#ecebe8'; x.fillRect(0, 0, 320, 320); x.drawImage(el2, 0, el2.height - px, px, px, 0, 0, 320, 320);
  gl.setScissorTest(false); gl.setViewport(v); world.children.forEach((c, i) => { c.visible = vis[i]; }); scene.children.forEach((c, i) => { c.visible = others[i]; });
  paint(id, true); redrawNow(); const url = pad.toDataURL('image/webp', 0.85); shots.set(key, url); return url;
}
let redrawNow = () => redraw(); export const onShot = (f: () => void) => { redrawNow = f; };
