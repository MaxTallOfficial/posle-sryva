# Валежник убежища — точка ручной добычи (Каталог 2.7, ТЗ 7.1): два варианта в одной модели.
#   deadwood_a — охапка сухих веток у корней дерева, 1,5 × 0,8 × 0,4 м;
#   deadwood_b — тонкий сухой ствол-жердь с обломанными сучьями, 2,5 × 0,4 × 0,3 м.
# Стадии: «лежит» (Body + Details) → «собран» (вместо них декаль трухи decal, гаснет за 30 с). Сбор — общий
# «сбор руками» (герой приседает у use), жердь в руки не берётся.
#
# Запуск (из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/deadwood/build_deadwood.py --python-exit-code 1 -- [кадры]
# Выгрузка — общий контейнер ресурсов двора (валежник, старый забор, поддоны): art/export/yard_sources.glb,
#   "$B" -b --factory-startup --python art/source/yard_sources/export_yard_sources.py --python-exit-code 1
# Кадры (по умолчанию все): closeup day8 day20 night20 sil dirs side rear stages points
# Куда рендерить: переменная YARD_RENDERS (по умолчанию временная папка сборщика), подпапка deadwood.
#
# Образец из нашего мира — сухой валежник в траве: серебристо-серая древесина без коры (кора отстаёт лохмотьями),
# на концах сучьев светлые свежие изломы, в щелях тёмная труха; листвы нет — с живым деревом не спутать.
# Запоминающаяся деталь — рыжий трутовик-полочка: три полки на жерди, две на толстой ветке охапки. Это и акцент.
# Тона: светлая серебристо-серая древесина / тёмная труха, щели и остатки коры / оранжевый трутовик.
# Оси: перёд — к камере (−Y, юг), право — +X (восток), верх — +Z. Корень каждого варианта — на земле в центре.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'faces', 'check_mower')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm, put, S
from lib.toon import toon_mat
from lib import look, look_s2
# стиль «фактуры» (направление D, 2026-12-06): серебристая древесина — фактура wood_bleached вдоль оси ветки
# (обесцвечена), кора-лохмотья — bark_deadwood; наши пятна коры, трещины, грязь и мох переносятся отношением к базе
look_s2.install()
_WD = dict(kind='gen', tile='wood_bleached', map='cyl', axis='X', length=0.42, turns=1.0, sat=0.25,
           base='#CDC9BF', target='#C8C4BA', k=1.0, cav=0.5, edge=0.25, bump=0.8)
look.set_model({
    'DryWood': _WD, 'PoleWood': dict(_WD, length=0.7, turns=1.5),
    'BarkOut': dict(kind='gen', tile='bark_deadwood', width=0.25, sat=0.6, base='#7E746A', k=0.6, cav=0.4),
    'FreshBreak': dict(kind='own'), 'RotEnd': dict(kind='own'), 'RotEndThin': dict(kind='own'),
    'Fungus': dict(kind='own'), 'BarkIn': dict(kind='own'),
})
GRAIN = 0.3 if look.ON else 1.0      # своё мелкое волокно тише: рисунок даёт фактура

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FRAMES = [a for a in args if '=' not in a]
MODEL = 'deadwood'
OUT = os.path.join(os.environ.get('YARD_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/props_yard'),
                   MODEL)
os.makedirs(OUT, exist_ok=True)
rad = math.radians

sc = P.setup_scene((1920, 1080), 32)
SPACE = geo.empty('pv.space', size=0.1)      # узоры износа — в координатах сцены (корни вариантов без поворота)
toon.set_space(SPACE)

# ---------- материалы ----------
M = toon_mat
DIRT = hx('#6B624F')
WOOD = (hx('#CDC9BF'), hx('#928D82'), hx('#E0DDD5'))       # серебристо-серая сухая древесина: основа, тёмное, выгорело
BARK, BARK_D, BARK_IN = hx('#7E746A'), hx('#615950'), hx('#B39A78')
MOSS = dict(dist=0.03, amt=0.55, brk=0.52, col=hx('#66733A'), col2=hx('#8A9448'), scale=5.0)


def bark_patches(seed=0.0, scale=9.0):
    """extra для SH.wood(): остатки коры крупными пятнами, вытянутыми вдоль волокон; сколько коры — свойство
    объекта 'bark' (0 — голая древесина, 1 — почти вся в коре). По краю пятна — тёмная кайма (отставшая кора)."""
    def ex(nt, po, pr, c):
        t = SH.obj_attr(nt, 'tone')
        bk = SH.obj_attr(nt, 'bark')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (4.1, 9.3, 2.2)))
        b = noise(nt, po2, scale, 2.0, (seed + 2.0, 5.0, 1.0), stretch=(0.22, 1.0, 1.0))
        nz = sepxyz(nt, world_normal(nt))[2]                # сверху кора слезает (солнце), снизу держится
        thr = fm(nt, 'ADD', fm(nt, 'SUBTRACT', 0.62, fm(nt, 'MULTIPLY', bk, 0.16)), fm(nt, 'MULTIPLY', nz, 0.10))
        m = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', b, thr), 0.012, clamp=True)
        rimm = fm(nt, 'MULTIPLY', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', b, fm(nt, 'SUBTRACT', thr, 0.035)), 0.035,
                                     clamp=True), fm(nt, 'SUBTRACT', 1.0, m))
        c = mixc(nt, fm(nt, 'MULTIPLY', rimm, 0.45), c, mixc(nt, 1.0, c, (0.62, 0.60, 0.57, 1), 'MULTIPLY'))
        fis = noise(nt, po2, 30.0, 2.0, (seed, 3.0, 0.0), stretch=(0.10, 1.0, 1.0))
        bc = mixc(nt, maprange(nt, fis, 0.42, 0.60, 0.0, 1.0), BARK, BARK_D)
        return mixc(nt, m, c, bc)
    return ex


def dry_wood(seed, gscale, bscale, crack=(6.0, 0.04, 0.42)):
    return SH.wood(WOOD[0], WOOD[1], WOOD[2], DIRT, 0.0, 0.07, grain=0.16 * GRAIN, gscale=gscale, seed=seed, tone=0.45,
                   tone_col=hx('#AFA99E'), fade_amt=0.5, dirt_amt=0.75,
                   cracks=dict(scale=crack[0], width=crack[1], region=crack[2], col=hx('#58514A'), amt=0.85),
                   moss=MOSS, extra=bark_patches(seed, bscale))


M_DRY = M('DryWood', build=dry_wood(1.0, 9.0, 7.0))        # ветки охапки и сучья


