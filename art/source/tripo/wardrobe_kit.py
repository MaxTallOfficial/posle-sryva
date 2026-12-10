"""Общее для wardrobe_1/2/3_fix.py: створки шкафчиков, полость за створкой, вешалки, точки.

Шкафчики у Tripo чуть повёрнуты вокруг Z, поэтому всё считается в «рамке шкафчика» Frame: x — вдоль лица слева
направо, y — вглубь (лицо y = 0, назад +), z — вверх. Створка-узел: начало на оси петли (кромка створки, лицо, низ),
поворот узла 0 = створка закрыта; приоткрытая на картинке створка хранится закрытой геометрией + поворот узла.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from split_kit import cut, take, cap, node, open_loops, flood


class Frame:
    def __init__(self, p0, ang_deg, tilt_deg=0.0):
        """ang — поворот лица вокруг Z (против часовой сверху), tilt — наклон лица назад вверху (вокруг X)"""
        self.P0 = Vector(p0)
        self.R = Matrix.Rotation(math.radians(ang_deg), 3, 'Z') @ Matrix.Rotation(math.radians(-tilt_deg), 3, 'X')
        self.Ri = self.R.transposed()
        self.ang = math.radians(ang_deg)

    def loc(self, p): return self.Ri @ (Vector(p) - self.P0)
    def wld(self, q): return self.R @ Vector(q) + self.P0
    def dir(self, q): return self.R @ Vector(q)


def extrude_back(B, ring, F, depth, uv):
    """от петли края ring — стенки по нормали рамки вглубь до y = depth (в рамке F) и плоская заглушка.
    Обход согласован с соседними гранями: заплата manifold, нормали наружу вместе с телом."""
    uvl = B.loops.layers.uv.active
    back = []
    for v in ring:
        q = F.loc(v.co); back.append(B.verts.new(F.wld((q.x, depth, q.z))))
    new = []; n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        try: new.append(B.faces.new((ring[j], ring[i], back[i], back[j])))
        except ValueError: pass
    try: new.append(B.faces.new(list(reversed(back))))
    except ValueError: pass
    tr = bmesh.ops.triangulate(B, faces=new, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
    out = set(f for f in new if f.is_valid) | set(tr)
    for f in out:
        for l in f.loops: l[uvl].uv = uv
    bmesh.ops.remove_doubles(B, verts=back, dist=1e-6)
    return out


def biggest_loop(B):
    ls = [r for r, ok in open_loops(B) if ok and len(r) >= 3]
    return max(ls, key=lambda r: sum((r[i].co - r[i - 1].co).length for i in range(len(r)))) if ls else None


def snap_ring(ring, F, x0, x1, z0, z1, tol=0.025):
    """вершины края проёма, не попавшие на плоскости реза (рез Tripo-сетки в углах уходит в сторону), — на ближайшую
    плоскость: стенки полости и торцы створки лежат точно в плоскостях x0, x1, z0, z1 и не цепляют друг друга на ходу"""
    n = 0
    for v in ring:
        q = F.loc(v.co); c = min(((abs(q.x - x0), 0, x0), (abs(q.x - x1), 0, x1), (abs(q.z - z0), 2, z0), (abs(q.z - z1), 2, z1)))
        if 1e-5 < c[0] < tol: q[c[1]] = c[2]; v.co = F.wld(q); n += 1
    print('SNAP ring', n, 'of', len(ring))


def door_closed(bm, F, x0, x1, z0, z1, src, door_uv_pt, dark_uv_pt, front=0.015, slab=0.08, depth=0.45, T=0.03, Tmax=0.06,
                purge=False):
    """закрытая створка: рез плоскостями x0, x1, z0, z1 (рамка F) в слое у лица, створка — грани прямоугольника перед
    y < front; в корпусе — проём со стенками полости до y = depth и тёмной задней стенкой; створке — толщина T.
    purge — всё, что Tripo оставил внутри проёма (вмятины лица, заплаты, полки и стенки, видные сквозь приоткрытую
    соседнюю створку), удаляется: в полости остаются только её стенки, створке ничто не мешает закрываться и ходить"""
    near = lambda c, m=0.06: (lambda q: q.y < slab and x0 - m < q.x < x1 + m and z0 - m < q.z < z1 + m)(F.loc(c))
    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
        cut(bm, F.wld(co), F.dir(no), near)
    ins = lambda c: (lambda q: x0 < q.x < x1 and z0 < q.z < z1 and q.y < front)(F.loc(c))
    D = take(bm, lambda c, f: ins(c))
    ring = biggest_loop(bm); snap_ring(ring, F, x0, x1, z0, z1)
    # 2026-12-11: лицо створки у Tripo не плоское (жалюзи, вмятины уходят за front) — толщина створки не меньше
    # глубины кромки проёма, иначе оборот створки выворачивается наизнанку и закрытая створка пересекает корпус
    ys = sorted(F.loc(v.co).y for v in ring); ry = ys[int(0.95 * (len(ys) - 1))]; T = min(max(T, ry + 0.006), Tmax)
    print('DOOR ring y', [round(ys[int(k * (len(ys) - 1))], 3) for k in (0, 0.25, 0.5, 0.75, 0.95, 1)])
    nf = extrude_back(bm, ring, F, depth, src.at(dark_uv_pt))
    cap(bm, name='body-rest')
    lay = bm.faces.layers.int.get('cavity') or bm.faces.layers.int.new('cavity')
    for f in nf:                                  # стенки полости помечены: purge их не трогает, а закрытая створка
        if f.is_valid: f[lay] = 1                 # касается их кромкой по той же плоскости — это не пересечение
    if purge: PURGES.append((F, x0, x1, z0, z1, depth))   # чистка — после всех резов и заплат: purge_openings(bm)
    ring = biggest_loop(D); snap_ring(ring, F, x0, x1, z0, z1)
    extrude_back(D, ring, F, T, src.at(door_uv_pt))
    cap(D, name='door-rest')
    print('DOOR closed', len(D.faces), 'faces', 'x', x0, x1, 'z', z0, z1, 'front', front, 'T', round(T, 3))
    return D


PURGES = []


def purge_openings(bm, m=0.006):
    """из проёмов door_closed(purge=True) удалить всё, кроме стенок полости: грани, у которых хоть одна вершина строго
    внутри проёма (рамка створки, от лица до задней стенки). Вызывать после последней cap(): дыры в оболочке Tripo
    внутри полости остаются открытыми (их не видно, а заплата поперёк проёма снова встала бы на пути створки)"""
    lay = bm.faces.layers.int.get('cavity')
    for F, x0, x1, z0, z1, depth in PURGES:
        inside = lambda q: x0 + m < q.x < x1 - m and z0 + m < q.z < z1 - m and -0.03 < q.y < depth - m
        junk = [f for f in bm.faces if not (lay and f[lay]) and (inside(F.loc(f.calc_center_median())) or any(inside(F.loc(v.co)) for v in f.verts))]
        bmesh.ops.delete(bm, geom=junk, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        print('PURGE', len(junk), 'faces inside the opening x', x0, x1)
    PURGES.clear()


def door_ajar(bm, F, hinge, free, z0, z1, src, side, thick=0.07, gap=0.012, fit=None, back=-0.004, edge=None):
    """приоткрытая створка: hinge, free — точки мира (x, y) на лице створки у оси петли и у свободной кромки;
    рез плоскостью поперёк створки в gap от оси и плоскостями z0, z1 в слое створки; возвращает (bm створки,
    ось петли (мир), угол открытия, ширина). Геометрия поворачивается в закрытое положение."""
    h = Vector((hinge[0], hinge[1], 0)); fr = Vector((free[0], free[1], 0))
    d = (fr - h); L = d.length; d.normalize(); t = Vector((-d.y, d.x, 0))
    al = lambda c: (Vector((c.x, c.y, 0)) - h).dot(d)
    ac = lambda c: (Vector((c.x, c.y, 0)) - h).dot(t)
    slab = lambda c, m=0.05: -0.06 < al(c) < L + 0.06 and abs(ac(c)) < thick and z0 - m < c.z < z1 + m
    cut(bm, h + d * gap, d, slab)
    for z in (z0, z1): cut(bm, (0, 0, z), (0, 0, 1), slab)
    D = take(bm, lambda c, f: gap < al(c) < L + 0.06 and abs(ac(c)) < thick and z0 < c.z < z1)
    cap(D, name='ajar-door'); cap(bm, name='ajar-body')
    closed = F.dir((-1, 0, 0) if side == 'r' else (1, 0, 0))
    ang = math.atan2(closed.x * d.y - closed.y * d.x, closed.dot(d))
    piv = Vector((h.x, h.y, z0))
    bmesh.ops.rotate(D, cent=piv, matrix=Matrix.Rotation(-ang, 3, 'Z'), verts=D.verts)
    if fit:                                       # ширина створки Tripo меньше проёма — растянуть поперёк оси петли
        k = fit / L; c = closed.normalized()
        for v in D.verts:
            r = v.co - piv; a_ = r.dot(c); v.co = v.co + c * (a_ * (k - 1))
        print('DOOR fit', round(L, 3), '->', fit); L = fit
    if edge is not None:                          # крайняя точка свободной кромки (с наплывом Tripo) — на x = edge рамки F
        c = closed.normalized(); amax = max((v.co - piv).dot(c) for v in D.verts); want = abs(F.loc(piv).x - edge); k = want / amax
        for v in D.verts:
            r = v.co - piv; a_ = r.dot(c); v.co = v.co + c * (a_ * (k - 1))
        print('DOOR edge', round(amax, 3), '->', round(want, 3)); L = L * k
    if back is not None:                          # створка Tripo толще рамы: оборот прижать к лицу рамы (закрытая не входит в раму)
        n = 0
        for v in D.verts:
            q = F.loc(v.co)
            if q.y > back: v.co = F.wld((q.x, back, q.z)); n += 1
        print('DOOR flat back verts', n)
    print('DOOR ajar', len(D.faces), 'faces, width', round(L, 3), 'angle', round(math.degrees(ang), 1))
    return D, piv, ang, L


def hangers(bm, box, zcut, name='hangers'):
    """вешалки с одеждой: рез z = zcut (под штангой) в box, всё ниже в box → отдельный bm"""
    x0, x1, y0, y1, z0 = box
    inb = lambda c: x0 < c.x < x1 and y0 < c.y < y1 and z0 < c.z
    cut(bm, (0, 0, zcut), (0, 0, 1), lambda c: inb(c) and abs(c.z - zcut) < 0.08)
    H = take(bm, lambda c, f: inb(c) and c.z < zcut)
    cap(H, name=name); cap(bm, name=name + '-rail')
    print('HANGERS', len(H.faces))
    return H


def bbox(B):
    xs = [v.co for v in B.verts]
    return Vector([min(p[i] for p in xs) for i in range(3)]), Vector([max(p[i] for p in xs) for i in range(3)])


def _bvh_body(body, skip_cavity=False):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    at = body.data.attributes.get('cavity'); P = body.data.polygons
    keep = [p.vertices[:] for p in P if not (skip_cavity and at and at.data[p.index].value)]
    return BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], keep)


def swing_hits(bb, door, sgn, off=Vector(), angles=range(10, 101, 10)):
    """пересечения створки с корпусом на углах angles при оси, сдвинутой на off (мир); створка сжата на 3 мм"""
    from mathutils.bvhtree import BVHTree
    cc = sum((v.co for v in door.data.vertices), Vector()) / len(door.data.vertices)
    V = [cc + Vector([(v.co - cc)[i] - math.copysign(min(0.003, abs((v.co - cc)[i])), (v.co - cc)[i]) for i in range(3)]) for v in door.data.vertices]
    V = [p - off for p in V]
    base = door.parent.matrix_world @ Matrix.Translation(door.location + off); hits = []
    for a in angles:
        M = base @ Matrix.Rotation(math.radians(sgn * a), 4, 'Z')
        t = BVHTree.FromPolygons([M @ p for p in V], [p.vertices[:] for p in door.data.polygons])
        n = len(bb.overlap(t))
        if n: hits.append((a, n))
    return hits


def swing_check(body, door, sgn):
    h = swing_hits(_bvh_body(body), door, sgn); print('SWING', door.name, h or 'без пересечений'); return h


def _dbg(bb, body, door):
    from mathutils.bvhtree import BVHTree
    M = door.matrix_world; dv = [M @ v.co for v in door.data.vertices]
    t = BVHTree.FromPolygons(dv, [p.vertices[:] for p in door.data.polygons]); pr = bb.overlap(t)
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    cb = [sum((bv[k] for k in body.data.polygons[a].vertices), Vector()) / len(body.data.polygons[a].vertices) for a, b in pr]
    cd = [sum((dv[k] for k in door.data.polygons[b].vertices), Vector()) / len(door.data.polygons[b].vertices) for a, b in pr]
    for nm, C in (('body', cb), ('door', cd)):
        print('DBG', nm, len(C), [round(min(c[i] for c in C), 3) for i in range(3)], [round(max(c[i] for c in C), 3) for i in range(3)])


def _hits_faces(body, door, sgn, angles, skip_cavity=False, m=0.003):
    """номера граней корпуса, которые створка задевает на углах angles (створка сжата на m)"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    at = body.data.attributes.get('cavity'); P = body.data.polygons
    idx = [p.index for p in P if not (skip_cavity and at and at.data[p.index].value)]
    bb = BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], [P[i].vertices[:] for i in idx])
    cc = sum((v.co for v in door.data.vertices), Vector()) / len(door.data.vertices)
    V = [cc + Vector([(v.co - cc)[i] - math.copysign(min(m, abs((v.co - cc)[i])), (v.co - cc)[i]) for i in range(3)]) for v in door.data.vertices]
    base = door.parent.matrix_world @ Matrix.Translation(door.location); out = set()
    for a in angles:
        M = base @ Matrix.Rotation(math.radians(sgn * a), 4, 'Z')
        t = BVHTree.FromPolygons([M @ p for p in V], [p.vertices[:] for p in door.data.polygons])
        out |= {idx[i] for i, j in bb.overlap(t)}
    return out


