"""Builds the furniture showroom, bakes its light and exports web assets.
Usage: build.py OUT_DIR FONT.ttf [--preview out.png] [--samples N]"""
import bpy, bmesh, sys, math, json, os, random
from mathutils import Vector, Matrix, noise
from math import pi, sin, cos, radians

OUT, FONT = sys.argv[1:3]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg('--samples', 24)); PREVIEW = arg('--preview')
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; C = bpy.context
random.seed(3)

# ---------- materials: name -> (sRGB hex, roughness, metalness, texture) ----------
MATS = {
 'sofa.fab': ('b9ab98', .95, 0, 'weave'), 'arm.fab': ('a4552f', .95, 0, 'boucle'), 'bed.fab': ('8f8a80', .95, 0, 'weave'),
 'bench.fab': ('e6dccb', .95, 0, 'boucle'), 'chair.fab': ('5d6b57', .95, 0, 'weave'), 'ochair.fab': ('3f4a5c', .95, 0, 'weave'),
 'sofa.wood': ('6b4a33', .5, 0, 'wood'), 'arm.wood': ('6b4a33', .5, 0, 'wood'), 'coffee.wood': ('b98d5f', .5, 0, 'wood'), 'tv.wood': ('b98d5f', .5, 0, 'wood'),
 'night.wood': ('6b4a33', .5, 0, 'wood'), 'bench.wood': ('6b4a33', .5, 0, 'wood'), 'ward.wood': ('b98d5f', .5, 0, 'wood'), 'table.wood': ('6b4a33', .45, 0, 'wood'), 'chair.wood': ('6b4a33', .5, 0, 'wood'),
 'side.wood': ('b98d5f', .5, 0, 'wood'), 'desk.wood': ('b98d5f', .45, 0, 'wood'), 'shelf.wood': ('b98d5f', .5, 0, 'wood'),
 'lamp.shade': ('20201f', .4, 0, ''), 'pend.shade': ('d9a441', .4, 0, ''), 'rug.fab': ('cfc4b2', 1, 0, 'rug'),
 'rugb.fab': ('b7a79a', 1, 0, 'rug'), 'rugc.fab': ('8793a3', 1, 0, 'rug'),
 'marble': ('efece6', .22, 0, 'marble'), 'brass': ('c79a55', .3, 1, ''), 'steel': ('9a9a9a', .32, 1, ''), 'black': ('1f1f20', .5, 0, ''),
 'screen': ('0b0c0f', .12, 0, ''), 'linen': ('f1eee8', .95, 0, 'weave'), 'linen2': ('c9b8a6', .95, 0, 'weave'), 'pilA': ('c27a4a', .95, 0, 'boucle'), 'pilB': ('efe7da', .95, 0, 'boucle'),
 'throw': ('7c2f3b', .95, 0, 'boucle'), 'ceramic': ('ece7df', .35, 0, ''), 'clay': ('b5694a', .8, 0, ''), 'soil': ('3a2c22', 1, 0, ''), 'bark': ('6e5a46', .9, 0, ''),
 'leaf': ('4f7a45', .6, 0, ''), 'treeleaf': ('5f8f4c', .8, 0, ''), 'paper': ('f4f0e8', .9, 0, ''), 'bookA': ('7c2f3b', .8, 0, ''), 'bookB': ('2f4a5f', .8, 0, ''), 'bookC': ('d2a45a', .8, 0, ''), 'bookD': ('e6dfd2', .8, 0, ''),
 'floor': ('cdb595', .42, 0, 'floor'), 'white': ('f3f1ed', .9, 0, ''), 'ceil': ('f4f3f0', .95, 0, ''), 'skirt': ('faf9f6', .6, 0, ''), 'cap': ('ffffff', .9, 0, ''),
 'wallL': ('b4bab0', .92, 0, ''), 'wallB': ('8c6570', .92, 0, ''), 'wallD': ('c9a48c', .92, 0, ''), 'wallO': ('6f8496', .92, 0, ''), 'brand': ('7c1f33', .6, 0, ''),
 'slat': ('8a5f40', .5, 0, 'wood'), 'frame': ('26262a', .45, 0, ''), 'sign': ('fffdf8', .6, 0, ''), 'pave': ('d3d0ca', .95, 0, ''), 'kerb': ('bdb9b1', .95, 0, ''), 'hedge': ('55803f', .95, 0, ''),
 'glow': ('ffffff', 1, 0, ''), 'bulb': ('fff0d8', 1, 0, ''), 'glass': ('ffffff', .05, 0, ''),
}
AVG = {'wood': .97, 'floor': .97, 'weave': .82, 'boucle': .85, 'rug': .85, 'marble': .95}
lin = lambda h: [((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in bytes.fromhex(h)]
def mat(n):
    m = bpy.data.materials.get(n)
    if m: return m
    hx, rough, metal, tex = MATS[n]; m = bpy.data.materials.new(n); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(hx), 1); b.inputs['Roughness'].default_value = rough
    if n in ('glow', 'bulb'):
        b.inputs['Emission Color'].default_value = (1, .985, .96, 1) if n == 'glow' else (1, .78, .5, 1); b.inputs['Emission Strength'].default_value = 9 if n == 'glow' else 14
    return m

# ---------- geometry helpers ----------
PARTS = []          # parts of the group being built
def evaluated(o):
    dg = C.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear(); o.data = me; return o
def box_uv(me, grain=None):
    """Metre-scale box projection; U runs along the part's longest axis (wood grain)."""
    uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    vs = [v.co for v in me.vertices]; dim = [max(v[i] for v in vs) - min(v[i] for v in vs) for i in range(3)]
    g = grain if grain is not None else dim.index(max(dim)); off = (random.random() * 3, random.random() * 3)
    for p in me.polygons:
        n = [abs(c) for c in p.normal]; k = n.index(max(n)); ax = [i for i in range(3) if i != k]
        if g in ax: ax = [g] + [i for i in ax if i != g]
        for li in p.loop_indices:
            co = vs[me.loops[li].vertex_index]; uv.data[li].uv = (co[ax[0]] + off[0], co[ax[1]] + off[1])
def add(me, m, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, uv=True, grain=None, scale=(1, 1, 1)):
    o = bpy.data.objects.new('p', me); S.collection.objects.link(o)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if uv: box_uv(me, grain)
    me.materials.clear(); me.materials.append(mat(m))
    o.matrix_world = Matrix.Translation(loc) @ (Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')) @ Matrix.Diagonal((*scale, 1))
    PARTS.append(o); return o
def box(m, size, loc, bev=.004, seg=2, rot=(0, 0, 0), grain=None):
    """loc = centre of the bottom face"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=(0, 0, size[2] / 2), verts=bm.verts)
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o = add(me, m, loc, rot, uv=False)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = min(bev, min(size) * .49); b.segments = seg; b.limit_method = 'NONE'
        w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = False; evaluated(o)
    else:
        for p in o.data.polygons: p.use_smooth = False
    box_uv(o.data, grain); return o
def lathe(m, prof, loc, seg=40, rot=(0, 0, 0)):
    vs, fs = [], []; n = len(prof)
    for i in range(seg):
        a = 2 * pi * i / seg; vs += [(r * cos(a), r * sin(a), z) for r, z in prof]
    for i in range(seg):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) % seg * n + j; fs.append((a, b, b + 1, a + 1))
    me = bpy.data.meshes.new('l'); me.from_pydata(vs, [], fs)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle() > radians(40): e.smooth = False
    bm.to_mesh(me); bm.free(); return add(me, m, loc, rot)
def cyl(m, r, h, loc, r2=None, seg=24, rot=(0, 0, 0), bev=.003):
    r2 = r if r2 is None else r2; b = min(bev, h * .4, r * .4)
    return lathe(m, [(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)], loc, seg, rot)
def tube(m, pts, r, closed=False, res=6, seg=8):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = max(1, seg // 4); cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = closed
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    t = bpy.data.objects.new('t', cu); S.collection.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(C.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
    return add(me, m)
def arc(c, r, a0, a1, n, plane='xz'):
    return [(c[0] + r * cos(a0 + (a1 - a0) * i / n), c[1], c[2] + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
def cushion(m, size, loc, r=.05, puff=.03, n=18, rot=(0, 0, 0), piping=True, wr=.0035, seed=0):
    """Soft rounded block, centre origin, crowned top/bottom and slight wrinkles."""
    hx, hy, hz = [s / 2 for s in size]; r = min(r, hx, hy, hz)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=n, use_grid_fill=True)
    for v in bm.verts:
        p = Vector([sin(c * pi / 2) for c in v.co]); q = Vector((p.x * hx, p.y * hy, p.z * hz))
        i = Vector([max(-(h - r), min(h - r, c)) for h, c in zip((hx, hy, hz), q)]); d = q - i; q = i + (d.normalized() * r if d.length > 1e-6 else d)
        cx, cy, cz = [1 - abs(c) ** 3 for c in p]
        q.z += p.z * puff * cx * cy; q.y += p.y * puff * .45 * cx * cz; q.x += p.x * puff * .45 * cy * cz
        edge = max(abs(p.x), abs(p.y)) ** 4
        s = Vector((seed * 7.3, seed, 0)); q += Vector((0, 0, 1)) * (noise.noise(q * 5 + s) * wr * 1.6 + noise.noise(Vector((q.x * 22, q.y * 22, 0)) + s) * wr * edge)
        v.co = q
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = add(me, m, loc, rot)
    if piping:
        k = .3 * r; w, d = hx - k, hy - k; cr = r
        for z in (hz - k, -hz + k):
            pts = [(sx * (w - cr) + cr * cos(a), sy * (d - cr) + cr * sin(a), z) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)) for a in [a0 + pi / 2 * i / 5 for i in range(6)]]
            t = tube(m, pts, .0048, True, seg=4); t.matrix_world = o.matrix_world
    return o
def sweep(m, pts, sec, loc=(0, 0, 0), rot=(0, 0, 0), n=20):
    """Rounded-rect wall along a plan path. sec(t) -> (z0, z1, thickness, lean)"""
    vs, fs = [], []; N = len(pts)
    for i, p in enumerate(pts):
        a, b = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, N - 1)]); d = (b - a).normalized(); nr = Vector((d.y, -d.x))
        z0, z1, th, lean = sec(i / (N - 1)); hz = (z1 - z0) / 2; r = th / 2 * .98
        for j in range(n):
            a = 2 * pi * j / n; x = cos(a) * r; zz = sin(a) * r + (hz - r) * (1 if sin(a) > 1e-9 else -1 if sin(a) < -1e-9 else 0)
            off = x + lean * (zz + hz) / (2 * hz); vs.append((p[0] + nr.x * off, p[1] + nr.y * off, z0 + hz + zz))
    for i in range(N - 1):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; fs.append((a, b, b + n, a + n))
    fs += [tuple(range(n))[::-1], tuple((N - 1) * n + j for j in range(n))]
    me = bpy.data.meshes.new('s'); me.from_pydata(vs, [], fs); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = add(me, m, loc, rot, uv=False); b = o.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = radians(60)
    w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); evaluated(o); box_uv(o.data); return o

# ---------- cloth ----------
def simulate(o, frames, colliders=(), **kw):
    for c in colliders:
        c.modifiers.new('col', 'COLLISION'); c.collision.thickness_outer = .012; c.collision.cloth_friction = 30
    cl = o.modifiers.new('cloth', 'CLOTH'); st = cl.settings; st.quality = 8; st.mass = .35; cl.collision_settings.distance_min = .008
    for k, v in kw.items(): setattr(cl.collision_settings if hasattr(cl.collision_settings, k) else st, k, v)
    cl.point_cache.frame_end = frames
    for f in range(1, frames + 1): S.frame_set(f); C.view_layer.update()
    evaluated(o)
    for c in colliders: c.modifiers.clear()
    S.frame_set(1)
_pil = []
def pillow_mesh():
    """Two square sheets sewn at the rim and inflated by cloth pressure."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(1, 1, .04), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4], cuts=30, use_grid_fill=True)
    me = bpy.data.meshes.new('pil'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pil', me); S.collection.objects.link(o)
    S.use_gravity = False
    simulate(o, 45, use_pressure=True, uniform_pressure_force=6, shrink_min=-.12, tension_stiffness=12, compression_stiffness=12, bending_stiffness=.25)
    S.use_gravity = True; me = o.data; bpy.data.objects.remove(o); 
    ext = [max(abs(v.co[i]) for v in me.vertices) * 2 for i in range(3)]
    for v in me.vertices: v.co = Vector([c / e for c, e in zip(v.co, ext)])
    return me
def pillow(m, size, loc, rot):
    if not _pil: _pil.append(pillow_mesh())
    me = _pil[0].copy(); me.transform(Matrix.Diagonal((*size, 1))); return add(me, m, loc, rot)
def drape(m, size, loc, colliders, n=(70, 56), frames=70, th=.02, rot=0, **kw):
    me = bpy.data.meshes.new('d'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=n[0], y_segments=n[1], size=.5); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((size[0], size[1], 1, 1)))
    for v in me.vertices: v.co.z += noise.noise(v.co * 3.1) * .03
    o = add(me, m); simulate(o, frames, colliders, **kw)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = th; s.offset = 1
    b = o.modifiers.new('u', 'SUBSURF'); b.levels = 1; evaluated(o)
    for p in o.data.polygons: p.use_smooth = True
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .4; evaluated(o)
    for p in o.data.polygons: p.use_smooth = True
    box_uv(o.data); return o

# ---------- grouping ----------
META = {'products': {}, 'solids': [], 'mats': {}}
GROUPS = []
def group(name, lm, at=(0, 0), rot=0, product=True, solid=True, box_parts=None, copies=None, start=0):
    """Join PARTS[start:] to one lightmapped object; copies = [(x, y, rot)] instances."""
    parts = PARTS[start:]; del PARTS[start:]; C.view_layer.update()
    for o in parts: o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    if len(parts) > 1:
        with C.temp_override(active_object=parts[0], selected_editable_objects=parts, selected_objects=parts, object=parts[0]): bpy.ops.object.join()
    o = parts[0]; places = copies or [(*at, rot)]; objs = []
    for i, (x, y, r) in enumerate(places):
        q = o if i == len(places) - 1 else o.copy()
        if q is not o: q.data = o.data.copy(); S.collection.objects.link(q)
        objs.append(q)
    for q, (x, y, r) in zip(objs, places):
        q.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(r, 4, 'Z')); vs = [v.co for v in q.data.vertices]
        bb = [[round(f(v[i] for v in vs), 3) for i in range(3)] for f in (min, max)]
        if solid: META['solids'].append([bb[0][0], bb[0][1], bb[1][0], bb[1][1]])
        if product and name not in META['products']: META['products'][name] = {'min': bb[0], 'max': bb[1], 'face': places[0][2]}
    if len(objs) > 1:
        with C.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs, object=objs[0]): bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name; o['lm'] = lm; GROUPS.append(o); return o
