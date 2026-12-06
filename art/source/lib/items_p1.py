# Общий набор для предметов P1 потока 2 (пакеты items_p1a … items_p1e): подготовка сцены, материалы стиля D
# (фактура lib/tiles × наши крупные пятна, lib/look_s2.py), частые формы (донца, банки, ремни), рисунки-наклейки.
# Учёт предметов, узлов, пустышек и выгрузка — lib/items_s2.py (Item, export_group), как у items_p0 и tools_t1.
#
# Подключение в build-скрипте пакета:
#   from lib import items_p1 as K;  K.setup();  M_X = K.M('Имя', K.gen('#hex', 'steel_dull'), build=K.worn(...))
#   …построить предметы через items_s2.Item…;  K.finish(HERE, 'items_p1a', ORDER)
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from . import toon, geo, look, look_s2, items_s2 as IT
from .nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz, vm
from .toon import toon_mat, worn as _worn

rad = math.radians
MUD = hx('#5E5843')
SPEC = {}


def setup():
    look_s2.install()
    SPEC.clear()
    IT.Item.ALL.clear()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    toon.get_toon()
    toon.set_space(None)


def gen(base, tile, sat=0.3, width=0.3, k=1.0, **kw):
    d = dict(kind='gen', tile=tile, width=width, sat=sat, base=base, k=k, keep=(0.06, 0.06), cav=0.45, edge=0.25,
             bump=0.5, cav_d=0.006, edge_r=0.0015)
    d.update(kw)
    return d


def wood(base, length=0.45, sat=0.5, tile='wood_bleached', **kw):
    """дерево вдоль оси (рукояти, ложа): цилиндрическая проекция фактуры"""
    d = dict(map='cyl', axis='Z', length=length, turns=1.0, k=1.0, cav=0.5, edge=0.2, bump=0.8)
    d.update(kw)
    return gen(base, tile, sat=sat, **d)


def M(name, spec=None, **kw):
    if spec is not None:
        SPEC[name] = spec
        look.set_model(SPEC)
    return toon_mat(name, **kw)


def worn(base, under=None, fade=None, zlow=-1, zhigh=-1, **kw):
    """короткая запись toon.worn: under / fade по умолчанию — от base"""
    b = hx(base) if isinstance(base, str) else base
    u = hx(under) if isinstance(under, str) else (under or tuple(min(1, x * 0.75) for x in b[:3]) + (1,))
    f = hx(fade) if isinstance(fade, str) else (fade or tuple(min(1, x * 1.08 + 0.02) for x in b[:3]) + (1,))
    kw.setdefault('dirt_amt', 0.0)
    return _worn(b, u, f, MUD, zlow, zhigh, **kw)


def flat(name, col):
    """материал одного цвета (тёмные каналы, внутренности, нитки)"""
    return M(name, dict(kind='own'), color=hx(col))


def own(name, build, **kw):
    return M(name, dict(kind='own'), build=build, **kw)


def rust_spots(nt, p, c, amt=1.0, scale=14.0, seed=0.0, col='#7A4326', thr=0.55):
    n = noise(nt, p, scale, 2.0, (seed, 3.0, 1.0))
    return mixc(nt, maprange(nt, n, thr, thr + 0.04, 0.0, amt), c, hx(col))


def spots(nt, p, c, col, amt=0.5, scale=10.0, seed=0.0, thr=0.58, soft=0.05):
    """крупные мягкие пятна цвета col (грязь, пот, подпалины)"""
    n = noise(nt, p, scale, 2.0, (seed, seed * 1.3 + 2.0, 1.0))
    return mixc(nt, maprange(nt, n, thr, thr + soft, 0.0, amt), c, hx(col))


def band(nt, coord, a, b, soft=0.002):
    """1 на отрезке a..b координаты coord (мягкие края)"""
    return fm(nt, 'MULTIPLY', maprange(nt, coord, a - soft, a + soft, 0.0, 1.0),
              maprange(nt, coord, b + soft, b - soft, 0.0, 1.0))


