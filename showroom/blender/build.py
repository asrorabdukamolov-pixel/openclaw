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
 'stand': ('d9c3a0', .5, 0, 'wood'), 'floor': ('cdb595', .42, 0, 'floor'), 'white': ('f3f1ed', .9, 0, ''), 'ceil': ('5b5c5f', .95, 0, ''), 'skirt': ('faf9f6', .6, 0, ''), 'cap': ('ffffff', .9, 0, ''),
 'wallL': ('b4bab0', .92, 0, ''), 'wallB': ('8c6570', .92, 0, ''), 'wallD': ('c9a48c', .92, 0, ''), 'wallO': ('6f8496', .92, 0, ''), 'brand': ('7c1f33', .6, 0, ''),
 'slat': ('8a5f40', .5, 0, 'wood'), 'frame': ('26262a', .45, 0, ''), 'sign': ('fffdf8', .6, 0, ''), 'pave': ('d3d0ca', .95, 0, ''), 'kerb': ('bdb9b1', .95, 0, ''), 'hedge': ('55803f', .95, 0, ''),
 'glow': ('ffffff', 1, 0, ''), 'bulb': ('fff0d8', 1, 0, ''), 'glass': ('ffffff', .05, 0, ''),
 'hall.body': ('d9c3a0', .5, 0, 'wood'), 'hall.front': ('f2f0ec', .5, 0, ''), 'hall.seat': ('a98f74', .95, 0, 'weave'), 'kit.body': ('f2f0ec', .5, 0, ''), 'kit.front': ('7f8f84', .45, 0, ''), 'kit.top': ('c9a87c', .4, 0, 'wood'),
 'kbed.body': ('f2f0ec', .5, 0, ''), 'kbed.front': ('d9c3a0', .5, 0, 'wood'), 'kbed.fab': ('8fa9b8', .95, 0, 'weave'), 'kdesk.body': ('f2f0ec', .5, 0, ''), 'kdesk.front': ('d9c3a0', .5, 0, 'wood'), 'kshelf.body': ('f2f0ec', .5, 0, ''), 'kshelf.front': ('d9c3a0', .5, 0, 'wood'),
 'van.body': ('b98d5f', .5, 0, 'wood'), 'van.front': ('b98d5f', .5, 0, 'wood'), 'pen.body': ('b98d5f', .5, 0, 'wood'), 'pen.front': ('b98d5f', .5, 0, 'wood'), 'night.body': ('d9c3a0', .5, 0, 'wood'), 'night.front': ('f2f0ec', .5, 0, ''),
 'mirror': ('e8ecee', .03, 1, ''), 'teal': ('00737d', .5, 0, ''), 'grey': ('d5d5d3', .9, 0, ''), 'rackw': ('f0efec', .5, 0, ''), 'rackb': ('dcd9d3', .7, 0, ''), 'conc': ('c3c1bd', .38, 0, ''), 'tile': ('dfe4e3', .25, 0, 'tile'), 'tilef': ('c9c6c0', .35, 0, 'tile'),
 'wHall': ('c8c0b3', .92, 0, ''), 'wZal': ('b4bab0', .92, 0, ''), 'wKit': ('e7ddcd', .92, 0, ''), 'wBed': ('93767b', .92, 0, ''), 'wKid': ('b9cdd2', .92, 0, ''), 'wOff': ('7c8f9c', .92, 0, ''),
 'panA.pan': ('b98d5f', .5, 0, 'wood'), 'panB.pan': ('6b4a33', .5, 0, 'wood'), 'panC.pan': ('efece6', .18, 0, 'marble'), 'panD.pan': ('b9ab98', .95, 0, 'weave'), 'panE.pan': ('f2f0ec', .6, 0, ''),
 'pufA.fab': ('a4552f', .95, 0, 'boucle'), 'pufB.fab': ('5d6b57', .95, 0, 'weave'), 'pufC.fab': ('e6dccb', .95, 0, 'boucle'), 'pufD.fab': ('3f5670', .95, 0, 'weave'),
 'vase.cer': ('ece7df', .35, 0, ''), 'boxes.fab': ('b7a58e', .9, 0, 'weave'), 'tlamp.base': ('b5694a', .5, 0, ''), 'mirr.fr': ('20201f', .4, 0, ''), 'carton': ('c29a6b', .9, 0, ''), 'beam': ('e08a2e', .55, 0, ''),
}
SON, WHT, OAK, WAL = ('d9c3a0', .5, 0, 'wood'), ('f2f0ec', .5, 0, ''), ('b98d5f', .5, 0, 'wood'), ('6b4a33', .5, 0, 'wood')
for _k, _b, _f in (('A', SON, WHT), ('B', WHT, SON), ('C', WHT, WHT), ('D', OAK, WHT), ('E', WAL, WAL)):
    for _w in ('40', '50'): MATS[f'tum{_k}{_w}.body'], MATS[f'tum{_k}{_w}.front'] = _b, _f
for _k, _b, _f in (('komA', WHT, WHT), ('komB', SON, WHT), ('komC', WAL, WAL), ('ward2', WHT, WHT), ('ward3', SON, WHT), ('ward4', OAK, OAK)): MATS[_k + '.body'], MATS[_k + '.front'] = _b, _f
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
def pend():
    for x, h in ((-.62, 1.62), (0, 1.56), (.62, 1.62)):
        p = [(.016, .2), (.03, .195), (.07, .16), (.14, .09), (.18, .01), (.184, 0)]; lathe('pend.shade', p + [(r - .005, z - .003) for r, z in p[::-1]], (x, 0, h), 48)
        cyl('black', .003, 3.9 - h - .2, (x, 0, h + .2), seg=8, bev=.0005); lathe('bulb', [(0, .02), (.035, .035), (.045, .065), (.03, .1), (0, .12)], (x, 0, h), 20)
    box('black', (1.5, .05, .03), (0, 0, 3.865), .004)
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


# ================= BOARD FURNITURE (LDSP, plinth, no legs) =================
def handle(x, y, z, w=.14, vert=False, m='black'):
    box(m, (.012, .022, w) if vert else (w, .022, .012), (x, y - .011, z - (w / 2 if vert else .006)), .004)