def legs(m, w, d, h, r=.018, r2=.011, splay=.03, z=0):
    for sx in (1, -1):
        for sy in (1, -1):
            o = cyl(m, r2, h, (0, 0, 0), r2=r, seg=16); o.data.transform(Matrix.Shear('XY', 4, (-sx * splay / h, -sy * splay / h))); o.matrix_world = Matrix.Translation((sx * (w / 2), sy * (d / 2), z))

# ================= PRODUCTS (front faces -Y) =================
def sofa():
    f = 'sofa.fab'; legs('sofa.wood', 2.05, .74, .13, .024, .016)
    box(f, (2.28, .92, .15), (0, 0, .12), .03, 3)
    for s in (-1, 1): cushion(f, (.2, .94, .46), (s * 1.06, 0, .38), .075, .012, 14, seed=s)
    cushion(f, (1.95, .2, .6), (0, .37, .5), .07, .01, 16, rot=(-.06, 0, 0), piping=False)
    for i, s in enumerate((-1, 1)):
        cushion(f, (.955, .76, .19), (s * .48, -.1, .355), .05, .028, seed=i + 2)
        cushion(f, (.94, .2, .46), (s * .48, .22, .63), .075, .045, rot=(-.2, 0, 0), seed=i + 5)
    pillow('pilA', (.48, .48, .17), (-.7, .03, .66), (radians(68), 0, .22)); pillow('pilB', (.42, .42, .16), (-.38, -.03, .625), (radians(62), 0, -.12)); pillow('pilB', (.5, .5, .17), (.72, .03, .67), (radians(68), 0, -.2))
