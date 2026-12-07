# Быстрый набор для построек убежища (поток 2): палитра материалов стиля D (фактуры lib/tiles × наш износ
# крупными пятнами), простые детали (брус, труба, бревно, доска, ящик), учёт узлов и пустышек через
# items_s2.Item, выгрузка через items_s2.export_group(keep_bottom=False).
#
# Оси постройки: фасад смотрит в −Y (юг, к игровой камере), начало координат — центр основания на земле,
# основание кратно клетке 1,5 м (lib/camera_iso.json, cell_m).
#
# Подключение в сборке:
#   from lib import build_kit as K
#   K.reset();  B = K.Building('sawmill_1', cells=(3, 2));  m = K.mats()
#   B.add('table', K.box((1.6, 0.9, 0.06), (0, 0, 0.9)), m['steel'], 'base')
#   B.empty('use', (0, -1.2, 0), K.FACE_N)
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, Euler
from . import toon, geo, look, look_s2, items_s2 as IT, shelter as SH
from .nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz
from .toon import toon_mat, worn

HERE = os.path.dirname(os.path.abspath(__file__))
ISO = json.load(open(os.path.join(HERE, 'camera_iso.json')))
CELL = ISO['cell_m']
rad = math.radians
# пустышка use: здесь стоит герой, его перёд — ось −Y пустышки (как у верстака); FACE_N — лицом на север,
# к постройке (герой стоит перед фасадом со стороны камеры)
FACE_N = (0.0, 0.0, 180.0)


def reset():
    look_s2.install()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    toon.get_toon()
    toon.set_space(None)
    IT.Item.ALL.clear()


def lin(c, k):
    c = hx(c) if isinstance(c, str) else c
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)


# ---------- палитра ----------
SPEC = {}
DIRT = '#6E634C'


def gen(base, tile, sat=0.3, width=0.6, k=1.0, **kw):
    d = dict(kind='gen', tile=tile, width=width, sat=sat, base=base, k=k, keep=(0.06, 0.06), cav=0.45,
             edge=0.25, bump=0.6, cav_d=0.01, edge_r=0.003)
    d.update(kw)
    return d


