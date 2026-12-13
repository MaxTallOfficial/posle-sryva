# Патронный пресс ур. 4 — ammo_press_4 (Каталог 2.3, таблица уровней): эпоха «ладно», военная техника.
# Военный автомат снаряжения: бронированный шкаф из тёмного титанового сплава — броневые листы с круглыми вырезами
# облегчения (сквозь них видно графитовое нутро), у вырезов сине-фиолетовый отлив нагрева, на дверце — белый трафарет
# оборонного подрядчика; сверху на пружинных стойках — широкая круглая чаша вибробункера со спиральной дорожкой и
# гильзами (bowl, примета издалека), под ней холодное белое кольцо; от чаши по прямому жёлобу (chute) гильзы текут в
# приёмник у стола; на фасаде — пульт с холодной белой индикацией, сзади-слева — мачта датчика с огнём (3,2 м).
# На столе — графитовые ребристые пеналы вольфрамовых патронов (out_boxes, 3 ступени — упаковка ammo_w).
# Рецепт: 20 титанового сплава (шкаф, чаша), 10 легированной стали (рама, стол, приёмник).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1–3. Фасад — юг (−Y).
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + палитра прессов (../ammo_press_2/ap_kit.py). Плитки Gemini:
# шкаф и чаша — titanium_brushed, нутро и пульт — polymer_stippled, рамы — steel_millscale вдоль куска, жёлоб и дорожка —
# tin_plate, плита — concrete_poured, гильзы — copper_brushed, пороховой тубус — paint_khaki_chipped. Отлив у вырезов,
# трафарет, рёбра пеналов, шкалы экрана, решётка вентилятора — нодами.
# Тона: тёмный титан с сине-фиолетовым отливом / графит / холодная белая индикация (материал AP4Ind).
# Подвижное: bowl (чаша дрожит: поворот ±0,6° вокруг Z и ±3 мм по Z), chute (жёлоб) → rounds (гильзы в жёлобе: петля —
# сдвиг узла по своей оси +X от 0 до 0,2 м и скачок назад; начало скрыто затвором чаши, конец — в приёмнике),
# out_boxes → out_boxes_1…3.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
# Загрузка у земли (2026-12-07, решение пользователя: чаша на 2,7 м, с земли не достать): ковшовый подъёмник у западной
# стенки шкафа (AP.press_skip → ../smelter_2/skip_kit.py). Узлы skip (каретка), skip_bucket (бадья на шарнире);
# пустышки skip_low / skip_high / load. Наверху бадья опрокидывается на восток в чашу через короткий носок feed_tray.
# use перенесён к бадье (герой лицом на запад), пороховой тубус — за приёмник (северо-восток).
#
#   art/source/lib/brun.sh art/source/ammo_press_4/build_ammo_press_4.py                  (→ ammo_press_4.blend)
#   art/source/lib/brun.sh -f art/source/ammo_press_4/ammo_press_4.blend art/source/ammo_press_4/export_ammo_press_4.py
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/ammo_press_4.glb cells=3x2 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/ammo_press_4.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'ap_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'ammo_press_2'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, sepxyz
import ap_kit as AP

K.reset()
K.hq()
K2.install_hq()
AP.install()
B = K.Building('ammo_press_4', cells=(3, 2))
rnd = random.Random(64)
B.node('Details')
RAW_T, RAW_L, RAW_D = K.HQ['raw_tube'], K.HQ['raw_lathe'], K.HQ['raw_disc']

SL = 0.1
CX, CY, W, D, H = -0.4, 0.24, 1.6, 1.12, 1.8
ZT = SL + H
XL, XR, YF, YB = CX - W / 2, CX + W / 2, CY - D / 2, CY + D / 2
SHN = K2.sheen('#B8BCE0', 0.3, 0.72, 0.98)

_ln = AP.rects_mask([(-1.36, 1.82, -0.94, -0.88), (-1.36, -1.30, -0.94, 0.98), (1.76, 1.82, -0.94, 0.98)], 'x', 'y', 0.004)


def line_w(nt, p, n, c):                                    # белая линия зоны на плите, местами стёрта
    w = maprange(nt, AP.noise(nt, p, 3.0, 2.0, (1.0, 4.0, 2.0)), 0.38, 0.5, 0.15, 0.85)
    return mixc(nt, fm(nt, 'MULTIPLY', _ln(nt, p), w), c, hx('#E6E8E6'))


