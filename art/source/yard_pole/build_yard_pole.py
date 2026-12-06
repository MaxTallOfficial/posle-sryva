# Столб у верстака — yard_pole (ТЗ 7.3, 2.4, 3.4; вместо дома): старый деревянный столб ЛЭП с подкосом и траверсой
# с фарфоровыми изоляторами; наверху солнечная панель и тонкая антенна с янтарным огоньком Опекуна (mast_light);
# ниже уличный рупор-громкоговоритель с вмятиной (radio_src); фонарь-«колокол» на изогнутом кронштейне в сторону
# верстака (lamp, к юго-западу); на высоте 1,3 м — серый электрощиток с ржавой дверцей (panel, door открыт навсегда);
# провод тянется к навесу верстака (узел wire — игра может спрятать, если верстак не рядом).
# Площадка 0,6 × 0,6 м → 1 × 1 клетка. Высота 6,5 м, антенна до 7,5 м. Износ «заброшенное». Фасад (дверца) — юг.
# Тона: выгоревшее серое дерево / тёмные кабели и кронштейны / акцент — жёлтый знак молнии на дверце,
# янтарный огонёк (свечение, только у Опекуна).
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq: столб, подкос, изоляторы, рупор, колпак фонаря, антенна,
# кабели), фаски в 2 сегмента, рисунок фактур ярче; когти-ступеньки монтёра по столбу, жестяная бирка с номером
# опоры, стяжной болт подкоса, рёбра изоляторов.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/yard_pole/build_yard_pole.py                                        (→ yard_pole.blend)
#   $T/brun.sh -f art/source/yard_pole/yard_pole.blend art/source/yard_pole/export_yard_pole.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/yard_pole.glb cells=1x1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/yard_pole.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('yard_pole', cells=(1, 1))
m = K.mats('old', 'dark', 'steel', 'steel_l', 'rust', 'enamel', 'glass', 'yellow', 'rubber', 'graphite')
m['amber'] = K.mat('yellow', name='GuardianAmber', emit=('#FFB547', 3.0))
m['lamp'] = K.mat('enamel', name='PoleLamp', emit=('#FFC36B', 0.0))
rnd = random.Random(21)
B.node('Details')

PR = 0.14                      # радиус столба (у земли), к верху 0,11
H = 6.5
TOP = Vector((0.03, 0.02, H))  # столб чуть завален
BOT = Vector((0.0, 0.0, -0.1))


def pr(z):
    return PR + (0.11 - PR) * (z - BOT.z) / (TOP.z - BOT.z)


def axis(z):
    return BOT.lerp(TOP, (z - BOT.z) / (TOP.z - BOT.z))


def on_pole(z, ang=0.0, out=0.0):
    t = (z - BOT.z) / (TOP.z - BOT.z)
    c = BOT.lerp(TOP, t)
    r = PR + (0.11 - PR) * t + out
    return Vector((c.x + r * math.cos(ang), c.y + r * math.sin(ang), z))


# ---------- столб, подкос, бандажи ----------
B.add('pole', K.log(BOT, TOP, PR, seed=3, seg=10, wobble=0.03), [m['old'], m['old']])
SB = Vector((0.42, 0.44, -0.05))                  # подкос с северо-востока
ST = on_pole(2.7, math.radians(45))
B.add('strut', K.log(SB, ST + Vector((0.0, 0.0, 0.05)), 0.1, seed=4, seg=8, wobble=0.04), [m['old'], m['old']])
bands = []
for z in (0.55, 2.62, 2.78):
    c = axis(z)
    bands.append(K.cyl((c.x, c.y, z), (c.x, c.y, z + 0.04), pr(z) + 0.012, 12))
B.add('bands', K.merge(*bands), m['steel'], 'Details', smooth=True)
# ступеньки монтёра: стальные штыри в шахматном порядке с 2,2 до 5 м (с востока и запада, не к камере)
steps = []
for k in range(6):
    z = 2.3 + k * 0.45
    ang = math.radians(0 if k % 2 else 180)
    p0 = on_pole(z, ang, -0.03)
    p1 = on_pole(z, ang, 0.17)
    steps.append(IT.bm_sweep([p0, p1 + Vector((0, 0, 0.02)), p1 + Vector((0, 0, 0.07))], 0.014, seg=64, cap0=False,
                             up=(0, 0, 1)))