# имя: (фактура, базовый цвет, насыщенность фактуры, ширина фактуры, м; износ: под краской, выгоревший верх,
#       peel — облезлые пятна; доп. к spec)
PAL = {
    'plank':    ('wood_bleached',     '#C8B28A', 0.55, 0.9, dict(under='#A08A66', fade='#D8C8A6'), dict(along='X')),
    'plank_y':  ('wood_bleached',     '#C8B28A', 0.55, 0.9, dict(under='#A08A66', fade='#D8C8A6'), dict(along='Y')),
    'plank_v':  ('wood_bleached',     '#C2AC86', 0.55, 0.9, dict(under='#A08A66', fade='#D8C8A6'), dict(along='Z')),
    'old':      ('wood_pallet_grey',  '#8E867A', 0.45, 0.9, dict(under='#6E675D', fade='#A39C90'), dict(along='Z')),
    'old_h':    ('wood_pallet_grey',  '#8E867A', 0.45, 0.9, dict(under='#6E675D', fade='#A39C90'), dict(along='X')),
    'dark':     ('wood_dark_oily',    '#5E4A38', 0.6, 0.8, dict(under='#4A3A2C', fade='#6E5A46'), dict(along='Z')),
    'steel':    ('steel_dull',        '#4C5156', 0.2, 0.7, dict(under='#6E4A30', fade='#5A5F64',
                                                                   peel=dict(thr=0.62, scale=1.6, col='#7A4A2E')), {}),
    'steel_l':  ('steel_dull',        '#A7ABAD', 0.2, 0.7, dict(under='#8A8C8C', fade='#B8BBBC'), {}),
    'rust':     ('rust_iron',         '#7C4A2E', 0.8, 0.6, dict(under='#5E3622', fade='#8C5A3A'), {}),
    'enamel':   ('plastic_ivory',     '#E4E0D4', 0.2, 0.6, dict(under='#9A9488', fade='#EEEAE0',
                                                                   peel=dict(thr=0.66, scale=1.8, col='#7A4A2E')), {}),
    'yellow':   ('paint_khaki_chipped', '#E2AE22', 0.1, 0.6, dict(under='#5A5650', fade='#EBC048',
                                                                     peel=dict(thr=0.72, scale=0.9, col='#4C4A46')), {}),
    'blue':     ('paint_blue_chipped', '#2F6DB5', 0.5, 0.6, dict(under='#2A5A92', fade='#4A86C8'), {}),
    'teal':     ('paint_blue_chipped', '#2A9A90', 0.2, 0.6, dict(under='#4C5156', fade='#3EB0A4',
                                                                   peel=dict(thr=0.66, scale=1.8, col='#4C5156')), {}),
    'lime':     ('plaster_limewash',  '#DAD4C6', 0.4, 1.2, dict(under='#B0A898', fade='#E6E0D4'), {}),
    'brick':    ('brick_red',         '#985038', 0.8, 1.0, dict(under='#7A3E2C', fade='#A86048'), {}),
    'corr':     ('corrugated_faded',  '#B9BAB3', 0.3, 1.2, dict(under='#8A7A66', fade='#CACBC4',
                                                                   peel=dict(thr=0.64, scale=1.2, col='#8C5A3A')), {}),
    'tarp':     ('plastic_ivory',     '#C7BFA8', 0.0, 3.0, dict(under='#BDB59E', fade='#D6D0BE'), dict(bump=0.2)),
    'rubber':   ('rubber_black',      '#2C2C2C', 0.3, 0.5, dict(under='#3A3A3A', fade='#3C3C3C'), {}),
    'copper':   ('steel_dull',        '#B66A3A', 0.0, 0.5, dict(under='#4E8C78', fade='#C88050'), {}),
    'glass':    ('plastic_graphite',  '#1C2126', 0.2, 0.5, dict(under='#1C2126', fade='#2A3036'), {}),
    'graphite': ('plastic_graphite',  '#3A3F45', 0.3, 0.5, dict(under='#2C3034', fade='#4A5056'), {}),
    'stone':    ('stone_flint',       '#9C988E', 0.5, 0.8, dict(under='#7E7A72', fade='#AEAAA0'), {}),
    'block':    ('plaster_limewash',  '#A8A49A', 0.2, 0.8, dict(under='#8A867C', fade='#B8B4AA'), {}),
    'bark':     ('bark_deadwood',     '#6E5C48', 0.6, 0.6, dict(under='#5A4A3A', fade='#7E6C58'), dict(along='X')),
    'endgrain': ('wood_bleached',     '#D8C094', 0.6, 0.4, dict(under='#C0A880', fade='#E0CCA4'), {}),
    'cloth':    ('plastic_ivory',     '#D8CDB4', 0.0, 0.5, dict(under='#B8AC94', fade='#E4DCC8'), {}),
    'red':      ('paint_khaki_chipped', '#B83A2C', 0.1, 0.6, dict(under='#5A5650', fade='#C85040'), {}),
    'soot':     ('rust_iron',         '#33302C', 0.2, 0.6, dict(under='#2A2724', fade='#3C3834'), {}),
}


def mat(key, name=None, gloss=0.0, rim=0.0, extra=None, seed=None, emit=None, **over):
    """Материал палитры (имя — name или «B_<key>»). emit = (цвет, сила) — светится (горн, экран)."""
    tile, base, sat, width, w, sp = PAL[key]
    name = name or 'B_' + key
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    spec = gen(base, tile, sat=sat, width=width, **sp)
    if HQ.get('contrast') and 'contrast' not in spec:     # hq(): рисунок фактуры ярче
        spec['contrast'] = HQ['contrast']
    spec.update(over)
    SPEC[name] = spec
    look.set_model(SPEC)
    sd = seed if seed is not None else (hash(name) % 97) * 0.37
    peel = w.get('peel')
    if peel:
        peel = dict(peel)
        peel['col'] = hx(peel['col'])
    b = worn(hx(base), hx(w['under']), hx(w['fade']), hx(DIRT), 0.0, 0.45, seed=sd, nscale=0.9,
             fade_amt=0.6, dirt_amt=0.7, peel=peel, extra=extra)
    m = toon_mat(name, build=b, gloss=gloss, rim=rim)
    if emit:
        g = m.node_tree.nodes['TOON']
        g.inputs['Emit'].default_value = hx(emit[0]) if isinstance(emit[0], str) else emit[0]
        g.inputs['EmitStrength'].default_value = emit[1]
    return m


def mats(*keys):
    keys = keys or tuple(PAL)
    return {k: mat(k) for k in keys}


# ---------- детали (bmesh в осях постройки) ----------
def box(size, center=(0, 0, 0), r=0.0, rot=None):
    bm = IT.bm_cbox(size, r, (0, 0, 0)) if r > 0 else IT.bm_box(size)
    M = Matrix.Translation(center)
    if rot:
        M = M @ Euler([rad(a) for a in rot]).to_matrix().to_4x4()
    return IT.xf(bm, M)


