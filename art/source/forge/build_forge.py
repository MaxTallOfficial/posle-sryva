# Кузница — forge (Каталог 2.4; ТЗ): низкий кузнечный горн-стол из блоков с закопчённым колпаком-зонтом и
# короткой трубой сквозь кровлю, ручные мехи-гармошка, наковальня на пне, бочка для закалки, двускатный навес из
# светлых досок, вывеска-подкова из жести на цепях; у правой стойки — стойка с крюками для готового (out_rack).
# Площадка 5 × 4 м → 3 × 3 клетки = 4,5 × 4,5 м; высота 4 м с трубой.
# Навес — односкатный над задней половиной (стойка, уголь), горн стоит перед ним: жар виден игровой камере.
# Тона: светлый навес и блоки горна / чёрная наковальня, закопчённый зонт / оранжевый жар горна.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче, бюджет 4–9 тыс.;
# стропила и обрешётка под навесом, заплата из профлиста на кровле, подкосы и камни-опоры у стоек, кладка горна
# вперевязку из шлакоблока, сопло мехов и фурма-труба, кольца на трубе, бочка с обручами, клещи у пня, точило на
# станке у бочки, лопата в угольном ящике.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/forge/build_forge.py                                   (→ forge.blend)
#   $T/brun.sh -f art/source/forge/forge.blend art/source/forge/export_forge.py   (→ art/export/forge.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/forge.glb cells=3x3 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/forge.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('forge', cells=(3, 3))
K.PAL['block'] = ('concrete_cinder', '#ABA79C', 0.3, 0.8, dict(under='#8A867C', fade='#BAB6AC'), {})
K.PAL['leather'] = ('rubber_black', '#6A4A34', 0.0, 0.4, dict(under='#4E3626', fade='#7E5C42'), {})
m = K.mats('plank', 'old', 'old_h', 'dark', 'block', 'soot', 'steel', 'rust', 'bark', 'endgrain', 'leather',
           'corr', 'stone', 'glass')
m['glow'] = K.mat('soot', name='ForgeGlow', emit=('#FF7A1E', 3.0))
rnd = random.Random(31)

# ---------- навес над задней половиной: односкатный, высокий край спереди ----------
# горн с зонтом и трубой стоит перед навесом — жар и труба видны игровой камере, под навесом — стойка с готовым
XP, YF, YB, ZE, ZB = 1.95, 0.75, 2.05, 3.0, 2.6
posts = [K.beam((x, YF, 0), (x, YF, ZE), 0.14, r=0.012) for x in (-XP, XP)]
posts += [K.beam((x, YB, 0), (x, YB, ZB), 0.14, r=0.012) for x in (-XP, XP)]
posts += [K.beam((x, y, z0), (x + s_ * 0.45, y, z0 + 0.45), 0.07, r=0.006)            # подкосы под балки
          for x, s_ in ((-XP, 1), (XP, -1)) for (y, z0) in ((YB, ZB - 0.6),)]
B.add('posts', K.merge(*posts), m['old'])
B.add('footings', K.merge(*[K.box((0.3, 0.3, 0.12), (x, y, 0.06), r=0.03, rot=(0, 0, 10 * i))
                            for i, (x, y) in enumerate(((-XP, YF), (XP, YF), (-XP, YB), (XP, YB)))]), m['stone'])
B.add('beams', K.merge(K.beam((-XP - 0.15, YF, ZE - 0.06), (XP + 0.15, YF, ZE - 0.06), 0.13),
                       K.beam((-XP - 0.15, YB, ZB - 0.06), (XP + 0.15, YB, ZB - 0.06), 0.13),
                       *[K.beam((x, YF, ZE - 0.6), (x + s_ * 0.5, YF, ZE - 0.1), 0.07) for x, s_ in ((-XP, 1), (XP, -1))]),
      m['old_h'])