B.add('steps', K.merge(*steps), m['steel'], smooth=True)
# бирка с номером опоры (жесть на двух гвоздях, к камере)
tp = on_pole(2.0, math.radians(-90), 0.005)
B.add('pole_tag', K.box((0.16, 0.012, 0.11), (tp.x, tp.y - 0.006, 2.0), r=0.004), m['yellow'], 'Details')

# ---------- траверса с изоляторами ----------
ZA = 5.95
ca = axis(ZA)
B.add('crossarm', K.beam((ca.x - 0.7, ca.y + 0.16, ZA), (ca.x + 0.7, ca.y + 0.16, ZA), 0.1, 0.12), m['dark'])
B.add('arm_braces', K.merge(K.beam((ca.x - 0.45, ca.y + 0.16, ZA - 0.04), (ca.x, ca.y + 0.14, ZA - 0.5), 0.05, 0.03),
                            K.beam((ca.x + 0.45, ca.y + 0.16, ZA - 0.04), (ca.x, ca.y + 0.14, ZA - 0.5), 0.05, 0.03)),
      m['steel'])
ins = []
for dx in (-0.6, -0.2, 0.6):
    p = geo.bm_lathe([(0.0, 0.0), (0.03, 0.0), (0.03, 0.04), (0.075, 0.06), (0.05, 0.1), (0.07, 0.13), (0.04, 0.17),
                      (0.0, 0.18)], seg=64)
    geo.move(p, Vector((ca.x + dx, ca.y + 0.16, ZA + 0.06)))
    ins.append(p)
B.add('insulators', K.merge(*ins), m['enamel'], smooth=True)
# оборванный провод свисает с левого изолятора
B.add('dead_wire', K.tube([(ca.x - 0.6, ca.y + 0.16, ZA + 0.2), (ca.x - 0.75, ca.y + 0.2, ZA - 0.3),
                           (ca.x - 0.72, ca.y + 0.3, ZA - 1.1), (ca.x - 0.6, ca.y + 0.32, ZA - 1.5)], 0.012, 4),
      m['rubber'], 'Details')

# ---------- солнечная панель на макушке ----------
pt = axis(H)
B.add('solar_mount', K.merge(K.beam((pt.x, pt.y, H - 0.25), (pt.x, pt.y - 0.12, H + 0.12), 0.05, 0.05),
                             K.box((0.1, 0.1, 0.08), (pt.x, pt.y, H + 0.02))), m['steel'])
SP = Matrix.Translation((pt.x, pt.y - 0.2, H + 0.2)) @ Matrix.Rotation(math.radians(-35), 4, 'X')
B.add('solar_frame', IT.xf(K.box((0.78, 0.52, 0.04), (0, 0, 0), r=0.008), SP), m['enamel'])
B.add('solar_cells', IT.xf(K.box((0.7, 0.44, 0.012), (0, 0, 0.022)), SP), m['glass'])

# ---------- антенна и огонёк Опекуна ----------
AX, AY = pt.x + 0.1, pt.y + 0.08
B.add('antenna', K.merge(K.cyl((AX, AY, H - 0.4), (AX, AY, 7.42), 0.016, 6),
                         K.cyl((AX, AY, H - 0.38), (AX, AY, H + 0.1), 0.03, 8)), m['graphite'])
B.add('ant_clamps', K.merge(K.beam((pt.x, pt.y, H - 0.3), (AX, AY, H - 0.3), 0.04, 0.04),
                            K.beam((pt.x, pt.y, H - 0.05), (AX, AY, H - 0.05), 0.04, 0.04)), m['steel'], 'Details')
B.node('mast_light', (AX, AY, 7.5))
B.add('mast_light', geo.bm_ico(0.09, sub=2), m['amber'], 'mast_light', smooth=True)
B.add('mast_cap', K.cyl((AX, AY, 7.4), (AX, AY, 7.44), 0.04, 8), m['graphite'], 'mast_light')

