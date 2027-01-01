import * as THREE from 'three';
import { GLTFLoader } from './lib/GLTFLoader.js';
import { PRODUCTS, ZONES, PALETTES, SHOP, ROUTE } from './catalog.js';

const $ = id => document.getElementById(id), { PI, sin, cos, min, max, abs, hypot, atan2 } = Math;
const clamp = (v, a, b) => min(b, max(a, v)), ease = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2, smooth = (a, b, t) => { t = clamp((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const wrap = a => a - 2 * PI * Math.round(a / (2 * PI)), money = n => String(n).replace(/\B(?=(\d{3})+$)/g, ' ') + ' so‘m';
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const esc = s => s.replace(/[&<>"']/g, c => `&#${c.charCodeAt()};`);
const EYE = 1.5, ROOM = { x: 10.72, z: 6.72 };

// ---------- shader: baked light carries diffuse, the panorama only reflections ----------
THREE.ShaderChunk.lights_fragment_maps = THREE.ShaderChunk.lights_fragment_maps
  .replace('irradiance += lightMapIrradiance;', `
    #ifdef USE_NORMALMAP_TANGENTSPACE
      vec3 keyDir = normalize((viewMatrix * vec4(.35, .8, .5, 0.)).xyz);
      lightMapIrradiance *= max(.25, 1. + .9 * (dot(normal, keyDir) - dot(nonPerturbedNormal, keyDir)));
    #endif
    irradiance += lightMapIrradiance;
    float specOcc = clamp(dot(lightMapIrradiance, vec3(.333)) * .55, .12, 1.);`)
  .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', `
    #ifndef USE_LIGHTMAP
      iblIrradiance += getIBLIrradiance( geometryNormal );
      float specOcc = 1.;
    #endif`)
  .replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', 'radiance += specOcc * getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );');

// ---------- renderer ----------
const canvas = $('view');
let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' }); }
catch (e) { $('loadText').textContent = 'Qurilmangiz 3D (WebGL) ni qo‘llamaydi. Boshqa brauzerda ochib ko‘ring.'; throw e; }
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.06; renderer.setClearColor(0, 0);
let dpr = min(devicePixelRatio || 1, 2);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 1, .08, 120);
let W = 1, H = 1, dirty = 3;
const wake = (n = 3) => { dirty = max(dirty, n); };
function resize() { W = innerWidth; H = innerHeight; renderer.setPixelRatio(dpr); renderer.setSize(W, H, false); wake(); }
addEventListener('resize', resize); resize();

// ---------- loading ----------
const A = './assets/', groups = {}, tint = {}, TEX = { wood: [.83, 1.66], floor: [1 / 2.4, 1 / 1.6], weave: [11, 11], boucle: [5, 5], rug: [3.2, 3.2], marble: [.8, .8], tile: [.42, .42] };
const AVG = { wood: .6, floor: .59, weave: .47, boucle: .53, rug: .5, marble: .66, tile: .6 };   // mean linear value of each albedo texture
let meta, got = 0, total = 1;
const tick = n => { got += n; $('bar').style.transform = `scaleX(${min(1, got / total)})`; };
async function bytes(u) {
  const r = await fetch(A + u); if (!r.ok) throw Error(u + ' ' + r.status);
  const rd = r.body.getReader(), c = []; for (;;) { const { done, value } = await rd.read(); if (done) break; c.push(value); tick(value.length); }
  return new Blob(c);
}
async function texture(u, srgb, ready) {
  const bmp = await createImageBitmap(await bytes(u), { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const t = new THREE.Texture(bmp); t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; ready?.(t); return t;
}
async function load() {
  meta = await (await fetch(A + 'scene.json')).json(); total = meta.bytes;
  const aniso = min(8, renderer.capabilities.getMaxAnisotropy()), tx = {};
  const detail = k => t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...TEX[k.replace('_n', '')]); t.anisotropy = aniso; if (k.startsWith('floor')) t.rotation = PI / 2; };
  const jobs = ['wood', 'wood_n', 'floor', 'weave', 'weave_n', 'boucle', 'boucle_n', 'rug', 'rug_n', 'marble', 'tile', 'tile_n'].map(async k => { tx[k] = await texture(k + '.webp', !k.endsWith('_n'), detail(k)); });
  const lm = {};
  jobs.push(...meta.lm.map(async k => { lm[k] = await texture(`lm_${k}.webp`, true, t => { t.channel = 1; t.anisotropy = 2; }); }));
  let gltf; jobs.push((async () => { gltf = await new GLTFLoader().parseAsync(await (await bytes('scene.glb')).arrayBuffer(), ''); })());
  jobs.push((async () => {
    const t = await texture('env.webp', true); t.mapping = THREE.EquirectangularReflectionMapping; t.flipY = false;
    const p = new THREE.PMREMGenerator(renderer); scene.environment = p.fromEquirectangular(t).texture; scene.environmentIntensity = meta.envRange; p.dispose(); t.dispose();
  })());
  await Promise.all(jobs);

  const cache = {};
  const material = (name, g) => {
    const key = name + '|' + g; if (cache[key]) return cache[key];
    const d = meta.mats[name]; let m;
    if (name === 'glow' || name === 'bulb') m = new THREE.MeshBasicMaterial({ color: name === 'glow' ? '#fffdf8' : '#ffe9c4', toneMapped: false });
    else if (name === 'glass') m = new THREE.MeshStandardMaterial({ color: '#dfe9ee', roughness: .04, transparent: true, opacity: .1, depthWrite: false });
    else {
      m = new THREE.MeshStandardMaterial({ color: '#' + d.c, roughness: d.r, metalness: d.m });
      if (d.t) { m.map = tx[d.t]; if (tx[d.t + '_n']) { m.normalMap = tx[d.t + '_n']; const s = { weave: .55, boucle: .9, wood: .35, rug: .8, tile: .5 }[d.t]; m.normalScale.set(s, s); } m.userData.k = 1 / AVG[d.t]; m.color.multiplyScalar(m.userData.k); }
      if (lm[g]) { m.lightMap = lm[g]; m.lightMapIntensity = meta.range * PI; }
      if (/leaf|paper|lamp|pend/.test(name)) m.side = THREE.DoubleSide;
      if (name === 'pave') {
        const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), gr = x.createRadialGradient(128, 128, 50, 128, 128, 126); gr.addColorStop(0, '#fff'); gr.addColorStop(1, '#000'); x.fillStyle = gr; x.fillRect(0, 0, 256, 256);
        m.alphaMap = new THREE.CanvasTexture(c); m.alphaMap.channel = 1; m.transparent = true; m.depthWrite = false;
      }
    }
    (tint[name] ||= []).push(m); return cache[key] = m;
  };
  for (const o of [...gltf.scene.children]) {
    const g = o.name; o.traverse(m => { if (m.isMesh) { m.material = material(m.material.name, g); m.matrixAutoUpdate = false; m.updateMatrix(); } });
    groups[g] = o; scene.add(o); if (g === 'ground') o.traverse(m => { m.renderOrder = -1; });
  }
  for (const p of PRODUCTS) {
    const b = meta.products[p.id]; p.c = new THREE.Vector3((b.min[0] + b.max[0]) / 2, (b.min[2] + b.max[2]) / 2, -(b.min[1] + b.max[1]) / 2);
    p.top = b.max[2]; p.low = b.min[2]; p.face = b.face; p.sel = p.opts.map(o => max(0, PALETTES[o.pal].findIndex(c => c[1] === meta.mats[o.mat].c)));
  }
  renderer.compile(scene, camera);
}

// ---------- colours ----------
const fades = new Map();
function paint(p, i, k, instant) {
  p.sel[i] = k; const o = p.opts[i], to = new THREE.Color('#' + PALETTES[o.pal][k][1]);
  for (const m of tint[o.mat] || []) { const t = to.clone().multiplyScalar(m.userData.k || 1); if (instant) { m.color.copy(t); fades.delete(m); } else fades.set(m, { a: m.color.clone(), b: t, t: 0 }); }
  wake();
}

// ---------- camera: each mode yields a pose, moves blend between poses ----------
let mode = 'load', zone = ZONES.find(z => z.id === 'tumba'), item = null, move = null, door = 0, doorTo = 0;
const START = zone;
const over = { az: .42, el: .68, taz: .42, tel: .68, k: 1, tk: 1 };
const walk = { x: 0, z: 4, yaw: 0, pitch: -.06, tx: 0, tz: 4, tyaw: 0, tpitch: -.06 };
const orb = { az: 0, el: .3, r: 3, taz: 0, tel: .3, tr: 3, base: 0, r0: 3 };
const view = { x: 0, y: 0, tx: 0, ty: 0 }, cur = { p: new THREE.Vector3(8, 15, 18), yaw: 0, pitch: 0, fov: 40 };
const fovFor = h => { const a = W / H; return clamp(2 * Math.atan(Math.tan(h / 2) / a) * 180 / PI, 44, 74); };
const aim = (p, t) => { const d = t.clone().sub(p); return { p, yaw: atan2(d.x, -d.z), pitch: atan2(d.y, hypot(d.x, d.z)) }; };
function pose() {
  if (mode === 'overview' || mode === 'load') {
    const wide = W > 720, r = (wide ? max(29, 42 / (W / H)) : 36 / max(.62, W / H) * .78) * over.k;
    const t = new THREE.Vector3(0, .4, wide ? .6 : 1.5), p = new THREE.Vector3(sin(over.az) * cos(over.el), sin(over.el), cos(over.az) * cos(over.el)).multiplyScalar(r).add(t);
    return { ...aim(p, t), fov: wide ? 34 : 44 };
  }
  if (mode === 'focus') {
    const t = item.c.clone(), d = new THREE.Vector3(sin(orb.az) * cos(orb.el), sin(orb.el), cos(orb.az) * cos(orb.el)); let r = orb.r;
    // stay inside the room
    const [x0, x1, z0, z1] = zone.box;
    if (d.x) r = min(r, ((d.x > 0 ? x1 : x0) - t.x) / d.x); if (d.z) r = min(r, ((d.z > 0 ? z1 : z0) - t.z) / d.z);
    if (d.y > 0) r = min(r, (3.5 - t.y) / d.y); else if (d.y < 0) r = min(r, (.15 - t.y) / d.y);
    return { ...aim(t.clone().addScaledVector(d, max(.4, r)), t), fov: 42 };
  }
  return { p: new THREE.Vector3(walk.x, EYE, walk.z), yaw: walk.yaw, pitch: walk.pitch, fov: fovFor(1.25) };
}
function go(pts, sec, done) {
  if (calm) { move = null; done?.(); wake(); return; }
  const from = { p: cur.p.clone(), yaw: cur.yaw, pitch: cur.pitch, fov: cur.fov };
  move = { from, pts, t: 0, sec, done, curve: null }; wake();
}
const placeWalk = (x, z, yaw, pitch) => Object.assign(walk, { x, z, yaw, pitch, tx: x, tz: z, tyaw: yaw, tpitch: pitch });
function setMode(m) { mode = m; document.body.dataset.mode = m; spots(); wake(); }

// shortest way along the aisles, then pulled straight wherever nothing stands in between
const clear = (a, b) => { const n = Math.ceil(hypot(b.x - a.x, b.z - a.z) / .2); for (let i = 1; i < n; i++) if (blocked(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n)) return false; return true; };
function route(a, b) {
  if (clear(a, b)) return []; const N = ROUTE.nodes.map(([x, z]) => new THREE.Vector3(x, EYE, z)), near = p => N.reduce((m, n, i) => { const d = p.distanceTo(n) + (clear(p, n) ? 0 : 6); return d < m[0] ? [d, i] : m; }, [1e9, 0])[1];
  const s = near(a), t = near(b), D = N.map(() => 1e9), P = []; D[s] = 0; const Q = new Set(N.keys());
  while (Q.size) { const u = [...Q].reduce((m, i) => D[i] < D[m] ? i : m); Q.delete(u); for (const [i, j] of ROUTE.links) { const v = i === u ? j : j === u ? i : -1; if (v >= 0 && D[u] + N[u].distanceTo(N[v]) < D[v]) { D[v] = D[u] + N[u].distanceTo(N[v]); P[v] = u; } } }
  const way = [b]; for (let i = t; i !== undefined; i = P[i]) way.unshift(N[i]); way.unshift(a);
  const res = [a]; let i = 0; while (i < way.length - 1) { let j = way.length - 1; while (j > i + 1 && !clear(way[i], way[j])) j--; i = j; res.push(way[i]); } return res.slice(1, -1);
}
function toZone(z, hint) {
  closeCard(); const wasOut = mode === 'overview'; zone = z;
  const e = new THREE.Vector3(z.eye[0], EYE, z.eye[1]), a = aim(e, new THREE.Vector3(...z.look)), pts = [];
  if (wasOut) pts.push(new THREE.Vector3(1.2, 2.2, 14), new THREE.Vector3(0, EYE, 8.8), new THREE.Vector3(0, EYE, 6.2), ...route(new THREE.Vector3(0, EYE, 6.2), e));
  else if (hypot(cur.p.x - e.x, cur.p.z - e.z) > 2.5) {
    pts.push(...route(cur.p, e));
  }
  placeWalk(e.x, e.z, a.yaw, a.pitch); doorTo = 1; setMode('walk');
  const len = [cur.p, ...pts, e].reduce((s, p, i, l) => i ? s + p.distanceTo(l[i - 1]) : 0, 0);
  go(pts, wasOut ? 4.2 : clamp(1.1 + len * .17, 1.3, 4), () => { if (!wasOut) return; say(matchMedia('(pointer:coarse)').matches ? 'Suring: atrofga qarash. Polga bosing: yurish. Nuqtaga bosing: mebelni ko‘rish' : 'Suring: atrofga qarash. Polga bosing yoki W A S D: yurish. Nuqtaga bosing: mebelni ko‘rish'); });
  nav(); if (hint) say(hint);
}
function toOverview() { closeCard(); const inside = mode !== 'overview'; if (!inside) return; const out = new THREE.Vector3(0, EYE, 6.2), pts = [...route(cur.p, out), out, new THREE.Vector3(0, EYE, 8.8), new THREE.Vector3(1.4, 3, 14)]; setMode('overview'); go(pts, 3.6, () => { doorTo = 0; }); nav(); say(); }
function toItem(p) {
  item = p; zone = ZONES.find(z => z.id === p.zone); doorTo = 1;
  const s = p.size.map(v => v / 100), big = hypot(s[0], s[1] * .7, s[2]), mob = W <= 720, half = (mob ? min(1, W / (H * .5)) : clamp((W - 380) / H, .5, 1)) * Math.tan(21 * PI / 180);
  orb.r0 = clamp(big * .6 / half + .2, .95, 7); if (mob) orb.r0 *= 1.55; orb.base = p.face; orb.az = orb.taz = p.face + p.az * PI / 180; orb.el = orb.tel = p.id === 'pend' ? -.08 : p.id === 'rug' ? .75 : clamp(.34 - s[2] * .08, .12, .34) + (s[2] < .8 ? .1 : 0); orb.r = orb.tr = orb.r0;
  setMode('focus'); const end = pose().p; go(cur.p.y > 3 ? [] : route(cur.p, end), clamp(.9 + cur.p.distanceTo(end) * .16, 1, 3.4)); card(); nav(); say();
}
function leaveItem() {
  if (mode !== 'focus') return; closeCard(); const z = zone, a = aim(new THREE.Vector3(z.eye[0], EYE, z.eye[1]), new THREE.Vector3(...z.look));
  placeWalk(z.eye[0], z.eye[1], a.yaw, a.pitch); setMode('walk'); go([], 1.2);
}

// ---------- frame ----------
const keys = {}, damp = (a, b, k, dt) => abs(b - a) < 1e-4 ? b : a + (b - a) * (1 - Math.exp(-k * dt));
function blocked(x, z) { const m = .28; if (abs(x) > ROOM.x - .1 || abs(z) > ROOM.z - .1) return true; return meta.solids.some(([a, b, c, d]) => x > a - m && x < c + m && -z > b - m && -z < d + m); }
function update(dt) {
  let busy = false;
  const d = (o, k, t, sp) => { const v = damp(o[k], o[t], sp, dt); if (v !== o[k]) busy = true; o[k] = v; };
  d(over, 'az', 'taz', 7); d(over, 'el', 'tel', 7); d(over, 'k', 'tk', 7); d(orb, 'az', 'taz', 9); d(orb, 'el', 'tel', 9); d(orb, 'r', 'tr', 8); d(walk, 'yaw', 'tyaw', 11); d(walk, 'pitch', 'tpitch', 11); d(view, 'x', 'tx', 5); d(view, 'y', 'ty', 5);
  if (mode === 'walk' && !move) {
    const f = (keys.w || keys.arrowup ? 1 : 0) - (keys.s || keys.arrowdown ? 1 : 0), s = (keys.d ? 1 : 0) - (keys.a ? 1 : 0), r = (keys.arrowright ? 1 : 0) - (keys.arrowleft ? 1 : 0);
    if (r) { walk.tyaw += r * 1.6 * dt; busy = true; }
    if (f || s) { const n = 2.6 * .24 / hypot(f, s); walk.tx = walk.x + (sin(walk.yaw) * f + cos(walk.yaw) * s) * n; walk.tz = walk.z + (-cos(walk.yaw) * f + sin(walk.yaw) * s) * n; }
    const dx = walk.tx - walk.x, dz = walk.tz - walk.z, L = hypot(dx, dz);
    if (L > .004) {
      busy = true; const st = min(L * (1 - Math.exp(-4.2 * dt)), 3.2 * dt), nx = walk.x + dx / L * st, nz = walk.z + dz / L * st;
      if (!blocked(nx, nz)) { walk.x = nx; walk.z = nz; } else if (!blocked(nx, walk.z) && abs(dx) > .01) { walk.x = nx; walk.tz = walk.z; } else if (!blocked(walk.x, nz) && abs(dz) > .01) { walk.z = nz; walk.tx = walk.x; } else { walk.tx = walk.x; walk.tz = walk.z; }
      const hx = walk.x + sin(walk.yaw) * 1.6, hz = walk.z - cos(walk.yaw) * 1.6, far = q => hypot(hx - clamp(hx, q.box[0], q.box[1]), hz - clamp(hz, q.box[2], q.box[3])) + .25 * hypot(hx - q.look[0], hz - q.look[2]), z = ZONES.reduce((m, q) => far(q) < far(m) - (m === zone ? .4 : 0) ? q : m, zone); if (z !== zone) { zone = z; nav(); spots(); }
    }
  }
  const to = pose();
  if (move) {
    busy = true; move.t = min(1, move.t + dt / move.sec); const e = ease(move.t), a = move.from;
    if (!move.curve) move.curve = new THREE.CatmullRomCurve3([a.p, ...move.pts, to.p], false, 'centripetal', .5);
    if (move.pts.length) {
      move.curve.getPointAt(e, cur.p); const g = move.curve.getTangentAt(clamp(e, .001, .999)), w = mode === 'overview' ? 0 : smooth(0, .3, e) * (1 - smooth(.5, .97, e)), ty = atan2(g.x, -g.z);
      const base = a.yaw + wrap(to.yaw - a.yaw) * smooth(.15, 1, e); cur.yaw = base + wrap(ty - base) * w; cur.pitch = a.pitch + (to.pitch - a.pitch) * smooth(0, mode === 'overview' ? 1 : .6, e);
    } else { cur.p.lerpVectors(a.p, to.p, e); cur.yaw = a.yaw + wrap(to.yaw - a.yaw) * e; cur.pitch = a.pitch + (to.pitch - a.pitch) * e; }
    cur.fov = a.fov + (to.fov - a.fov) * e;
    if (move.t >= 1) { const f = move.done; move = null; f?.(); spots(); }
  } else { cur.p.copy(to.p); cur.yaw = to.yaw; cur.pitch = to.pitch; cur.fov = to.fov; }
  const dn = damp(door, doorTo, 3.2, dt); if (dn !== door) { door = dn; busy = true; for (const [n, s] of [['doorL', -1], ['doorR', 1]]) if (groups[n]) groups[n].position.x = groups[n].userData.x0 + s * door * 1.02; }
  for (const [m, f] of fades) { f.t = min(1, f.t + dt / .35); m.color.lerpColors(f.a, f.b, ease(f.t)); busy = true; if (f.t >= 1) fades.delete(m); }
  return busy;
}
const V = new THREE.Vector3(), E = new THREE.Euler(0, 0, 0, 'YXZ');
function applyCamera() {
  camera.position.copy(cur.p); E.set(cur.pitch, -cur.yaw, 0); camera.quaternion.setFromEuler(E); camera.fov = cur.fov; camera.aspect = W / H;
  if (abs(view.x) + abs(view.y) > .3) camera.setViewOffset(W, H, view.x, view.y, W, H); else camera.clearViewOffset(); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
}
let last = 0, slow = 0, seen = 0, rid;
function frame(now) {
  rid = requestAnimationFrame(frame); const raw = now - last; last = now; if (mode === 'load') return;
  const dt = min(.05, raw / 1000); if (update(dt)) { wake(2);
    // drop resolution when the device cannot keep up
    if (raw < 250) { seen++; if (raw > 25) slow++; if (seen >= 50) { if (slow > 25 && dpr > .8) { dpr = max(.75, dpr * .78); resize(); } seen = slow = 0; } } }
  if (dirty <= 0) return; dirty--; applyCamera(); renderer.render(scene, camera); project();
}

// ---------- labels ----------
let marks = [];
function spots() {
  const list = mode === 'overview' ? ZONES.map(z => ({ cls: 'zone', name: z.name, at: V.clone().set(clamp(z.look[0], -9, 9.6), z.id === 'komod' ? .4 : 2.2, z.id === 'komod' ? -.6 : z.look[2]), run: () => toZone(z) }))
    : mode === 'walk' && !move ? PRODUCTS.filter(p => p.zone === zone.id).map(p => ({ cls: '', name: p.name, at: V.clone().set(p.c.x, p.id === 'rug' ? .05 : p.id === 'pend' ? p.low + .25 : p.low + (p.top - p.low) * .62, p.id === 'rug' ? p.c.z + .95 : p.c.z), run: () => toItem(p) })) : [];
  $('spots').replaceChildren(...list.map(m => { const b = document.createElement('button'), i = document.createElement('i'), s = document.createElement('span'); b.className = m.cls; s.textContent = m.name; b.append(i, s); b.setAttribute('aria-label', m.name); b.onclick = m.run; m.el = b; return b; })); marks = list; wake();
}
const toScreen = v => { V.copy(v).project(camera); return [(V.x + 1) * W / 2, (1 - V.y) * H / 2, V.z < 1 && abs(V.x) < 1.1 && abs(V.y) < 1.1]; };
function project() {
  for (const m of marks) { const [x, y, ok] = toScreen(m.at); m.el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)`; m.el.style.visibility = ok && mode !== 'load' ? 'visible' : 'hidden'; }
  if (dimOn) dimEls.forEach((el, i) => { const [x, y, ok] = toScreen(dimMid[i]); el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)`; el.style.visibility = ok ? 'visible' : 'hidden'; });
}