def clear_swing(body, door, sgn, F, it=6, cap_move=0.04):
    """«срез лишней рамы» по граням, которые створка задевает на ходу 0…100°: что за лицом шкафчика (остатки Tripo в
    проёме, кромки полок) — удаляется; что перед лицом (петли, наплывы рамы у оси) и стенки полости — вершины
    выводятся из створки по её толщине (не дальше cap_move); мелкая грань, которую так не освободить, удаляется."""
    import bmesh as _bm
    mw = body.matrix_world; mi = mw.inverted(); at = body.data.attributes.get('cavity')
    base = door.parent.matrix_world @ Matrix.Translation(door.location); V = door.data.vertices
    ys = sorted(v.co.y for v in V); m = 0.003
    lo = Vector((min(v.co.x for v in V) + m, ys[int(0.02 * (len(ys) - 1))] + m, min(v.co.z for v in V) + m))
    hi = Vector((max(v.co.x for v in V) - m, ys[int(0.98 * (len(ys) - 1))] - m, max(v.co.z for v in V) - m))
    deleted = moved = 0
    for k in range(it):
        hit = _hits_faces(body, door, sgn, (0,), True) | _hits_faces(body, door, sgn, range(5, 101, 5))
        if not hit: break
        P = body.data.polygons; at = body.data.attributes.get('cavity'); junk = []; mv = set()
        for i in hit:
            c = F.loc(mw @ P[i].center); cav = at and at.data[i].value
            if c.y > 0.005 and not cav: junk.append(i)
            else: mv.update(P[i].vertices)
        for vi in mv:                                         # вершины — из створки по толщине на всех углах
            v = body.data.vertices[vi]; p0 = mw @ v.co
            for a in range(0, 101, 5):
                M = base @ Matrix.Rotation(math.radians(sgn * a), 4, 'Z'); q = M.inverted() @ (mw @ v.co)
                if lo.x < q.x < hi.x and lo.y < q.y < hi.y and lo.z < q.z < hi.z:
                    q.y = hi.y + 0.002 if a == 0 or (hi.y - q.y) < (q.y - lo.y) else lo.y - 0.002
                    p = M @ q
                    if (p - p0).length <= cap_move: v.co = mi @ p; moved += 1
        if k >= 1:                                            # что не вышло вершинами — мелкие грани удаляются
            junk += [i for i in hit if i not in junk and P[i].area < (0.003 if k == 1 else 0.012)]
        if junk:
            B = _bm.new(); B.from_mesh(body.data); B.faces.ensure_lookup_table()
            _bm.ops.delete(B, geom=[B.faces[i] for i in set(junk)], context='FACES')
            _bm.ops.delete(B, geom=[v for v in B.verts if not v.link_faces], context='VERTS')
            B.to_mesh(body.data); B.free(); deleted += len(set(junk))
        body.data.update()
    print('CLEAR', door.name, 'удалено граней', deleted, '| сдвигов вершин', moved)


