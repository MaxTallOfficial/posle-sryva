"""Общие куски для ящиков хранения stash_box_1…3 (stash_box_*_fix.py): ящик собирается заново из простых тел,
фактуры — выпрямленные куски concept.png в атласе 1024; крышка — узел lid (ось по заднему верхнему ребру, в файле
открыта на −100°), держатель крышки — узел lid_chain / lid_stay; точки use и bubble.

Система координат (после finish.py, поворот −90): перед ящика смотрит в −Y, зад в +Y, низ z = 0, середина x = y = 0.
Крышка строится закрытой (лежит на кромке z = ZT … ZT + LT) и поворачивается вокруг оси (y = YD, z = ZT) по X:
нижняя (внутренняя) сторона закрытой крышки у открытой смотрит вперёд. Точка закрытой крышки → открытой: opened(p).
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b6_kit import concept, rect, crop, blur, Atlas, newbm, axis_of, tri_count, TRIPO
from fix_kit import cbox, cyl, tube
from split_kit import load, node, empty, check_open

OPEN = math.radians(-100)


def T(r):
    """tube/cyl → список граней"""
    if not isinstance(r, tuple): return r
    out = list(r[0])
    for c in (r[1] or []): out += c if isinstance(c, list) else [c]
    return out


def opened(p, YD, ZT, ang=OPEN):
    """точка закрытой крышки → та же точка у открытой"""
    H = Vector((0, YD, ZT)); return H + Matrix.Rotation(ang, 3, 'X') @ (Vector(p) - H)


def mute_rust(a, k=0.6):
    """рыжие пятна приглушить: насыщенные тёплые пиксели тянутся к своему серо-бурому"""
    g = a.mean(2, keepdims=True); warm = np.clip((a[..., :1] - a[..., 2:3]) * 4 - 0.25, 0, 1)
    tgt = g * np.array((1.04, 1.0, 0.95), np.float32)
    return np.clip(a + (tgt - a) * warm * k, 0, 1)


def stack(*rows):
    """полосы одной ширины одна под другой"""
    w = min(r.shape[1] for r in rows); return np.concatenate([r[:, :w] for r in rows], 0)


def proj_box(A, B, faces, fn):
    """грани коробки: fn(ось, центр) → (имя куска, функция точки → (s, t))"""
    for f in faces:
        f.normal_update(); nm, g = fn(axis_of(f), f.calc_center_median()); A.proj(B, [f], nm, g)


def plate(A, B, lo, hi, ch, name, fn=None):
    """плоская коробка с фаской; вся — в кусок name (по осям: большая грань целиком)"""
    lo, hi = Vector(lo), Vector(hi); F = cbox(B, lo, hi, ch); d = hi - lo
    def g(ax, c):
        a = ax[0]
        if a == 'z': return name, (lambda p: ((p.x - lo.x) / d.x, (hi.y - p.y) / d.y))
        if a == 'y': return name, (lambda p: ((p.x - lo.x) / d.x, (hi.z - p.z) / d.z))
        return name, (lambda p: ((p.y - lo.y) / d.y, (hi.z - p.z) / d.z))
    proj_box(A, B, F, fn or g); return F


def bolt(A, B, c, n, r=0.016, h=0.009, sides=8, cap='nail', side='iron'):
    """круглая шляпка на поверхности: центр c, наружу n (ось), радиус r, высота h; верх — кусок cap по кругу"""
    c, n = Vector(c), Vector(n).normalized()
    side_f, caps, L, rings = tube(B, [c - n * 0.002, c + n * h], r, sides, True, rfn=lambda i: (r, r * 0.78)[i])
    A.proj(B, side_f + [caps[0]], side, lambda p: (0.5, 0.5))
    a1 = n.orthogonal().normalized(); a2 = n.cross(a1)
    A.proj(B, [caps[1]], cap, lambda p: (0.5 + (p - c).dot(a1) / (2 * r), 0.5 - (p - c).dot(a2) / (2 * r)))


def ring(B, c, a, b, ra, rb, w, n=8, k=4):
    """замкнутое кольцо-эллипс (полуоси ra по a, rb по b) из трубки радиусом w: n сегментов, k граней по кругу"""
    c, a, b = Vector(c), Vector(a).normalized(), Vector(b).normalized(); m = a.cross(b); V = []
    for i in range(n):
        t = 2 * math.pi * i / n; q = c + a * ra * math.cos(t) + b * rb * math.sin(t)
        u = (a * (math.cos(t) / ra) + b * (math.sin(t) / rb)).normalized()          # нормаль эллипса в плоскости
        V.append([B.verts.new(q + (u * math.cos(2 * math.pi * j / k) + m * math.sin(2 * math.pi * j / k)) * w) for j in range(k)])
    F = [B.faces.new((V[i][j], V[(i + 1) % n][j], V[(i + 1) % n][(j + 1) % k], V[i][(j + 1) % k])) for i in range(n) for j in range(k)]
    bmesh.ops.recalc_face_normals(B, faces=F); return F


def chain(A, B, P0, P1, side_axis, link=0.085, wire=0.009, name='iron'):
    """натянутая цепь от P0 до P1: звенья-кольца, через одно повёрнуты на 90°"""
    P0, P1 = Vector(P0), Vector(P1); d = (P1 - P0); L = d.length; d.normalize()
    n = max(3, round(L / (link * 0.78))); s1 = Vector(side_axis).normalized()
    s1 = (s1 - d * s1.dot(d)).normalized(); s2 = d.cross(s1)
    for k in range(n):
        c = P0.lerp(P1, (k + 0.5) / n); side = s1 if k % 2 == 0 else s2
        A.proj(B, ring(B, c, d, side, link / 2, link * 0.24, wire), name, lambda p: (0.5, 0.5))
    return n


def eye(A, B, c, n, along, name='iron'):
    """ушко крепления цепи: пластинка и кольцо"""
    c, n, along = Vector(c), Vector(n).normalized(), Vector(along).normalized(); w = n.cross(along)
    lo = -along * 0.035 - w * 0.022; hi = along * 0.035 + w * 0.022
    q = [B.verts.new(c + p) for p in (lo, lo + along * 0.07, hi, hi - along * 0.07)]
    t = [B.verts.new(c + p + n * 0.006) for p in (lo, lo + along * 0.07, hi, hi - along * 0.07)]
    G = [B.faces.new(list(reversed(q))), B.faces.new(t)] + [B.faces.new((q[i], q[(i + 1) % 4], t[(i + 1) % 4], t[i])) for i in range(4)]
    bmesh.ops.recalc_face_normals(B, faces=G); A.proj(B, G, name, lambda p: (0.5, 0.5))
    A.proj(B, ring(B, c + n * 0.024, along, n, 0.018, 0.018, 0.006), name, lambda p: (0.5, 0.5))
    return c + n * 0.042


def finish(root, mat, parts, points, out, lid_angle=OPEN):
    """parts: {имя: (bm, начало)} в мире; крышка lid строится закрытой и поворачивается на lid_angle"""
    for o in list(bpy.data.objects):
        if o is not root: bpy.data.objects.remove(o)
    root.location = (0, 0, 0)
    for nm, (b, piv) in parts.items():
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
        bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
        check_open(nm, b); node(b, nm, [mat], root, Vector(piv))
    # в файле ящик закрыт (открывает игра), цепь и стойка под открытую крышку спрятаны — см. close_default.py
    for nm in ('lid_chain', 'lid_stay'):
        if nm in parts: bpy.data.objects[nm].scale = (0.001,) * 3
    for nm, p in points.items(): empty(nm, root, Vector(p))
    for m in bpy.data.materials: m.use_backface_culling = False
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    print('TRIS', {o.name: tri_count(o) for o in ms}, sum(tri_count(o) for o in ms))
    P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    print('BOX', [round(min(p[i] for p in P), 3) for i in range(3)], [round(max(p[i] for p in P), 3) for i in range(3)])
    for o in bpy.data.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
    print('EXPORTED', out)
