"""Общие куски для правок моделей Tripo в Blender (tool_cutter_1_fix.py, tool_lantern_fix.py, wpn_fireaxe_fix.py,
tool_rod_1_fix.py, bobber_fix.py): атлас из вырезок concept.png, развёртка новых граней в прямоугольник атласа,
чистые детали (труба, цилиндр, коробка, дуга-полоса), заделка петель открытых краёв, узлы и пустышки-точки, выгрузка.

Подключение в скрипте: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fix_kit import *
Правило для новых граней: UV получают ВСЕ грани (и все треугольники после triangulate) — иначе «хромовые» заплатки.
"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix

H = os.path.dirname(os.path.abspath(__file__)); TRIPO = os.path.abspath(H + '/../../concept/tripo')


# --- атлас ------------------------------------------------------------------------------------------------------------
def build_atlas(ident, size, parts, out):
    """parts: {имя: ((x0, y0, x1, y1) в атласе, (cx0, cy0, cx1, cy1) в concept.png, множитель яркости)} — пиксели
    от левого верхнего угла. Сохраняет PNG out, возвращает словарь прямоугольников."""
    ci = bpy.data.images.load(f'{TRIPO}/{ident}/concept.png'); Wc, Hc = ci.size
    cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
    AW, AH = size; at = np.zeros((AH, AW, 4), np.float32); at[..., 3] = 1; rects = {}
    for name, (r, c, k) in parts.items():
        x0, y0, x1, y1 = r; crop = cpx[c[1]:c[3], c[0]:c[2]]
        ys = np.linspace(0, crop.shape[0] - 1, y1 - y0).astype(int); xs = np.linspace(0, crop.shape[1] - 1, x1 - x0).astype(int)
        cc = crop[ys][:, xs].copy(); cc[..., :3] *= k; at[y0:y1, x0:x1] = cc; rects[name] = r
    im = bpy.data.images.new(os.path.basename(out)[:-4], AW, AH); im.pixels[:] = at[::-1].ravel()
    im.filepath_raw = out; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(ci)
    rects['_size'] = size; return rects


def uvr(rects, name, s, t, pad=2):
    """точка (s, t) ∈ [0,1]² прямоугольника атласа (t = 0 — верх) → UV"""
    AW, AH = rects['_size']; x0, y0, x1, y1 = rects[name]
    s = min(max(s, 0.0), 1.0); t = min(max(t, 0.0), 1.0)
    x = x0 + pad + s * (x1 - x0 - 2 * pad); y = y0 + pad + t * (y1 - y0 - 2 * pad)
    return (x / AW, 1 - y / AH)


def uv_planar(bm, faces, rects, name, scale, origin=(0, 0, 0), tile=True):
    """грани в прямоугольник атласа: проекция по главной оси нормали, scale — метров на весь прямоугольник"""
    lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap'); o = Vector(origin)
    for f in faces:
        f.normal_update(); n = f.normal
        for l in f.loops:
            p = l.vert.co - o
            if abs(n.z) >= max(abs(n.x), abs(n.y)): s, t = p.x, -p.y
            elif abs(n.x) >= abs(n.y): s, t = p.y, -p.z
            else: s, t = p.x, -p.z
            s, t = s / scale, t / scale
            if tile: s, t = s % 1.0, t % 1.0
            else: s, t = s + 0.5, t + 0.5
            l[lay].uv = uvr(rects, name, s, t)


def uv_fn(bm, faces, rects, name, fn):
    """UV по своей функции fn(co, face) → (s, t) в прямоугольнике name"""
    lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    for f in faces:
        for l in f.loops: l[lay].uv = uvr(rects, name, *fn(l.vert.co, f))


def tri(bm, faces):
    """треугольники вместо n-угольников; возвращает ВСЕ грани результата (исходная остаётся одним из треугольников)"""
    faces = [f for f in faces if f.is_valid]
    out = bmesh.ops.triangulate(bm, faces=faces, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
    return list({f for f in faces if f.is_valid} | set(out))


# --- детали -----------------------------------------------------------------------------------------------------------
def catmull(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out


def tube(bm, path, r, sides, caps=True, rfn=None):
    """труба по пути; rfn(i) — свой радиус кольца. Возвращает (грани боков, грани крышек, длины вдоль пути)"""
    rings = []; up = Vector((0, 0, 1)); prev = None; L = [0.0]
    for i, p in enumerate(path):
        p = Vector(p); d = (Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])).normalized()
        if prev is None: a1 = d.cross(up if abs(d.dot(up)) < 0.9 else Vector((1, 0, 0))).normalized()
        else: a1 = (prev - d * prev.dot(d)).normalized()           # без перекрута по пути
        prev = a1; a2 = d.cross(a1); rr = rfn(i) if rfn else r
        rings.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / sides) + a2 * math.sin(2 * math.pi * k / sides)) * rr) for k in range(sides)])
        if i: L.append(L[-1] + (p - Vector(path[i - 1])).length)
    side, cap = [], []
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % sides; side.append(bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])))
    if caps:
        cap.append(bm.faces.new(list(reversed(rings[0])))); cap.append(bm.faces.new(rings[-1]))
    return side, cap, L, rings


def wire_uv_tube(bm, faces, rings, L, rects, name, wrap=1.0):
    """UV трубы: s — вдоль пути (доля длины × wrap), t — по окружности; крышки — в угол прямоугольника"""
    lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap'); n = len(rings[0])
    idx = {v: (i, k) for i, r in enumerate(rings) for k, v in enumerate(r)}
    for f in faces:
        ks = [idx[l.vert][1] for l in f.loops]; cap = len(set(idx[l.vert][0] for l in f.loops)) == 1
        for l in f.loops:
            i, k = idx[l.vert]
            if cap: l[lay].uv = uvr(rects, name, 0.05, 0.5); continue
            if k == 0 and max(ks) == n - 1: k = n                        # шов окружности
            l[lay].uv = uvr(rects, name, (L[i] / max(L[-1], 1e-6)) * wrap % 1.0001, k / n)


def cyl(bm, c0, c1, r, sides, r1=None):
    """цилиндр (или усечённый конус) от c0 до c1 с крышками"""
    return tube(bm, [Vector(c0), Vector(c1)], r, sides, True, (lambda i: r if i == 0 else (r1 if r1 else r)))


def box(bm, lo, hi):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    return list({f for v in vv for f in v.link_faces})


def cbox(bm, lo, hi, ch):
    """коробка с фаской ch по всем рёбрам (усечённые углы): 3 кольца по высоте"""
    lo, hi = Vector(lo), Vector(hi); c = (lo + hi) / 2; h = (hi - lo) / 2

    def ring(z, dx, dy):
        P = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            a = Vector((c.x + sx * dx, c.y + sy * (dy - ch), z)); b = Vector((c.x + sx * (dx - ch), c.y + sy * dy, z))
            P += [a, b] if sx * sy > 0 else [b, a]
        return [bm.verts.new(p) for p in P]
    R = [ring(lo.z, h.x - ch, h.y - ch), ring(lo.z + ch, h.x, h.y), ring(hi.z - ch, h.x, h.y), ring(hi.z, h.x - ch, h.y - ch)]
    F = []
    for a, b in zip(R, R[1:]):
        for k in range(8): F.append(bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k])))
    F.append(bm.faces.new(list(reversed(R[0])))); F.append(bm.faces.new(R[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=F)
    return F


def arc_band(bm, center, r0, r1, y0, y1, a0, a1, n):
    """толстая дуга в плоскости XZ (ось — Y через center): радиусы r0…r1, толщина y0…y1, углы a0…a1 (рад, 0 — +X,
    против часовой при взгляде с −Y). Замкнутое тело. Возвращает грани."""
    c = Vector(center); F = []
    def V(r, a, y): return bm.verts.new((c.x + r * math.cos(a), y, c.z + r * math.sin(a)))
    A = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    Q = [[V(r0, a, y0), V(r1, a, y0), V(r1, a, y1), V(r0, a, y1)] for a in A]
    for i in range(n):
        for k in range(4): F.append(bm.faces.new((Q[i][k], Q[i][(k + 1) % 4], Q[i + 1][(k + 1) % 4], Q[i + 1][k])))
    F.append(bm.faces.new(list(reversed(Q[0])))); F.append(bm.faces.new(Q[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=F)
    return F


# --- открытые края ----------------------------------------------------------------------------------------------------
def open_loops(bm):
    """петли открытых рёбер (список списков BMVert по порядку)"""
    open_e = {e for e in bm.edges if len(e.link_faces) == 1}; out = []
    while open_e:
        e = open_e.pop(); f = e.link_faces[0]
        lp = [l for l in f.loops if l.edge == e][0]; start, cur = lp.vert, lp.link_loop_next.vert; ring = [start]
        while cur is not start:
            ring.append(cur)
            nx = [x for x in cur.link_edges if x in open_e]
            if not nx: break
            x = nx[0]; open_e.discard(x); cur = x.other_vert(cur)
        out.append(ring)
    return out


def cap_loops(bm, loops, want=None):
    """каждую петлю — плоской гранью (затем треугольники). want(центр) → вектор, куда должна смотреть нормаль."""
    new = []
    for r in loops:
        if len(r) < 3: continue
        try: f = bm.faces.new(r)
        except ValueError: continue
        f.normal_update()
        if want is not None:
            c = f.calc_center_median()
            if f.normal.dot(want(c)) < 0: f.normal_flip()
        else:
            # наружу: против соседних граней (по ребру петли сосед должен смотреть «как продолжение»)
            e = f.edges[0]; g = [x for x in e.link_faces if x is not f]
            if g and (g[0].calc_center_median() - f.calc_center_median()).dot(f.normal) > 0: f.normal_flip()
        new.append(f)
    return tri(bm, new)


# --- объекты ----------------------------------------------------------------------------------------------------------
def to_object(bm, name, mats, parent, loc=(0, 0, 0)):
    """bm в мировых координатах → объект с началом в loc"""
    bmesh.ops.translate(bm, vec=-Vector(loc), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    return o


def point(name, parent, loc):
    old = bpy.data.objects.get(name)
    if old and old.type == 'EMPTY': bpy.data.objects.remove(old)
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = parent; e.location = loc
    return e


def tex_mat(name, path, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_backface_culling = False; nt = m.node_tree
    b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


def import_battery(scale, loc, parent, name='battery', rotz=0.0):
    """эталон bat_lead без ремешка (bat_lead_low.glb) отдельным объектом: низ по центру → loc, масштаб scale"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=H + '/bat_lead_low/bat_lead_low.glb')
    new = [o for o in bpy.data.objects if o not in before]; ob = [o for o in new if o.type == 'MESH'][0]
    ob.data.transform(Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Scale(scale, 4))
    for o in new:
        if o is not ob: bpy.data.objects.remove(o)
    ob.parent = None; ob.matrix_world = Matrix(); ob.name = name; ob.data.name = name
    ob.parent = parent; ob.location = loc
    return ob


def finish(out):
    for m in bpy.data.materials: m.use_backface_culling = False
    bpy.context.view_layer.update()
    trc = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    print('TRIS', {o.name: trc(o) for o in ms}, sum(trc(o) for o in ms))
    print('NODES', {o.name: [round(x, 4) for x in o.matrix_world.translation] for o in bpy.data.objects})
    for o in bpy.data.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