// ---------- dimensions ----------
let dimOn = false; const dimEls = [...$('dims').children], dimMid = [V.clone(), V.clone(), V.clone()];
const dimLine = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: '#231f1e', depthTest: false, transparent: true })); dimLine.renderOrder = 9; dimLine.visible = false; dimLine.frustumCulled = false; scene.add(dimLine);
function showDims(on) {
  dimOn = on && !!item; $('dims').hidden = !dimOn; dimLine.visible = dimOn; $('cDims').setAttribute('aria-pressed', dimOn); wake(); if (!dimOn) return;
  const [w, d, h] = item.size.map(v => v / 100), c = cos(item.face), s = sin(item.face), y0 = item.low + .01, o = .1, pts = [];
  const P = (x, y, z) => new THREE.Vector3(item.c.x + x * c + z * s, y, item.c.z - x * s + z * c), side = wrap(orb.az - item.face) >= 0 ? 1 : -1, zf = cos(orb.az - item.face) >= 0 ? 1 : -1;
  const seg = (a, b, n, i) => { const k = n.clone().multiplyScalar(.05); pts.push(a, b, a.clone().add(k), a.clone().sub(k), b.clone().add(k), b.clone().sub(k)); dimMid[i].copy(a).add(b).multiplyScalar(.5); };
  const zd = P(0, 0, 1).sub(P(0, 0, 0)), xd = P(1, 0, 0).sub(P(0, 0, 0));
  seg(P(-w / 2, y0, zf * (d / 2 + o)), P(w / 2, y0, zf * (d / 2 + o)), zd, 0); seg(P(side * (w / 2 + o), y0, -d / 2), P(side * (w / 2 + o), y0, d / 2), xd, 1); seg(P(-side * (w / 2 + o), y0, zf * d / 2), P(-side * (w / 2 + o), y0 + h, zf * d / 2), xd, 2);
  dimLine.geometry.dispose(); dimLine.geometry = new THREE.BufferGeometry().setFromPoints(pts); item.size.forEach((v, i) => { dimEls[i].textContent = v + ' sm'; });
}