m_slab = K2.mat_x('slab_c', name='B_slab4', dirt=0.15, fade=0.2, spec=AP.INK,
                  extra=line_w)
m_graph = K2.mat_x('graph_s')
m_core = K2.mat_x('graph_s', name='B_graph_core', extra=AP.ribs('z', 0.07, '#15171A', 0.45))
m_steel = K2.mat_x('steel_t', dirt=0.0, extra=K2.chain(K2.roll_streaks('x'), K2.sheen('#FFFFFF', 0.35, 0.72, 0.97)))
m_rub = K.mat('rubber')
m_blk = K.mat('hz_k')
m_brass = K2.mat_x('brass_f', name='B_brass_case', dirt=0.0, fade=0.1, extra=K2.sheen('#FFF0C0', 0.45, 0.7, 0.97))
m_mouth = K2.mat_x('lead', name='B_case_mouth', spec=dict(lo=0.1), dirt=0.0)

# ---------- экран и огни: один светящийся материал AP4Ind; на экране горят шкалы, остальное — тёмное стекло ----------
SCX, SCZ, SCW, SCH = CX + 0.42, 1.235, 0.48, 0.165           # экран пульта (в проекции XZ)
bars = []
for k, hh in enumerate((0.5, 0.75, 1.0, 0.85, 0.6, 0.9, 0.4)):
    x = SCX - SCW / 2 + 0.03 + k * 0.034
    bars.append((x, x + 0.022, SCZ - SCH / 2 + 0.02, SCZ - SCH / 2 + 0.02 + hh * (SCH - 0.045)))
for k, ww in enumerate((0.15, 0.11, 0.15)):
    z = SCZ + SCH / 2 - 0.045 - k * 0.043
    bars.append((SCX + 0.05, SCX + 0.05 + ww, z, z + 0.022))
lit = AP.rects_mask(bars, soft=0.002)
scr = AP.rects_mask([(SCX - SCW / 2 - 0.02, SCX + SCW / 2 + 0.02, SCZ - SCH / 2 - 0.02, SCZ + SCH / 2 + 0.02)])
scr_y = AP.band_mask('y', YF - 0.5, YF - 0.05)


def off_mask(nt, p):                                        # 1 — тёмное стекло экрана
    return fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', scr(nt, p), scr_y(nt, p)), fm(nt, 'SUBTRACT', 1.0, lit(nt, p)))


m_ind = K2.mat_x('white_pc2', name='AP4Ind', emit=('#DDF2FF', 3.0), dirt=0.0, spec=AP.INK,
                 extra=lambda nt, p, n, c: mixc(nt, off_mask(nt, p), c, hx('#10161C')))
_nt = m_ind.node_tree
_p = AP.texco_obj(_nt)
_nt.links.new(mixc(_nt, off_mask(_nt, _p), hx('#DDF2FF'), (0, 0, 0, 1)), _nt.nodes['TOON'].inputs['Emit'])

# ---------- плита ----------
B.add('slab', K.box((3.33, 2.1, SL), (0.235, 0.03, SL / 2), r=0.02), m_slab)
B.add('skip_pad', K.box((0.69, 1.95, 0.03), (-1.775, -0.375, 0.015), r=0.008), m_slab)

# ---------- бронешкаф: графитовое нутро, листы с вырезами, цоколь, верхняя плита, уголки ----------
B.add('cabinet_core', K.box((W - 0.09, D - 0.09, H - 0.1), (CX, CY, SL + H / 2)), m_core)
he = [(CY + s * 0.235, z, 0.15) for z in (0.55, 1.02, 1.49) for s in (-1, 1)]
he_l = [(CY - 0.27 + 0.27 * i, 0.62, 0.1) for i in range(3)] + [(CY - 0.27 + 0.27 * i, 1.46, 0.1) for i in range(3)]
hf = [(CX - 0.6 + 0.4 * i, 0.5, 0.11) for i in range(4)]


TOP = K2.sheen('#C8D0DC', 0.35, 0.55, 0.85)                # верхние грани и кромки ловят свет (металл, а не крашеное дерево)


def ti_mat(nm, key, *ex, spec=None, **kw):
    """титан: штрих шлифовки мелкий и прямой вдоль одной оси, слабый; фиолет — только отлив у вырезов (heat_halo)"""
    return K2.mat_x(key, name=nm, dirt=0.3, fade=0.25, z=(0.1, 0.45), spec=dict(spec or {}),
                    extra=K2.chain(AP.brushed('z' if key.endswith('z') else 'x', 0.07, k=0.012, scale=80.0), *ex, SHN, TOP), **kw)