def cab(body, front, w, d, h, cols, z0=0, plinth=.07, hm='black', t=.016):
    """Cabinet from boards. cols = [(width share, [(height share, kind)])] bottom to top; kind: F drawer, L/R door, O open"""
    if plinth: box(body, (w - .002, d - .05, plinth), (0, .02, z0), .002)
    zb = z0 + plinth; H_ = h - plinth
    for s_ in (-1, 1): box(body, (t, d - .018, H_ - t), (s_ * (w - t) / 2, .009, zb), .0015, grain=2)
    box(body, (w - 2 * t, d - .018, t), (0, .009, zb), .0015); box(body, (w, d, t), (0, 0, z0 + h - t), .0015); box(body, (w - 2 * t, .004, H_ - 2 * t), (0, d / 2 - .01, zb + t), 0)
    tot = sum(c for c, _ in cols); x = -w / 2; ih = H_ - t
    for ci, (cw, cells) in enumerate(cols):
        cw = cw / tot * w; cx = x + cw / 2
        if ci: box(body, (t, d - .02, H_ - 2 * t), (x, .01, zb + t), .001, grain=2)
        z = zb; th = sum(c for c, _ in cells)
        for k, (ch, kind) in enumerate(cells):
            ch = ch / th * ih
            if k: box(body, (cw - t, d - .03, t), (cx, .012, z - t / 2), .001)
            if kind != 'O':
                box(front, (cw - .004, t, ch - .004), (cx, -d / 2 + t / 2 - .002, z + .002), .002, grain=2 if kind in 'LR' else 0); fy = -d / 2 - .002
                if kind == 'F': handle(cx, fy, z + ch * .62, min(.18, cw * .4), m=hm)
                else: handle(cx + (cw / 2 - .04) * (1 if kind == 'L' else -1), fy, z + (ch * .55 if ch > .5 else ch * .6), min(.3, ch * .4), True, hm)
            z += ch
        x += cw
def tumba(pid, w, kind):
    k = {'A': [(1, [(.55, 'O'), (.45, 'F')])], 'B': [(1, [(1, 'F'), (1, 'F')])], 'C': [(1, [(1, 'F')] * 3)], 'D': [(1, [(.66, 'L'), (.34, 'F')])], 'E': [(1, [(1, 'O'), (1, 'O')])]}[kind]
    cab(pid + '.body', pid + '.front', w, .4, .56 if kind == 'C' else .5, k)
def komod(pid, w, h, n, cols=1): cab(pid + '.body', pid + '.front', w, .45, h, [(1, [(1, 'F')] * n)] * cols)
def wardrobe(pid, w, doors):
    cab(pid + '.body', pid + '.front', w, .6, 2.3, [(1, [(1, 'L' if i % 2 == 0 else 'R')]) for i in range(doors)] if doors != 3 else [(1, [(1, 'L')]), (1, [(1, 'R')]), (1, [(.3, 'F'), (.18, 'F'), (.52, 'O'), (1, 'R')])], hm='steel')
def hall():
    b, f = 'hall.body', 'hall.front'; W = 1.25
    cab(b, f, W, .36, .46, [(1, [(.5, 'O'), (.5, 'F')]), (1, [(.5, 'O'), (.5, 'F')])]); cushion('hall.seat', (.8, .34, .06), (-.21, -.005, .49), .025, .008, 12, piping=False)
    for i in range(9): box(f, (.07, .018, 1.34), (-.585 + i * .094, .168, .5), .004, grain=2)
    box(b, (.835, .016, 1.36), (-.207, .175, .49), .002, grain=2); box(b, (W, .3, .018), (0, .03, 1.98), .002); box(b, (.84, .26, .018), (-.205, .05, 1.84), .002)
    box(b, (.4, .016, 1.52), (.42, .172, .46), .002, grain=2); box('mirror', (.34, .006, 1.3), (.42, .16, .56), 0)
    for i in range(4): tube('black', [(-.52 + i * .21, .16, 1.6), (-.52 + i * .21, .09, 1.59), (-.52 + i * .21, .085, 1.63)], .007)
    cushion('bookB', (.3, .1, .26), (-.42, .09, 1.42), .04, .02, 10, piping=False); tube('bookB', [(-.42 + .1 * cos(a), .09, 1.53 + .1 * sin(a)) for a in [pi * k / 12 for k in range(13)]], .007)
    for i in range(3): cushion(('black', 'paper', 'clay')[i], (.09, .25, .09), (-.5 + i * .19, -.02, .135), .04, .01, 8, piping=False)
def kitchen():
    b, f = 'kit.body', 'kit.front'; st = len(PARTS)
    def at(x, y, z, fn):
        k = len(PARTS); fn(); C.view_layer.update()
        for o in PARTS[k:]: o.matrix_world = Matrix.Translation((x, y, z)) @ o.matrix_world
    low = [(.6, [(1, 'F')] * 3), (.8, [(1, 'L')]), (.6, None), (.6, [(1, 'F')] * 2), (.45, [(1, 'R')])]; x = -1.525 - .3
    at(-1.825 - .0, 0, 0, lambda: cab(b, f, .6, .58, 2.18, [(1, [(.62, 'L'), (.38, 'L')])], plinth=.1, hm='brass')); x = -1.525
    for w, c in low:
        cx = x + w / 2
        if c: at(cx, 0, 0, lambda: cab(b, f, w, .56, .82, [(1, c)] if w < .7 else [(1, [(1, 'L')]), (1, [(1, 'R')])], plinth=.1, hm='brass'))
        else:
            box(b, (w, .5, .1), (cx, .02, 0), .001); box('black', (w - .004, .55, .6), (cx, 0, .16), .004); box('screen', (w - .1, .006, .36), (cx, -.278, .23), .002); box('steel', (w - .12, .02, .016), (cx, -.3, .64), .005); box('steel', (w - .03, .004, .07), (cx, -.276, .67), .001)
        x += w
    W = 3.05; box('kit.top', (W, .61, .038), (0, -.01, .82), .004); box('kit.top', (W, .012, .58), (0, .274, .858), .001)
    x = -1.525
    for w in (.6, .8, .6, .6, .45):
        cx = x + w / 2
        if abs(w - .6) < .01 and x > -.2 and x < 0: box('steel', (w - .01, .3, .1), (cx, .12, 1.5), .01); box('black', (.25, .25, .6), (cx, .14, 1.6), .004)
        else: at(cx, .12, 1.44, lambda: cab(b, f, w, .32, .74, [(1, [(1, 'L')])] if w < .7 else [(1, [(1, 'L')]), (1, [(1, 'R')])], plinth=0, hm='brass'))
        x += w
    box('screen', (.56, .48, .006), (.175, -.02, .858), .002); box('steel', (.56, .4, .006), (-.525, -.03, .857), .003); box('black', (.48, .32, .002), (-.525, -.03, .863), .001)
    tube('brass', [(-.525, .2, .86), (-.525, .2, 1.12)] + [(-.525, .2 - .08 + .08 * cos(a), 1.12 + .08 * sin(a)) for a in [pi * i / 10 for i in range(1, 11)]] + [(-.525, .04, 1.07)], .01, seg=12)
    lathe('clay', [(0, 0), (.05, 0), (.065, .06), (.05, .14), (.045, .14), (.055, .06), (0, .01)], (1.2, .1, .858), 28); box('coffee.wood', (.28, .02, .36), (.85, .24, .858), .01, rot=(-.12, 0, 0)); cyl('ceramic', .05, .12, (1.05, .12, .858))
    lathe('steel', [(0, 0), (.1, 0), (.11, .02), (.11, .13), (.1, .135), (0, .15)], (.3, .08, .864), 32)