def armchair():
    f = 'arm.fab'; legs('arm.wood', .5, .46, .16, .02, .012, .04)
    pts = [(.36 * math.copysign(abs(sin(a)) ** .8, sin(a)), .02 + .34 * cos(a) if abs(a) < pi / 2 else .02 - .34 * (abs(a) - pi / 2) * .95) for a in [radians(-138 + 276 * i / 46) for i in range(47)]]
    sweep(f, pts, lambda t: (.15, .5 + .3 * sin(pi * min(1, max(0, (t - .12) / .76))) ** 1.3, .11, -.03))
    box(f, (.62, .62, .1), (0, -.02, .15), .04, 3); cushion(f, (.62, .66, .2), (0, -.05, .345), .07, .035, seed=9)
    pillow('pilB', (.44, .32, .14), (0, .16, .58), (radians(66), 0, 0))
def coffee():
    for x, y, r, h, top in ((0, 0, .46, .36, 'coffee.wood'), (.56, -.24, .3, .46, 'marble')):
        lathe(top, [(0, h), (r - .02, h), (r, h + .014), (r, h + .022), (r - .008, h + .03), (0, h + .03)], (x, y, 0), 64)
        for k in range(3):
            a = 2 * pi * k / 3 + .5; cyl('coffee.wood', .017, h, (x + cos(a) * r * .68, y + sin(a) * r * .68, 0), r2=.026, seg=18)
    z = .39
    for i, (c, w) in enumerate((('bookA', .28), ('bookD', .25))): box(c, (w, .2, .028), (-.14, .06, z + i * .0285), .002, rot=(0, 0, .2 + i * .18))
    lathe('ceramic', [(0, 0), (.05, 0), (.085, .03), (.09, .055), (.083, .055), (.075, .032), (0, .015)], (.16, -.16, z), 32)
def tv():
    w = 'tv.wood'; box(w, (1.84, .42, .03), (0, 0, .5), .005); box(w, (1.84, .42, .025), (0, 0, .14), .005)
    for s in (-1, 1): box(w, (.025, .42, .36), (s * .9075, 0, .14), .004)
    box('black', (1.77, .36, .32), (0, .02, .17), 0)
    for i in range(66): box(w, (.0165, .02, .33), (-.877 + i * .027, -.18, .166), .005, 2, grain=2)
    legs('brass', 1.6, .3, .14, .012, .009, .015)
    box('black', (.36, .2, .012), (0, .02, .53), .004); box('black', (.06, .03, .06), (0, .04, .54), .004); box('black', (1.24, .035, .71), (0, .04, .59), .008); box('screen', (1.225, .004, .695), (0, .021, .5975), 0)
    lathe('clay', [(0, 0), (.04, 0), (.075, .07), (.07, .14), (.03, .19), (.032, .22), (.026, .22), (.02, .19), (0, .18)], (-.77, 0, .53), 32)
def lamp():
    lathe('marble', [(0, 0), (.16, 0), (.165, .008), (.165, .05), (.157, .058), (0, .058)], (0, 0, 0), 48)
    tube('brass', [(0, 0, .05), (0, 0, 1.45)] + [(.34 - .34 * cos(a), 0, 1.45 + .34 * sin(a)) for a in [pi * i / 20 for i in range(1, 19)]], .011, seg=12)
    x = .34 - .34 * cos(pi * .9); z = 1.45 + .34 * sin(pi * .9)
    prof = [(.018, .15), (.05, .145), (.11, .11), (.155, .05), (.17, -.02)]; lathe('lamp.shade', prof + [(r - .006, h - .004) for r, h in prof[::-1]], (x, 0, z - .1), 48)
    lathe('bulb', [(0, -.045), (.03, -.035), (.045, 0), (.03, .035), (0, .045)], (x, 0, z - .07), 20)
def rug(n, w, d):
    o = box(n, (w, d, .016), (0, 0, .001), .007, 2)