z0, z1 = SL + 0.13, ZT - 0.07
# восток: три ряда вырезов; запад: два ряда
B.add('plate_e', AP.holed_plate(YF + 0.05, YB - 0.05, z0, z1, he, XR + 0.005, 1, 'Y', seg=48), ti_mat('B_ti_e', 'ti_apz', AP.heat_halo(he, 'y', 'z')))
B.add('plate_w', AP.holed_plate(YF + 0.05, YB - 0.05, z0, z1, he_l, XL - 0.005, -1, 'Y', seg=16), ti_mat('B_ti_w', 'ti_apz', AP.heat_halo(he_l, 'y', 'z')), uvw=0.6)
# фасад: нижний лист с рядом вырезов, дверца с трафаретом слева, лист пульта справа
B.add('plate_f', K.merge(AP.holed_plate(XL + 0.05, XR - 0.05, z0, 0.72, hf, YF - 0.005, -1, 'X')), ti_mat('B_ti_f', 'ti_ap', AP.heat_halo(hf, 'x', 'z')))
ST_W = 0.66
m_door = ti_mat('B_ti_door', 'ti_ap', AP.decal_xz(AP.stencil_bars('ap4_stencil', '#E9ECEC', 5, emblem=True), XL + 0.11, 1.28, ST_W, ST_W / 2), spec=AP.INK)
B.add('door', AP.holed_plate(XL + 0.05, CX + 0.03, 0.75, z1, [], YF - 0.015, -1, 'X', t=0.05), m_door, uvw=1.4)
B.add('plate_f2', AP.holed_plate(CX + 0.06, XR - 0.05, 0.75, z1, [], YF - 0.005, -1, 'X'), ti_mat('B_ti_f2', 'ti_ap'))
B.add('plate_b', AP.holed_plate(XL + 0.05, XR - 0.05, z0, z1, [], YB + 0.005, 1, 'X'), uvw=0.6, mats_=
      ti_mat('B_ti_b', 'ti_ap', lambda nt, p, n, c: AP.fan_grille(nt, p, c, (CX + 0.3, 1.2), 0.3)))
AP.rolled_m(B, 'frame', [*[K.box((0.1, 0.1, H - 0.1), (x, y, SL + H / 2), r=0.02) for x in (XL + 0.03, XR - 0.03) for y in (YF + 0.03, YB - 0.03)],
                         K.box((W + 0.1, D + 0.1, 0.12), (CX, CY, SL + 0.06), r=0.02)], prefix='alloy')
B.add('deck', K.box((W + 0.08, D + 0.08, 0.08), (CX, CY, ZT - 0.03), r=0.02), ti_mat('B_ti_deck', 'ti_ap'))
# ручка-рычаг и петли дверцы
B.add('door_gear', K.merge(K.box((0.05, 0.05, 0.3), (CX - 0.06, YF - 0.065, 1.02), r=0.014), K.box((0.09, 0.03, 0.1), (CX - 0.06, YF - 0.03, 1.02), r=0.008),
                           *[K.box((0.07, 0.04, 0.14), (XL + 0.06, YF - 0.03, z), r=0.01) for z in (0.95, 1.58)]), m_steel, 'Details')
# пульт
con = K.box((0.62, 0.26, 0.42), (0, 0, 0), r=0.025)
con.transform(Matrix.Translation((SCX, YF - 0.1, 1.12)) @ Matrix.Rotation(math.radians(-22), 4, 'X'))
B.add('console', con, m_graph, uvw=1.3)
MC = Matrix.Translation((SCX, YF - 0.1, 1.12)) @ Matrix.Rotation(math.radians(-22), 4, 'X')
sc = K.merge(K.box((SCW, 0.012, SCH + 0.015), (0, -0.134, 0.07)))
sc.transform(MC)
bt = K.merge(*[RAW_D((-0.18 + 0.12 * k, -0.136, -0.11), 0.03, 0.025, 'Y', 16) for k in range(3)])
bt.transform(MC)
B.add('console_lights', sc, m_ind, 'Details', uvw=2.0)
B.add('console_keys', bt, m_ind, 'Details')
kn = K.merge(RAW_D((0.2, -0.145, -0.11), 0.045, 0.04, 'Y', 24))
kn.transform(MC)
B.add('console_knob', kn, m_steel, 'Details')