def settle_door(body, door, sgn, F, out, pushes=(0, 0.005, 0.01), ds=(0, 0.005, 0.01, 0.015, 0.02, 0.03, 0.04)):
    """1) створку целиком чуть вперёд (до 1 см), пока закрытая не перестанет пересекать корпус; 2) ось петли — наружу
    (out = −1 левая кромка, +1 правая) и вперёд, как у настоящей петли, пока ход 10…100° не станет чистым (или
    минимальным); 3) что осталось на пути — clear_swing(); итог проверяется заново (0…100° через 5°)"""
    bb = _bvh_body(body); bb0 = _bvh_body(body, True); rot = door.rotation_euler.z; door.rotation_euler.z = 0
    bpy.context.view_layer.update(); base = door.location.copy(); push = None
    for p in pushes:
        door.location = base + F.dir((0, -p, 0)); bpy.context.view_layer.update()
        if not swing_hits(bb0, door, sgn, angles=(0,)): push = p; break
    if push is None:
        door.location = base; push = 0; print('SETTLE', door.name, 'закрытая касается корпуса — срежем')
    best, bs, bhits = None, None, None
    for d in ds:
        for dx, dy in ((d, 0.0), (d, -d), (0.0, -d), (d / 2, -d)):
            off = F.dir((out * dx, dy, 0)); h = swing_hits(bb, door, sgn, off)
            sc = (h[0][0] if h else 101, -sum(x[1] for x in h))       # дальше первый удар, меньше пересечений
            if bs is None or sc > bs: best, bs, bhits = off, sc, h
            if not h: break
        if bs[0] == 101: break
    door.data.transform(Matrix.Translation(-best)); door.location = door.location + best; bpy.context.view_layer.update()
    print('SETTLE', door.name, 'вперёд', push, 'ось', [round(x, 3) for x in best], 'чисто до', (bs[0] - 10) if bhits else 100, '° | удары', bhits)
    h0 = swing_hits(_bvh_body(body, True), door, sgn, angles=(0,)); hs = swing_hits(_bvh_body(body), door, sgn, angles=range(5, 101, 5))
    if h0 or hs:
        clear_swing(body, door, sgn, F)
        h0 = swing_hits(_bvh_body(body, True), door, sgn, angles=(0,)); hs = swing_hits(_bvh_body(body), door, sgn, angles=range(5, 101, 5))
    print('SWING', door.name, '0°:', h0 or 'чисто', '| 5…100°:', hs or 'чисто')
    door.rotation_euler.z = rot; bpy.context.view_layer.update()
    return push, best, sum(x[1] for x in h0 + hs)