def bed():
    f = 'bed.fab'; W = 1.72; legs('black', 1.5, 1.8, .1, .025, .02, 0)
    box(f, (W, 2.08, .24), (0, -.06, .09), .03, 3)
    for i in range(7): cushion(f, (W / 7 + .035, .12, 1.0), ((i - 3) * (W + .1) / 7, 1.03, .62), .055, .012, 10, piping=False, seed=i)
    mt = cushion('linen', (1.6, 2.0, .24), (0, -.06, .44), .06, .012, 20, seed=3)
    low = box('linen', (1.76, 2.12, .5), (0, -.07, .0), .03); col = [mt, low]; C.view_layer.update()
    d = drape('linen', (2.3, 1.7), (0, -.42, .62), col, (80, 62), 60, .035, bending_stiffness=1.2)
    PARTS.remove(low); bpy.data.objects.remove(low)
    d2 = drape('throw', (2.25, .62), (0, -.72, .72), [d], (90, 26), 55, .012, rot=.05, bending_stiffness=.6)
    for s in (-1, 1):
        pillow('linen2', (.72, .5, .2), (s * .4, .74, .69), (radians(58), 0, s * .03)); pillow('linen', (.7, .48, .19), (s * .39, .56, .665), (radians(44), 0, -s * .04))
    pillow('throw', (.5, .32, .15), (0, .38, .68), (radians(50), 0, .03))
def night():
    w = 'night.wood'; box(w, (.5, .4, .4), (0, 0, .14), .012, 3); legs(w, .4, .3, .14, .016, .011, .02)
    for z in (.165, .35): box(w, (.465, .014, .17), (0, -.204, z), .004); box('brass', (.14, .014, .012), (0, -.216, z + .1), .004)
    lathe('ceramic', [(0, 0), (.05, 0), (.085, .05), (.08, .12), (.03, .18), (.014, .2), (.014, .25), (0, .25)], (.06, .04, .54), 32)
    p = [(.09, .4), (.135, .22)]; lathe('paper', p + [(.132, .22), (.087, .4)], (.06, .04, .54), 40); lathe('bulb', [(0, .25), (.03, .27), (.03, .31), (0, .33)], (.06, .04, .54), 16)
    box('bookC', (.15, .2, .025), (-.14, 0, .54), .002, rot=(0, 0, .2))
def ward():
    w = 'ward.wood'; H = 2.3; box(w, (2.0, .6, .03), (0, 0, H - .03), .004); box(w, (2.0, .6, .03), (0, 0, .06), .004); box('black', (1.9, .5, .06), (0, .02, 0), 0)
    for s in (-1, 1): box(w, (.025, .6, H - .06), (s * .9875, 0, .06), .004)
    box('black', (1.94, .5, H - .14), (0, .04, .09), 0)
    for i in range(4):
        x = (i - 1.5) * .486
        if i in (1, 2):
            box(w, (.48, .02, H - .1), (x, -.285, .09), .004, grain=2)
            for k in range(12): box(w, (.022, .014, H - .12), (x - .22 + k * .04, -.298, .1), .006, 2, grain=2)
        else: box(w, (.48, .024, H - .1), (x, -.287, .09), .004, grain=2)
    for x in (-.5, .5): box('brass', (.012, .02, .9), (x - math.copysign(.02, x) * -1, -.312, .75), .004)
def bench():
    cushion('bench.fab', (1.3, .44, .16), (0, 0, .4), .065, .02, 16, seed=4); box('bench.wood', (1.16, .34, .03), (0, 0, .3), .006)
    for s in (-1, 1): box('bench.wood', (.04, .36, .3), (s * .5, 0, 0), .012, 3, grain=2)
def table():
    w = 'table.wood'; n = 72; L, D = 1.05, .48
    def ring(k): return [(k * L * math.copysign(abs(cos(a)) ** .62, cos(a)), (D - L * (1 - k)) * math.copysign(abs(sin(a)) ** .62, sin(a))) for a in [2 * pi * i / n for i in range(n)]]
    vs, fs = [], []; lv = [(.962, .712), (.985, .716), (1, .735), (1, .744), (.995, .75)]
    for k, z in lv: vs += [(x, y, z) for x, y in ring(k)]
    for j in range(len(lv) - 1):
        for i in range(n): fs.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    fs += [tuple(range(n))[::-1], tuple((len(lv) - 1) * n + i for i in range(n))]; me = bpy.data.meshes.new('t'); me.from_pydata(vs, [], fs); o = add(me, w)
    for p in me.polygons[-2:]: p.use_smooth = False
    for s in (-1, 1):
        for t in (-1, 1):
            g = cyl(w, .024, .715, (0, 0, 0), r2=.04, seg=20); g.data.transform(Matrix.Shear('XY', 4, (-s * .14, -t * .1))); g.matrix_world = Matrix.Translation((s * .84, t * .33, 0))
    box(w, (1.45, .04, .07), (0, 0, .645), .01)
    for s in (-1, 1): box(w, (.05, .56, .07), (s * .72, 0, .645), .01)
    lathe('ceramic', [(0, 0), (.055, 0), (.1, .06), (.105, .13), (.06, .2), (.035, .25), (.042, .28), (.034, .28), (.027, .25), (0, .22)], (-.05, 0, .75), 36)
    for k in range(9): 
        a = k * 2.4; r = .1 + .05 * (k % 3); h = 1.28 + .05 * (k % 4); tube('bark', [(-.05, 0, 1.0), (-.05 + cos(a) * r * .4, sin(a) * r * .4, 1.15), (-.05 + cos(a) * r, sin(a) * r, h)], .0022, seg=4)
        leaves('leaf', (-.05 + cos(a) * r, sin(a) * r, h - .03), .07, 9, .055)
    for x in (-.62, .62):
        for s in (-1, 1): lathe('ceramic', [(0, .004), (.09, .004), (.13, .018), (.133, .022), (.09, .012), (0, .012)], (x, s * .27, .75), 36)
def chair():
    w = 'chair.wood'
    for sx in (1, -1):
        for sy in (1, -1):
            g = cyl(w, .012, .44, (0, 0, 0), r2=.019, seg=14); g.data.transform(Matrix.Shear('XY', 4, (-sx * .1, -sy * .1))); g.matrix_world = Matrix.Translation((sx * .225, sy * .21, 0))
    box(w, (.4, .38, .03), (0, 0, .41), .01); cushion('chair.fab', (.47, .46, .09), (0, -.01, .465), .04, .016, 12, seed=2)
    pts = [(.235 * sin(a), .22 * cos(a)) for a in [radians(-100 + 200 * i / 26) for i in range(27)]]
    sweep('chair.fab', pts, lambda t: (.56 + .06 * abs(2 * t - 1) ** 2, .8 - .07 * abs(2 * t - 1) ** 2.5, .05, -.03), n=14)
    for s in (-1, 1): cyl(w, .012, .2, (s * .16, .165, .43), seg=12, rot=(-.06, 0, 0))