def kbed():
    b, f = 'kbed.body', 'kbed.front'; L, W = 1.98, .98
    for y in (-L / 2 + .03, L / 2 - .03):
        for x in (-W / 2 + .03, W / 2 - .03): box(b, (.05, .05, 1.35), (x, y, 0), .008, 3)
        for s_ in (-1, 1): box(b, (.05, .05, .7), (s_ * (W / 2 - .03), y, 1.32), .008, 3, rot=(0, -s_ * radians(45), 0))
        box(b, (W - .1, .03, .34), (0, y, .2), .006)
    for s_ in (-1, 1): box(b, (.05, L, .05), (s_ * (W / 2 - .03), 0, 1.3), .008, 3); box(f, (.02, L - .1, .2), (s_ * (W / 2 - .03), 0, .2), .004)
    box(b, (.05, L, .05), (0, 0, 1.79), .008, 3); box(b, (.02, .9, .14), (W / 2 - .03, .48, .5), .006); box(b, (W - .08, L - .1, .03), (0, 0, .28), .002)
    m = cushion('linen', (.9, 1.88, .16), (0, 0, .39), .05, .01, 16, seed=11); cushion('kbed.fab', (.94, 1.3, .07), (0, -.3, .5), .034, .02, 22, piping=False, wr=.012, seed=12)
    pillow('linen', (.62, .42, .15), (0, .68, .56), (radians(18), 0, 0)); pillow('pilA', (.3, .3, .13), (.14, .46, .6), (radians(50), 0, .2))
def kdesk():
    b, f = 'kdesk.body', 'kdesk.front'; box(b, (1.0, .5, .018), (0, 0, .732), .002); box(b, (.016, .48, .732), (-.49, 0, 0), .0015, grain=2); box(b, (.64, .016, .35), (-.17, .2, .38), .0015)
    st = len(PARTS); cab(b, f, .33, .48, .732, [(1, [(1, 'F')] * 3)], plinth=.06); C.view_layer.update()
    for o in PARTS[st:]: o.matrix_world = Matrix.Translation((.335, 0, 0)) @ o.matrix_world
    for i, c in enumerate(('bookB', 'bookC', 'bookA', 'bookD')): box(c, (.03, .17, .22), (.3 + i * .034, .12, .75), .002)
    cyl('bookC', .035, .1, (-.38, .14, .75)); cyl('steel', .06, .015, (-.1, .16, .75)); tube('steel', [(-.1, .16, .76), (-.1, .16, 1.05), (-.1, .05, 1.1)], .007); lathe('bookC', [(.015, .05), (.06, 0), (.055, 0), (.01, .045)], (-.1, .04, 1.05), 24); box('paper', (.21, .28, .003), (-.12, -.08, .75), .001, rot=(0, 0, .1))
def kshelf():
    cab('kshelf.body', 'kshelf.front', 1.0, .34, 1.1, [(1, [(1, 'F'), (1.3, 'O'), (1.2, 'O')]), (1, [(1, 'F'), (1.3, 'O'), (1.2, 'O')])], plinth=.06)
    r = random.Random(8)
    for x, z, n in ((-.45, .8, 7), (.03, .43, 8)):
        for k in range(n): h_ = r.uniform(.18, .24); box(r.choice(('bookA', 'bookB', 'bookC', 'bookD')), (.032, .18, h_), (x + .02 + k * .036, .02, z), .002)
    cushion('bookC', (.3, .22, .2), (-.25, .0, .55), .03, .01, 8, piping=False); lathe('leaf', [(0, 0), (.05, 0), (.07, .1), (0, .17)], (.3, 0, .8), 20); box('clay', (.12, .12, .12), (.12, 0, .8), .01)
def vanity():
    b, f = 'van.body', 'van.front'; cab(b, f, .8, .46, .46, [(1, [(1, 'F'), (1, 'F')])], z0=.36, plinth=0)
    box('ceramic', (.82, .48, .03), (0, 0, .82), .01, 3); lathe('ceramic', [(0, .03), (.12, .03), (.19, .1), (.2, .13), (.212, .13), (.2, .08), (.13, 0), (0, 0)], (0, -.02, .85), 48)
    tube('black', [(0, .2, .85), (0, .2, 1.1), (0, .18, 1.12), (0, .06, 1.12), (0, .06, 1.09)], .011, seg=12)
    cab(b, 'mirror', .8, .14, .7, [(1, [(1, 'L')]), (1, [(1, 'R')])], z0=1.3, plinth=0); C.view_layer.update()
    lathe('clay', [(0, 0), (.03, 0), (.035, .1), (.012, .12), (.012, .15), (0, .15)], (.3, .05, .85), 24); cyl('ceramic', .03, .1, (-.3, .08, .85))
def penal(): cab('pen.body', 'pen.front', .35, .34, 1.7, [(1, [(.5, 'L'), (.25, 'O'), (.5, 'L')])], z0=.2, plinth=0)
def puf(pid, kind):
    f = pid + '.fab'
    if kind == 'round':
        lathe(f, [(0, .05), (.21, .05), (.225, .07), (.235, .12), (.235, .33), (.225, .385), (.19, .415), (.1, .43), (0, .432)], (0, 0, 0), 56); cyl('black', .19, .05, (0, 0, 0))
        for z in (.09, .365): tube(f, [(.236 * cos(a), .236 * sin(a), z) for a in [2 * pi * i / 48 for i in range(48)]], .005, True, seg=4)
    else: box('black', (.38, .38, .04), (0, 0, 0), .003); cushion(f, (.44, .44, .36), (0, 0, .22), .04, .012, 14, seed=5); cushion(f, (.45, .45, .06), (0, 0, .41), .028, .014, 14, seed=6)
