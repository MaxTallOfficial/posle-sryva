# Предметы P1, пакет 2г (поток 2) — простые блюда и консервы, контейнер art/export/items_p1d.glb (общий атлас).
# Каждое блюдо — в своей посуде из найденного (Каталог 3.7, «Еда»): блюда различаются силуэтом. «Мелочь в руке» —
# в 1,5 раза крупнее настоящей.
#   food_carrot_salad  — стеклянная банка с завинчивающейся крышкой, внутри оранжевая стружка моркови.
#   food_berry_mors    — стеклянная бутылка, заткнутая тряпицей (перевязана ниткой), внутри тёмные ягоды.
#   food_corn_porridge — солдатский котелок (бобовидный, алюминиевый) с крышкой-миской, приподнятой — видна жёлтая
#                        каша; дужка-ручка.
#   food_fish_soup     — термос с облезлой эмалью (бирюзово-синий, сколы до тёмного железа), крышка-кружка.
#   food_pumpkin_stew  — маленькая выдолбленная тыква с крышкой-верхушкой (хвостик), из-под крышки видно рагу.
#   food_canned        — консервы: плоская «ветчинная» банка с облезлой этикеткой корпорации (кольцо с дугой) и
#                        ключом-открывашкой на торце.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p1d/build_items_p1d.py              (→ items_p1d.blend)
#   Blender -b art/source/items_p1d/items_p1d.blend --python art/source/items_p1d/export_items_p1d.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p1d.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1d.glb kind=resource
#
# Оси: дном на −Z, «лицом» (этикетка, ручка) к −Y; начало — grip_r.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import geo, items_s2 as IT, items_p1 as K, items_q as R
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz

rad = math.radians
K.setup()
R.reset()
R.patch_round()        # круглое — 64 грани, мелочь < 1 см — 16, фаски в 2 сегмента (правило 2026-12-06)
M, gen, worn = K.M, K.gen, K.worn


def metal(name, base, seed=0.0, rust=0.3, gloss=0.45, extra=None, axis='Z', hl=True):
    # круг 2: жесть и алюминий — литая фактура + риски + царапины + блик (раньше — облачные пятна plastic_ivory)
    return R.steel(name, base, axis=axis, seed=seed, gloss=gloss, extra=extra, rust_amt=rust * 1.6, hl=hl,
                   width=0.06)


def glass(name, body, fill=None, level=None, fill_fn=None):
    return R.glass(name, body, fill_fn=fill_fn or (lambda nt, p: hx(fill)) if (fill or fill_fn) else None,
                   level=level)


# ======================================================================================================
# ---------- food_carrot_salad ----------
CJ_R, CJ_H = 0.050, 0.120


def carrot_fill(nt, p):
    # стружка: вытянутые светлые и тёмные штрихи по оранжевому
    n1 = noise(nt, p, 90.0, 1.0, (1, 0, 0), stretch=(1.0, 1.0, 0.25))
    c = mixc(nt, maprange(nt, n1, 0.40, 0.60, 0.0, 1.0), hx('#E8761E'), hx('#F7A04A'))
    n2 = noise(nt, p, 70.0, 1.0, (4, 2, 0), stretch=(0.3, 1.0, 1.0))
    c = mixc(nt, maprange(nt, n2, 0.62, 0.68, 0.0, 0.8), c, hx('#B8520E'))
    n3 = noise(nt, p, 50.0, 1.0, (8, 8, 0))
    return mixc(nt, maprange(nt, n3, 0.70, 0.74, 0.0, 0.9), c, hx('#6E9A3A'))       # петрушка


M_CJAR = glass('CarrotJar', '#D8E4DE', level=CJ_H - 0.020, fill_fn=carrot_fill)
M_CLID = metal('JarLidGold', '#C9A04A', 1.0, rust=0.35, gloss=0.6)
M_TWINE = R.cloth('JarTwine', '#B89A6A', pitch=0.002, seed=3.0, width=0.03)