def pole_bark(nt, po, pr, c):
    """extra жерди: кора осталась одним пятном — снизу у комля (с земли её не видно солнцу, там она держится);
    верх жерди — светлая голая древесина. Край пятна рваный, вытянут вдоль волокон, с тёмной каймой."""
    x = sepxyz(nt, po)[0]                                # локальная X жерди — вдоль оси, комель в −1,2
    nz = sepxyz(nt, world_normal(nt))[2]
    b = noise(nt, po, 5.0, 2.0, (11.0, 3.0, 1.0), stretch=(0.25, 1.0, 1.0))
    e = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', b, 0.5), 0.9)
    along = maprange(nt, fm(nt, 'ADD', x, fm(nt, 'MULTIPLY', e, 0.35)), -0.35, -0.55, 0.0, 1.0)
    under = maprange(nt, fm(nt, 'ADD', nz, fm(nt, 'MULTIPLY', e, 0.5)), 0.30, 0.05, 0.0, 1.0)
    k = fm(nt, 'MULTIPLY', along, under)
    m = maprange(nt, k, 0.45, 0.55, 0.0, 1.0)
    rim = fm(nt, 'MULTIPLY', maprange(nt, k, 0.25, 0.45, 0.0, 1.0), fm(nt, 'SUBTRACT', 1.0, m))
    c = mixc(nt, fm(nt, 'MULTIPLY', rim, 0.45), c, mixc(nt, 1.0, c, (0.62, 0.60, 0.57, 1), 'MULTIPLY'))
    fis = noise(nt, po, 30.0, 2.0, (3.0, 3.0, 0.0), stretch=(0.10, 1.0, 1.0))
    bc = mixc(nt, maprange(nt, fis, 0.42, 0.60, 0.0, 1.0), BARK, BARK_D)
    return mixc(nt, m, c, bc)


# жердь: крупнее волокна и трещины; кора — только пятном снизу у комля
M_POLE = M('PoleWood', build=SH.wood(WOOD[0], WOOD[1], WOOD[2], DIRT, 0.0, 0.07, grain=0.16 * GRAIN, gscale=4.0, seed=3.0,
                                     tone=0.45, tone_col=hx('#AFA99E'), fade_amt=0.5, dirt_amt=0.75,
                                     cracks=dict(scale=4.0, width=0.07, region=0.30, col=hx('#58514A'), amt=0.85),
                                     moss=MOSS, extra=pole_bark))
M_BREAK = M('FreshBreak', build=SH.end_grain(hx('#EADFC6'), hx('#D8C8A6'), hx('#B8A27E'), DIRT, 0.0, 0.05,
                                             ring_step=0.009))


def rot_build(nt, g):
    """Торец у корня жерди: светлый скол с тёмной трухой в середине (сердцевина выгнила)."""
    po = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, po)
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
    c = mixc(nt, maprange(nt, noise(nt, po, 30.0, 1.0), 0.45, 0.6, 0.0, 1.0), hx('#E2D5B8'), hx('#CDBB97'))
    rot = maprange(nt, fm(nt, 'ADD', r, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 18.0, 1.0), 0.5), 0.03)),
                   0.022, 0.03, 1.0, 0.0)
    return mixc(nt, rot, c, hx('#6A5440'))


M_ROT = M('RotEnd', build=rot_build)


def rot_thin_build(nt, g):
    """Торец тонкой ветки охапки: сгнил — тёмная труха почти во весь торец, светлый тонкий ободок."""
    po = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, po)
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
    rr = fm(nt, 'DIVIDE', r, SH.obj_attr(nt, 'r_end'))
    rot = maprange(nt, fm(nt, 'ADD', rr, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 40.0, 1.0), 0.5), 0.25)),
                   0.62, 0.78, 1.0, 0.0)
    return mixc(nt, rot, hx('#BFAF92'), hx('#5E4A38'))


M_ROT_THIN = M('RotEndThin', build=rot_thin_build)


def fungus_build(nt, g):
    """Трутовик: рыжая полка с концентрическими зонами, светлая кромка, кремовый низ."""
    po = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, po)
    R = SH.obj_attr(nt, 'R')
    D = SH.obj_attr(nt, 'D')
    fx = fm(nt, 'DIVIDE', x, R)
    fy = fm(nt, 'DIVIDE', y, D)
    f = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fx, fx), fm(nt, 'MULTIPLY', fy, fy)))
    f = fm(nt, 'ADD', f, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 22.0, 1.0), 0.5), 0.08))
    c = mixc(nt, maprange(nt, f, 0.30, 0.42, 0.0, 1.0), hx('#8E4520'), hx('#D06A24'))
    c = mixc(nt, maprange(nt, f, 0.60, 0.66, 0.0, 1.0), c, hx('#B9561F'))
    c = mixc(nt, maprange(nt, f, 0.70, 0.76, 0.0, 1.0), c, hx('#E07E2C'))
    c = mixc(nt, maprange(nt, f, 0.86, 0.92, 0.0, 1.0), c, hx('#F2B25A'))
    nz = sepxyz(nt, texco(nt, None).outputs['Normal'])[2]
    return mixc(nt, maprange(nt, nz, -0.15, -0.45, 0.0, 1.0), c, hx('#E6D6AE'))


M_FUNGUS = M('Fungus', build=fungus_build, gloss=0.15)
M_TATTER_OUT = M('BarkOut', build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 40.0, 1.0), 0.45, 0.6, 0.0, 1.0), BARK, BARK_D))
M_TATTER_IN = M('BarkIn', color=BARK_IN)


# ---------- геометрия ----------
def crook(n, amp, rnd):
    """Кривизна ветки: случайное блуждание направления по n отрезкам, концы остаются на оси (смещения 0 на концах)."""
    out = [0.0]
    ang = rnd.uniform(-1, 1) * amp
    for i in range(n):
        ang += rnd.uniform(-1, 1) * amp
        out.append(out[-1] + math.tan(ang) / n)
    return [o - out[-1] * i / n for i, o in enumerate(out)]