def radial(nt, p, axis='Z', c=(0, 0)):
    """радиус от оси (в координатах объекта)"""
    x, y, z = sepxyz(nt, p)
    a, b = {'Z': (x, y), 'X': (y, z), 'Y': (x, z)}[axis]
    a = fm(nt, 'SUBTRACT', a, c[0])
    b = fm(nt, 'SUBTRACT', b, c[1])
    return fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', a, a), fm(nt, 'MULTIPLY', b, b)))


def angle(nt, p, axis='Z', front='-Y'):
    """угол вокруг оси, 0 — к фронту (−Y по умолчанию)"""
    x, y, z = sepxyz(nt, p)
    if axis == 'Z':
        return fm(nt, 'ARCTAN2', x, fm(nt, 'MULTIPLY', y, -1.0))
    if axis == 'X':
        return fm(nt, 'ARCTAN2', z, fm(nt, 'MULTIPLY', y, -1.0))
    return fm(nt, 'ARCTAN2', x, fm(nt, 'MULTIPLY', z, -1.0))


def wrap_decal(nt, c, img, p, z0, h, ang_w, axis='Z', ang0=0.0, normal_axis=None):
    """наклейка, обёрнутая вокруг цилиндра вдоль axis: высота z0..z0+h, ширина по углу ang_w (рад), центр ang0"""
    x, y, z = sepxyz(nt, p)
    hh = {'Z': z, 'X': x, 'Y': y}[axis]
    ang = angle(nt, p, axis)
    u = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', ang, ang0), ang_w))
    v = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', hh, z0), h)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.interpolation = 'Linear'
    t.extension = 'CLIP'
    nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
    return mixc(nt, t.outputs['Alpha'], c, t.outputs['Color'])


def proj_decal(nt, c, img, p, origin, au, av, w, h, normal_axis=None, facing=0.3):
    return IT.decal(nt, c, img, p, origin, au, av, w, h, normal_axis=normal_axis, facing=facing)