def build_carrot(off):
    it = IT.Item('food_carrot_salad', off)
    it.node('Body')
    it.node('lid', (0, 0, CJ_H))
    it.node('Details')
    prof = [(0.0, 0.0), (CJ_R - 0.006, 0.0), (CJ_R, 0.008), (CJ_R, CJ_H - 0.022), (CJ_R - 0.010, CJ_H - 0.008),
            (CJ_R - 0.010, CJ_H)]
    it.part('Jar', K.lathe(prof, seg=16, cap0=False, cap1=False), M_CJAR, 'Body', uvw=1.6)
    prof = [(CJ_R - 0.007, CJ_H - 0.008), (CJ_R - 0.0055, CJ_H - 0.006), (CJ_R - 0.0055, CJ_H - 0.001),
            (CJ_R - 0.0045, CJ_H + 0.001), (CJ_R - 0.0045, CJ_H + 0.006), (CJ_R - 0.0055, CJ_H + 0.008),
            (CJ_R - 0.0055, CJ_H + 0.012), (CJ_R - 0.008, CJ_H + 0.015), (CJ_R - 0.016, CJ_H + 0.0155),
            (CJ_R - 0.018, CJ_H + 0.0140), (0.0, CJ_H + 0.0140)]
    it.part('Lid', K.lathe(prof, seg=16, cap0=False, cap1=False), M_CLID, 'lid', uvw=1.0)
    # витки резьбы на горле банки под крышкой и бечёвка с бумажной биркой — примета домашней заготовки
    it.part('Thread', K.ring(CJ_R - 0.0085, 0.0016, 64, 8, (0, 0, CJ_H - 0.012)), M_CJAR, 'Body', uvw=0.3)
    it.part('Twine', K.ring(CJ_R - 0.005, 0.0018, 64, 8, (0, 0, CJ_H - 0.004)), M_TWINE, 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, CJ_H / 2))
    K.shift(it, (0, 0, -CJ_H / 2))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- food_berry_mors ----------
BB_R, BB_H = 0.040, 0.270


def berry_fill(nt, p):
    c = hx('#3A1830')
    n = noise(nt, p, 160.0, 1.0)
    c = mixc(nt, maprange(nt, n, 0.62, 0.66, 0.0, 1.0), c, hx('#6A3058'))           # блики ягод
    x, y, z = sepxyz(nt, p)
    return mixc(nt, maprange(nt, z, 0.050, 0.020, 0.0, 1.0), c, hx('#1E0E1A'))       # осевшие ягоды на дне


M_BOTTLE = glass('MorsBottle', '#C6D8CC', level=BB_H - 0.085, fill_fn=berry_fill)
M_RAG = R.cloth('BottleRag', '#D6CCB4', pitch=0.0035, seed=11.0, width=0.05,
                extra=R.spots('#7A4A62', 0.55, 30.0, 11.0, thr=0.62))                  # пятна сока
M_THREAD = K.flat('MorsThread', '#4A3A2C')


def build_mors(off):
    it = IT.Item('food_berry_mors', off)
    it.node('Body')
    it.node('Details')
    prof = [(0.0, 0.0), (BB_R - 0.005, 0.0), (BB_R, 0.006), (BB_R, 0.165), (BB_R - 0.010, 0.195), (0.016, 0.225),
            (0.014, 0.250), (0.016, 0.254), (0.016, 0.258), (0.0, 0.258)]
    it.part('Bottle', K.lathe(prof, seg=14, cap0=False, cap1=False), M_BOTTLE, 'Body', uvw=1.4)
    # тряпица: комок над горлышком с махрами, свисает по горлу
    rag = geo.bm_ico(0.022, 2)
    for v in rag.verts:
        v.co.z *= 0.8
        v.co += Vector((0, 0, 0)) * 0
        k = 1.0 + 0.18 * math.sin(v.co.x * 220) * math.cos(v.co.y * 190)
        v.co.x *= k
        v.co.y *= k
    IT.xf(rag, K.T(0, 0, 0.268))
    it.part('RagBall', rag, M_RAG, 'Body', uvw=0.6)
    skirt = K.lathe([(0.026, 0.262), (0.022, 0.248), (0.020, 0.232), (0.024, 0.222)], seg=12, cap0=False, cap1=False)
    for v in skirt.verts:
        a = math.atan2(v.co.y, v.co.x)
        if v.co.z < 0.235:
            v.co.z += 0.010 * math.sin(a * 5)
            v.co.x *= 1.0 + 0.15 * math.sin(a * 5)
            v.co.y *= 1.0 + 0.15 * math.sin(a * 5)
    K.shell_two_sided(skirt, gap=0.0, axis=2)
    bmesh.ops.recalc_face_normals(skirt, faces=skirt.faces[:])
    it.part('RagSkirt', skirt, M_RAG, 'Body', uvw=0.6, wnormal=False)
    it.part('Thread', K.ring(0.0185, 0.0018, 12, 3, (0, 0, 0.244)), M_THREAD, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, 0.11))
    K.shift(it, (0, 0, -0.11))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- food_corn_porridge ----------
