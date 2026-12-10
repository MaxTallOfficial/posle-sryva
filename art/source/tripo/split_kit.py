"""Разбор цельной сетки Tripo на подвижные узлы (courier_fix.py, guard_dog_fix.py, night_hunter_fix.py).

Сетка Tripo — одна замкнутая оболочка (вершины разбиты швами UV — сливаем). Часть отделяем так:
- cut(): плоский рез только в заданной области (рёбра режутся точно по плоскости, края ровные);
- take() / flood(): грани части — по условию на центр грани или заливкой от точки до рёбер реза;
- cap(): дыры с обеих сторон реза закрываем плоскими гранями; их UV — одна точка атласа, взятая с исходной
  поверхности у заданной точки (цвет заплатки = цвет соседней поверхности), чтобы не было «хромовых» заплат;
- node(): часть — отдельный объект со своим началом координат на оси шарнира, вложенный в родителя.
Подключение: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from split_kit import *
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def load(src, ident):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
    root = bpy.data.objects[ident]; body = bpy.data.objects['Body']
    bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return root, body, bm


class UVSource:
    """исходная поверхность: UV по ближайшей точке (барицентрически)"""
    def __init__(self, bm):
        self.bm = bm.copy(); bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])
        self.bm.faces.ensure_lookup_table(); self.tree = BVHTree.FromBMesh(self.bm)
        self.uv = self.bm.loops.layers.uv.active

    def at(self, p):
        from mathutils.geometry import barycentric_transform
        loc, n, i, d = self.tree.find_nearest(Vector(p))
        f = self.bm.faces[i]; a, b, c = [l.vert.co for l in f.loops]; ua, ub, uc = [l[self.uv].uv.to_3d() for l in f.loops]
        r = barycentric_transform(loc, a, b, c, ua, ub, uc)
        return (r.x, r.y)

    def color_at(self, p):
        """UV по ближайшей точке — для заплат одного цвета"""
        return self.at(p)


def region(bm, sel):
    faces = [f for f in bm.faces if sel(f.calc_center_median())]
    edges = {e for f in faces for e in f.edges}; verts = {v for e in edges for v in e.verts}
    return list(verts) + list(edges) + faces


def cut(bm, co, no, sel=lambda c: True):
    """рез плоскостью (co, no) только по граням, центр которых удовлетворяет sel"""
    geom = region(bm, sel)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=Vector(co), plane_no=Vector(no).normalized())


def take(bm, pred):
    """грани pred(центр, грань) → новый bmesh; из bm удаляются"""
    bm.faces.ensure_lookup_table(); bm.faces.index_update()
    keep = {f.index for f in bm.faces if pred(f.calc_center_median(), f)}
    D = bm.copy(); D.faces.ensure_lookup_table()
    bmesh.ops.delete(D, geom=[f for f in D.faces if f.index not in keep], context='FACES')
    bmesh.ops.delete(D, geom=[v for v in D.verts if not v.link_faces], context='VERTS')
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in keep], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    return D


def flood(bm, seed, barrier):
    """грани, связанные с гранью у точки seed, не переходя рёбра barrier(e) → множество индексов"""
    bm.faces.ensure_lookup_table(); bm.faces.index_update()
    s = min(bm.faces, key=lambda f: (f.calc_center_median() - Vector(seed)).length)
    seen = {s}; st = [s]
    while st:
        f = st.pop()
        for e in f.edges:
            if barrier(e): continue
            for g in e.link_faces:
                if g not in seen: seen.add(g); st.append(g)
    return {f.index for f in seen}


def on_plane(co, no, tol=2e-5):
    co, no = Vector(co), Vector(no).normalized()
    return lambda e: all(abs((v.co - co).dot(no)) < tol for v in e.verts)


def open_loops(bm):
    open_e = {e for e in bm.edges if len(e.link_faces) == 1}; out = []
    while open_e:
        e = open_e.pop(); f = e.link_faces[0]
        lp = [l for l in f.loops if l.edge == e][0]; start, cur = lp.vert, lp.link_loop_next.vert; ring = [start]; ok = True
        while cur is not start:
            ring.append(cur)
            nx = [x for x in cur.link_edges if x in open_e]
            if not nx: ok = False; break
            x = nx[0]; open_e.discard(x); cur = x.other_vert(cur)
        out.append((ring, ok))
    return out


def cap(bm, uvsrc=None, uv_point=None, name=''):
    """закрыть все петли открытых рёбер. UV заплаты: uv_point (точка мира → UV с исходной поверхности) или UV соседней
    грани у первой вершины петли. Печатает число петель и незамкнутых."""
    uvl = bm.loops.layers.uv.active; new = []; bad = 0; loops = open_loops(bm)
    for ring, ok in loops:
        if not ok or len(ring) < 3: bad += 1; continue
        # обход петли совпадает с обходом соседних граней → заплата в обратном порядке согласована с ними (нормаль наружу)
        try: f = bm.faces.new(list(reversed(ring)))
        except ValueError: bad += 1; continue
        f.normal_update()
        if uv_point is not None and uvsrc is not None: uv = uvsrc.at(uv_point)
        else:
            v0 = ring[0]; lp = [l for l in v0.link_loops if l.face is not f]
            uv = tuple(lp[0][uvl].uv) if lp else (0.5, 0.5)
        new.append((f, uv))
    out = []
    for f, uv in new:
        tr = bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
        for t in tr:
            for l in t.loops: l[uvl].uv = uv
        out += tr
    print('CAP', name, 'loops', len(loops), 'capped', len(new), 'bad', bad)
    return out


def mirror(bm, co, axis):
    """отражение bm плоскостью через co, перпендикулярной оси axis (0, 1, 2)"""
    s = [1, 1, 1]; s[axis] = -1; c = Vector(co)
    M = Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)) @ Matrix.Translation(-c)
    bm.transform(M); bmesh.ops.reverse_faces(bm, faces=bm.faces[:])


def rotate(bm, center, axis, ang):
    c = Vector(center); M = Matrix.Translation(c) @ Matrix.Rotation(ang, 4, Vector(axis).normalized()) @ Matrix.Translation(-c)
    bm.transform(M)


def node(bm, name, mats, parent, pivot):
    """bm в координатах мира → объект name с началом в pivot (мир), вложенный в parent (без поворотов)"""
    pivot = Vector(pivot); bmesh.ops.translate(bm, vec=-pivot, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = parent; bpy.context.view_layer.update()
    o.location = pivot - parent.matrix_world.translation
    return o


def empty(name, parent, pivot):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = parent
    bpy.context.view_layer.update(); e.location = Vector(pivot) - parent.matrix_world.translation
    return e


def set_body(body, bm):
    bm.transform(body.matrix_world.inverted()); bm.to_mesh(body.data); bm.free()


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def check_open(name, bm):
    n = sum(1 for e in bm.edges if len(e.link_faces) == 1); m = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    print('OPEN', name, 'open_edges', n, 'nonmanifold', m)