def beam(p0, p1, w, h=None, up=(0, 0, 1), r=0.0, ext=0.0):
    """брус сечением w × h от p0 до p1 (ext — выпуск за концы)"""
    h = h or w
    M, L = SH.beam_frame(p0, p1, up)
    bm = IT.bm_cbox((L + 2 * ext, w, h), r) if r > 0 else IT.bm_box((L + 2 * ext, w, h))
    return IT.xf(bm, M)


def tube(pts, r, seg=8, cap=True, up=(0, 0, 1), mats=None):
    return IT.bm_sweep([Vector(p) for p in pts], r, seg=seg, cap0=cap, cap1=cap, up=up)


def cyl(p0, p1, r, seg=12, cap=True):
    return tube([p0, p1], r, seg, cap)


def log(p0, p1, r, seed=1, seg=8, wobble=0.08):
    """бревно: кора — материал 0, торцы — материал 1"""
    M, L = SH.beam_frame(p0, p1)
    bm = SH.bm_log(L, r, r * 0.92, seg=seg, rings=2, wobble=wobble, rnd=random.Random(seed))
    return IT.xf(bm, M)


def disc(c, r, t, axis='Y', seg=20):
    bm = geo.bm_cyl(r, t, seg, axis)
    geo.move(bm, Vector(c))
    return bm


def merge(*b):
    return IT.merge(*b)


def corrugated(W, L, M, period=0.19, height=0.03):
    """профлист W × L (волны поперёк X), уложен матрицей M (лист в плоскости XY от y = 0 до L)"""
    return IT.xf(SH.bm_corrugated(W, L, period, height, ny=2, lip=0.0), M)


def board_stack(n_rows, n_cols, L, w, t, c, along='X', gap=0.01, seed=0):
    """штабель досок: n_rows слоёв по n_cols досок, центр низа — c"""
    rnd = random.Random(seed)
    out = []
    W = n_cols * w + (n_cols - 1) * gap
    for i in range(n_rows):
        for j in range(n_cols):
            o = -W / 2 + w / 2 + j * (w + gap)
            dx = rnd.uniform(-0.04, 0.04)
            z = c[2] + t / 2 + i * t
            if along == 'X':
                out.append(box((L, w, t), (c[0] + dx, c[1] + o, z)))
            else:
                out.append(box((w, L, t), (c[0] + o, c[1] + dx, z)))
    return IT.merge(*out)


def log_pile(rows, L, r, c, seed=0):
    """пирамида брёвен вдоль X: rows = (4, 3, 2) — сколько в каждом ряду снизу вверх"""
    rnd = random.Random(seed)
    out = []
    for i, n in enumerate(rows):
        W = n * 2 * r
        for j in range(n):
            y = c[1] - W / 2 + r + j * 2 * r
            z = c[2] + r + i * r * 1.72
            dx = rnd.uniform(-0.06, 0.06)
            out.append(log((c[0] - L / 2 + dx, y, z), (c[0] + L / 2 + dx, y, z), r * rnd.uniform(0.9, 1.05),
                           seed=seed * 31 + i * 7 + j))
    return IT.merge(*out)


# ---------- правила качества 2026-12-06 (включаются вызовом hq(); без него всё как раньше) ----------
HQ = {}
ROUND_MIN = 64          # круглое — не меньше 64 сегментов
ROUND_TINY_R = 0.005    # тоньше 1 см в диаметре (болты, проволока) — 16


def round_seg(r, seg=None):
    """число сегментов круглого по правилу качества: 64, у мелочи тоньше 1 см — 16; сег ≤ 6 (шестигранник,
    квадрат) не трогаем"""
    if seg is not None and seg <= 6:
        return seg
    for rmax, n in HQ.get('small_tiers', ()):      # мелочь, которой много (заклёпки, гильзы, болты): см. kit_p2.install_hq
        if abs(r) < rmax:
            return n
    return ROUND_MIN if abs(r) >= ROUND_TINY_R else 16