# ---------- формы ----------
def disc(r, z, seg, up=True, dome=0.0, axis='Z', cx=0.0, cy=0.0):
    """круглая пластина (донце, крышка, стекло): кольцо + центр; нормаль по оси (+ при up)"""
    bm = bmesh.new()
    geo.layers(bm)

    def P(a, b, h):
        return Vector(geo._ax(axis, a + cx, b + cy, h))
    c = bm.verts.new(P(0, 0, z + (dome if up else -dome)))
    ring = [bm.verts.new(P(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
            for i in range(seg)]
    for i in range(seg):
        bm.faces.new((c, ring[i], ring[(i + 1) % seg]))
    ai = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    for f in bm.faces:
        f.normal_update()
        if (f.normal[ai] > 0) != up:
            f.normal_flip()
    return bm


def lathe(profile, seg=16, axis='Z', cap0=True, cap1=True, mats=None, at=(0, 0, 0)):
    bm = geo.bm_lathe(profile, seg=seg, axis=axis, cap0=cap0, cap1=cap1, mats=mats)
    if at != (0, 0, 0):
        IT.xf(bm, Matrix.Translation(at))
    return bm


def box(size, r=0.004, center=(0, 0, 0), rot=None):
    bm = IT.bm_cbox(size, min(r, min(size) * 0.45))
    if rot is not None:
        IT.xf(bm, rot)
    IT.xf(bm, Matrix.Translation(center))
    return bm


def tube(pts, r, ry=None, seg=8, up=(0, 0, 1), cap0=True, cap1=True, **kw):
    return IT.bm_sweep(pts, r, ry, seg=seg, up=up, cap0=cap0, cap1=cap1, **kw)


def ring(R, r, seg=16, rseg=4, at=(0, 0, 0), rot=None, flat=1.0):
    bm = geo.bm_torus(R, r, seg=seg, rseg=rseg, flat=flat)
    if rot is not None:
        IT.xf(bm, rot)
    IT.xf(bm, Matrix.Translation(at))
    return bm


def rot(ax, deg):
    return Matrix.Rotation(rad(deg), 4, ax)


def T(*v):
    return Matrix.Translation(v if len(v) == 3 else v[0])


def prism(poly, t, axis='X', off=0.0, mat_side=None):
    """плоская деталь толщиной 2t из контура poly [(a, b)] (вогнутый — можно): лицо и изнанка — n-угольники,
    бока помечены «кромкой». axis — нормаль лица ('X': точки (y, z))."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    ai = {'X': 0, 'Y': 1, 'Z': 2}[axis]

    def P(a, b, h):
        co = [0.0, 0.0, 0.0]
        rest = [i for i in range(3) if i != ai]
        co[rest[0]], co[rest[1]], co[ai] = a, b, h
        return Vector(co)
    top = [bm.verts.new(P(a, b, off + t)) for a, b in poly]
    bot = [bm.verts.new(P(a, b, off - t)) for a, b in poly]
    ft = bm.faces.new(top)
    fb = bm.faces.new(list(reversed(bot)))
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f[elay] = 1.0
        if mat_side is not None:
            f.material_index = mat_side
    bmesh.ops.triangulate(bm, faces=[ft, fb], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def slab(poly, t_edge, inset, t_mid, axis='X', off=0.0, edge_mat=None, side_mat=None):
    """IT.bm_slab со сдвигом по оси нормали; t_mid — число или функция (a, b)"""
    f = t_mid if callable(t_mid) else (lambda a, b: t_mid)
    bm = IT.bm_slab(poly, t_edge, inset, f, axis=axis, edge_mat=edge_mat, side_mat=side_mat)
    if off:
        v = [0.0, 0.0, 0.0]
        v[{'X': 0, 'Y': 1, 'Z': 2}[axis]] = off
        IT.xf(bm, Matrix.Translation(v))
    return bm


def shell_two_sided(bm, gap=0.0012, axis=2):
    """тонкий лист с изнанкой: дублировать грани со сдвигом и развернуть"""
    dup = bmesh.ops.duplicate(bm, geom=list(bm.faces) + list(bm.edges) + list(bm.verts))
    for g in dup['geom']:
        if isinstance(g, bmesh.types.BMVert):
            co = list(g.co)
            co[axis] -= gap
            g.co = Vector(co)
        if isinstance(g, bmesh.types.BMFace):
            g.normal_flip()
    return bm


# ---------- рисунки ----------
class Canvas(IT.Canvas):
    """IT.Canvas с честным прямоугольником: у IT.Canvas.rect при r = 0 внутренность закрашена на 50 % (расстояние
    без знака) — здесь внутренность всегда сплошная"""

    def rect(self, u0, v0, u1, v1, col, r=0.0):
        px = 1.0 / max(self.w, self.h)
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        hu, hv = (u1 - u0) / 2, (v1 - v0) / 2
        r = min(r, hu, hv)
        qu = np.abs(self.u - cu) - hu + r
        qv = np.abs(self.v - cv) - hv + r
        out = np.sqrt(np.maximum(qu, 0) ** 2 + np.maximum(qv, 0) ** 2)
        d = out + np.minimum(np.maximum(qu, qv), 0) - r
        self._put(np.clip(0.5 - d / px, 0, 1), col)


def canvas(w, h, bg=(0, 0, 0, 0)):
    return Canvas(w, h, bg)


def hexc(h, a=1.0):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def logo_ring(c, cu, cv, r, col, w=None):
    """логотип корпорации Опекуна: кольцо с дугой под ним (как на core_simple)"""
    w = w or r * 0.35
    c.circle(cu, cv, r, col, ring=w)
    c.line([(cu - r * 0.8, cv - r * 1.25), (cu, cv - r * 1.6), (cu + r * 0.8, cv - r * 1.25)], w, col)


def scribble(c, u0, v0, u1, rows, dv, col, w=0.01, seed=0):
    """строки «текста» штрихами (мельче 1 см — только текстурой)"""
    rnd = random.Random(seed)
    for k in range(rows):
        v = v0 - k * dv
        u = u0
        end = u1 if k < rows - 1 else u0 + (u1 - u0) * 0.5
        while u < end:
            ww = rnd.uniform(0.05, 0.15) * (u1 - u0)
            c.line([(u, v), (min(u + ww, end), v)], w, col)
            u += ww + rnd.uniform(0.02, 0.05) * (u1 - u0)


def wear_alpha(c, scale=5, seed=1, thr=0.68, amt=0.8):
    m = c.noise_mask(scale, seed, thr, 0.06)
    c.a[..., 3] *= 1 - m * amt


# ---------- конец сборки ----------
def finish(here, name, order):
    for it in IT.Item.ALL.values():
        faces = sum(len(o.data.polygons) for o in it.parts)
        tris = 0
        for o in it.parts:
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        print('ITEM', it.name, 'parts', len(it.parts), 'faces', faces, 'tris~', tris)
    bpy.context.scene['items'] = ','.join(order)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, name + '.blend'))
    print('SAVED BLEND', name)


def shift(it, d):
    """сдвинуть всё собранное у предмета на d (до создания grip_r): узлы верхнего уровня и пустышки; детали
    висят на узлах и едут вместе с ними"""
    d = Vector(d)
    for nd, pv in it.nodes.items():
        if not pv.get('node_parent'):
            pv.location = pv.location + d
    for nm, e in it.empties.items():
        e.location = e.location + d
    bpy.context.view_layer.update()


# ---------- наклейки отдельной геометрией (картинка как есть, без фактуры поверх) ----------
def image_mat(name, img, uv_fn, under='#888888', gloss=0.2, post=None):
    """материал-картинка: uv_fn(nt, p) → (u, v); где альфа картинки < 1 — цвет under; post(nt, p, c) → c"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        u, v = uv_fn(nt, p)
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = img
        t.interpolation = 'Linear'
        t.extension = 'EXTEND'
        nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
        c = mixc(nt, t.outputs['Alpha'], hx(under), t.outputs['Color'])
        if post:
            c = post(nt, p, c)
        return c
    return M(name, dict(kind='own'), build=build, gloss=gloss)


def uv_planar(origin, au, av, w, h):
    def fn(nt, p):
        d = vm(nt, 'SUBTRACT', p, tuple(origin))
        return (fm(nt, 'DIVIDE', vm(nt, 'DOT_PRODUCT', d, tuple(au)), w),
                fm(nt, 'DIVIDE', vm(nt, 'DOT_PRODUCT', d, tuple(av)), h))
    return fn


def uv_wrap(z0, h, ang_w, ang0=0.0, axis='Z'):
    def fn(nt, p):
        x, y, z = sepxyz(nt, p)
        hh = {'Z': z, 'X': x, 'Y': y}[axis]
        a = angle(nt, p, axis)
        return (fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', a, ang0), ang_w)),
                fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', hh, z0), h))
    return fn


def band_mesh(r, z0, z1, a0, a1, seg=10, ry=None, cx=0.0, cy=0.0):
    """полоса-этикетка на цилиндре радиуса r (по Z) от угла a0 до a1 (0 — к −Y)"""
    bm = bmesh.new()
    geo.layers(bm)
    ry = ry or r
    lo, hi = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        x, y = math.sin(a) * r + cx, -math.cos(a) * ry + cy
        lo.append(bm.verts.new((x, y, z0)))
        hi.append(bm.verts.new((x, y, z1)))
    for i in range(seg):
        bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.dot(Vector((c.x - cx, c.y - cy, 0))) < 0:
            f.normal_flip()
    return bm


def plate(w, h, t, center, normal='-Y', r=0.0):
    """тонкая пластина-наклейка w × h, лицом по normal"""
    sz = {'-Y': (w, t, h), 'Y': (w, t, h), 'Z': (w, h, t), '-Z': (w, h, t), 'X': (t, w, h), '-X': (t, w, h)}[normal]
    return box(sz, r or min(sz) * 0.4, center)


def icon_view(it, dv=(-0.55, -1.0, 0.85)):
    """пустышка icon_view: значок снимается спереди-слева сверху (иначе icon_render разворачивает вытянутые вещи
    по диагонали и может показать спину)"""
    dv = Vector(dv)
    it.empty('icon_view', tuple(dv.normalized() * 1.5), (-dv).to_track_quat('-Z', 'Y').to_euler())