# солдатский котелок: бобовидное сечение (вогнутая сторона — к спине, +Y), алюминий, крышка-миска с ручкой-скобой
# приподнята и сдвинута — видна жёлтая каша; проволочная дужка поднята.
KT_W, KT_D, KT_H = 0.200, 0.120, 0.180


def bean(t, w, d):
    """точка бобовидного контура по параметру t ∈ [0, 1)"""
    a = 2 * math.pi * t
    x = math.cos(a) * w / 2
    y = math.sin(a) * d / 2
    if y > 0:                                  # вогнутость сзади
        y -= 0.028 * (1 - (x / (w / 2)) ** 2) * (y / (d / 2))
    return x, y


def bean_shell(zs, scale, seg=64, cap0=True):
    bm = bmesh.new()
    geo.layers(bm)
    rings = []
    for z, s in zip(zs, scale):
        rings.append([bm.verts.new((*[c * s for c in bean(i / seg, KT_W, KT_D)], z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap0:
        bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def porridge_build(nt, g):
    p = texco(nt, None).outputs['Object']
    c = mixc(nt, maprange(nt, noise(nt, p, 60.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#F2C440'), hx('#E0A82A'))
    c = mixc(nt, maprange(nt, noise(nt, p, 140.0, 1.0, (3, 3, 3)), 0.66, 0.70, 0.0, 1.0), c, hx('#FFE07A'))
    # зёрна крупы: ячейки Вороного — светлая середина, тёмная щель между зёрнами
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.feature = 'DISTANCE_TO_EDGE'
    v.inputs['Scale'].default_value = 160.0
    nt.links.new(p, v.inputs['Vector'])
    c = mixc(nt, maprange(nt, v.outputs['Distance'], 0.10, 0.0, 0.0, 0.75), c, hx('#A8701A'))
    return mixc(nt, maprange(nt, v.outputs['Distance'], 0.30, 0.45, 0.0, 0.5), c, hx('#FFF0A8'))


M_ALU = metal('PotAlu', '#B9BCB8', 21.0, rust=0.0, gloss=0.5,
              extra=lambda nt, p, n, c: K.spots(nt, p, c, '#6E6E68', 0.3, 5.0, 22.0, thr=0.64))   # копоть
M_PORR = M('Porridge', dict(kind='own'), build=porridge_build)
M_BAIL = R.dark_metal('BailWire', '#3E4044', seed=23.0)


def build_porridge(off):
    it = IT.Item('food_corn_porridge', off)
    it.node('Body')
    it.node('lid', (0, 0.040, KT_H))
    it.node('bail', (0, 0, KT_H - 0.030))
    zs = [0.0, 0.004, 0.012, KT_H - 0.034, KT_H - 0.030, KT_H - 0.004]
    sc = [0.94, 0.98, 1.0, 1.0, 1.02, 1.0]
    it.part('Pot', bean_shell(zs, sc), M_ALU, 'Body', uvw=1.1)
    # каша вровень с краем
    top = bmesh.new()
    geo.layers(top)
    seg = 64
    ring = [top.verts.new((*[c * 0.97 for c in bean(i / seg, KT_W, KT_D)], KT_H - 0.012)) for i in range(seg)]
    f = top.faces.new(ring)
    bmesh.ops.triangulate(top, faces=[f])
    for fc in top.faces:
        fc.normal_update()
        if fc.normal.z < 0:
            fc.normal_flip()
    it.part('Porridge', top, M_PORR, 'Body', uvw=1.0, wnormal=False)
    # крышка-миска: ниже — край надет на котелок, приподнята сзади и сдвинута назад
    lid = bean_shell([KT_H - 0.030, KT_H + 0.006, KT_H + 0.010], [1.03, 1.03, 0.98], cap0=False)
    lt = [v for v in lid.verts if v.co.z > KT_H + 0.008]
    c0 = lid.verts.new((0, 0, KT_H + 0.010))
    seg = 64
    lt.sort(key=lambda v: math.atan2(v.co.y, v.co.x))
    for i in range(len(lt)):
        lid.faces.new((c0, lt[i], lt[(i + 1) % len(lt)]))
    bmesh.ops.recalc_face_normals(lid, faces=lid.faces[:])
    IT.xf(lid, K.T(0, 0.040, KT_H) @ Matrix.Rotation(rad(-38), 4, 'X') @ K.T(0, -0.040, -KT_H) @ K.T(0, 0.020, 0.014))
    it.part('Lid', lid, M_ALU, 'lid', uvw=1.0)
    # дужка: проволочная скоба на ушках по бокам
    for sx in (-1, 1):
        it.part('Ear', K.box((0.010, 0.024, 0.020), 0.004, (sx * (KT_W / 2 + 0.003), 0, KT_H - 0.030)), M_ALU, 'Body',
                uvw=0.3)
    pts = [(sx * (KT_W / 2 + 0.008), 0.0, KT_H - 0.030) for sx in (-1,)]
    pts = []
    for i in range(13):
        a = math.pi * i / 12
        pts.append((-math.cos(a) * (KT_W / 2 + 0.008), -0.012 * math.sin(a), KT_H - 0.030 + math.sin(a) * 0.095))
    it.part('Bail', K.tube(pts, 0.0032, seg=5, up=(0, 1, 0)), M_BAIL, 'bail', uvw=0.5)
    it.empty('grip_r', (0, -0.012, KT_H + 0.065))
    K.shift(it, (0, 0.012, -(KT_H + 0.065)))
    it.empties['grip_r'].location = (0, 0, 0)
    K.icon_view(it)                 # значок спереди: видна каша под приподнятой крышкой
    return it


# ======================================================================================================
# ---------- food_fish_soup ----------
TH_R, TH_H = 0.058, 0.300


def enamel_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # рисунок: белая рыбка спереди (эмаль советского термоса) и крупные сколы до тёмного железа
    ang = K.angle(nt, p, 'Z')
    fz = fm(nt, 'SUBTRACT', z, 0.140)
    body = fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'DIVIDE', ang, 0.55), fm(nt, 'DIVIDE', ang, 0.55)),
              fm(nt, 'MULTIPLY', fm(nt, 'DIVIDE', fz, 0.022), fm(nt, 'DIVIDE', fz, 0.022)))
    fish = maprange(nt, body, 1.0, 0.85, 0.0, 1.0)
    tail = fm(nt, 'MULTIPLY', K.band(nt, ang, 0.50, 0.75, 0.01),
              maprange(nt, fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', fz), fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', ang, 0.5),
                                                                           0.10)), 0.002, -0.002, 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MAXIMUM', fish, tail), c, hx('#F0ECE0'))
    eye = fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'ADD', ang, 0.30), fm(nt, 'ADD', ang, 0.30)),
             fm(nt, 'MULTIPLY', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', fz, 0.004), 0.06),
                fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', fz, 0.004), 0.06)))
    c = mixc(nt, maprange(nt, eye, 0.006, 0.003, 0.0, 1.0), c, hx('#1E5470'))
    chip = maprange(nt, noise(nt, p, 7.0, 2.0, (5, 2, 0)), 0.68, 0.70, 0.0, 1.0)
    c = mixc(nt, chip, c, hx('#2E2C2A'))
    rim = fm(nt, 'MULTIPLY', chip, 0.0)
    return c


M_ENAMEL = M('ThermosEnamel', gen('#2C7FA8', 'paint_blue_chipped', sat=0.0, width=0.10, keep=(0.05, 0.05),
                                  edge=0.45, bump=0.3, contrast=1.6),
             build=worn('#2C7FA8', '#1E5A78', '#3A92BA', edge_thr=0.5, nscale=8.0, seed=31.0, fade_amt=0.3,
                        extra=enamel_extra), gloss=0.6)
M_CUP = R.plastic('ThermosCup', '#E2D8C0', 32.0, extra=R.chain(R.ribs(28, 0.35), R.hl_band('Z', amt=0.35)))     # крышка-кружка — полимер
M_THDARK = R.plastic('ThermosBand', '#34383C', 33.0, tile='plastic_graphite')


def build_thermos(off):
    it = IT.Item('food_fish_soup', off)
    it.node('Body')
    it.node('lid', (0, 0, TH_H - 0.075))
    prof = [(0.0, 0.0), (TH_R - 0.006, 0.0), (TH_R, 0.008), (TH_R, TH_H - 0.090), (TH_R - 0.006, TH_H - 0.080)]
    it.part('Flask', K.lathe(prof, seg=18, cap0=False, cap1=True), M_ENAMEL, 'Body', uvw=1.2)
    it.part('Base', K.lathe([(TH_R + 0.002, 0.0), (TH_R + 0.002, 0.020), (TH_R, 0.022)], seg=18, cap0=False,
                            cap1=False), M_THDARK, 'Body', uvw=0.5)
    # крышка-кружка: чуть шире, с ручкой-ушком
    prof = [(TH_R + 0.002, TH_H - 0.080), (TH_R + 0.004, TH_H - 0.010), (TH_R - 0.004, TH_H), (0.0, TH_H + 0.002)]
    it.part('Cup', K.lathe(prof, seg=18, cap0=True, cap1=False), M_CUP, 'lid', uvw=1.0)
    it.part('CupHandle', K.tube([(TH_R + 0.002, 0, TH_H - 0.020), (TH_R + 0.026, 0, TH_H - 0.026),
                                 (TH_R + 0.026, 0, TH_H - 0.062), (TH_R + 0.002, 0, TH_H - 0.068)], 0.006, 0.0045,
                                seg=6, up=(0, 1, 0)), M_CUP, 'lid', uvw=0.4)
    it.empty('grip_r', (0, 0, TH_H * 0.45))
    K.shift(it, (0, 0, -TH_H * 0.45))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- food_pumpkin_stew ----------
PU_R, PU_H = 0.095, 0.130
PU_CUT = 0.105


def pumpkin_r(a, z):
    t = z / PU_H
    prof = math.sin(math.pi * min(max(t, 0.03), 0.97)) ** 0.7
    rib = 1.0 - 0.07 * (0.5 + 0.5 * math.cos(a * 8))
    return PU_R * prof * rib


def pumpkin_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    c = K.spots(nt, p, c, '#C86A1E', 0.4, 6.0, 41.0)
    return mixc(nt, maprange(nt, z, 0.020, 0.0, 0.0, 0.6), c, hx('#8A6A3A'))          # подсохший низ


def pumpkin_ribs(nt, p, n, c):
    # продольные полосы по рёбрам тыквы (светлые гребни, тёмные ложбинки) и крапины
    ang = K.angle(nt, p, 'Z')
    r = fm(nt, 'COSINE', fm(nt, 'MULTIPLY', ang, 8.0))
    c = mixc(nt, maprange(nt, r, -0.4, -0.95, 0.0, 0.55), c, hx('#B0501A'))
    c = mixc(nt, maprange(nt, r, 0.6, 0.95, 0.0, 0.35), c, hx('#F8B460'))
    return R.stipple(220.0, 0.25, '#A04A14')(nt, p, n, c)


M_PUMP = M('PumpkinSkin', gen('#E88A2A', 'plaster_limewash', sat=0.0, width=0.12, keep=(0.05, 0.05), edge=0.25,
                              bump=0.4, contrast=1.6),
           build=worn('#E88A2A', '#B86020', '#F2A048', edge_thr=0.6, nscale=6.0, seed=41.0, fade_amt=0.3,
                      extra=R.chain(pumpkin_extra, pumpkin_ribs)), gloss=0.35)
M_PFLESH = M('PumpkinFlesh', dict(kind='own'), build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 40.0, 2.0), 0.4, 0.6, 0.0, 1.0), hx('#F6C060'),
    hx('#EEA848')))