// ---------- input ----------
const ptr = new Map(); let tap = null, pinch = 0; const ray = new THREE.Raycaster();
const ring = new THREE.Mesh(new THREE.RingGeometry(.15, .19, 40), new THREE.MeshBasicMaterial({ color: '#fff', transparent: true, opacity: .8, depthWrite: false })); ring.rotation.x = -PI / 2; ring.visible = false; scene.add(ring);
const rayAt = e => { ray.setFromCamera(new THREE.Vector2(e.clientX / W * 2 - 1, 1 - e.clientY / H * 2), camera); return ray; };
const floorHit = e => { const r = rayAt(e).ray; if (r.direction.y > -.02) return null; const t = -r.origin.y / r.direction.y; return t < 14 ? V.clone().copy(r.origin).addScaledVector(r.direction, t) : null; };
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); tap = ptr.size === 1 ? { x: e.clientX, y: e.clientY, t: e.timeStamp } : null; canvas.classList.add('drag'); pinch = 0; });
canvas.addEventListener('pointermove', e => {
  const q = ptr.get(e.pointerId);
  if (!q) { if (mode === 'walk' && !move && e.pointerType === 'mouse') { const f = floorHit(e), ok = f && !blocked(f.x, f.z); if (ok) ring.position.set(f.x, .03, f.z); if (ok || ring.visible) wake(1); ring.visible = !!ok; } return; }
  const dx = e.clientX - q[0], dy = e.clientY - q[1]; ptr.set(e.pointerId, [e.clientX, e.clientY]);
  if (tap && hypot(e.clientX - tap.x, e.clientY - tap.y) > 8) tap = null;
  if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(pinch / d); pinch = d; return; }
  const k = 3.4 / max(600, min(W, H));
  if (mode === 'overview') { over.taz = clamp(over.taz - dx * k, -1.15, 1.15); over.tel = clamp(over.tel + dy * k, .3, 1.3); }
  else if (mode === 'focus') { const l = item.free ? 9e9 : 1.25; orb.taz = orb.base + clamp(orb.taz - orb.base - dx * k * 1.5, -l, l); orb.tel = clamp(orb.tel + dy * k * 1.2, item.id === 'pend' ? -.5 : .04, 1.15); if (dimOn) showDims(true); }
  else if (mode === 'walk' && !move) { walk.tyaw -= dx * k; walk.tpitch = clamp(walk.tpitch + dy * k, -.9, .7); }
  ring.visible = false; wake();
});
const up = e => {
  if (!ptr.delete(e.pointerId)) return; if (!ptr.size) canvas.classList.remove('drag'); pinch = 0;
  if (!tap || e.type === 'pointercancel' || e.timeStamp - tap.t > 500 || move) return; tap = null;
  if (mode === 'overview') return toZone(START); if (mode !== 'walk' && mode !== 'focus') return;
  const r = rayAt(e), near = (mode === 'focus' ? PRODUCTS.filter(p => p.zone === item.zone) : PRODUCTS).map(p => ({ p, h: r.intersectObject(groups[p.id], true)[0]?.distance ?? 1e9 })).sort((a, b) => a.h - b.h)[0];
  if (near.h < 9 && near.p.id !== 'rug') { if (near.p !== item || mode !== 'focus') toItem(near.p); return; }
  if (mode === 'focus') return; const f = floorHit(e); if (f && !blocked(f.x, f.z) && f.z < ROOM.z) { walk.tx = f.x; walk.tz = f.z; say(); wake(); } else if (near.h < 9) toItem(near.p);
};
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('pointerleave', () => { if (ring.visible) { ring.visible = false; wake(1); } });
function zoom(f) {
  if (move) return; if (mode === 'overview') over.tk = clamp(over.tk * f, .6, 1.15); else if (mode === 'focus') orb.tr = clamp(orb.tr * f, orb.r0 * .5, orb.r0 * 1.35);
  else if (mode === 'walk') { const s = (1 - f) * 4; walk.tx += sin(walk.yaw) * s; walk.tz -= cos(walk.yaw) * s; } wake();
}
canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(clamp(e.deltaY * (e.deltaMode ? 30 : 1), -120, 120) * .0014)); }, { passive: false });
addEventListener('keydown', e => { if (document.querySelector('dialog[open]') || e.ctrlKey || e.metaKey) return; if (e.key === 'Escape') return leaveItem(); const k = e.key.toLowerCase(); if (/^(w|a|s|d|arrow.*)$/.test(k) && mode === 'walk') { keys[k] = 1; say(); wake(); e.preventDefault(); } });
addEventListener('keyup', e => { delete keys[e.key.toLowerCase()]; }); addEventListener('blur', () => { for (const k in keys) delete keys[k]; });