def panel_mat(pid, kind, w=.64, h=2.5):
    m = pid + '.pan'
    if kind == 'slat':
        box('black', (w, .01, h), (0, .01, 0), 0)
        for i in range(16): box(m, (.026, .02, h), (-w / 2 + .02 + i * .04, -.004, 0), .004, 2, grain=2)
    elif kind == 'board':
        for i in range(2): box(m, (w / 2 - .002, .018, h), ((i - .5) * w / 2, 0, 0), .003, grain=2)
    elif kind == 'marble': box(m, (w, .012, h), (0, 0, 0), .001)
    elif kind == 'soft':
        for i in range(2):
            for j in range(6): cushion(m, (w / 2 - .003, .05, h / 6 - .003), ((i - .5) * w / 2, 0, (j + .5) * h / 6), .022, .008, 8, piping=False)
    else:   # wave
        n = 96; vs = []; fs = []
        for i in range(n + 1): x = -w / 2 + w * i / n; y = -.012 - .012 * abs(sin(i / n * pi * 12)); vs += [(x, y, 0), (x, y, h)]
        fs = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]; me = bpy.data.meshes.new('w'); me.from_pydata(vs, [], fs); add(me, m); box(m, (w, .01, h), (0, .006, 0), 0)

# ---------- place everything ----------
X, Y, H, T, PH = 11, 7, 3.9, .1, 2.7; XR = 18   # XR: east wall, wing with accessories and warehouse
R90 = pi / 2
hall(); group('hall', 1024, (-10.76, -5.5), R90)
sofa(); group('sofa', 1024, (-10.38, -1.15), R90)
armchair(); group('arm', 1024, (-8.35, .62), radians(-20))
coffee(); group('coffee', 512, (-8.75, -1.0), R90)
tv(); group('tv', 1024, (-8.75, -3.5), pi)
lamp(); group('lamp', 512, (-10.55, .72), radians(-35))
rug('rug.fab', 3.0, 2.3); group('rug', 512, (-8.85, -1.15), R90, solid=False)
kitchen(); group('kitchen', 1024, (-10.66, 4.1), R90)
table(); group('table', 1024, (-8.35, 4.3), R90)
chair(); group('chair', 1024, copies=[(-7.58, 3.7, R90)] + [(x, y, r) for x, y, r in ((-7.58, 4.35, R90 + .05), (-7.56, 4.95, R90), (-9.12, 3.7, -R90), (-9.1, 4.35, -R90), (-9.12, 4.95, -R90 - .05))])
pend(); group('pend', 512, (-8.35, 4.3), R90, solid=False)
bed(); group('bed', 1024, (-2.1, 5.8))
bench(); group('bench', 512, (-2.1, 4.2))
kbed(); group('kbed', 1024, (1.06, 5.85))
kdesk(); group('kdesk', 512, (3.3, 6.66))
kshelf(); group('kshelf', 512, (4.34, 5.1), -R90)
shelf(); group('shelf', 1024, (6.3, 6.74))
desk(); group('desk', 1024, (6.3, 4.75))
ochair(); group('ochair', 512, (6.25, 5.6), .25)
vanity(); group('van', 512, (9.3, 6.68))
penal(); group('penal', 512, (10.3, 6.75))
for pid, w_, n_, y_ in (('ward2', 1.0, 2, -1.75), ('ward3', 1.5, 3, -.4), ('ward4', 2.0, 4, 1.45)): wardrobe(pid, w_, n_); group(pid, 512, (10.66, y_), -R90)
# tumbas on the rack: five on the plinth, five on the shelf
RX, RY = -1.2, -1.1; lift = lambda z: [setattr(o, 'matrix_world', Matrix.Translation((0, 0, z)) @ o.matrix_world) for o in (C.view_layer.update(), PARTS)[1]]
for i, k in enumerate('ABCDE'):
    for j, w_ in enumerate((.4, .5)):
        pid = f'tum{k}{int(w_ * 100)}'; tumba(pid, w_, k); lift(.15 if j else 1.22); group(pid, 512, (RX + (i - 2) * .88, RY - .34))
for i, (pid, w_, h_, n_, c_) in enumerate((('komA', .8, .85, 4, 1), ('komB', 1.2, .8, 3, 2), ('komC', 1.5, .72, 2, 3))): komod(pid, w_, h_, n_, c_); lift(.15); group(pid, 512, (RX + (-1.75, -.45, 1.3)[i], RY + .36), pi)
puf('pufA', 'round'); lift(.15); group('pufA', 512, (4.0, -1.25)); puf('pufB', 'cube'); lift(.15); group('pufB', 512, (4.65, -1.45)); puf('pufC', 'round'); lift(.42); group('pufC', 512, (4.45, -.72)); puf('pufD', 'cube'); lift(.15); group('pufD', 512, (5.25, -1.0), .5)
for i, k in enumerate(('slat', 'board', 'marble', 'soft', 'wave')): panel_mat('pan' + 'ABCDE'[i], k); lift(.12); group('pan' + 'ABCDE'[i], 512, (17.9, -5.72 + i * .74), -R90)
# home accessories on two display tables
def acc(pid, x, y, z=.76, rot=-R90): lift(z); group(pid, 512, (x, y), rot, solid=False)
for k_, x, y in ((1.5, 0, 0), (1.05, .26, -.1), (.8, -.2, -.14)): lathe('vase.cer', [(0, 0), (.05 * k_, 0), (.09 * k_, .07 * k_), (.08 * k_, .15 * k_), (.03 * k_, .21 * k_), (.036 * k_, .235 * k_), (.028 * k_, .235 * k_), (0, .17 * k_)], (x, y, 0), 40)
acc('vase', 13.6, -4.95)
for i, (w_, d_, h_) in enumerate(((.38, .28, .2), (.32, .24, .17), (.26, .2, .14))):
    z_ = (0, .2, .37)[i]; box('boxes.fab', (w_, d_, h_ - .03), (0, 0, z_), .012, 3); box('boxes.fab', (w_ + .008, d_ + .008, .03), (0, 0, z_ + h_ - .032), .006, 3); box('brass', (.05, .004, .03), (0, -d_ / 2 - .001, z_ + .08), .002)
acc('boxes', 13.6, -4.2)
lathe('tlamp.base', [(0, 0), (.06, 0), (.1, .06), (.095, .15), (.03, .22), (.014, .24), (.014, .31), (0, .31)], (0, 0, 0), 40); lathe('paper', [(.1, .47), (.16, .26), (.157, .26), (.097, .47)], (0, 0, 0), 44); lathe('bulb', [(0, .31), (.03, .33), (.03, .37), (0, .39)], (0, 0, 0), 16)
acc('tlamp', 13.6, -2.95)
tube('mirr.fr', [(.26 * cos(a), 0, .3 + .26 * sin(a)) for a in [2 * pi * i / 64 for i in range(64)]], .011, True, seg=8); cyl('mirror', .258, .008, (0, .004, .3), seg=64, rot=(pi / 2, 0, 0), bev=.001); box('mirr.fr', (.2, .1, .03), (0, .02, 0), .008, 3)
acc('mirr', 13.6, -2.2)
print('products built', flush=True)