M_STEW = M('Stew', dict(kind='own'), build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 90.0, 2.0), 0.55, 0.62, 0.0, 1.0), hx('#9A4E1E'),
    hx('#E6C24A')))
M_STEM = R.wood('PumpkinStem', '#7A7440', axis='Z', length=0.08, seed=42.0, tile='bark_deadwood', grain_scale=90.0)


def build_pumpkin(off):
    it = IT.Item('food_pumpkin_stew', off)
    it.node('Body')
    it.node('lid', (0.040, 0, PU_CUT))
    seg, nz = 64, 9

    def shell(z0, z1, n, close_bottom, close_top):
        bm = bmesh.new()
        geo.layers(bm)
        rings = []
        for k in range(n):
            z = z0 + (z1 - z0) * k / (n - 1)
            rings.append([bm.verts.new((pumpkin_r(2 * math.pi * i / seg, z) * math.cos(2 * math.pi * i / seg),
                                        pumpkin_r(2 * math.pi * i / seg, z) * math.sin(2 * math.pi * i / seg), z))
                          for i in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                bm.faces.new((a[i], a[j], b[j], b[i]))
        return bm, rings
    body, rings = shell(0.0, PU_CUT, 8, True, False)
    cb = body.verts.new((0, 0, 0.004))
    for i in range(seg):
        body.faces.new((cb, rings[0][(i + 1) % seg], rings[0][i]))
    # срез: кольцо мякоти внутрь и рагу
    inner = [body.verts.new((v.co.x * 0.82, v.co.y * 0.82, PU_CUT)) for v in rings[-1]]
    for i in range(seg):
        j = (i + 1) % seg
        f = body.faces.new((rings[-1][i], rings[-1][j], inner[j], inner[i]))
        f.material_index = 1
    cs = body.verts.new((0, 0, PU_CUT - 0.006))
    for i in range(seg):
        f = body.faces.new((cs, inner[i], inner[(i + 1) % seg]))
        f.material_index = 2
    bmesh.ops.recalc_face_normals(body, faces=body.faces[:])
    it.part('Pumpkin', body, [M_PUMP, M_PFLESH, M_STEW], 'Body', uvw=1.2)
    # крышка-верхушка: сдвинута и наклонена (видно рагу)
    lid, lr = shell(PU_CUT, PU_H, 4, False, True)
    ct = lid.verts.new((0, 0, PU_H - 0.002))
    for i in range(seg):
        lid.faces.new((ct, lr[-1][i], lr[-1][(i + 1) % seg]))
    cl = lid.verts.new((0, 0, PU_CUT))
    for i in range(seg):
        f = lid.faces.new((cl, lr[0][(i + 1) % seg], lr[0][i]))
        f.material_index = 1
    bmesh.ops.recalc_face_normals(lid, faces=lid.faces[:])
    IT.xf(lid, K.T(0.040, 0, PU_CUT) @ Matrix.Rotation(rad(-24), 4, 'Y') @ K.T(-0.040, 0, -PU_CUT) @
          K.T(0.022, 0.010, 0.008))
    it.part('Lid', lid, [M_PUMP, M_PFLESH], 'lid', uvw=1.0)
    stem = K.tube([(0, 0, PU_H - 0.004), (0.004, 0, PU_H + 0.022), (0.016, 0.004, PU_H + 0.036)], [0.010, 0.008, 0.006],
                  seg=6, up=(1, 0, 0))
    IT.xf(stem, K.T(0.040, 0, PU_CUT) @ Matrix.Rotation(rad(-24), 4, 'Y') @ K.T(-0.040, 0, -PU_CUT) @
          K.T(0.022, 0.010, 0.008))
    it.part('Stem', stem, M_STEM, 'lid', uvw=0.4)
    it.empty('grip_r', (0, 0, PU_H / 2))
    K.shift(it, (0, 0, -PU_H / 2))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- food_canned ----------
# «ветчинная» банка: скруглённый прямоугольник 0,13 × 0,08 × 0,07, по боку — отрывная лента, на торце припаян
# ключ-открывашка; облезлая бумажная этикетка корпорации: белая с кобальтовой полосой и знаком (кольцо с дугой).
CW, CD, CH = 0.130, 0.080, 0.068


def can_label():
    c = K.canvas(512, 160)
    c.rect(0.0, 0.0, 1.0, 1.0, '#ECEBE4')
    c.rect(0.0, 0.32, 1.0, 0.62, '#2F6FD0')
    K.logo_ring(c, 0.18, 0.56, 0.055, '#ECEBE4', w=0.018)
    c.rect(0.30, 0.42, 0.62, 0.52, '#ECEBE4')
    c.circle(0.80, 0.80, 0.075, '#E8761E')                    # нарисованная еда — кружок
    K.scribble(c, 0.08, 0.18, 0.60, 1, 0.1, '#5A5A60', w=0.04, seed=9)
    m = c.noise_mask(6, 13, 0.62, 0.05)                         # облезла крупными кусками
    c.a[..., 3] *= 1 - m
    return c.image('can_label')


IMG_CAN = can_label()


def can_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # этикетка по боковой ленте (развёртка по периметру ≈ x на передней/задней стороне)
    u = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', x, CW + 0.02))
    v = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', z, 0.010), CH - 0.020)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = IMG_CAN
    t.extension = 'CLIP'
    nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
    side = maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, texco(nt, None).outputs['Normal'])[2]), 0.5, 0.3, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', t.outputs['Alpha'], side), c, t.outputs['Color'])