slope = (ZB - ZE) / (YB - YF)
y0, y1 = YF - 0.25, YB + 0.18
roof = []
n = 11
W = 2 * XP + 0.3
for i in range(n):
    w = W / n
    x = -W / 2 + w / 2 + i * w
    roof.append(K.beam((x, y0, ZE + (y0 - YF) * slope + 0.03), (x, y1, ZE + (y1 - YF) * slope + 0.03), w - 0.012, 0.035))
B.add('roof', K.merge(*roof), K.mat('plank_y'))
# стропила по скату (видны снизу и с торцов) и прижимные планки сверху
raf = [K.beam((x, y0 + 0.05, ZE + (y0 + 0.05 - YF) * slope - 0.04), (x, y1 - 0.05, ZE + (y1 - 0.05 - YF) * slope - 0.04),
              0.06, 0.09, r=0.006) for x in (-XP, -XP / 3, XP / 3, XP)]
raf += [K.beam((-W / 2, y, ZE + (y - YF) * slope + 0.07), (W / 2, y, ZE + (y - YF) * slope + 0.07), 0.06, 0.025,
               r=0.005) for y in (y0 + 0.12, y1 - 0.12)]
B.add('rafters', K.merge(*raf), m['old_h'])
# заплата из профлиста поверх досок (рёбра — геометрия)
Mp = (Matrix.Translation((-0.9, YF + 0.05, ZE + 0.05 * slope + 0.075)) @
      Matrix.Rotation(math.atan(slope), 4, 'X') @ Matrix.Rotation(math.radians(4), 4, 'Z'))
B.add('roof_patch', K.corrugated(1.1, 0.95, Mp, period=0.13, height=0.03), m['corr'])

# ---------- горн-стол из блоков, колпак-зонт, труба ----------
HX, HY, HW, HD, HH = -0.75, -0.05, 1.3, 0.95, 0.78
blocks = []
for k in range(4):                                  # кладка вперевязку: в чётных рядах 3 блока, в нечётных — 2 + две половинки
    z = 0.1 + k * 0.19
    xs = ([(-HW / 3, HW / 3), (0, HW / 3), (HW / 3, HW / 3)] if k % 2 == 0 else
          [(-HW / 2 + HW / 12, HW / 6), (-HW / 6 + 0.0, HW / 3), (HW / 6, HW / 3), (HW / 2 - HW / 12, HW / 6)])
    for (cx, w) in xs:
        blocks.append(K.box((w - 0.014, HD, 0.18), (HX + cx, HY, z), r=0.012))