# ---------- рупор-громкоговоритель (смотрит на юг, чуть вниз), вмятина на раструбе ----------
ZH = 5.1
hp = on_pole(ZH, math.radians(-90))
horn = geo.bm_lathe([(0.0, -0.1), (0.07, -0.1), (0.07, 0.0), (0.05, 0.05), (0.07, 0.25), (0.13, 0.42),
                     (0.24, 0.55), (0.255, 0.56), (0.0, 0.56)], seg=14, axis='Z')
dent = Vector((0.16, 0.0, 0.45))
for v in horn.verts:
    d = (v.co - dent).length
    if d < 0.12:
        v.co -= Vector((1, 0, 0)) * (0.12 - d) * 0.5
HM = Matrix.Translation((hp.x, hp.y - 0.2, ZH)) @ Matrix.Rotation(math.radians(90 + 18), 4, "X") @ \
     Matrix.Rotation(math.radians(30), 4, 'Z')
horn.transform(HM)
B.add('horn', horn, m['steel_l'], smooth=True)
B.add('horn_bracket', K.merge(K.beam((hp.x, hp.y + 0.05, ZH), (hp.x, hp.y - 0.22, ZH), 0.05, 0.05),
                              K.cyl(axis(ZH - 0.03), axis(ZH + 0.03), pr(ZH) + 0.012, 12)),
      m['steel'])
B.empty('radio_src', tuple(HM @ Vector((0, 0, 0.6))))

# ---------- фонарь-«колокол» на изогнутом кронштейне к верстаку (юго-запад) ----------
ZL = 4.2
lp = on_pole(ZL, math.radians(-135))
d = Vector((-0.7071, -0.7071, 0))
arm_pts = [lp, lp + d * 0.35 + Vector((0, 0, 0.3)), lp + d * 0.8 + Vector((0, 0, 0.42)),
           lp + d * 1.15 + Vector((0, 0, 0.33)), lp + d * 1.25 + Vector((0, 0, 0.15))]
B.add('lamp_arm', K.merge(K.tube(arm_pts, 0.03, 8),
                          K.cyl(axis(ZL - 0.03), axis(ZL + 0.03), pr(ZL) + 0.012, 12),
                          K.beam(lp + Vector((0, 0, -0.35)), lp + d * 0.4 + Vector((0, 0, 0.28)), 0.04, 0.04)),
      m['steel'])
LP = lp + d * 1.25 + Vector((0, 0, 0.12))
B.node('lamp', tuple(LP))
shade = geo.bm_lathe([(0.0, 0.08), (0.06, 0.08), (0.08, 0.04), (0.2, -0.06), (0.26, -0.12), (0.25, -0.13),
                      (0.19, -0.08), (0.07, 0.02), (0.0, 0.03)], seg=16)
geo.move(shade, LP)
B.add('lamp_shade', shade, m['enamel'], 'lamp', smooth=True)
bulb = geo.bm_ico(0.06, sub=2)
geo.move(bulb, LP + Vector((0, 0, -0.06)))
B.add('lamp_bulb', bulb, m['lamp'], 'lamp', smooth=True)

# ---------- электрощиток (дверца открыта навсегда) ----------
ZP = 1.3
PW, PD, PH = 0.46, 0.2, 0.6
py = -PR - PD / 2 - 0.01
B.node('panel', (0.0, py, ZP))
B.add('panel_box', K.merge(K.box((PW, PD, PH), (0, py, ZP), r=0.015),
                           K.box((0.1, 0.06, 0.5), (0, -PR + 0.02, ZP))), m['steel_l'], 'panel')
B.add('panel_inside', K.box((PW - 0.05, 0.01, PH - 0.05), (0, py - PD / 2 - 0.001, ZP)), m['enamel'], 'panel')
brk = []
for row, z in enumerate((ZP + 0.12, ZP - 0.1)):
    brk.append(K.box((PW - 0.12, 0.03, 0.025), (0, py - PD / 2 - 0.012, z)))          # DIN-рейка
    for k in range(6 if row == 0 else 4):
        if row == 1 and k == 2:
            continue                                                                  # выдран автомат (плата взята)
        brk.append(K.box((0.045, 0.06, 0.1), (-0.15 + k * 0.058, py - PD / 2 - 0.035, z)))