def _log_hq(p0, p1, r, seed=1, seg=None, wobble=0.08):
    """бревно 64 сегмента с плавной неровностью сечения (гармоники, а не шум по вершинам): кора — материал 0,
    торцы — материал 1; торцы — кольцо + центр (годичные кольца читаются в текстуре)"""
    seg = round_seg(r, seg)
    rnd = random.Random(seed)
    M, L = SH.beam_frame(p0, p1)
    bm = bmesh.new()
    geo.layers(bm)
    harm = [(rnd.uniform(0, 6.283), rnd.uniform(0.3, 1.0) * wobble * 0.5 / k) for k in (2, 3, 5)]
    taper = rnd.uniform(0.9, 1.0)
    rings = []
    for i in range(2):                 # одна полоса: вдоль бревна неровность не видна, сечение — 64
        t = float(i)
        x = -L / 2 + L * t
        rr0 = r * (1.0 + (taper - 1.0) * t)
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            w = 1.0 + sum(amp * math.sin(n * a + ph) for (ph, amp), n in zip(harm, (2, 3, 5)))
            ring.append(bm.verts.new((x, rr0 * w * math.cos(a), rr0 * w * math.sin(a))))
        rings.append(ring)
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a_[k], a_[j], b_[j], b_[k]))
    for end, ring in ((0, rings[0]), (1, rings[-1])):
        sgn = -1 if end == 0 else 1
        c = bm.verts.new((ring[0].co.x + sgn * 0.004, 0, 0))
        for k in range(seg):
            f = bm.faces.new((ring[k], ring[(k + 1) % seg], c) if end else (ring[(k + 1) % seg], ring[k], c))
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return IT.xf(bm, M)


def cbox(size, r, seg=2):
    """коробка с фаской r в seg сегментов на всех рёбрах (~92 треугольника при seg = 2); фаска помечена 'edge'"""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    r = min(r, min(size) * 0.49)
    res = bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=seg, affect='EDGES',
                          profile=0.5, clamp_overlap=True)
    for f in res['faces']:
        f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def hq(contrast=1.8, bevel_seg=2):
    """Правила качества (решение пользователя 2026-12-06) для текущего запуска сборки:
    круглое — 64 сегмента (тоньше 1 см — 16) в cyl/tube/disc/log и geo.bm_lathe/bm_cyl/bm_torus; фаски box — 2
    сегмента; гладкое затенение с жёсткими рёбрами > 30° в Building.add; рисунок фактур ярче (contrast).
    Действует только в этом процессе Blender: модули lib перезагружаются каждым скриптом."""
    g = globals()
    if HQ.get('on'):
        return
    _cyl, _tube, _disc = g['cyl'], g['tube'], g['disc']
    # raw_* — без подъёма сегментов, для мелочи (шайбы, гильзы, звенья); bevel_seg — можно временно понизить
    # для массы мелких коробок (блоки кладки), см. kit_p1.block_wall
    _lathe, _gcyl, _torus = geo.bm_lathe, geo.bm_cyl, geo.bm_torus

    def raw_disc(c, r, t, axis='Y', seg=16):
        bm = _lathe([(r, -t / 2), (r, t / 2)], seg, axis)     # geo.bm_cyl зовёт подменённый bm_lathe — мимо него
        geo.move(bm, Vector(c))
        return bm
    HQ.update(on=True, contrast=contrast, raw_torus=_torus, raw_lathe=_lathe, raw_disc=raw_disc,
              raw_tube=_tube, bevel_seg=bevel_seg)

    def tube_(pts, r, seg=8, cap=True, up=(0, 0, 1), mats=None):
        return _tube(pts, r, round_seg(r), cap, up, mats)    # трубы, стержни — всегда круглые

    def cyl_(p0, p1, r, seg=12, cap=True):
        return _tube([p0, p1], r, round_seg(r), cap)

    def disc_(c, r, t, axis='Y', seg=20):
        return _disc(c, r, t, axis, round_seg(r))

    def box_(size, center=(0, 0, 0), r=0.0, rot=None):
        bm = cbox(size, r, HQ.get('bevel_seg', bevel_seg)) if r > 0 else IT.bm_box(size)
        M = Matrix.Translation(center)
        if rot:
            M = M @ Euler([rad(a) for a in rot]).to_matrix().to_4x4()
        return IT.xf(bm, M)

    def lathe_(profile, seg=24, axis='Z', mats=None, edges=None, cap0=True, cap1=True):
        return _lathe(profile, round_seg(max(abs(p[0]) for p in profile), seg), axis, mats, edges, cap0, cap1)

    def gcyl_(r, h, seg=16, axis='Z'):
        return _gcyl(r, h, round_seg(r, seg), axis)

    def torus_(R, r, seg=24, rseg=8, arc=360.0, flat=1.0, a0=0.0):
        seg = max(8, int(round(round_seg(R, seg) * arc / 360.0))) if seg > 6 else seg
        # сечение тонких дужек и ручек: 32 от 6 см, 16 от 4 см, тоньше — 8 (лесенки в кадре нет)
        rt = HQ.get('torus_rseg')                      # своя шкала сечения (kit_p2.install_hq)
        if rt and rseg > 4:
            rseg = next((n for rmax, n in rt if r < rmax), rt[-1][1])
        else:
            rseg = (32 if r >= 0.03 else 16 if r >= 0.02 else 8) if rseg > 4 else rseg
        return _torus(R, r, seg, rseg, arc, flat, a0)

    g['tube'], g['cyl'], g['disc'], g['log'], g['box'] = tube_, cyl_, disc_, _log_hq, box_
    geo.bm_lathe, geo.bm_cyl, geo.bm_torus = lathe_, gcyl_, torus_
    _add = Building.add

    def add_(self, nm, bm, mats_, nd='base', uvw=1.0, smooth=True, **props):
        if smooth:                                    # авто-сглаживание 30°: острые рёбра — жёсткие
            lim = math.radians(30)
            for e in bm.edges:
                if not e.is_manifold or e.calc_face_angle(0.0) > lim:
                    e.smooth = False
        return _add(self, nm, bm, mats_, nd, uvw=uvw, smooth=smooth, **props)
    Building.add = add_