M_CAN = metal('HamCan', '#BFC0BA', 51.0, rust=0.35, gloss=0.5, axis='X', hl=False)
M_CANLAB = K.image_mat('CanLabel', IMG_CAN, K.uv_wrap(0.012, CH - 0.034, 2 * math.pi), under='#B4B5AF')
M_KEY = R.steel('CanKey', '#9A9C9E', axis='Y', seed=52.0, width=0.04)


def build_canned(off):
    it = IT.Item('food_canned', off)
    it.node('Body')
    it.node('Details')
    bm = geo.bm_roundbox((CW, CD, CH), 0.018, 5)
    IT.xf(bm, K.T(0, 0, CH / 2))
    it.part('Can', bm, M_CAN, 'Body', uvw=1.5)
    # закатанные швы сверху и снизу, отрывная лента по боку
    for zz in (0.004, CH - 0.004):
        it.part('Seam', K.box((CW + 0.004, CD + 0.004, 0.006), 0.003, (0, 0, zz)), M_CAN, 'Body', uvw=0.5)
    pts = []
    rr = 0.018
    hx_, hy_ = CW / 2 - rr, CD / 2 - rr
    for cx_, cy_, a0 in ((hx_, -hy_, -90), (hx_, hy_, 0), (-hx_, hy_, 90), (-hx_, -hy_, 180)):
        for k in range(16):
            a = rad(a0 + 90 * k / 15)
            pts.append((cx_ + math.cos(a) * (rr + 0.0015), cy_ + math.sin(a) * (rr + 0.0015)))
    lb = bmesh.new()
    geo.layers(lb)
    lo = [lb.verts.new((x, y, 0.012)) for x, y in pts]
    hi = [lb.verts.new((x, y, CH - 0.022)) for x, y in pts]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        lb.faces.new((lo[i], lo[j], hi[j], hi[i]))
    for f in lb.faces:
        f.normal_update()
        c_ = f.calc_center_median()
        if f.normal.dot(Vector((c_.x, c_.y, 0))) < 0:
            f.normal_flip()
    it.part('Label', lb, M_CANLAB, 'Body', uvw=1.6, wnormal=False)
    it.part('Strip', K.box((CW + 0.002, CD + 0.002, 0.008), 0.0035, (0, 0, CH - 0.016)), M_KEY, 'Body', uvw=0.5)
    # ключ на торце (+X): стержень с прорезью и петля
    it.part('KeyShaft', K.tube([(CW / 2 + 0.006, 0.0, CH - 0.016), (CW / 2 + 0.006, -0.050, CH - 0.016)], 0.0035,
                               seg=6, up=(1, 0, 0)), M_KEY, 'Details', uvw=0.3)
    it.part('KeyLoop', K.ring(0.010, 0.003, 10, 4, (CW / 2 + 0.006, -0.062, CH - 0.016),
                              Matrix.Rotation(rad(90), 4, 'Y')), M_KEY, 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, CH / 2))
    K.shift(it, (0, 0, -CH / 2))
    it.empties['grip_r'].location = (0, 0, 0)
    K.icon_view(it)
    return it


# ======================================================================================================
BUILDERS = {'food_carrot_salad': build_carrot, 'food_berry_mors': build_mors, 'food_corn_porridge': build_porridge,
            'food_fish_soup': build_thermos, 'food_pumpkin_stew': build_pumpkin, 'food_canned': build_canned}
ORDER = ['food_carrot_salad', 'food_berry_mors', 'food_corn_porridge', 'food_fish_soup', 'food_pumpkin_stew',
         'food_canned']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((0.6 * k, 0.0, 0.0))
K.finish(HERE, 'items_p1d', ORDER)