// ---------- interface ----------
const say = t => { $('hint').hidden = !t; $('hint').textContent = t || ''; clearTimeout(say.t); if (t) say.t = setTimeout(say, 7000); };
$('zones').innerHTML = ZONES.map((z, i) => `<button data-i="${i}">${z.name}</button>`).join('');
$('zones').onclick = e => { const b = e.target.closest('button'); if (b) toZone(ZONES[b.dataset.i]); };
function nav() { const inside = mode === 'walk' || mode === 'focus'; [...$('zones').children].forEach((b, i) => { const on = inside && ZONES[i] === zone; b.setAttribute('aria-current', on); if (on) $('zones').scrollTo({ left: b.offsetLeft - $('zones').clientWidth / 2 + b.offsetWidth / 2, behavior: calm ? 'auto' : 'smooth' }); }); }
function card() {
  const p = item; $('card').hidden = false; $('card').scrollTop = 0; $('cName').textContent = p.name; $('cText').textContent = p.text; $('cSize').textContent = p.size.join(' × ') + ' sm'; $('cPrice').textContent = money(p.price); $('add').textContent = 'Savatga';
  $('cOpts').innerHTML = p.opts.map((o, i) => `<div class="opt"><p>${o.label}: <b>${PALETTES[o.pal][p.sel[i]][0]}</b></p><div class="sw" role="radiogroup" aria-label="${o.label}">${PALETTES[o.pal].map(([n, c], k) => `<button role="radio" aria-checked="${k === p.sel[i]}" aria-label="${n}" title="${n}" data-i="${i}" data-k="${k}"><i style="--c:#${c}"></i></button>`).join('')}</div></div>`).join('');
  showDims(false); offset();
}
function offset() { const open = !$('card').hidden; view.tx = open && W > 720 ? 178 : 0; view.ty = open && W <= 720 ? $('card').offsetHeight / 2 - 24 : 0; wake(); }
addEventListener('resize', offset);
function closeCard() { $('card').hidden = true; if (dimOn) showDims(false); offset(); }
$('cOpts').onclick = e => { const b = e.target.closest('button'); if (!b) return; const i = +b.dataset.i, k = +b.dataset.k; paint(item, i, k); const g = b.closest('.opt'); g.querySelector('b').textContent = PALETTES[item.opts[i].pal][k][0]; for (const x of g.querySelectorAll('button')) x.setAttribute('aria-checked', x === b); delete shots[item.id]; $('add').textContent = 'Savatga'; };
$('closeCard').onclick = leaveItem; $('cDims').onclick = () => showDims(!dimOn);
const step = n => { const l = PRODUCTS.filter(p => p.zone === item.zone); toItem(l[(l.indexOf(item) + n + l.length) % l.length]); }; $('prev').onclick = () => step(-1); $('next').onclick = () => step(1);
$('home').onclick = () => { if (mode !== 'load') toOverview(); }; $('enter').onclick = () => toZone(START);