# decor shared by the displays
plant(-10.5, -6.55, 1.5, 'clay', .8); plant(-10.5, -3.25, 1.8); plant(-10.55, 1.75, 1.6); plant(.0, 6.55, 1.7, 'clay'); plant(7.6, 6.5, 1.7); plant(5.9, .2, 1.9, 'ceramic', 1.15); plant(17.3, -6.5, 1.9, 'clay', 1.1); plant(-5.8, 6.4, 2.0, 'ceramic', 1.2); group('plants', 1024, product=False, solid=False)
rug('rugb.fab', 2.7, 2.0); PARTS[-1].matrix_world = Matrix.Translation((-2.1, 4.6, .006)); rug('rugc.fab', 2.4, 1.9); PARTS[-1].matrix_world = Matrix.Translation((6.3, 5.1, .006)); rug('rugc.fab', 2.0, 1.1); PARTS[-1].matrix_world = Matrix.Translation((-9.5, -5.4, .006)) @ Matrix.Rotation(R90, 4, 'Z'); lathe('rugb.fab', [(0, .02), (.78, .02), (.8, .008)], (2.75, 4.9, .004), 64); rug('rugc.fab', .9, .6); PARTS[-1].matrix_world = Matrix.Translation((9.3, 5.75, .006))

art(-10.94, -1.7, 1.5, .62, .84, R90, 0); art(-10.94, -.7, 1.5, .62, .84, R90, 1); art(5.0 - .33, 5.9, 1.3, .6, .8, R90, 1); art(3.3, 6.94, 1.35, .5, .62, 0, 1)
art(-9.2, -3.865, 1.4, .6, .8, 0, 0)
# till
box('teal', (2.2, .62, 1.0), (6.9, -5.9, 0), .01); box('marble', (2.3, .72, .04), (6.9, -5.9, 1.0), .008, 3); box('black', (2.2, .5, .06), (6.9, -5.9, 0), 0)
box('black', (.42, .02, .28), (6.5, -5.95, 1.14), .006); box('black', (.14, .12, .1), (6.5, -5.96, 1.04), .006); box('steel', (.09, .16, .05), (7.1, -5.75, 1.04), .01); box('paper', (.3, .2, .34), (7.6, -5.9, 1.04), .01); text('Kassa', 'sign', .3, (6.9, -5.585, .42), rot=(pi / 2, 0, pi))
# tumba rack: gondola with a back board, lit shelf and price tags
RW = 4.7
for s_ in (-1, 1): box('frame', (.05, 1.1, .05), (RX + s_ * RW / 2, RY, 0), .004); box('frame', (.05, .06, 2.35), (RX + s_ * RW / 2, RY, 0), .004)
box('rackw', (RW, 1.22, .15), (RX, RY, 0), .006); box('rackb', (RW - .05, .03, 2.05), (RX, RY, .15), .002); box('rackw', (RW - .05, .5, .035), (RX, RY - .3, 1.185), .004); box('teal', (RW + .05, .09, .36), (RX, RY, 2.2), .006)
box('rackw', (RW - .05, .4, .03), (RX, RY + .24, 1.45), .004)
text('Tumbalar', 'sign', .24, (RX, RY - .05, 2.3)); text('Komodlar', 'sign', .24, (RX, RY + .05, 2.3), rot=(pi / 2, 0, pi))
for i in range(5):
    x = RX + (i - 2) * .88
    for z in (.06, 1.175): box('paper', (.1, .004, .06), (x, RY - (.615 if z < 1 else .556), z), .001); box('teal', (.1, .002, .014), (x, RY - (.618 if z < 1 else .559), z + .046), 0)
for i, (x, m, k_) in enumerate(((-3.05, 'clay', 1.3), (-2.8, 'ceramic', 1), (-1.9, 'bookB', 1.1), (-.9, 'ceramic', 1.4), (-.6, 'clay', .9), (.5, 'bookC', 1.2), (.9, 'ceramic', 1))):
    lathe(m, [(0, 0), (.05 * k_, 0), (.09 * k_, .07 * k_), (.075 * k_, .15 * k_), (.03 * k_, .2 * k_), (.035 * k_, .22 * k_), (.028 * k_, .22 * k_), (0, .17 * k_)], (x, RY + .24, 1.48), 28)
# pouf podium, panel podium, wardrobe podium
lathe('rackw', [(0, 0), (1.14, 0), (1.15, .01), (1.15, .14), (1.14, .15), (0, .15)], (4.6, -1.05, 0), 72); lathe('teal', [(0, .15), (.4, .15), (.405, .16), (.405, .41), (.4, .42), (0, .42)], (4.45, -.72, 0), 56)
box('rackw', (.34, 3.8, .12), (17.79, -4.24, 0), .006); box('rackw', (.1, 3.8, .1), (17.9, -4.24, 2.64), .004)
# washing machine and towels for the bathroom display
box('ceramic', (.6, .56, .85), (8.42, 6.66, 0), .02, 3); tube('steel', [(8.42 + .17 * cos(a), 6.37, .42 + .17 * sin(a)) for a in [2 * pi * i / 40 for i in range(40)]], .018, True); cyl('screen', .16, .02, (8.42, 6.385, .42), seg=40, rot=(pi / 2, 0, 0)); box('black', (.14, .004, .05), (8.55, 6.378, .74), .001)
for i, c in enumerate(('linen', 'linen2', 'linen')): cushion(c, (.34, .26, .07), (8.42, 6.66, .89 + i * .07), .03, .006, 8, piping=False, seed=i)
# accessory tables, second till, warehouse racks with cartons
for y in (-4.6, -2.6):
    box('rackw', (.9, 1.7, .05), (13.6, y, .71), .006); box('stand', (.8, 1.5, .71), (13.6, y, 0), .006, grain=1)