# ---------- вибробункер: барабан, пружинные стойки, холодное кольцо, чаша ----------
BX, BY, BZ = CX, CY, ZT + 0.3
B.add('bowl_drum', geo.move(RAW_L([(0.5, ZT), (0.5, ZT + 0.1), (0.42, ZT + 0.12), (0.42, BZ + 0.02)], 64, 'Z', None, None, False, False), Vector((BX, BY, 0))), m_graph)
ring = RAW_L([(0.506, ZT + 0.035), (0.506, ZT + 0.085)], 64, 'Z', None, None, False, False)
B.add('bowl_glow', geo.move(ring, Vector((BX, BY, 0))), m_ind)
leaf = []
for k in range(6):
    a = math.radians(60 * k + 15)
    b = K.box((0.16, 0.03, 0.24), (0, 0, 0), rot=(0, 18, 0))
    b.transform(Matrix.Translation((BX, BY, ZT + 0.2)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, -0.52, 0)))
    leaf.append(b)
B.add('bowl_springs', K.merge(*leaf), m_steel)
B.node('bowl', (BX, BY, BZ))
R = 0.86
m_bow = K2.mat_x('ti_ap', name='B_ti_bowl', dirt=0.0, fade=0.2, extra=K2.chain(AP.brushed('x', 0.07, k=0.012, scale=80.0), K2.z_band([BZ + 0.17], [BZ + 0.2], '#9CA2AE', 0.7), SHN))
m_bin = K2.mat_x('steel_t', name='B_bowl_in', dirt=0.0, fade=0.0, spec=dict(contrast=0.2, width=3.0, lo=0.15),
                 extra=K2.chain(lambda nt, p, n, c: mixc(nt, 0.8, c, hx('#4C525E')), AP.swirl((BX, BY), BZ - 1.0, 0.16)))
bowl = RAW_L([(0.45, BZ), (0.62, BZ + 0.02), (R - 0.04, BZ + 0.14), (R, BZ + 0.48), (R + 0.045, BZ + 0.48), (R + 0.045, BZ + 0.53), (R - 0.035, BZ + 0.53),
              (R - 0.075, BZ + 0.16), (0.6, BZ + 0.08), (0.0, BZ + 0.17)], 64, 'Z', [0, 0, 0, 0, 0, 0, 1, 1, 1], None, False, False)
geo.move(bowl, Vector((BX, BY, 0)))
B.add('bowl', bowl, [m_bow, m_bin], 'bowl')
A1 = math.radians(-10)                                      # конец дорожки — у жёлоба (восток)
TURNS = 2.0
m_trk = K2.mat_x('steel_t', name='B_track', dirt=0.0, fade=0.3, spec=dict(contrast=0.3), extra=K2.sheen('#FFFFFF', 0.3, 0.75, 0.98))
TZ0, TZ1 = BZ + 0.12, BZ + 0.46
B.add('bowl_track', AP.track((BX, BY), 0.665, R - 0.045, TZ0, TZ1, TURNS, A1 - 2 * math.pi * TURNS), m_trk, 'bowl')


def on_track(u):                                            # точка и касательная дорожки: u = витков до конца
    a = A1 - 2 * math.pi * u
    z = TZ1 - (TZ1 - TZ0) * u / TURNS
    return Vector((BX + 0.735 * math.cos(a), BY + 0.735 * math.sin(a), z)), Vector((-math.sin(a), math.cos(a), 0.0))


cs = []
for k in range(15):
    q, tg = on_track(0.03 + 0.043 * k)
    cs.append((q + Vector((0, 0, 0.034)) - tg * 0.06, tg))
for k in range(6):
    q, tg = on_track(1.08 + 0.05 * k + 0.02 * (k % 2))
    cs.append((q + Vector((0, 0, 0.034)) - tg * 0.06, tg))