B.add('breakers', K.merge(*brk), m['graphite'], 'panel')
B.add('panel_wires', K.merge(K.tube([(-0.08, py - PD / 2 - 0.04, ZP - 0.27), (-0.1, py - PD / 2 - 0.08, ZP - 0.36),
                                     (-0.02, py - PD / 2 - 0.05, ZP - 0.42)], 0.012, 4),
                             K.tube([(0.1, py - PD / 2 - 0.04, ZP - 0.27), (0.13, py - PD / 2 - 0.1, ZP - 0.33),
                                     (0.16, py - PD / 2 - 0.12, ZP - 0.4)], 0.012, 4)), m['rubber'], 'Details')
# дверца: шарнир слева, открыта на 115°; геометрия строится закрытой и поворачивается вокруг шарнира
HX, HY = -PW / 2, py - PD / 2 - 0.01
DOOR_OPEN = -115.0
B.node('door', (HX, HY, ZP), rot=(0, 0, DOOR_OPEN), parent='panel')
R = Matrix.Translation((HX, HY, 0)) @ Matrix.Rotation(math.radians(DOOR_OPEN), 4, 'Z') @ Matrix.Translation((-HX, -HY, 0))
door = K.box((PW, 0.02, PH), (0, HY - 0.01, ZP), r=0.006)
B.add('door', IT.xf(door, R), m['rust'], 'door')
sign = SH_tri = bmesh.new()
geo.layers(sign)
tv = [sign.verts.new(p) for p in ((-0.09, 0, ZP + 0.06), (0.09, 0, ZP + 0.06), (0.0, 0, ZP + 0.21))]
tb = [sign.verts.new((v.co.x, -0.006, v.co.z)) for v in tv]
sign.faces.new(tb)
sign.faces.new(list(reversed(tv)))
for i in range(3):
    j = (i + 1) % 3
    sign.faces.new((tv[i], tv[j], tb[j], tb[i]))
bmesh.ops.recalc_face_normals(sign, faces=sign.faces[:])
# знак — на правом боку щитка (к камере), не на дверце: дверца открыта влево и смотрит от камеры
sign.transform(Matrix.Translation((0, 0, ZP + 0.0)) @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Translation((0, 0, -ZP - 0.135)))
geo.move(sign, Vector((PW / 2 + 0.002, py, 0)))
bolt = K.merge(K.box((0.025, 0.006, 0.07), (0.008, HY - 0.028, ZP + 0.14), rot=(0, -25, 0)),
               K.box((0.025, 0.006, 0.07), (-0.004, HY - 0.028, ZP + 0.1), rot=(0, -25, 0)))
B.add('panel_sign', sign, m['yellow'], 'panel')

# ---------- кабель-канал от щитка вверх и провод к навесу верстака ----------
B.add('conduit', K.merge(K.cyl(on_pole(ZP + 0.3, math.radians(-60), 0.02), on_pole(ZL - 0.1, math.radians(-60), 0.02),
                               0.025, 6),
                         K.cyl(on_pole(ZL + 0.3, math.radians(-60), 0.02), on_pole(H - 0.3, math.radians(-60), 0.02),
                               0.02, 6)), m['rubber'], 'Details')
B.node('wire', tuple(on_pole(3.0, math.radians(-135))))
w0 = on_pole(3.0, math.radians(-135))
wpts = [w0]
end = Vector((-1.55, -1.55, 2.45))
for k in range(1, 9):
    t = k / 8
    p = w0.lerp(end, t)
    p.z -= math.sin(math.pi * t) * 0.35
    wpts.append(p)
B.add('wire', K.tube(wpts, 0.014, 5), m['rubber'], 'wire')

# ---------- пустышки ----------
B.empty('use', (0.0, -0.72, 0.0), K.FACE_N)
B.empty('bubble', (0.0, -0.3, 2.3))

B.save(os.path.join(HERE, 'yard_pole.blend'))