box('teal', (2.2, .62, 1.0), (9.7, -5.9, 0), .01); box('marble', (2.3, .72, .04), (9.7, -5.9, 1.0), .008, 3); box('black', (.42, .02, .28), (9.3, -5.95, 1.14), .006); box('black', (.14, .12, .1), (9.3, -5.96, 1.04), .006); text('Kassa', 'sign', .3, (9.7, -5.585, .42), rot=(pi / 2, 0, pi))
group('decor', 1024, product=False, solid=False); rr = random.Random(21)
for x in (11.75, 14.6, 17.4):
    for y in (1.1, 3.0, 4.9, 6.8):
        for dx in (-.4, .4): box('teal', (.07, .07, 3.3), (x + dx, y, 0), .004)
        for z in (.5, 1.6, 2.7): box('teal', (.8, .03, .03), (x, y, z), 0)
    for z in (.1, 1.2, 2.3):
        for dx in (-.4, .4): box('beam', (.05, 5.7, .1), (x + dx, 3.95, z), .003)
        box('rackb', (.84, 5.7, .02), (x, 3.95, z + .1), 0); y = 1.2
        while y < 6.3:
            w_ = rr.uniform(.45, .95); n_ = rr.choice((1, 2, 2, 3)); hh = rr.uniform(.2, .8 / n_ + .05)
            for k in range(n_):
                box('carton', (rr.uniform(.66, .78), w_ - .05, hh - .006), (x, y + w_ / 2, z + .122 + k * hh), .006, 2)
                for sx in (-1, 1): box('paper', (.004, .14, .09), (x + sx * .391, y + w_ / 2, z + .122 + k * hh + hh * .4), 0)
            y += w_
group('store', 1024, product=False, solid=False)
META['solids'] += [[8.5, -6.3, 10.9, -5.5], [13.15, -5.45, 14.05, -3.75], [13.15, -3.45, 14.05, -1.75]] + [[x - .45, 1.05, x + .45, 6.85] for x in (11.75, 14.6, 17.4)]
# nightstands beside the bed are a product of their own
tumba('night', .46, 'B'); lathe('ceramic', [(0, 0), (.05, 0), (.085, .05), (.08, .12), (.03, .18), (.014, .2), (.014, .25), (0, .25)], (.06, .04, .5), 32); lathe('paper', [(.09, .4), (.135, .22), (.132, .22), (.087, .4)], (.06, .04, .5), 40); lathe('bulb', [(0, .25), (.03, .27), (.03, .31), (0, .33)], (.06, .04, .5), 16); box('bookC', (.15, .2, .025), (-.1, 0, .5), .002, rot=(0, 0, .2))
group('night', 512, copies=[(-.84, 6.74, 0), (-3.36, 6.74, 0)])

# ---------- shell ----------
quad('conc', [(-X, -Y, 0), (XR, -Y, 0), (XR, Y, 0), (-X, Y, 0)]); group('floor', 1536, product=False, solid=False)
def skin(m, a, b, z0, z1): quad(m, [(*b, z0), (*a, z0), (*a, z1), (*b, z1)])   # visible from the left of a->b
def wall(x0, y0, x1, y1, mi, mo='white', z1=PH, t=T, solid=True):
    a, b = Vector((x0, y0)), Vector((x1, y1)); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * t / 2
    skin(mi, a + n, b + n, 0, z1); skin(mo, b - n, a - n, 0, z1); skin('white', a - n, a + n, 0, z1); skin('white', b + n, b - n, 0, z1)
    quad('cap', [(*(a - n), z1), (*(b - n), z1), (*(b + n), z1), (*(a + n), z1)])
    if solid: META['solids'].append([min(x0, x1) - t / 2, min(y0, y1) - t / 2, max(x0, x1) + t / 2, max(y0, y1) + t / 2])
h = T / 2
# outer walls, white above the displays
for a, b in (((-X - h, Y + h), (-X - h, -Y)), ((XR + h, -Y), (XR + h, Y + h)), ((XR + h, Y + h), (-X - h, Y + h))): wall(*a, *b, 'white', 'grey', H, solid=False)
# left displays (open to +X), back displays (open to -Y): coloured lining 1 cm in front of the outer wall
def lining(m, a, b, z=PH): skin(m, Vector(a), Vector(b), 0, z); quad('cap', [(*a, z), (*b, z), (b[0] + (0 if a[0] != b[0] else -.02), b[1] + (.02 if a[0] != b[0] else 0), z), (a[0] + (0 if a[0] != b[0] else -.02), a[1] + (.02 if a[0] != b[0] else 0), z)])
e = .012; LX = -X + e; BY = Y - e; D1 = -7.0; D2 = 3.2
LY = [(-7, -3.8, 'wHall', 'Prixojka'), (-3.8, 1.4, 'wZal', 'Zal'), (1.4, 7, 'wKit', 'Oshxona')]
BX = [(-4.6, .4, 'wBed', 'Yotoqxona'), (.4, 4.6, 'wKid', 'Bolalar'), (4.6, 8, 'wOff', 'Ish burchagi'), (8, 11, 'tile', 'Sanuzel')]
for y0, y1, m, n_ in LY: lining(m, (LX, y1), (LX, y0))
for x0, x1, m, n_ in BX: lining(m, (x1, BY), (x0, BY))
wall(-X, -3.8, D1, -3.8, 'wZal', 'wHall'); wall(-X, 1.4, D1, 1.4, 'wKit', 'wZal')
wall(-4.6, Y, -4.6, D2, 'wBed', 'white'); wall(.4, Y, .4, D2, 'wKid', 'wBed'); wall(4.6, Y, 4.6, D2, 'wOff', 'wKid'); wall(8, Y, 8, D2, 'tile', 'wOff'); wall(X + h, -2.45, X + h, Y, 'white', 'white')
quad('ceil', [(-X, Y, H), (XR, Y, H), (XR, -Y, H), (-X, -Y, H)])
# display floors and the painted route
def fl(m, x0, y0, x1, y1, z=.004): quad(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]); box_uv(PARTS[-1].data, 1)
fl('floor', -X, -3.75, D1, 1.35); fl('tilef', -X, 1.45, D1, Y); fl('tilef', -X, -Y, D1, -3.85); fl('floor', -4.55, D2, .35, Y); fl('floor', .45, D2, 4.55, Y); fl('floor', 4.65, D2, 7.95, Y); fl('tilef', 8.05, D2, X, Y)
def arrow(x, y, a):
    me = bpy.data.meshes.new('a'); me.from_pydata([(-.07, -.42, 0), (.07, -.42, 0), (.07, .1, 0), (-.07, .1, 0), (-.24, .1, 0), (.24, .1, 0), (0, .42, 0)], [], [(0, 1, 2, 3), (4, 5, 6)]); add(me, 'sign', (x, y, .005), (0, 0, a), smooth=False)
for x, y, a in ((-1.2, -6, 0), (-4.2, -4.2, 1.1), (-5.6, -2.4, 0), (-5.6, .4, 0), (-4.2, 1.5, -R90), (.2, 1.6, -R90), (4.4, 1.6, -R90), (7.3, 1.3, -2.6), (7.7, -1.8, pi), (9.4, -3.6, -R90), (12.2, -1.2, 0), (12.2, -5.6, R90)): arrow(x, y, a)
# hanging section signs
def sign(s, x, y, rot):
    w_ = .2 * len(s) * .72 + .5
    st = len(PARTS); box('teal', (w_, .05, .4), (0, 0, 2.86), .006); text(s, 'sign', .22, (0, -.027, 2.985)); text(s, 'sign', .22, (0, .027, 2.985), rot=(pi / 2, 0, pi))
    for k in (-1, 1): cyl('black', .005, H - 3.26, (k * (w_ / 2 - .12), 0, 3.26), seg=8, bev=.001)
    C.view_layer.update(); M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z')
    for o in PARTS[st:]: o.matrix_world = M @ o.matrix_world