def door_node(D, name, piv, mat, root, rot=0.0):
    o = node(D, name, [mat], root, piv); o.rotation_euler = (0, 0, rot)
    print('PIVOT', name, [round(x, 3) for x in piv], 'rot', round(math.degrees(rot), 1))
    return o


def mirror_point(door, F, side, W, H, T=0.035):
    """точка mirror — на внутренней стороне створки, по центру ширины, на 0,55 высоты (координаты узла створки)"""
    from fix_kit import point
    c = F.dir((-1, 0, 0) if side == 'r' else (1, 0, 0))
    off = c * (W / 2) + F.dir((0, 1, 0)) * T + Vector((0, 0, 0.55 * H))
    return point('mirror', door, off)


def ring_center(B, z, tol=1e-4):
    r = [v.co for v in B.verts if abs(v.co.z - z) < tol]
    return Vector(((min(p.x for p in r) + max(p.x for p in r)) / 2, (min(p.y for p in r) + max(p.y for p in r)) / 2, z))


def door_pair(bm, F, x0, xm, x1, z0, z1, src, door_uv_pt, dark_uv_pt, depth=0.4, T=0.03, front=0.015, purge=False):
    """две закрытые створки одного шкафчика: проём и полость общие, створки делятся плоскостью шва xm (рамка F)"""
    D = door_closed(bm, F, x0, x1, z0, z1, src, door_uv_pt, dark_uv_pt, depth=depth, T=T, front=front, purge=purge)
    cut(D, F.wld((xm, 0, 0)), F.dir((1, 0, 0)))
    D2 = take(D, lambda c, f: F.loc(c).x > xm)
    cap(D, name='pair-l'); cap(D2, name='pair-r')
    print('DOOR pair', len(D.faces), len(D2.faces))
    return D, D2