def bm_branch(L, r0, r1, sides=6, rings=4, bend=(0.0, 0.0), wob=0.10, rnd=None, jag=(0.0, 0.0), twist=0.0,
              crooked=0.10, flare=0.0):
    """Ветка вдоль локальной X длиной L: радиус r0 → r1 (сужение к концу быстрее в последней трети), изгиб bend =
    (по Y, по Z) в середине плюс случайная кривизна crooked (рад на отрезок), неровное сечение; flare — утолщение
    у начала (комель). jag = (у начала, у конца) — длина щепы излома: рваный край с одной-двумя длинными
    щепками, середина излома чуть выступает; 0 — ровный срез. Торцы — материал 1 (светлый свежий излом)."""
    rnd = rnd or random.Random(1)
    bm = bmesh.new()
    geo.layers(bm)
    ph = [rnd.uniform(-0.3, 0.3) for _ in range(sides)]
    ky = crook(rings, crooked, rnd)
    kz = crook(rings, crooked * 0.7, rnd)
    rv = []
    for i in range(rings + 1):
        t = i / rings
        x = -L / 2 + L * t
        s = math.sin(math.pi * t)
        cy, cz = bend[0] * s + ky[i] * L, bend[1] * s + kz[i] * L
        r = r0 + (r1 - r0) * (t ** 1.3)
        r *= 1 + flare * max(0.0, 1 - t / 0.12) ** 2
        ring = []
        for k in range(sides):
            a = 2 * math.pi * (k + ph[k]) / sides + twist * t
            rr = r * (1 + wob * (rnd.random() - 0.5))
            ring.append(bm.verts.new((x, cy + rr * math.cos(a), cz + rr * math.sin(a))))
        rv.append(ring)
    for a_, b_ in zip(rv, rv[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((a_[k], a_[j], b_[j], b_[k]))
    for end, ring in ((0, rv[0]), (1, rv[-1])):
        sgn = -1 if end == 0 else 1
        jg = jag[end]
        cy = sum(v.co.y for v in ring) / sides
        cz = sum(v.co.z for v in ring) / sides
        if jg > 0:
            long_k = {rnd.randrange(sides), rnd.randrange(sides)}
            for k, v in enumerate(ring):                     # рваный край: щепа разной длины
                v.co.x += sgn * jg * (rnd.uniform(0.75, 1.0) if k in long_k else rnd.uniform(0.0, 0.35))
            cx = sum(v.co.x for v in ring) / sides + sgn * jg * 0.12
            c = bm.verts.new((cx, cy + rnd.uniform(-0.25, 0.25) * r0, cz + rnd.uniform(-0.25, 0.25) * r0))
            for k in range(sides):
                j = (k + 1) % sides
                f = bm.faces.new((ring[k], ring[j], c) if end == 1 else (ring[j], ring[k], c))
                f.material_index = 1
        else:
            f = bm.faces.new(ring if end == 1 else list(reversed(ring)))
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    centers = [(-L / 2 + L * i / rings, bend[0] * math.sin(math.pi * i / rings) + ky[i] * L,
                bend[1] * math.sin(math.pi * i / rings) + kz[i] * L) for i in range(rings + 1)]
    return bm, centers


def bm_bracket(R, D, h, segs=7):
    """Трутовик-полочка: полуэллипс R (вширь) × D (от ствола), выпуклый верх, светлая кромка-валик, плоский низ.
    Крепится к стволу у начала координат, растёт в +Y; задняя грань (к стволу) — 'cull'."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    prof = [(0.40, 0.90), (0.75, 0.62), (0.96, 0.26), (1.03, 0.0), (0.93, -0.17), (0.50, -0.22)]
    ct = bm.verts.new((0, 0, h))
    cb = bm.verts.new((0, 0, -0.2 * h))
    cols = []
    for k in range(segs + 1):
        a = math.pi * k / segs
        cols.append([bm.verts.new((R * f * math.cos(a), D * f * math.sin(a), h * z)) for f, z in prof])
    for k in range(segs):
        A, B = cols[k], cols[k + 1]
        bm.faces.new((ct, B[0], A[0]))
        for i in range(len(prof) - 1):
            bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
        bm.faces.new((A[-1], cb, B[-1]))
    f = bm.faces.new([ct] + cols[0] + [cb] + list(reversed(cols[-1])))
    f[clay] = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f[clay]:
            continue
        f[elay] = 0.0
    return bm


def bm_ribbon(pts, w0, w1, sides_dir, out_dir):
    """Лохмотья коры: лента по точкам pts шириной w0 → w1 поперёк sides_dir; две стороны: наружная кора
    (материал 0, смотрит в out_dir — от ствола) и светлая изнанка (материал 1). Строится в координатах варианта."""
    bm = bmesh.new()
    geo.layers(bm)
    n = len(pts)
    flip = sides_dir.cross(pts[1] - pts[0]).dot(out_dir) < 0
    rows = []
    for i, p in enumerate(pts):
        w = w0 + (w1 - w0) * i / (n - 1)
        rows.append((p - sides_dir * w / 2, p + sides_dir * w / 2))
    nrm = []                                             # нормаль ленты в каждой точке (наружу)
    for i in range(n):
        a_, b_ = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        nn = sides_dir.cross(b_ - a_).normalized()
        nrm.append(-nn if flip else nn)
    for back in (False, True):
        # изнанка отодвинута на 1,5 мм: две стороны не совпадают (нет мерцания, затенение не чернеет)
        vs = [(bm.verts.new(a - nrm[i] * 0.0015 * back), bm.verts.new(b - nrm[i] * 0.0015 * back))
              for i, (a, b) in enumerate(rows)]
        for i in range(n - 1):
            q = (vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0])
            f = bm.faces.new(tuple(reversed(q)) if back else q)
            f.material_index = (1 if back else 0) if not flip else (0 if back else 1)
    return bm


# ---------- узлы и детали ----------
VAR = {}


def new_variant(name):
    root = geo.empty('pv.' + name, size=0.3, props={'variant_root': name, 'model': MODEL})
    pv = {}
    for nd in ('Body', 'Details', 'decal'):
        pv[nd] = geo.empty('pv.%s.%s' % (name, nd), root, props={'export_node': nd, 'model': MODEL, 'variant': name})
    VAR[name] = dict(root=root, pv=pv, rnd=random.Random(len(name) * 7))
    return VAR[name]


def part(v, name, bm, mats, node, uvw=1.0, M=None, smooth=True, wnormal=True, **props):
    pr = {'node': node, 'uvw': uvw, 'model': MODEL, 'variant': v['root']['variant_root'], 'tone': v['rnd'].random()}
    pr.update(props)
    ob = geo.mk_obj(name, bm, mats, v['pv'][node], smooth=smooth, wnormal=wnormal, props=pr)
    if M is not None:
        bpy.context.view_layer.update()
        ob.matrix_basis = v['pv'][node].matrix_world.inverted() @ M
    return ob


class Branch:
    """Ветка между p0 и p1 (координаты варианта, корень в нуле на время сборки)."""

    def __init__(self, v, name, p0, p1, r0, r1, sides=6, rings=4, bend=(0.0, 0.0), jag=(0.05, 0.02), seed=1,
                 mats=None, node='Body', uvw=1.0, roll=0.0, crooked=0.10, flare=0.0, bark=0.35, **props):
        self.p0, self.p1, self.r0, self.r1 = Vector(p0), Vector(p1), r0, r1
        self.M, self.L = SH.beam_frame(p0, p1, roll=roll)
        bm, self.centers = bm_branch(self.L, r0, r1, sides, rings, bend, rnd=random.Random(seed), jag=jag,
                                     crooked=crooked, flare=flare)
        # sides / rings — топология сетки: по ним выгрузка ставит швы развёртки точно по индексам вершин
        self.ob = part(v, name, bm, mats or [M_DRY, M_BREAK], node, uvw=uvw, M=self.M, beam=1, bark=bark,
                       sides=sides, rings=rings, **props)

    def at(self, t):
        """Точка оси ветки (с учётом кривизны) и её радиус в доле длины t."""
        n = len(self.centers) - 1
        f = min(max(t, 0.0), 1.0) * n
        i = min(int(f), n - 1)
        a, b = Vector(self.centers[i]), Vector(self.centers[i + 1])
        return self.M @ a.lerp(b, f - i), self.r0 + (self.r1 - self.r0) * (t ** 1.3)

    def axis(self, t=None):
        if t is None:
            return (self.p1 - self.p0).normalized()
        a, _ = self.at(max(0.0, t - 0.08))
        b, _ = self.at(min(1.0, t + 0.08))
        return (b - a).normalized()

    def radial(self, az, t=0.5):
        """Направление от оси наружу: az 0 — вверх, 90 — к камере (−Y), −90 — назад."""
        x = self.axis(t)
        up = Vector((0, 0, 1))
        u = (up - x * up.dot(x)).normalized()
        fr = x.cross(u).normalized()                     # «вбок» относительно оси
        if fr.y > 0:
            fr = -fr                                     # к камере (−Y)
        return (u * math.cos(rad(az)) + fr * math.sin(rad(az))).normalized()


def twig(v, parent, name, t, length, r0, r1, az, ang, seed, node='Body', sides=5, rings=3, bend=(0.0, 0.0),
         jag=(0.0, 0.03), toward=1, bark=None, crooked=0.12):
    """Сук от ветки parent: из точки t под углом ang к оси (к её концу, toward=1), в сторону az."""
    c, r = parent.at(t)
    d = (parent.axis(t) * toward * math.cos(rad(ang)) + parent.radial(az, t) * math.sin(rad(ang))).normalized()
    p0 = c + d * (r * 0.3)
    p1 = p0 + d * length
    bk = parent.ob['bark'] if bark is None else bark
    return Branch(v, name, p0, p1, r0, r1, sides, rings, bend, jag, seed, node=node, bark=bk, crooked=crooked)


def fungus(v, parent, t, R, D, h, out_dir=None, yaw=0.0, dz=0.0, name='Fungus', segs=7):
    """Полка трутовика на ветке: горизонтальна (растёт по уровню), наружу — в сторону out_dir (по умолчанию к камере)."""
    c, r = parent.at(t)
    out = Vector(out_dir or (0, -1, 0))
    out.z = 0
    out.normalize()
    pos = c + out * r * 0.55 + Vector((0, 0, dz))
    ang = math.atan2(-out.x, out.y) + rad(yaw)           # локальная +Y → out
    Mw = Matrix.Translation(pos) @ Matrix.Rotation(ang, 4, 'Z')
    return part(v, name, bm_bracket(R, D, h, segs), M_FUNGUS, 'Details', uvw=2.2, M=Mw, R=R, D=D, keep_bottom=1)


def tatter(v, parent, t, az, length, w, curl=1.0, seed=0, node='Details'):
    """Лохмотья коры: короткий прилипший край, дальше полоска отстаёт от ветки, закручивается и свисает
    светлой изнанкой наружу."""
    rnd = random.Random(seed)
    c, r = parent.at(t)
    x = parent.axis(t)
    rd = parent.radial(az, t)
    side = x.cross(rd).normalized()
    down = Vector((0, 0, -1))
    p0 = c + rd * (r * 1.02)
    pts = [p0, p0 + x * length * 0.18 + rd * 0.003]
    p = pts[-1]
    for fx, fr, fd in ((0.22, 0.30, 0.05), (0.18, 0.30, 0.30), (0.08, 0.10, 0.45), (0.0, -0.06, 0.35)):
        p = p + x * length * fx + rd * length * fr * curl + down * length * fd * curl
        pts.append(p + side * rnd.uniform(-0.008, 0.008))
    return part(v, 'Tatter', bm_ribbon(pts, w, w * 0.4, side, rd), [M_TATTER_OUT, M_TATTER_IN], node, uvw=0.8,
                smooth=False, wnormal=False, keep_bottom=1)


def strip(v, parent, t0, t1, az, w, lift=0.035, seed=0, node='Details'):
    """Лоскут коры вдоль ствола: прилип полосой от t0 до t1 по поверхности, последняя треть отстала от ствола и
    чуть отогнулась наружу и вниз — видна светлая изнанка. Не крюк, а лента по волокну."""
    rnd = random.Random(seed)
    pts = []
    n = 6
    for i in range(n + 1):
        f = i / n
        t = t0 + (t1 - t0) * f
        c, r = parent.at(t)
        rd = parent.radial(az + rnd.uniform(-4, 4), t)
        off = lift * max(0.0, (f - 0.6) / 0.4) ** 1.6
        pts.append(c + rd * (r * 1.03 + off) + Vector((0, 0, -off * 0.5)))
    x = parent.axis((t0 + t1) / 2)
    rd = parent.radial(az, (t0 + t1) / 2)
    side = x.cross(rd).normalized()
    return part(v, 'BarkStrip', bm_ribbon(pts, w, w * 0.55, side, rd), [M_TATTER_OUT, M_TATTER_IN], node, uvw=0.8,
                smooth=False, wnormal=False, keep_bottom=1)


# ======================================================================================================
# ---------- вариант а: охапка сухих веток у корней ----------
A = new_variant('deadwood_a')
# Охапка — плотный холмик веток, лежащих в основном вдоль X в 4 слоя (чем плотнее, тем меньше щелей, которые
# контур на 20 м заливает тёмным). Основа — толстая кривая ветка спереди с трутовиком (Body); остальные ветки и
# сучья тонкие — в Details: общий внешний контур без внутренних линий (иначе на 20 м охапка — тёмный клубок).
# У каждой ветки своя доля коры: одни голые серебристые, другие ещё в коре (снизу).
LIMB = Branch(A, 'Limb', (-0.73, -0.30, 0.060), (0.62, -0.25, 0.10), 0.052, 0.022, sides=8, rings=6,
              bend=(-0.04, 0.04), jag=(0.07, 0.03), seed=11, crooked=0.07, flare=0.15, bark=0.40)
LAY = [  # p0, p1, r0, r1, кора; слои снизу вверх: нижний — вдоль X, выше — крест-накрест, верх — холмиком
    ((-0.70, -0.14, 0.036), (0.68, -0.02, 0.032), 0.040, 0.016, 0.30),
    ((-0.72, 0.06, 0.036), (0.62, 0.18, 0.032), 0.039, 0.015, 0.10),
    ((-0.60, 0.27, 0.034), (0.68, 0.30, 0.030), 0.035, 0.014, 0.35),
    ((0.72, -0.30, 0.040), (-0.45, -0.20, 0.06), 0.036, 0.014, 0.15),
    ((-0.66, -0.26, 0.10), (0.62, 0.20, 0.12), 0.037, 0.015, 0.10),
    ((-0.62, 0.30, 0.12), (0.60, -0.16, 0.10), 0.035, 0.014, 0.35),
    ((0.72, 0.10, 0.07), (-0.52, -0.06, 0.16), 0.034, 0.013, 0.05),
    ((-0.60, 0.08, 0.20), (0.50, -0.20, 0.22), 0.033, 0.013, 0.20),
    ((0.66, -0.10, 0.14), (-0.44, 0.24, 0.25), 0.031, 0.012, 0.40),
    ((-0.40, -0.22, 0.18), (0.52, 0.22, 0.28), 0.031, 0.012, 0.10),
    ((-0.46, 0.14, 0.30), (0.60, -0.08, 0.22), 0.029, 0.011, 0.25),
    ((0.42, 0.24, 0.26), (-0.36, -0.14, 0.33), 0.027, 0.011, 0.15),
    ((-0.20, -0.30, 0.24), (0.30, 0.28, 0.35), 0.026, 0.010, 0.10),
]
BR = [LIMB]
for i, (p0, p1, r0, r1, bk) in enumerate(LAY):
    # прямые палки — 3 кольца (меньше треугольников, силуэт тот же); коры вдвое меньше — охапка светлее травы и без
    # контура; торцы: у большинства сгнили (тёмная труха), у каждой третьей — светлый свежий излом
    b_ = Branch(A, 'Branch', p0, p1, r0, r1, sides=5, rings=3, bend=(0.02, 0.03), jag=(0.05, 0.0),
                seed=20 + i, crooked=0.10, flare=0.10, bark=bk * 0.5, node='Details', mats=[M_DRY, M_BREAK, M_ROT_THIN],
                r_end=(r0 + r1) / 2)
    for p in b_.ob.data.polygons:
        if p.material_index == 1 and (i % 3 != 1 or p.center.x > 0):
            p.material_index = 2
    BR.append(b_)
# развилки: сучья торчат из охапки вверх и в стороны — «щетинистый» силуэт кучи веток
TW = [  # родитель, t, длина, r0, r1, az, угол к оси
    (BR[11], 0.60, 0.26, 0.016, 0.007, 10, 38), (BR[12], 0.45, 0.24, 0.015, 0.006, -20, 40),
    (BR[13], 0.70, 0.20, 0.014, 0.006, 20, 40),
    (BR[9], 0.62, 0.26, 0.015, 0.006, 30, 40), (BR[10], 0.55, 0.22, 0.014, 0.006, -10, 45),
    (BR[3], 0.75, 0.20, 0.014, 0.006, -60, 40),
]
TWO = []
for i, (par, t, L, r0, r1, az, ang) in enumerate(TW):
    TWO.append(twig(A, par, 'Twig', t, L, r0, r1, az, ang, seed=40 + i, node='Details', sides=4, rings=2))
# рогатки: у трёх верхних веток конец раздваивается — второй рог почти той же толщины, под острым углом; на 20 м
# это узнаваемая «вилка» сухой ветки над холмиком охапки
FORK = [  # родитель, t, длина, r0, r1, az, угол к оси
    (BR[8], 0.66, 0.30, 0.017, 0.008, 35, 30), (LIMB, 0.70, 0.30, 0.020, 0.009, 50, 28),
    (BR[4], 0.72, 0.26, 0.016, 0.007, 70, 30),
]
for i, (par, t, L, r0, r1, az, ang) in enumerate(FORK):
    twig(A, par, 'Fork', t, L, r0, r1, az, ang, seed=90 + i, node='Details', sides=5, rings=2, jag=(0.0, 0.0))
for i, (k, t, L, az) in enumerate(((0, 0.6, 0.12, 50), (2, 0.55, 0.11, -40))):
    twig(A, TWO[k], 'Twig2', t, L, 0.008, 0.004, az, 38, seed=80 + i, sides=4, rings=2, jag=(0.0, 0.0),
         node='Details')
fungus(A, LIMB, 0.30, 0.085, 0.068, 0.025, yaw=6, segs=6)
fungus(A, LIMB, 0.38, 0.058, 0.048, 0.020, yaw=-10, dz=0.032, segs=5)
tatter(A, LIMB, 0.58, 50, 0.17, 0.042, seed=1)
tatter(A, BR[5], 0.40, 70, 0.14, 0.034, seed=2)
tatter(A, BR[8], 0.30, 60, 0.13, 0.032, seed=3)
A['use'] = (Vector((1.02, -0.28, 0.0)), Vector((0.30, -0.05, 0.0)))     # точка героя, куда смотрит
A['size'] = (1.6, 0.9)

# ---------- вариант б: жердь с обломанными сучьями ----------
B = new_variant('deadwood_b')
# жердь толще в 1,4 раза (комель 0,20 м, вершина 0,106 м): на 20 м без контура — светлая палка, а не тёмная нитка
POLE = Branch(B, 'Pole', (-1.20, 0.03, 0.098), (1.20, -0.05, 0.056), 0.100, 0.053, sides=10, rings=9,
              bend=(-0.06, 0.02), jag=(0.09, 0.07), seed=7, mats=[M_POLE, M_BREAK, M_ROT], uvw=1.1, crooked=0.05,
              flare=0.12, bark=0.0)
# у корня жердь обломилась: торец с выгнившей сердцевиной (свой материал), зубцы щепы
for p in POLE.ob.data.polygons:
    if p.material_index == 1 and p.center.x < 0:
        p.material_index = 2
STUBS = [  # t, длина, r0, r1, az, угол к оси (к вершине жерди), jag
    (0.17, 0.20, 0.026, 0.016, 15, 55, 0.035), (0.33, 0.26, 0.025, 0.014, -55, 50, 0.03),
    (0.47, 0.15, 0.022, 0.015, 80, 60, 0.03), (0.60, 0.24, 0.021, 0.012, 8, 50, 0.03),
    (0.53, 0.07, 0.020, 0.017, -25, 70, 0.02), (0.86, 0.13, 0.017, 0.011, 35, 50, 0.025),
]
SB = []
for i, (t, L, r0, r1, az, ang, jg) in enumerate(STUBS):
    SB.append(twig(B, POLE, 'Stub', t, L, r0 * 1.2, r1 * 1.2, az, ang, seed=60 + i, jag=(0.0, jg), sides=6,
                   crooked=0.08, node='Details', bark=0.12))
LONG = twig(B, POLE, 'Branch', 0.71, 0.34, 0.026, 0.012, -88, 58, seed=70, jag=(0.0, 0.0), sides=6, rings=4,
            bend=(0.0, -0.02), node='Details', bark=0.12)
twig(B, LONG, 'Twig', 0.55, 0.16, 0.011, 0.005, 20, 40, seed=71, jag=(0.0, 0.0), node='Details')
fungus(B, POLE, 0.21, 0.115, 0.092, 0.032, yaw=4, dz=0.010)
fungus(B, POLE, 0.27, 0.080, 0.066, 0.026, yaw=-8, dz=0.048)
fungus(B, POLE, 0.155, 0.064, 0.052, 0.022, yaw=12, dz=-0.030)
# лоскуты коры — лентами вдоль ствола у края коры (низ комля), концы отстали и видны светлой изнанкой
for i, (t0, t1, az, w) in enumerate(((0.03, 0.15, 82, 0.060), (0.11, 0.24, 96, 0.052), (0.30, 0.40, 78, 0.048))):
    strip(B, POLE, t0, t1, az, w, lift=0.025, seed=10 + i)
B['use'] = (Vector((0.28, -0.62, 0.0)), Vector((0.28, 0.0, 0.0)))
B['size'] = (2.6, 0.65)


# ---------- декаль «собран»: труха, щепки, примятая трава ----------
def vnoise(h, w, cells, rnd):
    """Плавный шум (h, w) из случайной сетки cells × cells, бикубическое сглаживание."""
    gy, gx = cells
    g = np.array([[rnd.random() for _ in range(gx + 3)] for _ in range(gy + 3)], dtype=np.float32)
    ys = np.linspace(1, gy + 1, h, endpoint=False)
    xs = np.linspace(1, gx + 1, w, endpoint=False)
    yi, xi = ys.astype(int), xs.astype(int)
    ty, tx = ys - yi, xs - xi
    ty = ty * ty * (3 - 2 * ty)
    tx = tx * tx * (3 - 2 * tx)
    a = g[np.ix_(yi, xi)]
    b = g[np.ix_(yi, xi + 1)]
    c = g[np.ix_(yi + 1, xi)]
    d = g[np.ix_(yi + 1, xi + 1)]
    return (a * (1 - tx) + b * tx) * (1 - ty[:, None]) + (c * (1 - tx) + d * tx) * ty[:, None]


def srgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


def decal_region(h, w, size, seed, blobs, sticks):
    """Пятно «собран» (h, w) в пикселях на size = (ширина, глубина) м: бледная примятая трава там, где лежали
    ветки (мягкий овал без углов), несколько мягких бурых пятен трухи, отдельные крошки, светлые и тёмные щепки.
    Крупными пятнами, без ряби: мелкий шум только по краю пятен. blobs — (x, y, rx, ry) в метрах от центра."""
    rnd = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (xx + 0.5) / w * size[0] - size[0] / 2
    Y = size[1] / 2 - (yy + 0.5) / h * size[1]
    n1 = vnoise(h, w, (4, 8), rnd)
    n2 = vnoise(h, w, (12, 24), rnd)
    col = np.zeros((h, w, 3), np.float32)
    col[:] = srgb('#BDB27C')
    # примятая трава: овал во всю декаль, край рваный, альфа к краю гаснет плавно
    d = np.sqrt((X / (size[0] * 0.44)) ** 2 + (Y / (size[1] * 0.40)) ** 2) + (n2 - 0.5) * 0.30
    alpha = np.clip((1.0 - d) / 0.30, 0, 1) * (0.50 + 0.12 * n1)
    rot = np.zeros((h, w), np.float32)
    for cx, cy, rx, ry in blobs:                         # труха: мягкие бурые пятна
        dd = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2) + (n2 - 0.5) * 0.45
        rot = np.maximum(rot, np.clip((1.0 - dd) / 0.35, 0, 1))
    cc = srgb('#6F5B44') * (1 - (n1[..., None] - 0.5) * 0.25)
    col = col * (1 - rot[..., None]) + cc * rot[..., None]
    alpha = np.maximum(alpha, rot * 0.85)
    for k in range(int(22 * size[0] * size[1])):         # отдельные крошки трухи и коры
        cx, cy = rnd.uniform(-0.36, 0.36) * size[0], rnd.uniform(-0.30, 0.30) * size[1]
        r = rnd.uniform(0.007, 0.014)
        m = np.clip((r - np.hypot(X - cx, Y - cy)) / 0.003 + 0.5, 0, 1)
        c = srgb('#6A5642') if k % 3 else srgb('#9A8A72')
        col = col * (1 - m[..., None]) + c * m[..., None]
        alpha = np.maximum(alpha, m * 0.9)
    for k in range(sticks):                              # щепки и обломки сучьев: светлые и тёмные
        cx, cy = rnd.uniform(-0.40, 0.40) * size[0], rnd.uniform(-0.32, 0.32) * size[1]
        ang = rnd.uniform(0, math.pi)
        L = rnd.uniform(0.06, 0.14)
        wd = rnd.uniform(0.006, 0.010)
        dxv, dyv = math.cos(ang), math.sin(ang)
        along = (X - cx) * dxv + (Y - cy) * dyv
        across = -(X - cx) * dyv + (Y - cy) * dxv
        taper = np.clip(1 - np.abs(along) / (L / 2), 0, 1) ** 0.4
        m = np.clip(1 - np.abs(across) / (wd * taper + 1e-4), 0, 1) * (np.abs(along) < L / 2)
        c = srgb('#5A5046') if k % 3 == 0 else srgb('#D3CBB9')
        col = col * (1 - m[..., None]) + c * m[..., None]
        alpha = np.maximum(alpha, m * 0.9)
    return np.concatenate([col, alpha[..., None]], axis=2)


DEC_W, DEC_H = 512, 384
dec = np.zeros((DEC_H, DEC_W, 4), np.float32)
dec[0:256] = decal_region(256, 512, (1.6, 0.9), 3, ((-0.38, -0.10, 0.16, 0.10), (0.10, 0.12, 0.18, 0.11),
                                                   (0.42, -0.14, 0.12, 0.08)), 11)   # а: 1,6 × 0,9 м
dec[256:384] = decal_region(128, 512, (2.6, 0.65), 4, ((-0.80, 0.0, 0.22, 0.09), (-0.05, 0.03, 0.18, 0.08),
                                                       (0.72, -0.02, 0.16, 0.07)), 9)   # б: 2,6 × 0,65 м
DEC_IMG = bpy.data.images.new('deadwood_decal', DEC_W, DEC_H, alpha=True)
DEC_IMG.colorspace_settings.name = 'sRGB'
DEC_IMG.pixels.foreach_set(np.ascontiguousarray(dec[::-1]).ravel())
DEC_IMG.update()
DEC_IMG.pack()
DEC_REG = {'deadwood_a': (0, 256), 'deadwood_b': (256, 384)}     # строки картинки (сверху)


def decal_mat():
    m = bpy.data.materials.new('DecalPreview')
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = toon.get_toon()
    for k in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
        g.inputs[k].default_value = 0.0
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = DEC_IMG
    nt.links.new(t.outputs['Color'], g.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(t.outputs['Alpha'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(g.outputs['Shader'], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m['decal_image'] = DEC_IMG.name
    return m


M_DECAL = decal_mat()
for nm, v in VAR.items():
    w, d = v['size']
    r0, r1 = DEC_REG[nm]
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((x, y, 0.004)) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    f = bm.faces.new(vs)
    v0, v1 = 1 - r1 / DEC_H, 1 - r0 / DEC_H
    for l in f.loops:
        l[uvl].uv = (0.0 if l.vert.co.x < 0 else 1.0, v0 if l.vert.co.y < 0 else v1)
    ob = geo.mk_obj('Decal', bm, M_DECAL, v['pv']['decal'], smooth=False, wnormal=False,
                    props={'node': 'decal', 'model': MODEL, 'variant': nm, 'decal': 1})
    ob.visible_shadow = False
    ob.hide_render = True                                # в «лежит» декаль спрятана


# ---------- пустышки для игры и расстановка превью ----------
for nm, v in VAR.items():
    loc, look = v['use']
    d = look - loc
    yaw = math.atan2(d.x, -d.y)                          # перёд героя — ось −Y пустышки (в glTF +Z)
    geo.empty('pv.%s.use' % nm, v['root'], loc, (0, 0, yaw),
              props={'export_empty': 'use', 'model': MODEL, 'variant': nm})

PLACE = {'deadwood_a': Vector((-1.55, 0.50, 0.0)), 'deadwood_b': Vector((1.15, -0.70, 0.0))}
for nm, v in VAR.items():
    v['root'].location = PLACE[nm]
bpy.context.view_layer.update()


def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


def meshes(nm, nodes=('Body', 'Details')):
    return [o for o in desc(VAR[nm]['root']) if o.type == 'MESH' and o.get('node') in nodes]


for nm in VAR:
    ms = meshes(nm, ('Body', 'Details'))
    t = {}
    for o in ms:
        t[o['node']] = t.get(o['node'], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('TRIS', nm, t, 'TOTAL', sum(t.values()))

# ---------- сцена превью ----------
SH.make_shelter_ground()
UA = VAR['deadwood_a']['root'].matrix_world
HERO_LOC = UA @ A['use'][0]
SH.make_hero_posed(HERO_LOC, UA @ A['use'][1], hands=UA @ Vector((0.62, -0.18, 0.55)), lean_deg=28)
OUTL = []
for i, nm in enumerate(VAR):
    OUTL.append(([o for o in meshes(nm, ('Body',))], 1 + i * 2, True))
    OUTL.append(([o for o in meshes(nm, ('Details',))], 1 + i * 2, False))
OUTL.append((list(desc(P.ST['hero'])), 2, True))
P.setup_outline(OUTL)
for nm in VAR:                                            # декаль — без контура (окружение)
    for o in meshes(nm, ('decal',)):
        o.pass_index = 0
REST = {o.name: (o.matrix_basis.copy(), o.hide_render) for o in bpy.data.objects}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, MODEL + '.blend'))
print('SAVED BLEND', MODEL)

# ======================================================================================================
# ---------- кадры ----------
def want(k):
    return not FRAMES or k in FRAMES


def path(n):
    return os.path.join(OUT, n + '.png')


def pose_reset(night=False, collected=False):
    for o in bpy.data.objects:
        if o.name in REST:
            o.matrix_basis = REST[o.name][0].copy()
            o.hide_render = REST[o.name][1]
    for nm in VAR:
        for o in meshes(nm, ('Body', 'Details')):
            o.hide_render = collected
        for o in meshes(nm, ('decal',)):
            o.hide_render = not collected
    P.set_mode(night)
    bpy.context.view_layer.update()


def frame_dir(width, target, yaw_deg):
    """Игровая камера (55°, 25°), повёрнутая вокруг цели на yaw_deg (180 — вид сзади)."""
    cam = P.ST['cam']
    cam.data.type = 'PERSP'
    cam.data.lens = 18 / math.tan(P.FOV / 2)
    dist = width / (2 * math.tan(P.FOV / 2))
    off = Matrix.Rotation(rad(yaw_deg), 3, 'Z') @ Vector((0, -dist * math.cos(P.PITCH), dist * math.sin(P.PITCH)))
    cam.location = Vector(target) + off
    cam.rotation_euler = (math.pi / 2 - P.PITCH, 0, rad(yaw_deg))


def crop_around(src, dst, pts, pad=40, scale=3):
    px = [P.to_pixels(p) for p in pts]
    x0 = max(0, min(p[0] for p in px) - pad); x1 = min(1920, max(p[0] for p in px) + pad)
    y0 = max(0, min(p[1] for p in px) - pad); y1 = min(1080, max(p[1] for p in px) + pad)
    P.crop(src, dst, (x0, y0, x1, y1), scale)
    return (x0, y0, x1, y1)


def region(nm, pad=0.15, z=0.42):
    w, d = VAR[nm]['size']
    Mw = VAR[nm]['root'].matrix_world
    return [Mw @ Vector((sx * (w / 2 + pad), sy * (d / 2 + pad), zz)) for sx in (-1, 1) for sy in (-1, 1)
            for zz in (0.0, z)]


def render(name):
    P.render(path(name))


def _box_blur(a, r):
    k = 2 * r + 1
    for ax in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        a = (np.take(c, range(k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - k), axis=ax)) / k
    return a


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def bw_check(src, sil, dst, box, groups):
    """Ч/б-проверка 20 м: яркость (Rec. 709 по sRGB) вещи по маске силуэта против травы рядом на солнечной стороне;
    картинка — резкий и размытый кадр рядом. groups = [(имя, точки травы)]."""
    a = P._load(src)[:, :, :3]
    s = P._load(sil)[:, :, :3]
    Y = luma(a)
    mask_all = s.mean(axis=2) < 0.5
    for nm, gpts, reg in groups:
        px = [P.to_pixels(p) for p in reg]
        x0, x1 = min(p[0] for p in px), max(p[0] for p in px)
        y0, y1 = min(p[1] for p in px), max(p[1] for p in px)
        m = np.zeros_like(mask_all)
        m[y0:y1, x0:x1] = mask_all[y0:y1, x0:x1]
        obj = Y[m]
        gl = []
        for p_ in gpts:
            x, y = P.to_pixels(p_)
            gl.append(float(np.median(Y[y - 3:y + 4, x - 3:x + 4])))
        g = float(np.median(gl))
        print('BW_CHECK %s obj luma median %.0f p25 %.0f p75 %.0f | grass %.0f | contrast median %+.0f%% p75 %+.0f%%' % (
            nm, np.median(obj) * 255, np.percentile(obj, 25) * 255, np.percentile(obj, 75) * 255, g * 255,
            (np.median(obj) / g - 1) * 100, (np.percentile(obj, 75) / g - 1) * 100))
    x0, y0, x1, y1 = box
    gcrop = Y[y0:y1, x0:x1]
    gb = _box_blur(gcrop, 5)
    row = np.concatenate([gcrop, np.ones((gcrop.shape[0], 12)), gb], axis=1)
    row = np.repeat(np.repeat(row, 2, axis=0), 2, axis=1)
    rgba = np.ones(row.shape + (4,), dtype=np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = row
    P._save(rgba, dst)


ALL = [o for nm in VAR for o in meshes(nm)]
CENTER = (PLACE['deadwood_a'] + PLACE['deadwood_b']) / 2
REG_ALL = region('deadwood_a') + region('deadwood_b') + [HERO_LOC + Vector((0, 0, 1.8))]
GRASS = {nm: [VAR[nm]['root'].matrix_world @ Vector((x, y, 0)) for x, y in
              ((-VAR[nm]['size'][0] / 2 - 0.5, -0.9), (-VAR[nm]['size'][0] / 2 - 0.3, -1.3), (0.0, -1.2))]
         for nm in VAR}

if want('closeup'):
    pose_reset()
    P.frame(2.3, PLACE['deadwood_a'] + Vector((0.05, -0.05, 0.12)))
    render('01a_closeup_a')
    P.frame(3.1, PLACE['deadwood_b'] + Vector((0.0, 0.0, 0.10)))
    render('01b_closeup_b')
if want('day8'):
    pose_reset()
    P.frame(8.0, CENTER + Vector((0.0, 0.2, 0.3)))
    render('03_8m_day')
for key, night, nm in (('day20', False, '05_20m_day'), ('night20', True, '06_20m_night')):
    if want(key):
        pose_reset(night=night)
        P.frame(20.0, CENTER)
        render(nm)
        box = crop_around(path(nm), path(nm + '_crop_x3'), REG_ALL, pad=24, scale=3)
        if not night:                                     # замер — без героя: его фигура и тень не мешают
            P.ST['hero'].location.z = -50
            render('_day20')
            P.silhouette(True, keep=ALL)
            render('_sil20')
            P.silhouette(False)
            bw_check(path('_day20'), path('_sil20'), path(nm + '_bw'), box,
                     [(k, GRASS[k], region(k, 0.05)) for k in VAR])
            os.remove(path('_sil20'))
            os.remove(path('_day20'))
if want('sil'):
    for k, nm in (('deadwood_a', '08a_silhouette_a'), ('deadwood_b', '08b_silhouette_b')):
        pose_reset()
        P.frame(3.2 if k == 'deadwood_b' else 2.4, PLACE[k] + Vector((0, 0, 0.1)))
        P.silhouette(True, keep=meshes(k))
        render(nm)
        P.silhouette(False)
if want('dirs'):
    tiles_day, tiles_sil = [], []
    for hd in (0, 45, 90, 135, 180, 225, 270, 315):
        pose_reset()
        for nm in VAR:
            VAR[nm]['root'].rotation_euler = (0, 0, rad(hd))
        P.ST['hero'].location.z = -50                     # герой не мешает силуэту
        bpy.context.view_layer.update()
        P.frame(20.0, CENTER)
        reg = [VAR[nm]['root'].location + Vector((x, y, z)) for nm in VAR for x in (-1.4, 1.4) for y in (-1.4, 1.4)
               for z in (0, 0.4)]
        render('_dir_%03d' % hd)
        crop_around(path('_dir_%03d' % hd), path('_dir_%03d_c' % hd), reg, pad=6, scale=2)
        tiles_day.append(path('_dir_%03d_c' % hd))
        P.silhouette(True, keep=ALL)
        render('_dirsil_%03d' % hd)
        P.silhouette(False)
        crop_around(path('_dirsil_%03d' % hd), path('_dirsil_%03d_c' % hd), reg, pad=6, scale=2)
        tiles_sil.append(path('_dirsil_%03d_c' % hd))
    P.montage(tiles_day, 4, path('09_dirs20_day'))
    P.montage(tiles_sil, 4, path('10_dirs20_sil'))
    pose_reset()
    for f_ in os.listdir(OUT):
        if f_.startswith('_dir'):
            os.remove(os.path.join(OUT, f_))
if want('side'):
    pose_reset()
    P.look_at(CENTER + Vector((0.3, -6.5, 0.45)), CENTER + Vector((0.0, 0.0, 0.18)), fov_deg=36)
    render('11_side_ground')
if want('rear'):
    pose_reset()
    frame_dir(6.5, CENTER + Vector((0, 0, 0.2)), 180)
    render('13_rear')
if want('stages'):
    pose_reset(collected=True)
    P.frame(8.0, CENTER + Vector((0.0, 0.2, 0.3)))
    render('14_8m_collected')
    pose_reset()
    if os.path.exists(path('03_8m_day')):
        P.montage([path('03_8m_day'), path('14_8m_collected')], 2, path('15_stages_lying_collected'))
if want('points'):
    pose_reset()
    em = bpy.data.materials.new('MarkerMat')
    nt = em.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.85, 0.1, 1)
    e.inputs['Strength'].default_value = 3
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    tmat = bpy.data.materials.new('LabelMat')
    nt = tmat.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.02, 0.02, 0.05, 1)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    mk = []
    for nm in VAR:
        ue = [o for o in desc(VAR[nm]['root']) if o.get('export_empty') == 'use'][0]
        loc = ue.matrix_world.translation
        fwd = ue.matrix_world.to_3x3() @ Vector((0, -1, 0))
        mk.append(geo.mk_obj('Marker', geo.bm_ico(0.035, 2), em, None, loc, wnormal=False))
        mk.append(geo.mk_obj('Marker_dir', geo.bm_tube([loc + Vector((0, 0, 0.02)), loc + fwd * 0.45 + Vector((0, 0, 0.02))],
                                                       0.015, seg=6), em, None, smooth=False, wnormal=False))
        cu = bpy.data.curves.new('Label', 'FONT')
        cu.body = nm[-1] + ': use'
        cu.size = 0.12
        lab = bpy.data.objects.new('Label', cu)
        sc.collection.objects.link(lab)
        lab.data.materials.append(tmat)
        lab.location = loc + Vector((0.06, -0.10, 0.05))
        lab.rotation_euler = (math.pi / 2 - P.PITCH, 0, 0)
        mk.append(lab)
    P.ST['hero'].location.z = -50
    P.frame(6.5, CENTER + Vector((0, -0.1, 0.2)))
    render('16_points')
    for o in mk:
        bpy.data.objects.remove(o, do_unlink=True)
    pose_reset()
print('BUILD DONE')