def side():
    w = 'side.wood'; box(w, (1.7, .45, .03), (0, 0, .75), .006); box(w, (1.7, .45, .025), (0, 0, .18), .006); box('black', (1.64, .38, .55), (0, .02, .2), 0)
    for s in (-1, 1): box(w, (.028, .45, .6), (s * .836, 0, .18), .006, grain=2)
    for i in range(4): box(w, (.404, .02, .54), ((i - 1.5) * .409, -.205, .207), .004, grain=2)
    for x in (-.43, -.388, .388, .43): cyl('brass', .012, .018, (x, -.214, .5), seg=16, rot=(pi / 2, 0, 0))
    legs(w, 1.45, .32, .18, .022, .014, .03)
    lathe('clay', [(0, 0), (.07, 0), (.12, .1), (.1, .24), (.045, .32), (.05, .36), (.04, .36), (.035, .32), (0, .3)], (-.58, 0, .78), 36); lathe('ceramic', [(0, 0), (.05, 0), (.08, .08), (.05, .16), (.055, .18), (.045, .18), (0, .14)], (-.38, -.04, .78), 32)
    lathe('ceramic', [(0, 0), (.06, 0), (.15, .05), (.17, .08), (.162, .08), (.14, .055), (0, .015)], (.5, 0, .78), 40)
def pend():
    for x, h in ((-.62, 1.62), (0, 1.56), (.62, 1.62)):
        p = [(.016, .2), (.03, .195), (.07, .16), (.14, .09), (.18, .01), (.184, 0)]; lathe('pend.shade', p + [(r - .005, z - .003) for r, z in p[::-1]], (x, 0, h), 48)
        cyl('black', .003, 3.2 - h - .2, (x, 0, h + .2), seg=8, bev=.0005); lathe('bulb', [(0, .02), (.035, .035), (.045, .065), (.03, .1), (0, .12)], (x, 0, h), 20)
    box('black', (1.5, .05, .03), (0, 0, 3.165), .004)
def desk():
    w = 'desk.wood'; box(w, (1.6, .75, .035), (0, 0, .715), .008, 3); box(w, (.42, .6, .5), (.52, .02, .2), .006, grain=0)
    for k in range(3): box(w, (.4, .016, .154), (.52, -.286, .212 + k * .161), .004); box('black', (.12, .012, .01), (.52, -.3, .325 + k * .161), .003)
    for s in (-1, 1):
        x = s * .7; tube('black', [(x, -.3, .012), (x, -.3, .715)], .014); tube('black', [(x, .3, .012), (x, .3, .715)], .014); tube('black', [(x, -.3, .014), (x, .3, .014)], .014)
    # laptop, lamp, notes: user side is +Y
    box('steel', (.33, .23, .014), (-.1, .08, .75), .006, 3, rot=(0, 0, .0)); box('steel', (.33, .008, .22), (-.1, -.045, .762), .004, 2, rot=(.28, 0, 0)); box('screen', (.31, .002, .2), (-.1, -.037, .772), 0, rot=(.28, 0, 0))
    cyl('brass', .08, .018, (.6, -.12, .75), seg=32); tube('brass', [(.6, -.12, .76), (.6, -.12, 1.1), (.56, -.1, 1.15), (.4, 0, 1.17)], .007); lathe('black', [(.02, .07), (.05, .06), (.085, 0), (.08, 0), (.045, .054), (.015, .064)], (.38, .01, 1.11), 32); lathe('bulb', [(0, .01), (.022, .02), (.022, .04), (0, .05)], (.38, .01, 1.11), 14)
    box('bookB', (.16, .22, .018), (-.52, .05, .75), .003, rot=(0, 0, -.15)); box('paper', (.21, .29, .004), (.25, .12, .75), .001, rot=(0, 0, .08))
    lathe('ceramic', [(0, 0), (.035, 0), (.04, .01), (.04, .09), (.036, .09), (.035, .012), (0, .01)], (-.6, -.18, .75), 24)
def ochair():
    for k in range(5):
        a = 2 * pi * k / 5 + .3; c, s = cos(a), sin(a); o = box('steel', (.3, .045, .028), (c * .16, s * .16, .075), .008, 2, rot=(0, .06, a)); cyl('black', .03, .045, (c * .3 - s * -.02, s * .3, .03), seg=18, rot=(pi / 2, 0, a))
    cyl('steel', .035, .1, (0, 0, .07)); cyl('black', .02, .27, (0, 0, .16)); box('black', (.24, .24, .03), (0, 0, .41), .01)
    f = 'ochair.fab'; cushion(f, (.52, .52, .1), (0, -.01, .485), .045, .018, 14, seed=6)
    pts = [(.255 * sin(a), .25 * cos(a) + .01) for a in [radians(-88 + 176 * i / 28) for i in range(29)]]
    sweep(f, pts, lambda t: (.5, .68 + .36 * sin(pi * t) ** .55, .06, -.06), n=16)
    for s in (-1, 1): tube('steel', [(s * .2, .02, .43), (s * .31, .02, .46), (s * .31, .02, .64)], .012); box('black', (.06, .27, .025), (s * .31, -.01, .64), .011, 3)
def shelf():
    w = 'shelf.wood'; W, H, D = 2.2, 2.1, .34; zs = (.08, .5, .92, 1.34, 1.74, 2.07)
    for z in zs: box(w, (W, D, .03), (0, 0, z), .005)
    for x in (-W / 2 + .014, -.36, .37, W / 2 - .014): box(w, (.028, D - .01, H - .06), (x, 0, .06), .004, grain=2)
    legs('black', W - .2, D - .08, .08, .015, .012, 0)
    for i in (0, 2): box(w, (.68, .018, .385), ((i - 1) * .725 + (.005 if i else -.0), -.155, .112), .004, grain=0); cyl('brass', .011, .016, ((i - 1) * .725 + (-.26 if i else .26), -.163, .3), rot=(pi / 2, 0, 0), seg=14)
    r = random.Random(5); cols = ['bookA', 'bookB', 'bookC', 'bookD', 'bookD']
    for zi, x0, n in ((1, -1.03, 13), (1, .42, 9), (2, -.3, 15), (3, -1.03, 9), (3, .5, 12), (4, -.3, 8), (0, -.3, 12)):
        x = x0
        for k in range(n):
            t = r.uniform(.022, .045); h = r.uniform(.2, .27); box(r.choice(cols), (t - .002, r.uniform(.16, .21), h), (x + t / 2, -.03, zs[zi] + .03), .002); x += t
    for x, zi, m, k in ((-.62, 2, 'clay', 1), (.72, 2, 'ceramic', 1.15), (.2, 4, 'ceramic', .85), (-.75, 4, 'bookA', .8), (.12, 3, 'clay', .9)):
        lathe(m, [(0, 0), (.05 * k, 0), (.09 * k, .07 * k), (.075 * k, .15 * k), (.03 * k, .2 * k), (.035 * k, .22 * k), (.028 * k, .22 * k), (.02 * k, .19 * k), (0, .17 * k)], (x, 0, zs[zi] + .03), 32)
    box('bookB', (.26, .19, .03), (.75, 0, zs[4] + .03), .002); box('bookC', (.23, .17, .03), (.76, 0, zs[4] + .061), .002, rot=(0, 0, .15))