B.add('bowl_cases', AP.cases(cs, 0.034, 0.13), [m_brass, m_mouth], 'bowl')
# насыпь гильз на дне (донца — нодами), сверху — россыпь
heap = RAW_L([(0.56, BZ + 0.07), (0.4, BZ + 0.16), (0.0, BZ + 0.225)], 64, 'Z', None, None, False, False)
B.add('bowl_heap', geo.move(heap, Vector((BX, BY, 0))), K2.mat_x('brass_f', name='B_brass_heap', dirt=0.0, fade=0.1, spec=dict(lo=0.12), extra=K2.chain(AP.brass_lumps(), K2.sheen('#FFF0C0', 0.4, 0.7, 0.97))), 'bowl')
ls = []
for k in range(8):
    a = k * 2.4
    r = 0.08 + 0.4 * math.sqrt(k / 8)
    aa = rnd.uniform(0, 6.28)
    ls.append((Vector((BX + r * math.cos(a), BY + r * math.sin(a), BZ + 0.225 - 0.16 * r + 0.03)), (math.cos(aa), math.sin(aa), rnd.choice((0.05, 0.12, 0.9)))))
B.add('bowl_load', AP.cases(ls, 0.034, 0.13), [m_brass, m_mouth], 'bowl')

# ---------- жёлоб от чаши к приёмнику (chute → rounds) ----------
P0 = Vector((BX + R - 0.02, BY - 0.14, BZ + 0.47))
P1 = Vector((1.22, -0.2, 1.22))
F, L = SH.beam_frame(tuple(P0), tuple(P1))                  # X — вдоль жёлоба, Z — вверх от дна
F0 = F.copy()
F0.translation = P0
if (F0.to_3x3() @ Vector((1, 0, 0))).dot(P1 - P0) < 0:
    F0 = F0 @ Matrix.Rotation(math.pi, 4, 'Z')
eul = [math.degrees(v) for v in F0.to_euler()]
B.node('chute', tuple(P0))
ch = K.merge(K.box((L, 0.15, 0.016), (L / 2, 0, -0.008)), *[K.box((L, 0.014, 0.085), (L / 2, s * 0.08, 0.026)) for s in (-1, 1)],
             *[K.box((0.03, 0.19, 0.03), (L * t, 0, -0.03)) for t in (0.3, 0.68)])
ch.transform(F0)
B.add('chute', ch, K2.mat_x('steel_t', name='B_chute', dirt=0.0, extra=K2.sheen('#FFFFFF', 0.3, 0.7, 0.97)), 'chute')
PT = 0.2
AP.subnode(B, 'rounds', P0, 'chute', tuple(F0.to_euler()))
n = int(L / PT)
rb = AP.cases([((0.0 + k * PT - 0.07, 0, 0.036), (1, 0, 0)) for k in range(n)], 0.034, 0.13)
rb.transform(F0)
B.add('rounds', rb, [m_brass, m_mouth], 'rounds')
gate = K.box((0.24, 0.24, 0.17), (0.03, 0, 0.045), r=0.018)
gate.transform(F0)
B.add('chute_gate', gate, m_graph, 'chute')

# ---------- приёмник и стол: пеналы вольфрамовых ----------
QX, QY = P1.x + 0.06, P1.y - 0.03
B.add('receiver', K.box((0.42, 0.36, 0.34), (QX, QY, 1.14), r=0.025), ti_mat('B_ti_rcv', 'ti_ap', spec=None))
B.add('receiver_slot', K.merge(K.box((0.3, 0.012, 0.13), (QX, QY - 0.182, 1.07))), m_blk)
B.add('receiver_light', K.box((0.26, 0.012, 0.03), (QX, QY - 0.183, 1.22)), m_ind, 'Details')
OX, OY, OZ = 1.28, -0.52, 0.88
# столешница — светлая оцинковка: готовое (тёмные пеналы) контрастнее фона
B.add('out_table_top', K.box((0.8, 0.92, 0.05), (OX, OY + 0.12, OZ - 0.025), r=0.01),
      K2.mat_x('zinc_p', name='B_zinc_top', dirt=0.1, extra=K2.chain(AP.brushed('x', 0.06, k=1.0, scale=70.0), K2.sheen('#FFFFFF', 0.4, 0.72, 0.97))))
AP.rolled_m(B, 'out_table', [
                             *[K.box((0.06, 0.06, OZ - 0.05 - SL), (OX + dx, OY + 0.12 + dy, SL + (OZ - 0.05 - SL) / 2)) for dx in (-0.35, 0.35) for dy in (-0.41, 0.41)],
                             K.box((0.3, 0.26, 0.1), (QX, QY, 0.93)), K.box((0.7, 0.045, 0.045), (OX, OY + 0.12 + 0.41, 0.35))], prefix='alloy')
