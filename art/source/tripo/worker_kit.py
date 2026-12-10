"""Общие куски для работников пачки 4 (worker_*_fix.py): часть вырезается коробкой.

boxpart(bm, lo, hi, sides): режет сетку плоскостями граней коробки (только перечисленные стороны: 'x' — x = lo.x,
'X' — x = hi.x, так же y/Y, z/Z), только у граней рядом с коробкой; часть — грани с центром внутри коробки; дыры
с обеих сторон закрываются плоскими заплатами цвета соседней поверхности (split_kit.cap).
mirror_x(bm): отражение всей модели по X (руки на картинке перепутаны) с разворотом граней — нормали наружу.
bbox(bm): углы описанной коробки.
Подключение: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from worker_kit import *
"""
import bmesh
from mathutils import Vector
from split_kit import cut, take, cap, mirror


def bbox(bm):
    P = [v.co for v in bm.verts]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def inside(c, lo, hi, e=1e-5):
    return all(lo[i] - e <= c[i] <= hi[i] + e for i in range(3))


def boxpart(bm, lo, hi, sides, name='', m=0.04, keep=None, docap=True):
    """sides — строка из xXyYzZ; keep(c) — дополнительное условие на центр грани части"""
    lo, hi = Vector(lo), Vector(hi)
    near = lambda c: all(lo[i] - m <= c[i] <= hi[i] + m for i in range(3))
    for s in sides:
        a = 'xyz'.index(s.lower()); co = Vector((0, 0, 0)); no = Vector((0, 0, 0)); no[a] = 1
        co[a] = lo[a] if s.islower() else hi[a]
        cut(bm, co, no, near)
    part = take(bm, lambda c, f: inside(c, lo, hi) and (keep is None or keep(c)))
    print('PART', name, 'faces', len(part.faces))
    assert len(part.faces) > 0, f'пустая часть {name}'
    if docap: cap(part, name=name)
    return part


def mirror_x(bm):
    mirror(bm, (0, 0, 0), 0)


def report_open(bm, name=''):
    """координаты открытых рёбер (после cap) — чтобы найти незакрытые петли"""
    E = [e for e in bm.edges if len(e.link_faces) == 1]
    for e in E[:12]:
        c = (e.verts[0].co + e.verts[1].co) / 2
        print('OPENEDGE', name, [round(x, 3) for x in c])
    return len(E)


def wheel_axis(W):
    """центр колеса с осью X: x — середина, z — середина высоты, y — середина шины на высоте оси"""
    l, h = bbox(W); zc = (l.z + h.z) / 2
    mid = [v.co.y for v in W.verts if abs(v.co.z - zc) < 0.02]
    return Vector(((l.x + h.x) / 2, (min(mid) + max(mid)) / 2, zc))


def mx(p):
    """точка после отражения по X"""
    return Vector((-p[0], p[1], p[2]))


def _islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f in seen: continue
        st, F = [f], []; seen.add(f)
        while st:
            x = st.pop(); F.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        out.append(F)
    return out


def merge_into(dst, src):
    """грани src → dst, совпавшие вершины сшиваются"""
    import bpy
    keys = {tuple(round(c, 5) for c in v.co) for v in src.verts}
    me = bpy.data.meshes.new('_m'); src.to_mesh(me); dst.from_mesh(me); bpy.data.meshes.remove(me)
    vs = [v for v in dst.verts if tuple(round(c, 5) for c in v.co) in keys]
    bmesh.ops.remove_doubles(dst, verts=vs, dist=1e-5)


def strays(parts, n=12):
    """parts — {имя: bmesh} (до заплат). Островки меньше n граней уходят в ту часть, с которой у них общие вершины"""
    for nm, b in parts.items():
        b.faces.ensure_lookup_table()
        for F in [F for F in _islands(b) if len(F) < n]:
            ids = {f.index for f in F}; b.faces.index_update(); ids = {f.index for f in F}
            s = take(b, lambda c, f: f.index in ids)
            K = {tuple(round(c, 5) for c in v.co) for v in s.verts}
            to = next((m for m, o in parts.items() if o is not b and any(tuple(round(c, 5) for c in v.co) in K for v in o.verts)), None)
            print('STRAY', nm, len(F), '->', to)
            if to: merge_into(parts[to], s)
            else: merge_into(b, s)
            b.faces.ensure_lookup_table()


def new_wheel(part, segs=20, inset=0.004):
    """колесо заново вместо срезанного (шина сплавлена с вилкой): цилиндр-шина + ступица, ось X.
    Центр и радиус — по шине в part (ширина по Y в поясе у оси, низ — на земле z = 0), цвет — UV шины (нижняя точка) и боковины
    (точка у центра сбоку) с исходной текстуры. Возвращает (bmesh, центр)."""
    import math
    from mathutils import Matrix
    uv = part.loops.layers.uv.active
    l, h = bbox(part)
    Y = [v.co.y for v in part.verts if l.z + 0.06 < v.co.z < l.z + 0.12]       # пояс у оси: без обрывков вилки сверху
    r = (max(Y) - min(Y)) / 2; C = Vector(((l.x + h.x) / 2, (max(Y) + min(Y)) / 2, r))   # шина стоит на земле z = 0
    w = (h.x - l.x) - 2 * inset
    lo_loop = min((lp for f in part.faces for lp in f.loops), key=lambda lp: lp.vert.co.z)
    side = min((lp for f in part.faces for lp in f.loops), key=lambda lp: (lp.vert.co - Vector((l.x, C.y, C.z))).length)
    UVT, UVS = lo_loop[uv].uv.copy(), side[uv].uv.copy()
    W = part.copy(); bmesh.ops.delete(W, geom=list(W.verts), context='VERTS'); uvw = W.loops.layers.uv.active
    R = Matrix.Translation(C) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    for rad, d, u in ((r, w, None), (r * 0.38, w + 0.016, UVS)):
        g = bmesh.ops.create_cone(W, cap_ends=True, segments=segs, radius1=rad, radius2=rad, depth=d, matrix=R)
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f.smooth = abs(f.normal.x) < 0.9
            for lp in f.loops: lp[uvw].uv = u if u is not None else (UVS if abs(f.normal.x) > 0.9 else UVT)
    print('NEWWHEEL r', round(r, 3), 'w', round(w, 3), 'C', [round(c, 3) for c in C])
    return W, C