B.add('hearth', K.merge(*blocks), m['block'])
B.add('hearth_top', K.box((HW + 0.06, HD + 0.06, 0.06), (HX, HY, HH + 0.03), r=0.01), m['soot'])
B.node('forge_glow', (HX, HY - 0.05, HH + 0.06))
coals = geo.bm_ico(0.24, 2, squash=0.3)
geo.move(coals, Vector((HX, HY - 0.05, HH + 0.06)))
B.add('coals', coals, m['glow'], 'forge_glow')
# зонт — усечённая пирамида
bm = bmesh.new(); geo.layers(bm)
lo = [(-0.7, -0.55), (0.7, -0.55), (0.7, 0.55), (-0.7, 0.55)]
hi_ = [(-0.18, -0.18), (0.18, -0.18), (0.18, 0.18), (-0.18, 0.18)]
z0, z1 = 1.65, 2.3
L = [bm.verts.new((HX + x, HY + y, z0)) for x, y in lo]
U = [bm.verts.new((HX + x, HY + y, z1)) for x, y in hi_]
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new((L[i], L[j], U[j], U[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for f in bm.faces:
    f.normal_update()
    if (f.calc_center_median() - Vector((HX, HY, (z0 + z1) / 2))).dot(f.normal) < 0:
        f.normal_flip()
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.02)
B.add('hood', K.merge(bm, K.cyl((HX, HY, z1), (HX, HY, 4.0), 0.14),
                      *[K.cyl((HX, HY, z), (HX, HY, z + 0.05), 0.155) for z in (2.75, 3.4)],     # стыки колен
                      K.box((1.46, 1.16, 0.05), (HX, HY, z0 - 0.02), r=0.01),                    # обвязка зонта
                      *[K.beam((HX + sx * 0.66, HY + sy * 0.5, z0), (HX + sx * 0.6, HY + sy * 0.45, HH + 0.06), 0.03)
                        for sx in (-1, 1) for sy in (-1, 1)]), m['soot'])
cap = geo.bm_lathe([(0.0, 0.18), (0.26, 0.0), (0.24, -0.01), (0.0, 0.15)], seg=64)
geo.move(cap, Vector((HX, HY, 4.08)))
B.add('pipe_cap', cap, m['corr'])

# ---------- мехи-гармошка слева от горна ----------
BX, BY, BZ = HX - 1.0, HY - 0.05, 0.62
B.add('bellows_stand', K.merge(K.beam((BX - 0.25, BY, 0), (BX - 0.25, BY, BZ - 0.06), 0.07),
                               K.beam((BX + 0.25, BY, 0), (BX + 0.25, BY, BZ - 0.06), 0.07),
                               K.beam((BX - 0.3, BY, BZ - 0.08), (BX + 0.3, BY, BZ - 0.08), 0.08),
                               K.beam((BX, BY - 0.18, 0.2), (BX, BY + 0.18, 0.2), 0.05)), m['dark'])
# фурма: труба от сопла мехов в бок горна
B.add('tuyere', K.merge(K.cyl((BX + 0.36, BY, BZ + 0.05), (HX - HW / 2 + 0.05, BY, HH - 0.12), 0.045),
                        K.cyl((HX - HW / 2 - 0.04, BY, HH - 0.115), (HX - HW / 2 + 0.01, BY, HH - 0.115), 0.075)),
      m['steel'], smooth=True)
B.node('bellows', (BX + 0.3, BY, BZ))           # шарнир у сопла: верхняя доска качается вокруг оси Y
B.add('bellows_body', K.merge(K.box((0.72, 0.4, 0.03), (BX - 0.05, BY, BZ)),
                              IT.xf(K.box((0.72, 0.4, 0.03), (0, 0, 0)),
                                    Matrix.Translation((BX - 0.05, BY, BZ + 0.1)) @ Matrix.Rotation(math.radians(-10), 4, 'Y'))),
      m['old_h'], 'bellows')
B.add('bellows_leather', K.merge(*[IT.xf(K.box((0.66 - 0.05 * k - 0.03 * (k % 2), 0.42 + 0.03 * (k % 2), 0.022),
                                               (0, 0, 0), r=0.008),
                                         Matrix.Translation((BX - 0.08 + 0.025 * k, BY, BZ + 0.02 + k * 0.018)) @
                                         Matrix.Rotation(math.radians(-2 - 1.6 * k), 4, 'Y')) for k in range(5)]),
      m['leather'], 'bellows')
noz = geo.bm_lathe([(0.0, 0.0), (0.07, 0.0), (0.045, 0.16), (0.0, 0.16)], seg=64, axis='X')
geo.move(noz, Vector((BX + 0.28, BY, BZ + 0.05)))
B.add('bellows_nozzle', noz, m['steel'], 'bellows', smooth=True)
B.add('bellows_handle', K.beam((BX - 0.38, BY, BZ + 0.15), (BX - 0.5, BY, BZ + 0.55), 0.04), m['dark'], 'bellows')

# ---------- наковальня на пне ----------
AX, AY = 0.45, -1.05
B.add('stump', K.merge(K.log((AX, AY, 0.0), (AX, AY, 0.62), 0.26, seed=7)), [m['bark'], m['endgrain']], smooth=True)
# клещи прислонены к пню
B.add('tongs', K.merge(*[K.tube([(AX - 0.3 + d, AY - 0.12, 0.02), (AX - 0.26 + d * 0.3, AY - 0.15, 0.4),
                                 (AX - 0.24, AY - 0.17, 0.5)], 0.012) for d in (-0.03, 0.03)]), m['steel'], smooth=True)
B.node('anvil', (AX, AY, 0.62))
anv = [K.box((0.34, 0.22, 0.08), (AX, AY, 0.66)), K.box((0.18, 0.14, 0.12), (AX, AY, 0.76)),
       K.box((0.46, 0.17, 0.1), (AX, AY, 0.87), r=0.01)]
horn = IT.bm_sweep([Vector((AX + 0.22, AY, 0.88)), Vector((AX + 0.34, AY, 0.89)), Vector((AX + 0.44, AY, 0.9))],
                   0.07, 0.05, seg=64, up=(0, 0, 1))
for v in horn.verts:
    t = (v.co.x - (AX + 0.22)) / 0.22
    if t > 0:
        c = Vector((v.co.x, AY, 0.89))
        v.co = c + (v.co - c) * max(0.12, 1 - t * 0.88)
anv.append(horn)
B.add('anvil', K.merge(*anv), m['soot'], 'anvil')
B.add('anvil_feet', K.merge(*[K.box((0.1, 0.07, 0.04), (AX + sx * 0.17, AY + sy * 0.11, 0.64), r=0.01)
                             for sx in (-1, 1) for sy in (-1, 1)]), m['soot'], 'anvil')
B.add('hammer', K.box((0.06, 0.13, 0.06), (AX - 0.12, AY + 0.04, 0.95), r=0.01), m['steel'], 'anvil')
B.add('hammer_handle', K.cyl((AX - 0.12, AY + 0.1, 0.95), (AX - 0.1, AY + 0.04 - 0.32, 0.93), 0.017), m['dark'], 'anvil',
      smooth=True)

# ---------- бочка для закалки ----------
QX, QY = -1.55, -1.2
barrel = geo.bm_lathe([(0.0, 0.0), (0.27, 0.0), (0.28, 0.35), (0.27, 0.7), (0.24, 0.7), (0.24, 0.62), (0.0, 0.62)],
                      seg=64)
geo.move(barrel, Vector((QX, QY, 0)))
B.add('quench_barrel', barrel, m['rust'], smooth=True)
B.add('quench_water', K.disc((QX, QY, 0.62), 0.245, 0.01, 'Z'), m['glass'], smooth=True)
B.add('barrel_hoops', K.merge(*[K.disc((QX, QY, z), r, 0.035, 'Z') for z, r in ((0.12, 0.282), (0.58, 0.282))]),
      m['soot'], smooth=True)
# точило: круг на козлах с ручкой — у бочки справа
GX, GY = -0.85, -1.35
B.add('grind_stand', K.merge(*[K.beam((GX + sx * 0.18, GY + sy * 0.12, 0), (GX + sx * 0.1, GY, 0.55), 0.05, r=0.005)
                               for sx in (-1, 1) for sy in (-1, 1)],
                             K.beam((GX - 0.2, GY, 0.55), (GX + 0.2, GY, 0.55), 0.06, r=0.006)), m['old'])
B.add('grind_wheel', K.disc((GX, GY, 0.82), 0.22, 0.07, 'X'), m['stone'], smooth=True)
B.add('grind_axle', K.merge(K.cyl((GX - 0.17, GY, 0.82), (GX + 0.2, GY, 0.82), 0.018),
                            K.cyl((GX + 0.2, GY, 0.82), (GX + 0.2, GY - 0.12, 0.82), 0.014),
                            K.cyl((GX + 0.2, GY - 0.12, 0.82), (GX + 0.3, GY - 0.12, 0.82), 0.02),
                            *[K.beam((GX + sx * 0.15, GY, 0.55), (GX + sx * 0.15, GY, 0.84), 0.04) for sx in (-1, 1)]),
      m['steel'], smooth=True)

# ---------- стойка с крюками (out_rack) у правой передней стойки ----------
RX, RY = 1.3, 1.45
B.add('rack', K.merge(K.beam((RX - 0.55, RY, 0), (RX - 0.55, RY, 1.9), 0.08, r=0.008),
                      K.beam((RX + 0.45, RY, 0), (RX + 0.45, RY, 1.9), 0.08, r=0.008),
                      K.beam((RX - 0.6, RY, 1.75), (RX + 0.5, RY, 1.75), 0.08, r=0.008),
                      K.beam((RX - 0.6, RY, 0.5), (RX + 0.5, RY, 0.5), 0.06, r=0.006),
                      *[K.beam((RX + sx * 0.5 - sx * 0.05, RY + 0.35, 0), (RX + sx * 0.5 - sx * 0.05, RY, 1.2), 0.06, r=0.006)
                        for sx in (-1, 1)]), m['old'])
hooks = []
for i in range(3):
    x = RX - 0.32 + i * 0.32
    hooks.append(IT.bm_sweep([Vector(p) for p in ((x, RY - 0.04, 1.75), (x, RY - 0.13, 1.64),
                                                  (x, RY - 0.1, 1.55))], 0.012, seg=64, up=(1, 0, 0)))
B.add('hooks', K.merge(*hooks), m['steel'])
B.node('out_rack', (RX, RY - 0.12, 1.56))

# ---------- вывеска-подкова на цепях с переднего свеса ----------
SX = 0.9
B.node('sign', (SX, YF - 0.05, ZE - 0.12))
shoe = IT.bm_sweep([Vector((SX + 0.22 * math.cos(math.radians(a)), YF - 0.06, ZE - 0.62 + 0.24 * math.sin(math.radians(a))))
                    for a in range(-35, 216, 5)], 0.045, 0.012, seg=8, up=(0, 1, 0))      # плоская полоса жести
B.add('sign', K.merge(shoe), m['rust'], 'sign')
links = []
for sx in (-0.16, 0.16):
    for k in range(4):                              # звенья — мелочь (Details-уровень), 12 × 6 сегментов
        t = K.HQ['raw_torus'](0.035, 0.007, seg=12, rseg=6)
        IT.xf(t, Matrix.Rotation(math.radians(90 * (k % 2)), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X'))
        geo.move(t, Vector((SX + sx, YF - 0.06, ZE - 0.11 - k * 0.075)))
        links.append(t)
B.add('sign_chains', K.merge(*links), m['steel'], 'sign')
# уголь в ящике у горна
cb = [K.box((0.5, 0.025, 0.25), (HX + 0.95, HY + 0.15 + sy * 0.19, 0.125)) for sy in (-1, 1)]
cb += [K.box((0.025, 0.4, 0.25), (HX + 0.95 + sx * 0.24, HY + 0.15, 0.125)) for sx in (-1, 1)]
cb += [K.box((0.5, 0.4, 0.02), (HX + 0.95, HY + 0.15, 0.01))]
B.add('coal_box', K.merge(*cb), m['old_h'])
B.add('shovel', K.merge(K.cyl((HX + 0.9, HY + 0.1, 0.25), (HX + 0.75, HY + 0.32, 1.05), 0.018),
                        K.box((0.2, 0.025, 0.24), (HX + 0.92, HY + 0.08, 0.22), r=0.008, rot=(-20, 10, 30))),
      m['steel'], smooth=True)
coal = geo.bm_ico(0.2, 2, squash=0.35)
geo.move(coal, Vector((HX + 0.95, HY + 0.15, 0.25)))
B.add('coal', coal, m['soot'])

# ---------- пустышки ----------
B.empty('worker_spot', (AX, AY + 0.6, 0), (0, 0, 0))      # кузнец за наковальней, лицом на юг, к камере
B.empty('use', (RX, RY - 0.95, 0), K.FACE_N)
B.empty('fx_sparks', (AX, AY, 0.93))
B.empty('quench', (QX, QY, 0.64))
B.empty('smoke', (HX, HY, 4.2))
B.empty('bubble', (0.0, 0.4, 4.4))
B.empty('ready', (RX - 0.1, YF - 0.5, 2.3))
for i in range(3):
    B.empty('out_rack_%d' % (i + 1), (RX - 0.32 + i * 0.32, RY - 0.13, 1.56))

B.save(os.path.join(HERE, 'forge.blend'))
