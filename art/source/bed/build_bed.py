# Грядка — bed (Каталог 2.1, ТЗ 7.3, 6.2): вскопанная почва с комьями, 1,5 × 1,5 × 0,15 м — ровно 1 клетка.
# Три состояния — три корня в одном bed.glb (игра меняет модель целиком, как workbench_0 / _1; так затенение
# одного состояния не ложится на другое):
#   bed            — «вскопана»: крупные комья, пласты, срезанные лопатой;
#   bed_planted    — «посажено»: земля пригорнута, 4 холмика над гнёздами, колышек с пустым пакетиком семян (акцент);
#   bed_harvested  — «после сбора»: 4 вырытые лунки с валиками, увядшая ботва и пара забытых клубней.
# Гнёзда культуры — пустышки crop_1 … crop_4 (сюда игра ставит crop_potato), по сетке 2 × 2.
# Бортик из досок — P1 (не делаем). Тона: тёмная почва на траве (темнее травы ≥ 15 %), сухие светлые комья сверху,
# акцент — жёлтый пакетик семян (только в «посажено»).
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq: холмики, лунки, стебли), комья гладче (ico 2), насыпь
# плотнее (24 × 24), на пакетике — крупные плашки цвета. 2026-12-07: почва — свои плитки Gemini
# soil_tilled / soil_dry / soil_wet вместо stone_flint; грядка ставится сеткой, поэтому бюджет состояния 2–5 тыс.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/bed/build_bed.py                                (→ bed.blend)
#   art/source/lib/brun.sh -f art/source/bed/bed.blend art/source/bed/export_bed.py   (→ art/export/bed.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/bed.glb cells=1x1 root=bed_planted out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/bed.glb kind=building   (значок на каждый корень — см. export_bed.py)
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p2 as K2, items_s2 as IT, geo
from lib.nodes import hx, mixc, maprange, sepxyz

K.reset()
K.hq()
# почва — своя запись палитры (в общем наборе её нет; build_kit не меняем)
# свои плитки почвы Gemini (бесшовные, 1024): ширина плитки не меньше 1 м — крупный ком на картинке выходит
# 20–26 см, средний 10–15 см, как геометрические комья (Ø 10–18 см)
K.PAL['soil'] = ('soil_tilled', '#5E4430', 0.9, 1.0, dict(under='#523C2C', fade='#6C5038'),
                 dict(contrast=0.85, bump=1.2, bump_d=0.012))
K.PAL['soil_dry'] = ('soil_dry', '#8A6A4A', 0.8, 1.1, dict(under='#72583E', fade='#997854'),
                     dict(contrast=0.75, bump=0.8, bump_d=0.006))
K.PAL['soil_wet'] = ('soil_wet', '#21160F', 0.9, 1.0, dict(under='#1C130D', fade='#281B13'),
                     dict(contrast=0.9, bump=1.4, bump_d=0.012))
K.PAL['haulm'] = ('wood_bleached', '#9A8A52', 0.3, 0.3, dict(under='#7A6C40', fade='#B0A068'), {})
K.PAL['potato'] = ('stone_flint', '#B8925E', 0.2, 0.3, dict(under='#9A7A4C', fade='#C8A470'), {})
m = K.mats('haulm', 'potato', 'old', 'yellow', 'plank')
# почва — без «грязи снизу» общего износа: вся грядка ниже 0,45 м, грязь красила её в один цвет, а spec keep
# возвращал этот ровный цвет вместо фактуры (насыпь выходила гладкой)
for _k in ('soil', 'soil_dry', 'soil_wet'):
    m[_k] = K2.mat_x(_k, dirt=0.0, fade=0.25, spec=dict(keep=None, cav=0.3, edge=0.1))
# холмики «посажено»: та же влажная плитка, но тёплая и светлеет к вершине — купол, а не яма (от поворота не зависит);
# тёмной остаётся только лунка «после сбора»
K.PAL['soil_hill'] = ('soil_wet', '#4A3020', 0.9, 1.0, dict(under='#3E281A', fade='#563A26'),
                      dict(contrast=1.0, bump=1.4, bump_d=0.012))


def hill_light(nt, p, n, c):
    z = sepxyz(nt, p)[2]
    return mixc(nt, maprange(nt, z, 0.12, 0.18, 0.0, 0.9), c, hx('#8A6642'))