PW, PD, PH, ST = 0.34, 0.15, 0.1, 0.106
LAY = ((-0.18, -0.16), (0.18, -0.16), (0.0, 0.02))
m_pen = K2.mat_x('graph_s', name='B_penal', dirt=0.0, spec=AP.INK, fade=0.9, extra=AP.ribs('x', 0.034, '#16181B', 0.42))
m_foam = K2.mat_x('white_pc2', name='B_foam', dirt=0.0, fade=0.0, spec=dict(contrast=0.3), extra=lambda nt, p, n, c: mixc(nt, 0.35, c, hx('#CFCABB')))
m_lab = K2.mat_x('white_pc2', name='B_label', dirt=0.0)
m_wcase = K2.mat_x('steel_t', name='B_wcase', dirt=0.0, extra=K2.sheen('#FFFFFF', 0.4, 0.7, 0.97))
m_wtip = K2.mat_x('lead', name='B_wtip', dirt=0.0, spec=AP.INK, extra=lambda nt, p, n, c: mixc(nt, 0.8, c, hx('#1C1E22')))
B.node('out_boxes', (OX, OY, OZ))
K.HQ['bevel_seg'] = 1
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = OZ + s * ST
    AP.subnode(B, nd, (OX, OY, z), 'out_boxes')
    bx, la, lb, fo, rd = [], [], [], [], []
    for dx, dy in LAY:
        M = Matrix.Translation((OX + dx, OY + dy, z)) @ Matrix.Rotation(math.radians(rnd.uniform(-3, 3)), 4, 'Z')
        # открытый пенал (как значок ammo_w): графитовый короб, светлая пена, в ней три серых патрона с чёрными носиками
        for lst, bm_ in ((bx, K.box((PW, PD, PH), (0, 0, PH / 2), r=0.01)),
                         (fo, K.box((PW - 0.03, PD - 0.03, 0.012), (0, 0, PH - 0.002))),
                         (la, K.merge(*[K.box((0.03, 0.012, 0.04), (sx * 0.11, -PD / 2 - 0.004, PH * 0.62)) for sx in (-1, 1)])),
                         (lb, K.box((0.16, 0.005, 0.022), (0.0, -PD / 2 - 0.002, PH * 0.32))),
                         (rd, AP.cases([((-0.14, -0.04 + 0.04 * j, PH + 0.012), (1, 0, 0)) for j in range(3)], 0.016, 0.21, tip=0.06, seg=10))):
            bm_.transform(M)
            lst.append(bm_)
    B.add(nd, K.merge(*bx), m_pen, nd)
    B.add(nd + '_foam', K.merge(*fo), m_foam, nd)
    B.add(nd + '_rounds', K.merge(*rd), [m_wcase, m_wtip], nd)
    B.add(nd + '_latch', K.merge(*la), m_steel, nd)
    B.add(nd + '_label', K.merge(*lb), m_lab, nd)
K.HQ['bevel_seg'] = 2

# ---------- мачта датчика, кабели, пороховой тубус ----------
MX, MY = XL - 0.1, YB + 0.14
AP.rolled_m(B, 'mast', [K.box((0.06, 0.06, 2.95), (MX, MY, SL + 1.475), r=0.01), *[K.box((0.2, 0.2, 0.04), (MX + 0.07, MY - 0.07, z)) for z in (0.6, 1.6)]], prefix='alloy')
B.add('mast_head', geo.move(RAW_L([(0.08, 0.0), (0.08, 0.04), (0.06, 0.05)], 32, 'Z', None, None, False, False), Vector((MX, MY, 3.05))), m_graph)
B.add('mast_light', geo.move(RAW_L([(0.06, 0.05), (0.06, 0.15), (0.045, 0.17), (0.0, 0.175)], 32, 'Z', None, None, False, False), Vector((MX, MY, 3.05))), m_ind)
B.add('cables', K.merge(RAW_T(K2.spline([(CX - 0.35, YB + 0.02, 0.5), (CX - 0.38, YB + 0.14, 0.42), (CX - 0.45, YB + 0.22, 0.15), (CX - 0.75, YB + 0.25, SL + 0.02)], 3), 0.035, 16),
                        RAW_T(K2.spline([(MX + 0.035, MY - 0.02, 2.9), (MX + 0.12, MY - 0.06, 2.3), (XL + 0.06, YB - 0.02, ZT + 0.02)], 3), 0.015, 8)), m_rub, 'Details')