for y0, y1, m, n_ in LY: sign(n_, D1 + .05, (y0 + y1) / 2 if y1 < 6 else 3.6, R90)
for x0, x1, m, n_ in BX: sign(n_, (x0 + x1) / 2, D2 - .05, 0)
sign('Shkaflar', 10.0, -.1, -R90); sign('Devor qoplamalari', 17.2, -4.2, -R90); sign('Aksessuarlar', 13.6, -3.6, -R90); sign('Ombor', 14.6, .5, 0); sign('Pufiklar', 4.6, -1.3, 0)
sk = lambda sx, sy, x, y: box('skirt', (sx, sy, .08), (x, y, 0), .003)
for y0, y1, *_ in LY: sk(.014, y1 - y0 - T, LX + .007, (y0 + y1) / 2)
for x0, x1, *_ in BX[:3]: sk(x1 - x0 - T, .014, (x0 + x1) / 2, BY - .007)
# facade
def fb(*a, **k): return box('frame', *a, **k)
FX = (-11, -9, -7, -5, -3, -1.1, 1.1, 3, 5, 7, 9, 11, 13.3, 15.6, 18)
for x in FX: fb((.06, .1, 3.05), (x, -Y, 0), .004)
fb((29.1, .1, .06), (3.5, -Y, 3.0), .004)
fb((9.9, .1, .07), (-6.05, -Y, 0), .004); fb((16.9, .1, .07), (9.55, -Y, 0), .004)
box('teal', (29.4, .22, .9), (3.5, -Y - .03, 3.06), .008); text('Express Market', 'sign', .62, (0, -Y - .155, 3.29), ext=.02)
group('arch', 2048, product=False, solid=False)
for x in (-9, -5.7, 2.5, 7.6): box('glow', (.05, 9, .02), (x, -1.2, H - .03), 0)
for y in (-4.2, 1.7): box('glow', (6, .05, .02), (-1.6, y, H - .03), 0)
for x in (13.3, 15.9): box('glow', (.05, 11, .02), (x, 0, H - .03), 0)
for x in (-2.1, 2.5, 6.3, 9.5): box('glow', (1.6, .05, .02), (x, 4.9, H - .03), 0)
group('glow', 0, product=False, solid=False)
for a, b in zip(FX, FX[1:]):
    if a != -1.1: box('glass', (b - a - .06, .012, 2.9), ((a + b) / 2, -Y, .07), 0)
group('glass', 0, product=False, solid=False)
for s_ in (-1, 1):
    fb((1.06, .035, .05), (s_ * .545, -Y + .09, .01), .003); fb((1.06, .035, .05), (s_ * .545, -Y + .09, 2.92), .003)
    for x in (.025, 1.065): fb((.04, .035, 2.94), (s_ * x, -Y + .09, .02), .003)
    box('glass', (1.02, .01, 2.88), (s_ * .545, -Y + .09, .05), 0); box('steel', (.02, .03, .6), (s_ * .1, -Y + .06, .9), .008); group('doorL' if s_ < 0 else 'doorR', 0, product=False, solid=False)
# outside
quad('pave', [(-32, -32, -.12), (32, -32, -.12), (32, 32, -.12), (-32, 32, -.12)]); group('ground', 1024, product=False, solid=False)
box('kerb', (29.9, 14.9, .11), (3.5, 0, -.124), .02); box('kerb', (29.9, 2.2, .11), (3.5, -8.4, -.12), .02); box('black', (2.0, .9, .012), (0, -7.75, -.01), .003)
for x in (-9.6, -6, -3, 3, 6, 9.6, 13, 16.4):
    box('kerb', (1.1, 1.1, .34), (x, -8.75, -.01), .02, 3); box('soil', (.96, .96, .02), (x, -8.75, .32), 0); tube('bark', [(x, -8.75, .3), (x + .03, -8.73, 1.0), (x, -8.75, 1.75)], .035, seg=8)
    r = random.Random(int(x * 10))
    for k in range(8):
        a = k * 2.4; q = .33 * (k % 3) / 2; leaves('treeleaf', (x + cos(a) * q, -8.75 + sin(a) * q, 1.75 + .1 * k), .36, 48, .18)
group('outside', 1024, product=False, solid=False)
print('tris', sum(len(p.vertices) - 2 for o in GROUPS for p in o.data.polygons), flush=True)

# ---------- light ----------
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .93, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .62
l = bpy.data.lights.new('sun', 'SUN'); l.energy = 2.3; l.angle = radians(2.5); l.color = (1, .95, .88); so = bpy.data.objects.new('sun', l); S.collection.objects.link(so); so.rotation_euler = (radians(52), 0, radians(-32))
for x, y, sx, sy, e in ((-8.9, -5.4, 2.6, 2.6, 62), (-8.8, -1.2, 3, 4, 92), (-8.8, 4.2, 3, 4.4, 98), (-2.1, 4.9, 4, 3, 92), (2.5, 4.9, 3.4, 3, 80), (6.3, 4.9, 2.8, 3, 74), (9.5, 4.9, 2.4, 3, 62), (-1.2, -3.1, 6.5, 2.4, 105), (-1.2, 1.3, 7, 2, 90), (4.6, -1.5, 2.4, 3.5, 62), (9, 0, 1.6, 5, 72), (9, -4.4, 1.8, 3.6, 60), (-5.6, -1, 1.2, 9, 62), (3.5, -5.5, 8, 1.6, 50), (14, -3.6, 4, 4, 92), (17, -4.3, 1.4, 4, 46), (13.3, 3.8, 1.4, 5, 62), (15.9, 3.8, 1.4, 5, 62)):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = (1, .985, .96); o = bpy.data.objects.new('a', l); S.collection.objects.link(o); o.location = (x, y, H - .06); o.visible_camera = False; o.visible_glossy = False
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 5; S.cycles.sample_clamp_indirect = 4; S.cycles.use_fast_gi = False
S.view_settings.view_transform = 'Standard'
G = {o.name: o for o in GROUPS}
for n in ('glass', 'doorL', 'doorR'): G[n].hide_render = True
bpy.context.preferences.edit.use_global_undo = False