# ================= DECOR =================
def leaves(m, c, spread, n, size, up=.3):
    vs, fs = [], []; r = random.Random(hash((round(c[0], 2), round(c[1], 2), n)) & 0xffff)
    for _ in range(n):
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(up, .8))).normalized(); p = Vector(c) + d * spread * r.uniform(.3, 1); l = (d + Vector((0, 0, -.25))).normalized(); w = l.cross(Vector((r.gauss(0, .3), r.gauss(0, .3), 1))).normalized(); nn = w.cross(l); s = size * r.uniform(.7, 1.2); i = len(vs)
        vs += [p, p + l * s * .45 + w * s * .26 + nn * s * .06, p + l * s * .5 - nn * s * .02, p + l * s * .45 - w * s * .26 + nn * s * .06, p + l * s - nn * s * .12]; fs += [(i, i + 1, i + 2), (i, i + 2, i + 3), (i + 1, i + 4, i + 2), (i + 2, i + 4, i + 3)]
    me = bpy.data.meshes.new('lv'); me.from_pydata(vs, [], fs); return add(me, m)
def plant(x, y, h=1.7, pot='ceramic', k=1.0):
    lathe(pot, [(0, 0), (.13 * k, 0), (.19 * k, .32 * k), (.2 * k, .36 * k), (.185 * k, .36 * k), (.17 * k, .3 * k), (0, .3 * k)], (x, y, 0), 40); lathe('soil', [(0, .31 * k), (.175 * k, .31 * k)], (x, y, 0), 24)
    r = random.Random(int(x * 10 + y))
    for i in range(5):
        a = i * 1.3 + r.random(); t = .1 + .2 * r.random(); top = Vector((x + cos(a) * t * k, y + sin(a) * t * k, h * (.62 + .09 * i))); tube('bark', [(x + cos(a) * .03, y + sin(a) * .03, .3 * k), (x + cos(a) * t * .35 * k, y + sin(a) * t * .35 * k, h * .45), top], .009, seg=6)
        for j in range(3): leaves('leaf', top - Vector((cos(a) * .05, sin(a) * .05, j * .17 * h)), .17 * k, 16, .16 * k)
def art(x, y, z, w, h, rot, kind):
    st = len(PARTS); box('frame', (w, .025, h), (0, 0, 0), .003); box('paper', (w - .04, .004, h - .04), (0, -.013, .02), 0)
    def disc(m, cx, cz, r, a0=0, a1=2 * pi, d=0):
        n = 40; vs = [(cx, 0, cz)] + [(cx + r * cos(a0 + (a1 - a0) * i / n), 0, cz + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        me = bpy.data.meshes.new('d'); me.from_pydata(vs, [], [(0, i, i + 1) for i in range(1, n + 1)]); add(me, m, (0, -.0165 - d, 0))
    if kind == 0: disc('bookA', -.08 * w, h * .62, w * .26); disc('bookC', .1 * w, h * .36, w * .3, pi, 2 * pi, .001); disc('bookB', .1 * w, h * .36, w * .3, 0, pi, .001)
    else: disc('bookB', 0, h * .3, w * .36, 0, pi); disc('clay', 0, h * .3, w * .25, 0, pi, .001); disc('paper', 0, h * .3, w * .14, 0, pi, .002); disc('bookC', .16 * w, h * .76, w * .1)
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z'); C.view_layer.update()
    for o in PARTS[st:]: o.matrix_world = M @ o.matrix_world
def text(s, m, size, loc, rot=(pi / 2, 0, 0), ext=.012, align='CENTER', bold=True):
    cu = bpy.data.curves.new('tx', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.size = size; cu.extrude = ext; cu.align_x = align; cu.offset = .012 * size if bold else 0; cu.resolution_u = 4
    t = bpy.data.objects.new('tx', cu); S.collection.objects.link(t); C.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(C.evaluated_depsgraph_get())); bpy.data.objects.remove(t); return add(me, m, loc, rot, smooth=False)

def quad(m, pts):
    me = bpy.data.meshes.new('q'); me.from_pydata(pts, [], [(0, 1, 2, 3)]); return add(me, m, smooth=False)

# ---------- place everything ----------
X, Y, H, T = 8, 6, 3.2, .14
sofa(); group('sofa', 1024, (-5.2, -.72))
armchair(); group('arm', 1024, (-6.75, -4.45), radians(128))
coffee(); group('coffee', 512, (-5.3, -2.55))
tv(); group('tv', 1024, (-7.72, -2.55), radians(90))
lamp(); group('lamp', 512, (-7.1, -.55), radians(-35))
rug('rug.fab', 3.0, 2.3); group('rug', 512, (-5.2, -2.35), solid=False)
bed(); group('bed', 1024, (-5.0, 4.72))
night(); group('night', 512, copies=[(-3.72, 5.65, 0), (-6.28, 5.65, 0)])
ward(); group('ward', 1024, (-7.66, 2.2), radians(90))
bench(); group('bench', 512, (-5.0, 3.15))
table(); group('table', 1024, (5.2, -2.95))
chair(); group('chair', 1024, copies=[(4.6, -3.72, pi)] + [(x, y, r) for x, y, r in ((5.25, -3.72, pi + .05), (5.9, -3.74, pi), (4.6, -2.18, 0), (5.25, -2.2, -.06), (5.9, -2.18, 0))])
side(); group('side', 1024, (5.2, -.34))
pend(); group('pend', 512, (5.2, -2.95), solid=False)
desk(); group('desk', 1024, (5.2, 2.9))
ochair(); group('ochair', 512, (5.15, 3.72), .25)
shelf(); group('shelf', 1024, (5.2, 5.72))
print('products built', flush=True)

plant(-2.75, -.5, 1.75); plant(-7.5, .45, 1.5, 'clay', .9); plant(7.45, -.55, 1.9, 'clay', 1.1); plant(7.4, 5.4, 1.8); plant(-1.55, 5.45, 1.8); plant(1.55, 5.45, 1.8, 'clay'); group('plants', 1024, product=False, solid=False)
rug('rugb.fab', 2.7, 1.9); PARTS[-1].matrix_world = Matrix.Translation((-5, 3.5, 0)); rug('rugc.fab', 2.6, 2.1); PARTS[-1].matrix_world = Matrix.Translation((5.2, 3.35, 0))
art(-5.65, -.085, 1.45, .7, .95, 0, 0); art(-4.75, -.085, 1.45, .7, .95, 0, 1); art(4.8, -.085, 1.35, .6, .8, 0, 1); art(5.6, -.085, 1.35, .6, .8, 0, 0)
art(7.915, 2.4, 1.2, .8, 1.1, radians(-90), 0); art(7.915, 3.5, 1.2, .8, 1.1, radians(-90), 1)
# reception
box('slat', (2.4, .6, 1.02), (0, 4.5, 0), .01, grain=0); box('marble', (2.5, .7, .04), (0, 4.5, 1.02), .008, 3)
for i in range(48): box('slat', (.03, .02, .96), (-1.175 + i * .05, 4.19, .03), .006, 2, grain=2)
box('black', (.42, .02, .28), (.55, 4.55, 1.16), .006); box('black', (.14, .12, .1), (.55, 4.56, 1.06), .006); box('paper', (.2, .29, .01), (-.5, 4.45, 1.06), .002, rot=(0, 0, .2))
lathe('ceramic', [(0, 0), (.06, 0), (.1, .1), (.06, .22), (.065, .25), (.055, .25), (0, .2)], (-.95, 4.5, 1.06), 32); leaves('leaf', (-.95, 4.5, 1.42), .2, 40, .13)
group('decor', 1024, product=False, solid=False); META['solids'] += [[-1.25, 4.1, 1.25, 6], [-3, -.8, -2.5, 0], [7.1, -.9, 8, 0], [7.1, 5.1, 8, 6], [-8, 0, -7.2, .8]]

# ---------- architecture ----------
quad('floor', [(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0)]); group('floor', 2048, product=False, solid=False)
def wall(x0, y0, x1, y1, mi, mo=None, z0=0, z1=H):
    """Wall as two skins (left skin = mi, right = mo) plus a white cap."""
    a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0)); d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * T / 2; U = Vector((0, 0, 1))
    quad(mi, [b + n + U * z0, a + n + U * z0, a + n + U * z1, b + n + U * z1]); quad(mo or mi, [a - n + U * z0, b - n + U * z0, b - n + U * z1, a - n + U * z1])
    quad('cap', [a - n + U * z1, b - n + U * z1, b + n + U * z1, a + n + U * z1])
    for s, e in ((a, -d), (b, d)): quad('white', [s + n * (-1 if e == -d else 1) * -1 + U * z0, s - n * (-1 if e == -d else 1) * -1 + U * z0, s - n * (-1 if e == -d else 1) * -1 + U * z1, s + n * (-1 if e == -d else 1) * -1 + U * z1])