TX, TY = 1.35, 0.72
m_tub = K2.mat_x('olive_p', name='B_olive_tube', z=(0.1, 0.3), dirt=0.4, spec=AP.INK, extra=K2.z_band([0.52], [0.56], '#E4E0D2', 0.85))
B.add('powder_tube', geo.move(RAW_L([(0.165, SL), (0.165, 0.62), (0.185, 0.62), (0.185, 0.74), (0.16, 0.765), (0.0, 0.77)], 64,
                                    'Z', None, None, False, False), Vector((TX, TY, 0))), m_tub)
B.add('tube_grip', K.merge(K.box((0.2, 0.035, 0.03), (TX, TY, 0.83), r=0.008), *[K.box((0.03, 0.035, 0.06), (TX + s * 0.085, TY, 0.79)) for s in (-1, 1)]), m_steel, 'Details')

# ---------- подъёмник сырья: бадья у земли, направляющие, носок в чашу ----------
sk_m = dict(steel_d=K2.mat_x('alloy_mz', name='B_alloy_skip', spec=dict(hi=1.6)), iron_c=K2.mat_x('alloy_my', name='B_alloy_rail', spec=dict(hi=1.6)),
            steel_l=m_steel, hz_y=m_lab, hz_k=m_blk, rubber=m_rub)
m_bkt = K2.mat_x('zinc_p', name='B_zinc_skip', dirt=0.15, extra=K2.chain(AP.brushed('x', 0.06, k=1.0, scale=70.0), K2.sheen('#FFFFFF', 0.4, 0.72, 0.97)))
HL, HH = (-1.49, -0.9, 0.86), (-1.49, BY, 3.02)
sk = AP.press_skip(B, sk_m, m_bkt, HL, HH, m_graph, supports=((0.42, 0.0), (0.72, 0.0), (1.0, 0.0)), ties=(0.25, 0.55, 0.85),
                   top_ext=0.45, winch_dy=0.16)
# распорка к раме шкафа — под рельсами, вне пути каретки
_q = sk['Q0'].lerp(sk['Q1'], 0.72)
B.add('skip_tie', K.beam((sk['xc'] + 0.09, _q.y, _q.z - 0.28), (XL, _q.y, _q.z - 0.28), 0.05, 0.05), sk_m['steel_d'])
print('SKIP', sk['theta'], sk['Pf'], sk['Pt'], sk['mouth'])
# графитовый пояс на южном (видимом) боку бадьи с холодной белой полосой — тот же знак, что на пеналах и пульте
B.add('skip_band', K.box((0.36, 0.012, 0.11), (HL[0] - 0.22, HL[1] - 0.184, HL[2] + 0.095)), m_graph, 'skip_bucket')
B.add('skip_band_light', K.box((0.26, 0.012, 0.028), (HL[0] - 0.22, HL[1] - 0.19, HL[2] + 0.095)), m_ind, 'skip_bucket')
TP0, TP1 = (HH[0] + 0.08, BY, HH[2] - 0.18), (BX - R + 0.1, BY, BZ + 0.56)
B.add('feed_tray', AP.channel(TP0, TP1, w=0.3, h=0.07, t=0.016), m_bkt, keep_bottom=1)
# стойки носка — от рамы шкафа, восточнее пути бадьи и западнее чаши
B.add('feed_tray_arm', K.merge(*[K.beam((XL, BY + s * 0.17, ZT - 0.12), (TP0[0] + 0.05, BY + s * 0.17, TP0[2] - 0.045), 0.035, 0.035) for s in (-1, 1)]),
      sk_m['steel_d'], keep_bottom=1)

# ---------- пустышки ----------
# use — у бадьи, герой лицом на запад: не стоит перед бадьёй, пультом и выдачей
B.empty('use', (-0.95, -1.18, 0), (0, 0, 250))
B.empty('bubble', (-0.8, -0.2, 3.6))
B.empty('ready', (OX, OY - 0.08, 1.75))
B.empty('fx_bowl', (BX, BY, BZ + 0.75))

# висит выше глаз героя: днища видно на уровне земли — не удалять
for _o in B.it.parts:
    if _o.name.split('.', 1)[-1] in ('bowl', 'chute', 'chute_gate', 'receiver', 'deck', 'mast_head', 'console'):
        _o['keep_bottom'] = 1
AP.autocull(B, skip=('cabinet_core',))
KP.tris_by_node(B)
AP.part_tris(B)
B.save(os.path.join(HERE, 'ammo_press_4.blend'))