// product pictures come from the same scene, in the chosen colours
const shots = {}, shotCam = new THREE.PerspectiveCamera(30, 1, .05, 40), pad = document.createElement('canvas'); pad.width = pad.height = 256;
function shot(p) {
  if (shots[p.id]) return shots[p.id]; const s = p.size.map(v => v / 100), a = p.face + p.az * PI / 180, el = p.id === 'rug' ? .9 : .3, r = hypot(...s) * .5 / sin(15 * PI / 180) * .98;
  shotCam.position.set(sin(a) * cos(el), sin(el), cos(a) * cos(el)).multiplyScalar(r).add(p.c); shotCam.lookAt(p.c);
  const vis = scene.children.map(o => o.visible); for (const o of scene.children) o.visible = o === groups[p.id];
  const px = min(512, renderer.domElement.width, renderer.domElement.height), x = pad.getContext('2d'); renderer.setViewport(0, 0, px / dpr, px / dpr); renderer.setScissor(0, 0, px / dpr, px / dpr); renderer.setScissorTest(true); renderer.render(scene, shotCam);
  x.fillStyle = '#ece8e3'; x.fillRect(0, 0, 256, 256); x.drawImage(canvas, 0, canvas.height - px, px, px, 0, 0, 256, 256);
  renderer.setScissorTest(false); renderer.setViewport(0, 0, W, H); scene.children.forEach((o, i) => { o.visible = vis[i]; }); applyCamera(); renderer.render(scene, camera); wake(); return shots[p.id] = pad.toDataURL('image/webp', .85);
}