h = T / 2
wall(-X - h, -Y, -X - h, 0, 'white', 'wallL'); wall(-X - h, 0, -X - h, Y + T, 'white', 'wallB')
wall(X + h, 0, X + h, -Y, 'white', 'wallD'); wall(X + h, Y + T, X + h, 0, 'white', 'wallO')
wall(-X, Y + h, -2.2, Y + h, 'white', 'wallB'); wall(-2.2, Y + h, 2.2, Y + h, 'white', 'brand'); wall(2.2, Y + h, X, Y + h, 'white', 'wallO')
wall(-X, 0, -2.3, 0, 'wallB', 'wallL'); wall(2.3, 0, X, 0, 'wallO', 'wallD')
# short returns that frame each room
for x, y, a, b in ((-2.3, 5.2, 'wallB', 'white'), ): wall(x, y, x, Y, a, b)
wall(2.3, Y, 2.3, 5.2, 'wallO', 'white')
quad('ceil', [(-X, Y, H), (X, Y, H), (X, -Y, H), (-X, -Y, H)])
sk = lambda sx, sy, x, y: box('skirt', (sx, sy, .09), (x, y, 0), .003)
sk(.015, 12, -X + .0075, 0); sk(.015, 12, X - .0075, 0); sk(5.6, .015, -5.1, Y - .0075); sk(5.6, .015, 5.1, Y - .0075)
for s in (-1, 1):
    for t in (-1, 1): sk(5.6, .015, s * 5.1, t * (h + .0075))
for i in range(46): box('slat', (.045, .03, 2.4), (-7.45 + .0 + i * .108, Y - .018, .09), .006, 1, grain=2) if -7.5 < -7.45 + i * .108 < -2.45 else None
for s, zx in (('Yashash xonasi', -5.2), ('Oshxona', 5.2)): text(s, 'sign', .27, (zx, -h - .012, 2.66))
text('Yotoqxona', 'sign', .27, (-5.0, Y - .012, 2.72)); text('Ish xonasi', 'sign', .27, (5.2, Y - .012, 2.66)); text('Maskan', 'sign', .62, (0, Y - .014, 2.05), ext=.02)
text('mebel saloni', 'sign', .2, (0, Y - .012, 1.72), bold=False)
# facade
def fb(*a, **k): return box('frame', *a, **k)
for x in (-8, -6.2, -4.4, -2.6, -1.1, 1.1, 2.6, 4.4, 6.2, 8): fb((.06, .1, 2.75), (x, -Y, 0), .004)
fb((16.1, .1, .06), (0, -Y, 2.72), .004)
for s in (-1, 1): fb((6.9, .1, .07), (s * 4.55, -Y, 0), .004)
box('brand', (16.3, .22, .62), (0, -Y - .03, 2.78), .008); text('Maskan', 'sign', .5, (0, -Y - .155, 2.93), ext=.02)
group('arch', 2048, product=False, solid=False)
for x in (-6.6, -3.8, 3.8, 6.6):
    for y in (-3, 3): box('glow', (.05, 3.6, .02), (x, y, H - .03), 0)
for x in (-.9, .9): box('glow', (.05, 9.5, .02), (x, 0, H - .03), 0)
group('glow', 0, product=False, solid=False)
for a, b in ((-8, -6.2), (-6.2, -4.4), (-4.4, -2.6), (-2.6, -1.1), (1.1, 2.6), (2.6, 4.4), (4.4, 6.2), (6.2, 8)): box('glass', (b - a - .06, .012, 2.65), ((a + b) / 2, -Y, .07), 0)
group('glass', 0, product=False, solid=False)
for s in (-1, 1):
    fb((1.06, .035, .05), (s * .545, -Y + .09, .01), .003); fb((1.06, .035, .05), (s * .545, -Y + .09, 2.64), .003)
    for x in (.025, 1.065): fb((.04, .035, 2.66), (s * x, -Y + .09, .02), .003)
    box('glass', (1.02, .01, 2.6), (s * .545, -Y + .09, .05), 0); box('steel', (.02, .03, .6), (s * .1, -Y + .06, .9), .008); group('doorL' if s < 0 else 'doorR', 0, product=False, solid=False)
# outside
quad('pave', [(-26, -26, -.12), (26, -26, -.12), (26, 26, -.12), (-26, 26, -.12)]); group('ground', 1024, product=False, solid=False)
box('kerb', (16.9, 12.9, .11), (0, 0, -.12), .02); box('kerb', (16.9, 2.2, .11), (0, -7.4, -.12), .02); box('black', (2.0, .9, .012), (0, -6.75, -.01), .003)
bpy.data.objects[PARTS[-3].name].location.z -= .004
for x in (-6.9, -3.6, 3.6, 6.9):
    box('kerb', (1.1, 1.1, .34), (x, -7.75, -.01), .02, 3); box('soil', (.96, .96, .02), (x, -7.75, .32), 0); tube('bark', [(x, -7.75, .3), (x + .03, -7.73, 1.0), (x, -7.75, 1.75)], .035, seg=8)
    r = random.Random(int(x * 10))
    for k in range(9):
        a = k * 2.4; q = .33 * (k % 3) / 2; leaves('treeleaf', (x + cos(a) * q, -7.75 + sin(a) * q, 1.75 + .1 * k), .36, 60, .17)
