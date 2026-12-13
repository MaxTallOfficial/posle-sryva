"""Общие куски правок пачки 4 (декор, растения, дроны, тягач). Вход art/concept/tripo/<id>/<id>.glb, выход art/export/<id>.glb.

- сетка без сварки вершин: повороты и сжатия идут по me.vertices, свои нормали Tripo поворачиваются вместе с вершинами;
- concept_mat — новая фактура куском из concept.png (четырёхугольник в долях картинки);
- Builder — новые детали (коробки, трубки, цилиндры) с развёрткой под эту фактуру;
- branch — ветка растения: связный кусок сетки за вычетом стебля (или шара у развилки)."""
import bpy, bmesh, math, os, shutil, sys
import numpy as np
from mathutils import Matrix, Vector
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from fix56_kit import raw, ART
from fix_kit import finish


def V(x, y, z):
    return Vector((x, y, z))


def copy_as_is(ident):
    """принято приёмкой без правок: в art/export уходит тот же файл"""
    shutil.copyfile(raw(ident), f'{ART}/export/{ident}.glb')
    print('EXPORTED', ident, 'copy')


def load(ident):
    """(root, body): сетка в координатах мира, начало объекта в нуле"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw(ident))
    bpy.context.view_layer.update()
    root, body = bpy.data.objects[ident], bpy.data.objects['Body']
    W = body.matrix_world.copy()
    body.parent = None
    xform(body, W)
    body.matrix_world = Matrix()
    body.parent = root
    bpy.context.view_layer.update()
    return root, body


def export(ident):
    lo, hi = bounds()
    print('SIZE', ident, [round(v, 3) for v in hi - lo], 'низ', round(lo.z, 3))
    finish(f'{ART}/export/{ident}.glb')
    print('EXPORTED', ident)


def bounds(objs=None):
    bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in (objs or [o for o in bpy.data.objects if o.type == 'MESH']) for v in o.data.vertices]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def coords(me):
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(float)


def set_coords(me, P):
    me.vertices.foreach_set('co', np.asarray(P, np.float32).ravel())
    me.update()


def normals(me):
    return np.array([n.vector[:] for n in me.corner_normals], float)


def loop_verts(me):
    a = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', a)
    return a


def set_normals(me, N):
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    me.normals_split_custom_set([tuple(n) for n in N])


def remap(obj, fn):
    """нелинейная деформация: fn(N×3) → N×3 для вершин; нормали поворачиваются по якобиану деформации"""
    me = obj.data
    P = coords(me); N = normals(me); lv = loop_verts(me)
    Q = fn(P.copy())
    e = 1e-4
    J = np.stack([(fn(P + np.eye(3)[i] * e) - fn(P - np.eye(3)[i] * e)) / (2 * e) for i in range(3)], axis=2)
    Ji = np.linalg.pinv(J)
    N2 = np.einsum('ij,ijk->ik', N, Ji[lv])
    set_coords(me, Q)
    set_normals(me, N2)


def xform(obj, M):
    """линейное преобразование сетки вместе со своими нормалями"""
    A = np.array(M.to_3x3()); t = np.array(M.translation)
    remap(obj, lambda P: P @ A.T + t)


def scale_all(sx=1.0, sy=1.0, sz=1.0):
    """масштаб всей вещи: сетки и начала узлов (поворотов у узлов нет)"""
    S = Matrix.Diagonal((sx, sy, sz, 1))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        o.location = S @ o.location
        if o.type == 'MESH':
            xform(o, S)
    bpy.context.view_layer.update()


def radial(body, axis, r0, k, names=None):
    """всё дальше r0 от оси стебля стянуть (k < 1) или раздвинуть; сам стебель не меняется. k = (kx, ky)"""
    a = np.array(axis, float)

    def fn(P):
        d = P[:, :2] - a
        r = np.linalg.norm(d, axis=1)
        f = np.where(r > r0, (r - r0) / np.maximum(r, 1e-9), 0.0)
        out = P.copy()
        out[:, :2] += d * (f[:, None] * (np.array(k) - 1.0))
        return out
    remap(body, fn)


def fit_radial(body, axis, r0, wx, wy):
    """довести ширину и глубину растения до wx × wy, не утончая стебель"""
    for _ in range(4):
        lo, hi = bounds([body])
        k = []
        for i, want in enumerate((wx, wy)):
            have = hi[i] - lo[i]
            k.append(max(0.3, min(2.5, (want - 2 * r0) / max(have - 2 * r0, 1e-3))))
        radial(body, axis, r0, k)


# --- ветки растений --------------------------------------------------------------------------------------------------
def welded(me):
    """(номер точки у каждой вершины, соседи точек)"""
    P = coords(me)
    _, inv = np.unique(np.round(P, 5), axis=0, return_inverse=True)
    inv = inv.ravel()
    adj = [set() for _ in range(inv.max() + 1)]
    for p in me.polygons:
        vs = list(p.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            adj[inv[a]].add(inv[b]); adj[inv[b]].add(inv[a])
    return inv, adj


def branch(body, seeds, core=None, balls=(), name='', within=None):
    """маска вершин ветки: от вершин у точек seeds по сетке, не заходя в стебель core = (x, y, r) и шары (точка, r);
    within(p) — дополнительная граница. Печатает габарит найденного."""
    me = body.data
    P = coords(me); inv, adj = welded(me)
    pos = np.zeros((len(adj), 3)); pos[inv] = P
    block = np.zeros(len(adj), bool)
    if core:
        block |= np.hypot(pos[:, 0] - core[0], pos[:, 1] - core[1]) <= core[2]
    for c, r in balls:
        block |= np.linalg.norm(pos - np.array(c), axis=1) <= r
    if within:
        block |= np.array([not within(p) for p in pos])
    seen = np.zeros(len(adj), bool)
    stack = []
    for s in seeds:
        d = np.linalg.norm(pos - np.array(s), axis=1)
        d[block] = 1e9
        stack.append(int(d.argmin()))
    for i in stack:
        seen[i] = True
    while stack:
        i = stack.pop()
        for j in adj[i]:
            if not seen[j] and not block[j]:
                seen[j] = True; stack.append(j)
    mask = seen[inv]
    Q = P[mask]
    print('BRANCH', name, len(Q), 'из', len(P), 'lo', np.round(Q.min(0), 3).tolist(), 'hi', np.round(Q.max(0), 3).tolist())
    return mask


def turn(body, mask, pivot, deg, r0, r1):
    """повернуть ветку вокруг вертикали через pivot = (x, y); у основания (ближе r0) не двигается, дальше r1 — целиком"""
    me = body.data
    P = coords(me); N = normals(me); lv = loop_verts(me)
    d = P[:, :2] - np.array(pivot)
    t = np.clip((np.linalg.norm(d, axis=1) - r0) / max(r1 - r0, 1e-6), 0, 1)
    ang = math.radians(deg) * (t * t * (3 - 2 * t)) * mask
    c, s = np.cos(ang), np.sin(ang)
    Q = P.copy()
    Q[:, 0] = pivot[0] + c * d[:, 0] - s * d[:, 1]
    Q[:, 1] = pivot[1] + s * d[:, 0] + c * d[:, 1]
    cl, sl = c[lv], s[lv]
    N2 = N.copy()
    N2[:, 0] = cl * N[:, 0] - sl * N[:, 1]
    N2[:, 1] = sl * N[:, 0] + cl * N[:, 1]
    set_coords(me, Q)
    set_normals(me, N2)


def piece(body, mask, M, name, parent, ratio=1.0, faces=None):
    """копия граней ветки (все вершины в mask) с преобразованием M, тот же материал и UV; ratio < 1 — проредить"""
    me = body.data
    N = normals(me)
    uvs = me.uv_layers.active.data
    ids = {}; verts, out, uv, nor = [], [], [], []
    for p in me.polygons:
        if (p.index not in faces) if faces is not None else not all(mask[v] for v in p.vertices):
            continue
        f = []
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            if vi not in ids:
                ids[vi] = len(verts); verts.append(me.vertices[vi].co.copy())
            f.append(ids[vi]); uv.append(uvs[li].uv.copy()); nor.append(N[li])
        out.append(f)
    m2 = bpy.data.meshes.new(name)
    m2.from_pydata(verts, [], out)
    lay = m2.uv_layers.new(name=me.uv_layers.active.name)
    for i, u in enumerate(uv):
        lay.data[i].uv = u
    for p in m2.polygons:
        p.use_smooth = True
    m2.materials.append(me.materials[0])
    set_normals(m2, np.array(nor))
    o = bpy.data.objects.new(name, m2)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    xform(o, M)
    if ratio < 1:
        mod = o.modifiers.new('d', 'DECIMATE'); mod.ratio = ratio
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier='d')
    print('PIECE', name, 'граней', len(o.data.polygons))
    return o


def around(pivot, deg, k=1.0, dz=0.0):
    """поворот вокруг вертикали через pivot (x, y, z) с масштабом k и сдвигом по высоте"""
    c = Vector(pivot)
    return Matrix.Translation(c + Vector((0, 0, dz))) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation(-c)


def join(target, others):
    bpy.ops.object.select_all(action='DESELECT')
    for o in others:
        o.select_set(True)
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()


def delete_faces(obj, pred, cap_holes=True):
    """убрать грани pred(центр, нормаль); дыры закрыть веером с UV края"""
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    gone = [f for f in bm.faces if pred(f.calc_center_median(), f.normal)]
    print('DELETE', obj.name, len(gone))
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if cap_holes:
        from split_kit import cap
        cap(bm, name=obj.name)
    bm.to_mesh(obj.data); bm.free()


# --- фактуры из концепта ---------------------------------------------------------------------------------------------
def concept_pixels(ident):
    im = bpy.data.images.load(f'{ART}/concept/tripo/{ident}/concept.png')
    w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    return a, w, h


def sample(ident, quad, size=(128, 128)):
    """кусок концепта по четырёхугольнику [TL, TR, BR, BL] в долях картинки (y вниз)"""
    a, w, h = concept_pixels(ident)
    q = np.array(quad, float) * [w, h]
    u = np.linspace(0, 1, size[0])[None, :, None]; v = np.linspace(0, 1, size[1])[:, None, None]
    top = q[0] + (q[1] - q[0]) * u
    bot = q[3] + (q[2] - q[3]) * u
    p = top + (bot - top) * v
    x = np.clip(p[..., 0].astype(int), 0, w - 1); y = np.clip(p[..., 1].astype(int), 0, h - 1)
    return a[y, x].copy()


def image_mat(name, rgba, rough=0.85, alpha=False):
    """материал с картинкой из массива (строка 0 — верх); alpha — полупрозрачный (BLEND)"""
    hh, ww = rgba.shape[:2]
    im = bpy.data.images.new(name, ww, hh, alpha=True)
    im.pixels = rgba[::-1].astype(np.float32).ravel()
    im.file_format = 'PNG'
    im.pack()
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if alpha:
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        m.surface_render_method = 'BLENDED'
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = 0.0
    m.use_backface_culling = False
    return m


def concept_mat(name, ident, quad, gain=1.0, mirror=True, size=(128, 128)):
    a = sample(ident, quad, size)
    a[..., :3] = np.clip(a[..., :3] * gain, 0, 1); a[..., 3] = 1
    if mirror:      # зеркальная плитка: швов при повторе нет
        a = np.concatenate([a, a[:, ::-1]], 1)
        a = np.concatenate([a, a[::-1]], 0)
    return image_mat(name, a)


# --- новые детали ----------------------------------------------------------------------------------------------------
class Builder:
    """меш из нескольких деталей; материалы по номеру; UV: проекция, density плиток на метр"""

    def __init__(self, mats, density=1.0):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.mats = mats; self.d = density

    def _uv(self, faces, mat, smooth=False, vertical_grain=False):
        for f in faces:
            f.material_index = mat; f.smooth = smooth
            f.normal_update()
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            i, j = [k for k in range(3) if k != ax]
            for l in f.loops:
                c = l.vert.co
                u, v = c[i], c[j]
                if vertical_grain:
                    u, v = v, u
                l[self.uv].uv = (u * self.d + 0.13 * ax, v * self.d + 0.07 * ax)

    def hexa(self, pts, mat=0, bevel=0.0, grain=False):
        """коробка по 8 углам: низ (4 по кругу против часовой), верх"""
        tmp = bmesh.new()
        v = [tmp.verts.new(p) for p in pts]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            tmp.faces.new([v[i] for i in q])
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        if bevel:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
        self._merge(tmp, mat, False, grain)

    def box(self, lo, hi, mat=0, bevel=0.0, grain=False):
        x0, y0, z0 = lo; x1, y1, z1 = hi
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                  mat, bevel, grain)

    def cyl(self, a, b, r, sides=10, mat=0, r1=None, cap_mat=None):
        a, b = Vector(a), Vector(b); d = b - a
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=sides, radius1=r, radius2=r if r1 is None else r1, depth=d.length,
                              matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        self._merge(tmp, mat, False, False, cap_mat=cap_mat, axis=d.normalized(), smooth_sides=True)

    def ball(self, c, r, mat=0, sub=1):
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=r, matrix=Matrix.Translation(c))
        self._merge(tmp, mat, True, False)

    def tube(self, path, r, sides=5, mat=0, caps=True):
        path = [Vector(p) for p in path]
        rings = []; prev = None; L = 0.0
        for i, p in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            if prev is None:
                side = t.orthogonal().normalized()
            else:
                side = (prev - t * prev.dot(t)).normalized()
            prev = side; up = t.cross(side)
            if i:
                L += (p - path[i - 1]).length
            rings.append(([self.bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * r)
                           for a in (2 * math.pi * k / sides for k in range(sides))], L))
        for (a, la), (b, lb) in zip(rings, rings[1:]):
            for k in range(sides):
                f = self.bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
                f.material_index = mat; f.smooth = True
                for l, u in zip(f.loops, ((k, la), (k + 1, la), (k + 1, lb), (k, lb))):
                    l[self.uv].uv = (u[0] / sides, u[1] * self.d)
        if caps:
            for ring, flip in ((rings[0][0], True), (rings[-1][0], False)):
                f = self.bm.faces.new(list(reversed(ring)) if flip else ring)
                f.material_index = mat
                for l in f.loops:
                    l[self.uv].uv = (l.vert.co.x * self.d, l.vert.co.y * self.d)

    def _merge(self, tmp, mat, smooth, grain, cap_mat=None, axis=None, smooth_sides=False):
        vm = {v: self.bm.verts.new(v.co) for v in tmp.verts}
        new = [self.bm.faces.new([vm[v] for v in f.verts]) for f in tmp.faces]
        tmp.free()
        self._uv(new, mat, smooth, grain)
        if axis is not None:
            for f in new:
                cap = abs(f.normal.dot(axis)) > 0.99
                f.smooth = smooth_sides and not cap
                if cap and cap_mat is not None:
                    f.material_index = cap_mat

    def object(self, name, parent, origin=(0, 0, 0)):
        o_ = Vector(origin)
        bmesh.ops.translate(self.bm, vec=-o_, verts=self.bm.verts)
        for e in self.bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(50):
                e.smooth = False
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        o.parent = parent
        bpy.context.view_layer.update()
        o.matrix_world = Matrix.Translation(o_)
        bpy.context.view_layer.update()
        print('BUILT', name, sum(len(p.vertices) - 2 for p in me.polygons))
        return o


def empty(name, parent, pos):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = parent
    bpy.context.view_layer.update()
    e.matrix_world = Matrix.Translation(Vector(pos))
    bpy.context.view_layer.update()
    print('POINT', name, [round(v, 3) for v in pos])
    return e