// cart
const KEY = 'express-market-3d-cart-1'; let cart = []; try { const s = JSON.parse(localStorage.getItem(KEY)); if (Array.isArray(s)) cart = s.filter(c => c.n > 0 && PRODUCTS.find(p => p.id === c.id && Array.isArray(c.sel) && p.opts.every((o, i) => PALETTES[o.pal][c.sel[i]]))); } catch {}
const prod = c => PRODUCTS.find(p => p.id === c.id), colours = c => prod(c).opts.map((o, i) => PALETTES[o.pal][c.sel[i]][0]).join(', '), sum = () => cart.reduce((s, c) => s + prod(c).price * c.n, 0);
function picture(c) { const p = prod(c); if (c.pic) return c.pic; const was = [...p.sel], old = shots[p.id]; delete shots[p.id]; c.sel.forEach((k, i) => paint(p, i, k, true)); c.pic = shot(p); was.forEach((k, i) => paint(p, i, k, true)); if (old) shots[p.id] = old; else delete shots[p.id]; return c.pic; }
function saveCart() { try { localStorage.setItem(KEY, JSON.stringify(cart.map(({ id, sel, n }) => ({ id, sel, n })))); } catch {} $('count').textContent = cart.reduce((s, c) => s + c.n, 0); }
function drawCart() {
  $('items').innerHTML = cart.length ? cart.map((c, i) => `<div class="item"><img src="${picture(c)}" alt=""><div><b>${prod(c).name}</b><small>${colours(c)}</small><div class="qty"><div><button data-i="${i}" data-d="-1" aria-label="Kamaytirish">−</button><output>${c.n}</output><button data-i="${i}" data-d="1" aria-label="Ko‘paytirish">+</button></div><span>${money(prod(c).price * c.n)}</span></div></div></div>`).join('') : '<p class="empty">Savat bo‘sh. Yoqqan mebelingizni tanlab, «Savatga» tugmasini bosing.</p>';
  $('sum').textContent = money(sum()); $('order').disabled = !cart.length;
}
$('items').onclick = e => { const b = e.target.closest('button'); if (!b) return; const c = cart[b.dataset.i]; c.n += +b.dataset.d; if (c.n < 1) cart.splice(b.dataset.i, 1); saveCart(); drawCart(); };
$('add').onclick = () => {
  const p = item, sel = [...p.sel], f = cart.find(c => c.id === p.id && c.sel.join() === sel.join()); for (const [m, x] of fades) m.color.copy(x.b); fades.clear(); const pic = shot(p);
  if (f) f.n++; else cart.push({ id: p.id, sel, n: 1, pic }); saveCart(); $('add').textContent = 'Yana qo‘shish';
  if (calm) return; const im = new Image(), t = $('openCart').getBoundingClientRect(), x = (W - view.tx * 2) / 2 - 60, y = (H - view.ty * 2) / 2 - 60; im.src = pic; im.className = 'fly'; im.alt = ''; document.body.append(im);
  im.animate([{ transform: `translate(${x}px,${y}px)`, opacity: .2 }, { transform: `translate(${x}px,${y - 20}px)`, opacity: 1, offset: .25 }, { transform: `translate(${t.x - 20}px,${t.y - 30}px) scale(.2)`, opacity: .9 }], { duration: 850, easing: 'cubic-bezier(.5,0,.3,1)' }).onfinish = () => { im.remove(); $('openCart').classList.remove('bump'); void $('openCart').offsetWidth; $('openCart').classList.add('bump'); };
};
$('openCart').onclick = () => { if (mode === 'load') return; drawCart(); $('cart').showModal(); };