# ---------- постройка ----------
class Building:
    def __init__(self, name, cells):
        self.name = name
        self.cells = cells
        self.size = (cells[0] * CELL, cells[1] * CELL)
        self.it = IT.Item(name)
        self.it.node('base')

    def node(self, nd, loc=(0, 0, 0), rot=(0, 0, 0), parent='base'):
        """loc — всегда в осях модели, и у вложенного узла тоже: переводится в оси родителя здесь
        (раньше клался как есть, и шарнир вложенного узла уезжал на координаты родителя)"""
        if parent and parent != 'base':
            bpy.context.view_layer.update()
            loc = tuple(self.it.nodes[parent].matrix_world.inverted() @ (self.it.root.matrix_world @ Vector(loc)))
        return self.it.node(nd, loc, tuple(rad(a) for a in rot), parent)

    def add(self, nm, bm, mats_, nd='base', uvw=1.0, smooth=False, **props):
        mats_ = mats_ if isinstance(mats_, (list, tuple)) else [mats_]
        return self.it.part(nm, bm, list(mats_), nd, uvw=uvw, smooth=smooth, wnormal=True, **props)

    def empty(self, nm, loc, rot=(0, 0, 0)):
        return self.it.empty(nm, loc, tuple(rad(a) for a in rot))

    def tris(self):
        n = 0
        for o in self.it.parts:
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
        return n

    def save(self, path, items=None):
        bpy.context.scene['items'] = items or [self.name]
        bpy.ops.wm.save_as_mainfile(filepath=path)
        print('SAVED', path, 'TRIS', self.tris())


def export(name, preview_dir, glow=None, size=1024, nsize=512, items=None):
    """items — несколько корней в одном .glb (модули стройки); по умолчанию один корень name"""
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    os.makedirs(preview_dir, exist_ok=True)
    items = items or list(bpy.context.scene.get('items', [name]))
    return IT.export_group(name, items, out, preview_dir, size=size, nsize=nsize, glow=glow, keep_bottom=False,
                           fast_pack=True, samples=(8, 24))


def export_hq(name, preview_dir, glow=None, items=None, size=2048, nsize=1024, shape='CONVEX'):
    """выгрузка по правилам качества 2026-12-06: атлас 2048, затем нормали и свечение ужимаются
    (shrink_maps.py). Упаковка островков — по выпуклым оболочкам
    (shape='CONVEX': плотнее прямоугольников export(), во много раз быстрее вогнутой на сотнях островков построек);
    затем ещё одна попытка CONVEX/SCALED, берётся лучшая."""
    from . import bake as BK_
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    os.makedirs(preview_dir, exist_ok=True)
    items = items or list(bpy.context.scene.get('items', [name]))
    _ua = BK_.unwrap_atlas

    def ua(copies, margin=0.004, angle=60, shape_=None, **kw):
        kw.pop('shape', None)
        return _ua(copies, margin=margin, angle=angle, shape=shape)
    BK_.unwrap_atlas = ua
    try:
        res = IT.export_group(name, items, out, preview_dir, size=size, nsize=nsize, glow=glow, keep_bottom=False,
                              fast_pack=True, samples=(8, 24))
    finally:
        BK_.unwrap_atlas = _ua
    if size >= 2048 and not name.startswith('veh_'):
        shrink(out)
    return res


def shrink(glb):
    """почти пустые карты построек (нормали, свечение) ужимаются после выгрузки: lib/shrink_maps.py, нужен обычный
    python3 с PIL — в Blender его нет"""
    import subprocess
    r = subprocess.run(['python3', os.path.join(HERE, 'shrink_maps.py'), glb], capture_output=True, text=True)
    print(r.stdout, end='')
    if r.returncode:
        print('SHRINK_FAILED', glb, r.stderr[-800:])