def cam(loc, look, lens=20):
    c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o; return o
if PREVIEW:
    S.render.resolution_x, S.render.resolution_y = 800, 500; S.cycles.samples = 24; S.cycles.use_denoising = True
    for i, (a, b, le) in enumerate((((0, -5.8, 1.55), (-1.6, 0, 1.2), 18), ((-5.3, -1.8, 1.5), (-10, -1, .9), 20), ((-5.4, 2, 1.5), (-10.3, 4.6, 1), 20), ((-5.7, -5.2, 1.5), (-10.8, -5.5, 1), 22), ((-1.2, .5, 1.5), (-2.2, 5.6, .8), 20), ((3, .6, 1.5), (2.5, 6, .8), 20), ((7.2, 1.4, 1.5), (8.2, 6.5, .9), 20), ((6.4, -2.2, 1.5), (10.8, -1.6, 1.1), 18), ((-1.2, -4.4, 1.5), (-1.2, -1.1, 1.05), 22), ((8.6, -3.6, 1.5), (14, -2.6, 1), 18), ((13.2, -.6, 1.6), (13.4, 5, 1.3), 18), ((6, -20, 14), (3.5, 0, 0), 24))):
        if arg('--only') and str(i) not in arg('--only').split(','): continue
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
def clean(px):
    """Edges of boards are only a few texels wide, too narrow for the denoiser: smooth each such island on its own, then grow every island outwards so no dark background leaks in."""
    from scipy import ndimage as nd
    on = px[..., 3] > .5; lab, n = nd.label(on, np.ones((3, 3))); rgb = px[..., :3]; deep = nd.distance_transform_edt(on)
    for k, sl in enumerate(nd.find_objects(lab), 1):
        m = lab[sl] == k
        if deep[sl][m].max() > 14: continue
        w = m.astype('f4'); sig = (4, 4); norm = np.maximum(nd.gaussian_filter(w, sig), 1e-6)
        for c in range(3): part = rgb[..., c][sl]; part[m] = (nd.gaussian_filter(part * w, sig) / norm)[m]
    i = nd.distance_transform_edt(~on, return_distances=False, return_indices=True); return np.dstack([rgb[i[0], i[1]], np.ones(on.shape, 'f4')]).astype('f4')
def save(name, px, rng, q=86):
    from PIL import Image
    v = np.clip(px[::-1, :, :3] / rng, 0, 1); v = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
    v = v * 255 + np.random.default_rng(1).uniform(0, 1, v.shape); Image.fromarray(np.clip(v, 0, 255).astype('uint8')).save(f'{OUT}/{name}.webp', quality=q, method=6)
bk = S.render.bake; bk.use_pass_direct = bk.use_pass_indirect = True; bk.use_pass_color = False; bk.margin = 0; S.cycles.use_denoising = False
if arg('--bake'): GROUPS = [o for o in GROUPS if o.name in arg('--bake').split(',')]   # trial bake of a few groups
for o in GROUPS:
    S.cycles.samples = SAMPLES if o['lm'] < 1500 else SAMPLES * 2 // 3
    res = o['lm']
    if not res: continue
    select(o); lm = o.data.uv_layers.new(name='LM'); o.data.uv_layers.active = lm
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    if o.name in ('floor', 'ground'): bpy.ops.uv.reset()
    else: bpy.ops.uv.smart_project(angle_limit=radians(66), island_margin=3 / res, area_weight=0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    im = bpy.data.images.new('bake', res, res, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
    for m in o.data.materials:
        nd = m.node_tree.nodes.get('BK') or m.node_tree.nodes.new('ShaderNodeTexImage'); nd.name = 'BK'; nd.image = im; m.node_tree.nodes.active = nd
    bpy.ops.object.bake(type='DIFFUSE', use_clear=True)
    px = np.empty(res * res * 4, 'f4'); im.pixels.foreach_get(px); px = px.reshape(res, res, 4)
    px = denoise(clean(px), res, res); save('lm_' + o.name, px, RANGE)
    print('baked', o.name, res, 'mean', px[..., :3].mean().round(3), 'p99', np.percentile(px[..., :3], 99).round(2), flush=True); bpy.data.images.remove(im)

# ---------- reflection panorama ----------
for n in MATS:
    m = bpy.data.materials.get(n)
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = MATS[n][2]
c = cam((-4.2, .9, 1.5), (-4.2, 7, 1.5)); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'
S.render.resolution_x, S.render.resolution_y = 1024, 512; S.cycles.samples = 128; S.cycles.use_denoising = True; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.filepath = OUT + '/_env.exr'; bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(OUT + '/_env.exr'); r.colorspace_settings.name = 'Non-Color'; q = np.empty(1024 * 512 * 4, 'f4'); r.pixels.foreach_get(q); save('env', q.reshape(512, 1024, 4), 6); os.remove(OUT + '/_env.exr')

# ---------- export ----------
for o in GROUPS: o.data.uv_layers.active = o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render = True
for m in bpy.data.materials:
    nd = m.node_tree.nodes.get('BK')
    if nd: m.node_tree.nodes.remove(nd)
CHUNKS = {'hall': ['hall'], 'zal': ['sofa', 'arm', 'coffee', 'tv', 'lamp', 'rug'], 'kitchen': ['kitchen', 'table', 'chair', 'pend'], 'bed': ['bed', 'bench', 'night'], 'kids': ['kbed', 'kdesk', 'kshelf'], 'office': ['shelf', 'desk', 'ochair'], 'bath': ['van', 'penal'],
          'ward': ['ward2', 'ward3', 'ward4'], 'walls': ['pan' + c for c in 'ABCDE'], 'puf': ['puf' + c for c in 'ABCD'], 'tumba': [f'tum{k}{w}' for k in 'ABCDE' for w in (40, 50)], 'komod': ['komA', 'komB', 'komC'], 'acc': ['vase', 'boxes', 'tlamp', 'mirr']}
used = {n for v in CHUNKS.values() for n in v}; CHUNKS['shell'] = [o.name for o in GROUPS if o.name not in used]
for cid, names in CHUNKS.items():
    for q in C.view_layer.objects: q.select_set(q.name in names and q in GROUPS)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/chunk_{cid}.glb', export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_animations=False, export_image_format='NONE')
META['chunks'] = CHUNKS
META['mats'] = {k: {'c': v[0], 'r': v[1], 'm': v[2], 't': v[3]} for k, v in MATS.items()}; META['range'] = RANGE; META['envRange'] = 6; META['lm'] = [o.name for o in GROUPS if o['lm']]
json.dump(META, open(OUT + '/scene.json', 'w'), separators=(',', ':'))
print('done', flush=True)