// catalogue
let chip = ''; const chips = () => { $('chips').innerHTML = [['', 'Hammasi'], ...ZONES.slice(0, -1).map(z => [z.id, z.name])].map(([v, n]) => `<button data-v="${v}" aria-pressed="${v === chip}">${n}</button>`).join(''); };
async function drawCat() { chips(); const l = PRODUCTS.filter(p => !chip || p.zone === chip); $('grid').innerHTML = l.map(p => `<button data-id="${p.id}"><img alt="" ${shots[p.id] ? `src="${shots[p.id]}"` : ''}><b>${p.name}</b><small>${money(p.price)}</small></button>`).join(''); for (const p of l) { const im = $('grid').querySelector(`[data-id=${p.id}] img`); if (!shots[p.id]) { await new Promise(r => setTimeout(r, 16)); im.src = shot(p); } } }
$('chips').onclick = e => { const b = e.target.closest('button'); if (b) { chip = b.dataset.v; drawCat(); } };
$('openCat').onclick = () => { if (mode === 'load') return; chip = mode === 'overview' || zone === ZONES.at(-1) ? '' : zone.id; $('cat').showModal(); drawCat(); };
$('grid').onclick = e => { const b = e.target.closest('button'); if (!b) return; $('cat').close(); const p = PRODUCTS.find(p => p.id === b.dataset.id), z = ZONES.find(z => z.id === p.zone); if (mode === 'walk' && zone === z || mode === 'focus' && item.zone === p.zone || calm) return toItem(p); toZone(z); const d = move.done; move.done = () => { d?.(); toItem(p); }; };