def decimate_to(o, n):
    """узел до ~n треугольников (Decimate), если он больше"""
    t = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if t <= n: return
    m = o.modifiers.new('trim', 'DECIMATE'); m.ratio = n / t
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
    print('DECIMATE', o.name, t, '->', sum(len(p.vertices) - 2 for p in o.data.polygons))


def scale_height(root, H, bubble=0.3):
    """высота по записи: всё по Z в k = H / высота (ширина и глубина как есть). Повороты узлов только вокруг Z, поэтому
    сжатие по Z запекается в сетки, а у узлов и точек умножается location.z; ход створок от этого не меняется"""
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    z0 = min((o.matrix_world @ v.co).z for o in ms for v in o.data.vertices)
    z1 = max((o.matrix_world @ v.co).z for o in ms for v in o.data.vertices)
    k = H / (z1 - z0); S = Matrix.Diagonal((1, 1, k, 1))
    for o in bpy.data.objects:
        if o is root: continue
        r = o.rotation_euler
        assert abs(r.x) < 1e-4 and abs(r.y) < 1e-4 and o.scale[:] == (1, 1, 1) or o.type == 'EMPTY', o.name
        if o.type == 'MESH': o.data.transform(S); o.data.update()
        o.location.z *= k
    b = bpy.data.objects.get('bubble')
    if b: b.location.z = H - z0 + bubble - root.matrix_world.translation.z
    bpy.context.view_layer.update()
    print('HEIGHT', round(z1 - z0, 3), '->', H, 'k', round(k, 4))
    return k


def trim_body(body, limit=15000, margin=150, extra=()):
    """бюджет faces.py: если всего треугольников больше limit — Body (и extra) упрощаются Decimate одной долей"""
    bpy.context.view_layer.update()
    trc = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    tot = sum(trc(o) for o in bpy.data.objects if o.type == 'MESH'); objs = [body] + list(extra); tb = sum(trc(o) for o in objs)
    if tot <= limit: print('TRIM не нужен', tot); return
    r = (tb - (tot - limit + margin)) / tb
    for o in objs:
        n0 = trc(o); m = o.modifiers.new('trim', 'DECIMATE'); m.ratio = r
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
        print('TRIM', o.name, n0, '->', trc(o), 'ratio', round(r, 3))