group('outside', 1024, product=False, solid=False)
print('tris', sum(len(p.vertices) - 2 for o in GROUPS for p in o.data.polygons), flush=True)

# ---------- light ----------
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .93, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .62
l = bpy.data.lights.new('sun', 'SUN'); l.energy = 2.3; l.angle = radians(2.5); l.color = (1, .95, .88); so = bpy.data.objects.new('sun', l); S.collection.objects.link(so); so.rotation_euler = (radians(52), 0, radians(-32))
for x, y, sx, sy, e in ((-5.1, -3, 4.5, 4.5, 92), (-5.1, 3, 4.5, 4.5, 105), (5.1, -3, 4.5, 4.5, 92), (5.1, 3, 4.5, 4.5, 105), (0, 0, 2.6, 10.5, 100)):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = (1, .985, .96); o = bpy.data.objects.new('a', l); S.collection.objects.link(o); o.location = (x, y, H - .06); o.visible_camera = False; o.visible_glossy = False
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 5; S.cycles.sample_clamp_indirect = 4; S.cycles.use_fast_gi = False
S.view_settings.view_transform = 'Standard'
G = {o.name: o for o in GROUPS}
for n in ('glass', 'doorL', 'doorR'): G[n].hide_render = True
bpy.context.preferences.edit.use_global_undo = False

def cam(loc, look, lens=20):
    c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o; return o
if PREVIEW:
    S.render.resolution_x, S.render.resolution_y = 960, 600; S.cycles.samples = 40; S.cycles.use_denoising = True
    for i, (a, b, le) in enumerate((((9, -17, 13), (0, -.6, 0), 32), ((-1.7, -4.7, 1.55), (-5.6, -1.6, .7), 20), ((-1.9, 1, 1.55), (-5.5, 4.4, .6), 20), ((2, -5, 1.6), (5.6, -2, .8), 20), ((1.9, .9, 1.55), (5.5, 4.4, .8), 20), ((0, -3, 1.55), (0, 6, 1.3), 20))):
        cam(a, b, le); S.render.filepath = f'{PREVIEW}{i}.png'; bpy.ops.render.render(write_still=True)
    sys.exit()

# ---------- lightmap UVs + bake ----------
import numpy as np
RANGE = 2.5   # lightmap value 1.0 (linear) means irradiance/pi = RANGE
def select(o):
    for q in C.view_layer.objects: q.select_set(False)
    o.select_set(True); C.view_layer.objects.active = o
def to_image(name, px, w, h):
    im = bpy.data.images.new(name, w, h, float_buffer=True, alpha=False); im.pixels.foreach_set(px.astype('f4').ravel()); im.update(); return im
def denoise(px, w, h):
    t = bpy.data.scenes.new('dn'); t.render.resolution_x, t.render.resolution_y = w, h; t.use_nodes = True; nt = t.node_tree; nt.nodes.clear()
    a = nt.nodes.new('CompositorNodeImage'); a.image = to_image('n', px, w, h); d = nt.nodes.new('CompositorNodeDenoise'); d.use_hdr = True; c = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(a.outputs[0], d.inputs[0]); nt.links.new(d.outputs[0], c.inputs[0]); t.camera = S.camera or cam((0, 0, 1), (0, 1, 1))
    t.render.image_settings.file_format = 'OPEN_EXR'; t.render.image_settings.color_depth = '32'; t.render.filepath = os.path.join(OUT, '_dn.exr'); t.view_settings.view_transform = 'Raw'
    bpy.ops.render.render(write_still=True, scene='dn'); r = bpy.data.images.load(t.render.filepath); r.colorspace_settings.name = 'Non-Color'; q = np.empty(w * h * 4, 'f4'); r.pixels.foreach_get(q)
    bpy.data.images.remove(r); bpy.data.images.remove(a.image); bpy.data.scenes.remove(t); os.remove(os.path.join(OUT, '_dn.exr')); return q.reshape(h, w, 4)
def save(name, px, rng, q=86):
    from PIL import Image
    v = np.clip(px[::-1, :, :3] / rng, 0, 1); v = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
    v = v * 255 + np.random.default_rng(1).uniform(0, 1, v.shape); Image.fromarray(np.clip(v, 0, 255).astype('uint8')).save(f'{OUT}/{name}.webp', quality=q, method=6)
bk = S.render.bake; bk.use_pass_direct = bk.use_pass_indirect = True; bk.use_pass_color = False; bk.margin = 12; bk.margin_type = 'EXTEND'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = False
for o in GROUPS:
    res = o['lm']
    if not res: continue
    select(o); lm = o.data.uv_layers.new(name='LM'); o.data.uv_layers.active = lm
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    if o.name in ('floor', 'ground'): bpy.ops.uv.reset()
    else: bpy.ops.uv.smart_project(angle_limit=radians(66), island_margin=3 / res, area_weight=0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    im = bpy.data.images.new('bake', res, res, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
    for m in o.data.materials:
        nd = m.node_tree.nodes.get('BK') or m.node_tree.nodes.new('ShaderNodeTexImage'); nd.name = 'BK'; nd.image = im; m.node_tree.nodes.active = nd
    bpy.ops.object.bake(type='DIFFUSE', use_clear=True)
    px = np.empty(res * res * 4, 'f4'); im.pixels.foreach_get(px); px = px.reshape(res, res, 4)
    px = denoise(px, res, res); save('lm_' + o.name, px, RANGE)
    print('baked', o.name, res, 'mean', px[..., :3].mean().round(3), 'p99', np.percentile(px[..., :3], 99).round(2), flush=True); bpy.data.images.remove(im)

# ---------- reflection panorama ----------
for n in MATS:
    m = bpy.data.materials.get(n)
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = MATS[n][2]
c = cam((0, -.4, 1.5), (0, 6, 1.5)); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'
S.render.resolution_x, S.render.resolution_y = 1024, 512; S.cycles.samples = 128; S.cycles.use_denoising = True; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.filepath = OUT + '/_env.exr'; bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(OUT + '/_env.exr'); r.colorspace_settings.name = 'Non-Color'; q = np.empty(1024 * 512 * 4, 'f4'); r.pixels.foreach_get(q); save('env', q.reshape(512, 1024, 4), 6); os.remove(OUT + '/_env.exr')

# ---------- export ----------
for o in GROUPS: o.data.uv_layers.active = o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render = True
for m in bpy.data.materials:
    nd = m.node_tree.nodes.get('BK')
    if nd: m.node_tree.nodes.remove(nd)
for q in C.view_layer.objects: q.select_set(q in GROUPS)
bpy.ops.export_scene.gltf(filepath=OUT + '/scene_raw.glb', export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_animations=False, export_image_format='NONE')
META['mats'] = {k: {'c': v[0], 'r': v[1], 'm': v[2], 't': v[3]} for k, v in MATS.items()}; META['range'] = RANGE; META['envRange'] = 6; META['lm'] = [o.name for o in GROUPS if o['lm']]
json.dump(META, open(OUT + '/scene.json', 'w'), separators=(',', ':'))
print('done', flush=True)