m['hill'] = K2.mat_x('soil_hill', name='B_soil_hill', dirt=0.0, fade=0.0, extra=hill_light,
                     spec=dict(keep=None, cav=0.3, edge=0.0, k=1.0, hi=2.3))
rnd = random.Random(3)

HS = 0.66          # полуширина насыпи (1,32 м: отступ 0,09 м от края клетки)
TOP = 0.12         # высота верха
SOCK = [(-0.32, -0.32), (0.32, -0.32), (-0.32, 0.32), (0.32, 0.32)]


def h_soil(x, y):
    """высота насыпи: плоский верх, скаты к краю, крупная неровность"""
    d = max(abs(x), abs(y))
    e = min(1.0, max(0.0, (HS - d) / 0.16))
    e = e * e * (3 - 2 * e)
    n = noise.noise(Vector((x * 3.1, y * 3.1, 0.5))) * 0.018 + noise.noise(Vector((x * 7, y * 7, 2.0))) * 0.006
    return max(0.0, TOP * e + n * e)


def soil_mound(N=24):
    bm = bmesh.new()
    geo.layers(bm)
    vs = []
    for j in range(N + 1):
        row = []
        for i in range(N + 1):
            u, v = -HS + 2 * HS * i / N, -HS + 2 * HS * j / N
            # край чуть «оплывший»: углы скруглены
            row.append(bm.verts.new((u, v, h_soil(u, v))))
        vs.append(row)
    for j in range(N):
        for i in range(N):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    # кромка вниз на 2 см под землю — чтобы не было щели у травы
    edge = [vs[0][i] for i in range(N + 1)] + [vs[j][N] for j in range(1, N + 1)] + \
           [vs[N][i] for i in range(N - 1, -1, -1)] + [vs[j][0] for j in range(N - 1, 0, -1)]
    low = [bm.verts.new((v.co.x * 1.02, v.co.y * 1.02, -0.02)) for v in edge]
    for k in range(len(edge)):
        k2 = (k + 1) % len(edge)
        bm.faces.new((edge[k2], edge[k], low[k], low[k2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def clod(c, r, seed, squash=0.6):
    bm = geo.bm_ico(r, sub=2, squash=squash)
    rr = random.Random(seed)
    for v in bm.verts:
        v.co *= rr.uniform(0.78, 1.15)
    bm.transform(Matrix.Rotation(rr.uniform(0, 6.28), 4, 'Z'))
    geo.move(bm, Vector(c))
    return bm


def mound(c, r, h, dip=0.0):
    prof = [(0.0, h - dip), (r * 0.35, h), (r * 0.7, h * 0.7), (r, 0.0), (r * 1.05, -0.02)]
    bm = geo.bm_lathe(prof, seg=10, cap1=False)
    geo.move(bm, Vector(c))
    return bm


def make(name, state):
    B = K.Building(name, cells=(1, 1))
    B.add('soil', soil_mound(), m['soil'], smooth=True)
    B.node('Details')
    if state == 'dug':
        # ---------- «вскопана»: крупные комья и пласты, срезанные лопатой ----------
        cl = []
        for k in range(16):
            x, y = rnd.uniform(-HS + 0.12, HS - 0.12), rnd.uniform(-HS + 0.12, HS - 0.12)
            r = rnd.uniform(0.05, 0.09)
            cl.append(clod((x, y, h_soil(x, y) + r * 0.25), r, 100 + k))
        # пласты: перевёрнутые лопатой куски дёрна-земли, плоские и угловатые, в два ряда
        for k in range(6):
            x = -0.4 + (k % 3) * 0.4 + rnd.uniform(-0.06, 0.06)
            y = -0.22 if k < 3 else 0.22
            y += rnd.uniform(-0.05, 0.05)
            cl.append(K.box((0.26, 0.17, 0.06), (x, y, h_soil(x, y) + 0.02), r=0.025,
                            rot=(rnd.uniform(-12, 12), rnd.uniform(-12, 12), rnd.uniform(-25, 25))))
        slabs = K.merge(*cl)
        for v in slabs.verts:                              # мнём плавным шумом: пласты не кирпичики
            v.co += noise.noise_vector(v.co * 11.0) * 0.032
        B.add('clods', slabs, m['soil_dry'], 'base', smooth=True)
    if state == 'planted':
        # ---------- «посажено»: 4 холмика, бороздки, колышек с пакетиком ----------
        pm_ = []
        for (x, y) in SOCK:
            pm_.append(mound((x, y, h_soil(x, y) - 0.01), 0.17, 0.065, dip=0.015))
        B.add('hills', K.merge(*pm_), m['hill'], 'base', smooth=True)
        cl = []
        for k in range(5):
            x, y = rnd.uniform(-HS + 0.1, HS - 0.1), rnd.uniform(-HS + 0.1, HS - 0.1)
            if min(math.hypot(x - a, y - b) for a, b in SOCK) < 0.2:
                continue
            r = rnd.uniform(0.04, 0.06)
            cl.append(clod((x, y, h_soil(x, y) + r * 0.2), r, 200 + k))
        if cl:
            B.add('clods_p', K.merge(*cl), m['soil_dry'], 'base', smooth=True)
        # колышек у переднего правого угла и пакетик семян на нём
        KX, KY = 0.56, -0.56
        B.add('stake', K.beam((KX, KY, -0.05), (KX, KY, 0.42), 0.035, 0.035), m['old'])
        B.add('packet', K.box((0.13, 0.025, 0.17), (KX, KY - 0.03, 0.33), r=0.006, rot=(0, 0, -20)), m['yellow'])
        # плашки на пакетике: белое окно с «картинкой» клубня и зелёная полоса
        B.add('packet_label', K.merge(K.box((0.09, 0.006, 0.07), (KX - 0.006, KY - 0.046, 0.35), rot=(0, 0, -20)),
                                      K.box((0.11, 0.006, 0.025), (KX - 0.006, KY - 0.046, 0.28), rot=(0, 0, -20))),
              [m['plank']], 'Details')
    if state == 'harvested':
        # ---------- «после сбора»: 4 лунки с валиками, ботва, забытые клубни ----------
        holes, rims = [], []
        for i, (x, y) in enumerate(SOCK):
            z = h_soil(x, y)
            holes.append(K.cyl((x, y, z - 0.005), (x, y, z + 0.006), 0.13, 12))
            for k in range(5):
                a = rnd.uniform(0, 6.28) + k * 1.25
                rims.append(clod((x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), z + 0.015), rnd.uniform(0.04, 0.06),
                                 300 + i * 10 + k, squash=0.5))
        B.add('holes', K.merge(*holes), m['soil_wet'])
        B.add('rims', K.merge(*rims), m['soil_dry'], 'base', smooth=True)
        # увядшая ботва: две кучки стеблей, лежат плашмя
        st = []
        for c, a0 in (((-0.05, 0.02), 20), ((0.45, 0.1), -50)):
            for k in range(3):
                a = math.radians(a0 + rnd.uniform(-35, 35))
                L = rnd.uniform(0.3, 0.42)
                x0, y0 = c
                z0 = h_soil(x0, y0) + 0.02 + k * 0.006
                st.append(K.tube([(x0, y0, z0), (x0 + L * 0.5 * math.cos(a), y0 + L * 0.5 * math.sin(a), z0 + 0.03),
                                  (x0 + L * math.cos(a), y0 + L * math.sin(a), z0 + 0.005)], 0.012, 4, cap=False))
        B.add('haulm', K.merge(*st), m['haulm'], 'Details')
        tb = []
        for k, (x, y) in enumerate(((0.12, -0.42), (-0.48, 0.05), (0.2, 0.45))):
            tb.append(clod((x, y, h_soil(x, y) + 0.02), 0.04, 400 + k, squash=0.75))
        B.add('tubers', K.merge(*tb), m['potato'], 'base', smooth=True)
    B.empty('use', (0.0, -0.98, 0.0), K.FACE_N)
    B.empty('bubble', (0.0, 0.0, 1.1))
    for i, (x, y) in enumerate(SOCK):
        B.empty('crop_%d' % (i + 1), (x, y, h_soil(x, y)))
    return B


STATES = (('bed', 'dug'), ('bed_planted', 'planted'), ('bed_harvested', 'harvested'))
for nm, st in STATES:
    B = make(nm, st)
    print('TRIS', nm, B.tris())
B.save(os.path.join(HERE, 'bed.blend'), items=[nm for nm, st in STATES])