// order
let orderText = '';
$('order').onclick = () => { $('cart').close(); toZone(ZONES.at(-1)); const show = () => { receipt(); $('receipt').showModal(); }; if (move) move.done = show; else show(); };
function receipt() {
  const now = new Date(), two = n => String(n).padStart(2, '0'), d = `${two(now.getDate())}.${two(now.getMonth() + 1)}.${now.getFullYear()} ${two(now.getHours())}:${two(now.getMinutes())}`;
  $('paper').innerHTML = `<h2>${esc(SHOP.name)}</h2><p>Buyurtma, ${d}</p>${cart.map(c => `<div><span>${prod(c).name} × ${c.n}<small>${colours(c)}</small></span><span>${money(prod(c).price * c.n)}</span></div>`).join('')}<div class="all"><span>Jami</span><span>${money(sum())}</span></div>`;
  orderText = `${SHOP.name}, buyurtma ${d}\n` + cart.map(c => `${prod(c).name} (${colours(c)}) × ${c.n}: ${money(prod(c).price * c.n)}`).join('\n') + `\nJami: ${money(sum())}`; $('copy').textContent = 'Buyurtmani nusxalash';
}
$('copy').onclick = async () => { try { await navigator.clipboard.writeText(orderText); $('copy').textContent = 'Nusxalandi'; } catch { $('copy').textContent = 'Nusxalab bo‘lmadi'; } };
$('again').onclick = () => $('receipt').close();
for (const d of document.querySelectorAll('dialog')) d.addEventListener('click', e => { if (e.target === d || e.target.closest('[data-close]')) d.close(); });
document.addEventListener('visibilitychange', () => { last = performance.now(); wake(); });

// ---------- start ----------
saveCart();
load().then(() => {
  for (const n of ['doorL', 'doorR']) if (groups[n]) groups[n].userData.x0 = groups[n].position.x;
  $('load').hidden = true; $('enter').hidden = false; setMode('overview'); if (!calm) { over.k = 1.12; over.az = .62; }
  last = performance.now(); rid = requestAnimationFrame(frame);
}).catch(e => { console.error(e); $('loadText').textContent = 'Do‘kon yuklanmadi. Internetni tekshirib, sahifani yangilang.'; });
self.showroom = { toZone: i => toZone(ZONES[i]), toItem: id => toItem(PRODUCTS.find(p => p.id === id)), get mode() { return mode; }, get moving() { return !!move; }, info: () => renderer.info.render, get dpr() { return dpr; } };
