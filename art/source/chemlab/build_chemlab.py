# Химлаборатория — chemlab (Каталог 2.4): мастерская химика. Будка из светлых блоков с тёмной плоской крышей; фасад —
# стена-витрина в стальной раме с наклонным верхом, как у лабораторного фонаря: с игровой камеры (45° сверху) сквозь
# него виден стол. Прозрачного стекла в игре нет, поэтому нижние проёмы открыты (только полоски-блики), верхний ряд
# наклонных проёмов — матовые стёкла. Внутри — белый кафель, стол с колбами из кварцевого стекла, фиолетовая жидкость
# с пузырьками мягко светится (рецепт: кварц). Справа — медный перегонный куб с куполом-«шлемом» на топке из блоков,
# «лебединая шея» идёт к змеевику над тёмной бочкой с водой (рецепт: медь), из крана бочки капает в бутыль; вытяжная
# труба до 5 м с фиолетовым налётом у колпака — из неё фиолетовый пар (запоминающаяся деталь); бурые подтёки под кубом;
# спереди — стеллаж с готовыми бутылями (out_rack); на крыше вывеска с колбой; дверь — в западной стене.
# Площадка (Предложение Каталога) 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м). Фасад — юг (−Y). Будка 3,0 м, труба 5,0 м.
# Круг качества: плитки Gemini через look (медный лист, оцинковка, литой бетон — с залеченным швом, шлакоблок,
# матовое стекло, бочка — тёмное дерево вдоль клёпок), кафель, заклёпки, жидкость и пузырьки — нодами; круглое 64
# (мелочь 32/16); бюджет ~10 000.
# Тона: светлые блоки / тёмная крыша и бочка / медь куба и змеевика.
# Подвижное: flasks (колбы — материал ChemGlow, светятся фиолетовым), fire (угли в топке — ChemFire),
# out_rack → out_rack_1…3; пустышки steam (над трубой), drip (капли из крана бочки), worker_spot (химик у куба).
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/chemlab/build_chemlab.py        (→ chemlab.blend)
#   art/source/lib/brun.sh -f art/source/chemlab/chemlab.blend art/source/chemlab/export_chemlab.py     (→ art/export/chemlab.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/chemlab.glb cells=3x3 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/chemlab.glb kind=building
# Залеченные плитки (copper_brushed, zinc_galvanized, concrete_poured) — art/source/assembly_rig_3/heal_tiles.py.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, combxyz

K.reset()
K.hq()
K2.install_hq()
TILE = lambda n: os.path.join(HERE, 'tiles', n)
RAW = K.HQ
K.PAL['copper_s'] = (TILE('copper_brushed'), '#C8713F', 0.35, 1.3, dict(under='#E09A68', fade='#DC8C5A'), dict(contrast=0.6, along='X', bump=0.12))
K.PAL['zinc'] = (TILE('zinc_galvanized'), '#A4ABB0', 0.1, 0.9, dict(under='#8E9498', fade='#B8BEC2'), dict(contrast=0.28, bump=0.08))
K.PAL['concrete_c'] = (TILE('concrete_poured'), '#C2BFB6', 0.2, 2.0, dict(under='#A19D94', fade='#CCC9C0'), dict(contrast=0.75, along='X'))
# блоки трёх видов вперемешку (раньше все в одинаковых порах — «в горошек»): мелкие редкие поры, крупные поры, гладкие
K.PAL['block_l'] = ('concrete_cinder', '#DDD8CA', 0.2, 0.9, dict(under='#B9B5AA', fade='#E6E2D6'), dict(contrast=0.36))
K.PAL['block_p'] = ('concrete_cinder', '#D8D3C5', 0.2, 1.9, dict(under='#B9B5AA', fade='#E2DED2'), dict(contrast=0.3, seed=0.4))
K.PAL['block_s'] = (TILE('concrete_poured'), '#DCD7C9', 0.2, 1.3, dict(under='#B9B5AA', fade='#E5E1D5'), dict(contrast=0.3, along='X'))
K.PAL['felt'] = ('rubber_black', '#474A4E', 0.2, 2.2, dict(under='#3A3C40', fade='#55585C'), dict(contrast=0.55))
K.PAL['frame'] = ('steel_millscale', '#3A4048', 0.2, 1.1, dict(under='#565C62', fade='#454B53'), dict(contrast=0.45, along='Z', bump=0.1))
K.PAL['door_g'] = ('paint_khaki_chipped', '#7F9296', 0.1, 0.9, dict(under='#5C6466', fade='#92A3A6'), dict(contrast=1.0))
K.PAL['water'] = ('glass_frosted', '#3F7E8E', 0.1, 0.9, dict(under='#3F7E8E', fade='#4C8C9C'), dict(contrast=0.8))
K.PAL['pane'] = ('glass_frosted', '#A9CFCB', 0.35, 0.9, dict(under='#A9CFCB', fade='#BBDAD6'), dict(contrast=0.9))
K.PAL['pharm'] = ('glass_frosted', '#7A4320', 0.1, 0.3, dict(under='#5E3218', fade='#8C5228'), dict(contrast=0.7))

X0, X1, Y0, Y1 = -2.10, 0.55, -0.50, 2.05
SL = 0.10                                          # плита
ZW, ZR = 1.66, 2.86                                # верх прямой витрины, низ крыши
YS = 0.42                                          # до какого y идёт наклонный фонарь
SX, SY = 1.40, 1.20                                # перегонный куб
BX, BY = 1.70, -0.48                               # бочка со змеевиком
TZ, TY = 0.95, 0.10                                # стол
PAD = 0.05                                         # площадка под кубом

B = K.Building('chemlab', cells=(3, 3))
m = K2.mats('graphite', 'steel_d', 'steel_l', 'black', 'plank', 'plank_y', 'iron_c', 'soot', 'rubber', 'zinc', 'pane', 'water')


def per_block(nt, p, n, c):
    """каждый блок — свой оттенок ±9 %"""
    g = nt.nodes.new('ShaderNodeNewGeometry')
    k = maprange(nt, g.outputs['Random Per Island'], 0.0, 1.0, 0.89, 1.07)
    return mixc(nt, 1.0, c, combxyz(nt, k, k, k), 'MULTIPLY')


def streaks(x0, x1, z0, z1, col='#6B4426', amt=0.8, yc=None):
    """бурые подтёки вниз от z1 к z0 между x0 и x1 (длинные языки разной длины)"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        t = noise(nt, combxyz(nt, fm(nt, 'ADD', x, y), 0.0, 0.0), 7.0, 2.0, (3.0, 1.0, 0.0))
        low = fm(nt, 'SUBTRACT', z1, fm(nt, 'MULTIPLY', maprange(nt, t, 0.42, 0.68, 0.0, 1.0), z1 - z0))
        k = maprange(nt, fm(nt, 'SUBTRACT', z, low), -0.02, 0.06, 0.0, 1.0)
        k = fm(nt, 'MULTIPLY', k, fm(nt, 'LESS_THAN', z, z1 + 0.01))
        k = fm(nt, 'MULTIPLY', k, fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', x, x0), fm(nt, 'LESS_THAN', x, x1)))
        return mixc(nt, fm(nt, 'MULTIPLY', k, amt), c, hx(col))
    return ex


def puddles(spots, col='#6B4A30', amt=0.75):
    """бурые пятна на площадке: ((x, y), радиус)"""
    def ex(nt, p, n, c):
        x, y, _ = sepxyz(nt, p)
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 3.0, 2.0, (1.0, 5.0, 2.0)), 0.5), 0.7)
        tot = None
        for (cx, cy), r in spots:
            d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'POWER', fm(nt, 'SUBTRACT', x, cx), 2.0), fm(nt, 'POWER', fm(nt, 'SUBTRACT', y, cy), 2.0)))
            k = maprange(nt, fm(nt, 'ADD', fm(nt, 'DIVIDE', d, r), wob), 0.75, 1.0, 1.0, 0.0)
            tot = k if tot is None else fm(nt, 'MAXIMUM', tot, k)
        return mixc(nt, fm(nt, 'MULTIPLY', tot, amt), c, hx(col))
    return ex


def kafel(pitch=0.2, w=0.012, col='#A9AFAE'):
    """белый кафель: швы по x + y и z"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        tot = None
        for v in (fm(nt, 'ADD', x, y), z):
            g = fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', v, 20.0), pitch)), w / pitch)
            tot = g if tot is None else fm(nt, 'MAXIMUM', tot, g)
        return mixc(nt, tot, c, hx(col))
    return ex


def rivet_belt(cx, cy, R, zs, pitch=0.1, rr=0.02):
    """пояса заклёпок нодами вокруг оси (cx, cy): светлая шляпка, тёмный ободок снизу"""
    nn = round(2 * math.pi * R / pitch)

    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'ARCTAN2', fm(nt, 'SUBTRACT', y, cy), fm(nt, 'SUBTRACT', x, cx))
        u = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'MULTIPLY', fm(nt, 'ADD', a, 7.0), nn / (2 * math.pi))), 0.5), pitch)
        for z0 in zs:
            for dz, r, col, am in ((-0.006, rr * 1.2, '#6A3418', 0.8), (0.0, rr, '#EDAA7C', 0.9)):
                v = fm(nt, 'SUBTRACT', z, z0 + dz)
                d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'POWER', u, 2.0), fm(nt, 'POWER', v, 2.0)))
                c = mixc(nt, maprange(nt, d, r - 0.003, r, am, 0.0), c, hx(col))
        return c
    return ex


# колбы: (x, y, радиус по горизонтали, низ, уровень жидкости)
FL = {'round': (-0.92, TY, 0.2, TZ + 0.24, TZ + 0.45), 'cone1': (-1.62, TY - 0.06, 0.16, TZ, TZ + 0.17),
      'cone2': (-0.36, TY - 0.08, 0.15, TZ, TZ + 0.14), 'tall': (-1.27, TY + 0.12, 0.09, TZ, TZ + 0.34),
      'recv': (0.04, TY + 0.06, 0.14, TZ, TZ + 0.16)}


def liquid_mask(nt, p):
    x, y, z = sepxyz(nt, p)
    tot = None
    for cx, cy, r, z0, zl in FL.values():
        k = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, cx)), r),
               fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', z, zl), fm(nt, 'LESS_THAN', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, cy)), r)))
        tot = k if tot is None else fm(nt, 'MAXIMUM', tot, k)
    return tot


def liquid_col(nt, p, dark, light):
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 19.0
    nt.links.new(p, v.inputs['Vector'])
    # пузырьки — у каждой третьей ячейки, мелкие; к поверхности жидкость светлее
    b = maprange(nt, v.outputs['Distance'], 0.17, 0.22, 1.0, 0.0)
    b = fm(nt, 'MULTIPLY', b, fm(nt, 'GREATER_THAN', sepxyz(nt, v.outputs['Color'])[0], 0.62))
    b = fm(nt, 'MAXIMUM', b, maprange(nt, noise(nt, p, 6.0, 1.0, (2.0, 2.0, 2.0)), 0.45, 0.75, 0.0, 0.45))
    return mixc(nt, b, hx(dark), hx(light))


m['flask'] = K2.mat_x('glass_c', name='ChemGlow', dirt=0.0, fade=0.0, emit=('#B57CFF', 3.0),
                      extra=lambda nt, p, n, c: mixc(nt, liquid_mask(nt, p), c, liquid_col(nt, p, '#8E4FE0', '#D9BCFF')))
_nt = m['flask'].node_tree
_p = _nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
_nt.links.new(mixc(_nt, liquid_mask(_nt, _p), (0, 0, 0, 1), liquid_col(_nt, _p, '#7A3BD0', '#C9A2FF')), _nt.nodes['TOON'].inputs['Emit'])
# угли: тёмные куски, между ними жар
m['fire'] = K2.mat_x('coal_k', name='ChemFire', dirt=0.0, fade=0.0, emit=('#FF7A1E', 3.0))
_nt = m['fire'].node_tree
_p = _nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
_v = _nt.nodes.new('ShaderNodeTexVoronoi')
_v.feature = 'DISTANCE_TO_EDGE'
_v.inputs['Scale'].default_value = 8.0
_nt.links.new(_p, _v.inputs['Vector'])
_nt.links.new(mixc(_nt, maprange(_nt, _v.outputs['Distance'], 0.05, 0.3, 1.0, 0.0), hx('#5A1604'), hx('#FF8A22')), _nt.nodes['TOON'].inputs['Emit'])

BLK = [K2.mat_x(k, z=(0.05, 0.5), dirt=0.45, extra=per_block) for k in ('block_l', 'block_p', 'block_s')]
_fx = lambda: K2.chain(per_block, K2.soot(9.0, 0.1, (((SX, SY - 0.5, 0.42), 0.42),), amt=0.75), streaks(SX - 0.6, SX + 0.6, 0.06, 0.62, amt=0.6))
BLK_F = [K2.mat_x(k, name='B_fire_' + k, z=(0.0, 0.3), dirt=0.4, extra=_fx()) for k in ('block_l', 'block_p', 'block_s')]
m['mortar'] = K2.mat_x('concrete_c', name='B_mortar', dirt=0.3, spec=dict(tint=(0.72, 0.70, 0.67)))
m['slab'] = K2.mat_x('concrete_c', z=(0.0, 0.0), dirt=0.0, extra=puddles((((SX - 0.1, SY - 0.75), 0.62), ((BX, BY - 0.42), 0.4))))
m['tiles'] = K2.mat_x('white_p', name='B_kafel', z=(0.1, 0.5), dirt=0.2, extra=kafel())
m['copper'] = K2.mat_x('copper_s', dirt=0.0, fade=0.3,
                       extra=K2.chain(rivet_belt(SX, SY, 0.54, (0.80, 1.26)), K2.patina_at((0.66, 1.42), band=0.07, amt=0.8),
                                      streaks(SX - 0.6, SX + 0.6, 0.6, 0.86, amt=0.55), K2.sheen('#FFE2C8', 0.5, 0.8, 0.99)))
m['copper_p'] = K2.mat_x('copper_s', name='B_copper_pipe', dirt=0.0, fade=0.3, spec=dict(seed=0.3), extra=K2.sheen('#FFE2C8', 0.4, 0.7, 0.98))
m['barrel'] = K2.mat_x('dark', name='B_barrel', dirt=0.3, spec=dict(width=1.0, contrast=0.95))
# вытяжная труба: оцинкованные звенья с кольцевыми швами, потёки ржавчины от швов, фиолетовый налёт градиентом
# к колпаку и по швам; колпак темнее трубы
FSEAMS = (3.25, 3.9, 4.55)
K.PAL['zinc_f'] = (TILE('zinc_galvanized'), '#98A0A5', 0.1, 0.8, dict(under='#7E858A', fade='#A8AEB2'), dict(contrast=0.45, bump=0.1))
m['flue'] = K2.mat_x('zinc_f', name='B_zinc_flue', dirt=0.0, fade=0.2,
                     extra=K2.chain(K2.z_band(tuple(z - 0.012 for z in FSEAMS), tuple(z + 0.012 for z in FSEAMS), '#4E5257', 0.85),
                                    K2.z_band(tuple(z + 0.012 for z in FSEAMS), tuple(z + 0.06 for z in FSEAMS), '#6E5E86', 0.35),
                                    streaks(-1.85, -1.25, 3.55, 3.9, col='#7A4A2C', amt=0.6), streaks(-1.85, -1.25, 2.95, 3.25, col='#7A4A2C', amt=0.45),
                                    K2.soot(4.95, 0.9, col='#6E4E9A', amt=0.6), K2.sheen('#E6ECF0', 0.3, 0.7, 0.98)))
m['flue_cap'] = K2.mat_x('zinc_f', name='B_zinc_cap', dirt=0.0, fade=0.0, spec=dict(tint=(0.62, 0.6, 0.66)),
                         extra=K2.soot(5.1, 0.25, col='#5A4282', amt=0.7))
m['frame'] = K2.mat_x('frame', dirt=0.15)
m['door'] = K2.mat_x('door_g', z=(0.1, 0.5), dirt=0.4)
m['felt'] = K2.mat_x('felt', dirt=0.0, fade=0.4)
m['pharm'] = K2.mat_x('pharm', dirt=0.0, fade=0.1, extra=K2.chain(K2.z_band((0.555,), (0.66,), '#E9E1C8'), K2.sheen('#E8B890', 0.4, 0.75, 0.98)))
rnd = random.Random(81)
B.node('Details')


def LR(prof, c, seg=64):
    """тело вращения без крышек на открытых концах профиля"""
    bm = RAW['raw_lathe'](prof, seg, 'Z', None, None, False, False)
    # открытую поверхность recalc_face_normals может вывернуть: сверяем с профилем (снизу вверх снаружи, сверху внутрь)
    (r0, h0), (r1, h1) = prof[0], prof[1]
    bm.faces.ensure_lookup_table()
    f = bm.faces[0]
    f.normal_update()
    cc = f.calc_center_median()
    rr = math.hypot(cc.x, cc.y) or 1.0
    if (f.normal.x * cc.x + f.normal.y * cc.y) / rr * (h1 - h0) + f.normal.z * (r0 - r1) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    geo.move(bm, Vector(c))
    return bm


# ---------- кладка: лицевые плиты блоков на общей стене (без задних граней) ----------
def blocks(a0, a1, z0, rows, face, axis, out, bl=0.55, bh=0.276, gap=0.02, t=0.035, skip=None):
    """ряды блоков от a0 до a1 вдоль axis ('X' / 'Y') на плоскости face, наружу — out (±1)"""
    res = []
    rk = random.Random(int(abs(a0 * 97 + face * 31 + z0 * 13)) + rows)
    for i in range(rows):
        x = a0 - (0.0 if i % 2 == 0 else bl / 2)
        while x < a1 - 1e-3:
            a, b = max(x, a0), min(x + bl, a1)
            x += bl
            if b - a < 0.08:
                continue
            c_, z = (a + b) / 2, z0 + bh * (i + 0.5)
            if skip and skip(a, b, z):
                continue
            tt = t + rnd.uniform(-0.006, 0.006)
            s_ = (b - a - gap, tt, bh - gap)
            cen = (c_, face + out * tt / 2, z)
            bm = K.box(s_ if axis == 'X' else (tt, s_[0], s_[2]), cen if axis == 'X' else (cen[1], cen[0], z))
            back = [f for f in bm.faces if (f.normal.y if axis == 'X' else f.normal.x) * out < -0.9]
            bmesh.ops.delete(bm, geom=back, context='FACES_ONLY')
            g = rk.random()
            mi = 0 if g < 0.35 else (1 if g < 0.6 else 2)      # вид блока: мелкие поры / крупные поры / гладкий
            for f in bm.faces:
                f.material_index = mi
            res.append(bm)
    return K.merge(*res)


def slope_cut(bm):
    """срезать всё выше наклонного фонаря (боковые стены)"""
    nrm = Vector((0, -(ZR - ZW), YS - Y0)).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, Y0, ZW)), plane_no=nrm, clear_outer=True)
    return bm


def side_wall(x, t=0.14):
    """боковая стена с косым верхом (призма в плоскости YZ)"""
    pts = [(Y0 + 0.04, SL), (Y1 - 0.04, SL), (Y1 - 0.04, ZR), (YS, ZR), (Y0 + 0.04, ZW + 0.04)]
    bm = SH.bm_prism(pts, t, 0.0)
    bm.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))       # (x, z) → (y, z)
    xs = [v.co.x for v in bm.verts]
    geo.move(bm, Vector((x - (min(xs) + max(xs)) / 2, 0, 0)))
    return bm


NR = 10
DRY0, DRY1 = 0.95, 1.75                                           # дверь в западной стене
B.add('slab', K.box((X1 - X0 + 0.14, Y1 - Y0 + 0.14, SL), ((X0 + X1) / 2, (Y0 + Y1) / 2, SL / 2), r=0.02), m['slab'])
B.add('pad', K.box((2.15 - X1 - 0.07, 3.0, PAD), ((2.15 + X1 + 0.07) / 2, 0.57, PAD / 2), r=0.015), m['slab'])
B.add('wall_core', K.merge(side_wall(X0 + 0.11), side_wall(X1 - 0.11), K.box((X1 - X0 - 0.08, 0.14, ZR - SL), ((X0 + X1) / 2, Y1 - 0.11, (ZR + SL) / 2)),
                           K.box((X1 - X0 - 0.08, 0.14, 0.78), ((X0 + X1) / 2, Y0 + 0.11, SL + 0.39))), m['mortar'])
B.add('walls', K.merge(blocks(X0, X1, SL, NR, Y1 - 0.04, 'X', 1),
                       slope_cut(blocks(Y0, Y1, SL, NR, X1 - 0.04, 'Y', 1)),
                       slope_cut(blocks(Y0, DRY0 - 0.02, SL, 8, X0 + 0.04, 'Y', -1)), blocks(DRY1 + 0.02, Y1, SL, 8, X0 + 0.04, 'Y', -1),
                       slope_cut(blocks(Y0, Y1, SL + 8 * 0.276, NR - 8, X0 + 0.04, 'Y', -1)),
                       blocks(X0, X1, SL, 3, Y0 + 0.04, 'X', -1, bh=0.26)), BLK)
B.add('kafel', K.merge(K.box((X1 - X0 - 0.36, 0.02, ZR - SL), ((X0 + X1) / 2, Y1 - 0.19, (ZR + SL) / 2)),
                       K.box((0.02, Y1 - YS - 0.2, ZR - SL), (X0 + 0.19, (Y1 + YS - 0.2) / 2, (ZR + SL) / 2)),
                       K.box((0.02, YS - Y0 - 0.04, ZW - SL), (X0 + 0.19, (YS + Y0 + 0.04) / 2, (ZW + SL) / 2)),
                       K.box((X1 - X0 - 0.36, Y1 - Y0 - 0.36, 0.02), ((X0 + X1) / 2, (Y0 + Y1) / 2, SL + 0.01))), m['tiles'])

# ---------- витрина: прямая часть и наклонный фонарь ----------
WZ0 = SL + 0.80
xs = [X0 + 0.06 + (X1 - X0 - 0.12) * k / 4 for k in range(5)]
sl = lambda t: (Y0 + (YS - Y0) * t, ZW + (ZR - ZW) * t)            # точка наклонной плоскости, t = 0…1
fr = [K.box((0.065, 0.1, ZW - WZ0), (x, Y0 + 0.05, (WZ0 + ZW) / 2)) for x in xs]
fr += [K.beam((x, *sl(0.0)), (x, *sl(1.0)), 0.065, 0.09) for x in xs]
fr += [K.box((X1 - X0, 0.12, 0.09), ((X0 + X1) / 2, Y0 + 0.05, ZW)), K.beam((X0 + 0.06, *sl(0.56)), (X1 - 0.06, *sl(0.56)), 0.06, 0.07)]
B.add('showcase_frame', K.merge(*fr), m['frame'])
B.add('sill', K.box((X1 - X0 + 0.06, 0.26, 0.05), ((X0 + X1) / 2, Y0 + 0.04, WZ0), r=0.01), m['zinc'])
# косые фартуки по боковым стенам
B.add('slope_flash', K.merge(*[K.beam((x, *sl(-0.06)), (x, *sl(1.0)), 0.26, 0.035) for x in (X0 + 0.1, X1 - 0.1)]), m['zinc'])
panes = []
for a, b in zip(xs, xs[1:]):
    (ya, za), (yb, zb) = sl(0.58), sl(0.98)
    panes.append(K.beam(((a + b) / 2, ya, za), ((a + b) / 2, yb, zb), b - a - 0.07, 0.02))
B.add('panes', K.merge(*panes), m['pane'])


def glare(x0, w, z0, z1, skew):
    """полоска-блик на плоскости витрины"""
    bm = bmesh.new()
    geo.layers(bm)
    bm.faces.new([bm.verts.new(v) for v in ((x0, Y0 + 0.03, z0), (x0 + w, Y0 + 0.03, z0), (x0 + w + skew, Y0 + 0.03, z1), (x0 + skew, Y0 + 0.03, z1))])
    return bm


B.add('glare', K.merge(glare(xs[0] + 0.1, 0.06, 1.08, 1.5, 0.18), glare(xs[0] + 0.21, 0.03, 1.08, 1.5, 0.18),
                       glare(xs[3] + 0.1, 0.06, 1.08, 1.5, 0.18), glare(xs[3] + 0.21, 0.03, 1.08, 1.5, 0.18)), m['pane'], 'Details')

# ---------- крыша, труба, вывеска ----------
B.add('roof', K.box((X1 - X0 + 0.2, Y1 - YS + 0.16, 0.14), ((X0 + X1) / 2, (YS + Y1) / 2 + 0.06, ZR + 0.07)), m['zinc'])
B.add('roof_felt', K2.felt_roof(X0 - 0.05, X1 + 0.05, YS + 0.04, Y1 + 0.1, ZR + 0.13, ZR + 0.13, n=4, t=0.025), m['felt'])
PX, PY = -1.55, 1.52
B.add('flue', K.merge(LR([(0.17, ZR + 0.14), (0.17, 4.86), (0.15, 4.86), (0.15, 4.7)], (PX, PY, 0), 64),
                      *[LR([(0.195, z - 0.03), (0.195, z + 0.025), (0.17, z + 0.035)], (PX, PY, 0), 64) for z in (3.55, 4.25)]), m['flue'])
B.add('flue_cap', LR([(0.33, 4.90), (0.31, 4.94), (0.0, 5.08)], (PX, PY, 0), 64), m['flue_cap'])
B.add('flue_base', K.merge(K.box((0.56, 0.56, 0.12), (PX, PY, ZR + 0.2), r=0.02), *[K.box((0.03, 0.03, 0.2), (PX + 0.15 * math.cos(a), PY + 0.15 * math.sin(a), 4.86)) for a in (0.8, 2.9, 5.0)]), m['frame'])
SGX, SGY, SGZ = -0.28, YS + 0.2, ZR + 0.58
B.add('sign', K.box((0.86, 0.06, 0.74), (SGX, SGY, SGZ), r=0.02), K2.mat_x('white', name='B_sign', dirt=0.0))
B.add('sign_posts', K.merge(*[K.box((0.06, 0.06, 0.9), (SGX + s * 0.3, SGY + 0.06, SGZ - 0.08)) for s in (-1, 1)]), m['frame'])
fl_pts = [(-0.21, -0.27), (0.21, -0.27), (0.235, -0.22), (0.075, 0.08), (0.075, 0.22), (0.11, 0.22), (0.11, 0.27), (-0.11, 0.27), (-0.11, 0.22), (-0.075, 0.22),
          (-0.075, 0.08), (-0.235, -0.22)]
K.PAL['violet'] = ('paint_blue_chipped', '#7B45C4', 0.1, 0.6, dict(under='#5E3498', fade='#8A58CE'), dict(contrast=0.8))
B.add('sign_flask', K.merge(*[IT.xf(SH.bm_prism([(s * x, z) for x, z in fl_pts][::s], 0.015, 0.0),
                                    Matrix.Translation((SGX, SGY - 0.03, SGZ)) if s > 0 else Matrix.Translation((SGX, SGY + 0.045, SGZ)))
                              for s in (1,)]), K2.mat_x('violet', dirt=0.0), 'Details')

# ---------- дверь в западной стене ----------
DYc = (DRY0 + DRY1) / 2
B.add('door', K.box((0.06, DRY1 - DRY0 - 0.06, 2.1), (X0 + 0.02, DYc, SL + 1.06), r=0.012), m['door'])
B.add('door_frame', K.merge(K.box((0.1, 0.07, 2.2), (X0 + 0.02, DRY0 + 0.0, SL + 1.1)), K.box((0.1, 0.07, 2.2), (X0 + 0.02, DRY1, SL + 1.1)),
                            K.box((0.1, DRY1 - DRY0 + 0.07, 0.08), (X0 + 0.02, DYc, SL + 2.2))), m['frame'])
B.add('door_handle', K.merge(K.box((0.05, 0.14, 0.03), (X0 - 0.035, DRY0 + 0.18, SL + 1.05)), K.box((0.02, 0.4, 0.5), (X0 - 0.012, DYc, SL + 1.6))), m['steel_l'], 'Details')

# ---------- стол с колбами за витриной ----------
XT0, XT1 = X0 + 0.24, X1 - 0.24
B.add('lab_table', K.merge(K.box((XT1 - XT0, 0.62, 0.05), ((XT0 + XT1) / 2, TY, TZ - 0.025), r=0.01),
                           *[K.box((0.05, 0.05, TZ - 0.15), (x, TY + dy, 0.1 + (TZ - 0.15) / 2)) for x in (XT0 + 0.06, XT1 - 0.06) for dy in (-0.26, 0.26)]),
      m['steel_l'])
B.node('flasks', ((X0 + X1) / 2, TY, TZ))


def flask(key, prof):
    x, y, r, z0, zl = FL[key]
    return LR([(pr, z0 + pz) for pr, pz in prof], (x, y, 0), 32)


def cone(r, h):
    return [(r * 0.96, 0.0), (r, 0.03), (r * 0.36, h * 0.66), (r * 0.36, h * 0.94), (r * 0.46, h), (0.0, h)]


ball = [(0.17 * math.sin(math.radians(a)), 0.17 - 0.17 * math.cos(math.radians(a))) for a in (50, 80, 110, 140)]
fls = [flask('round', ball + [(0.06, 0.34), (0.06, 0.48), (0.075, 0.5), (0.0, 0.5)]), flask('cone1', cone(0.15, 0.4)), flask('cone2', cone(0.14, 0.34)),
       flask('tall', [(0.08, 0.0), (0.08, 0.5), (0.095, 0.52), (0.0, 0.52)]), flask('recv', cone(0.13, 0.36))]
# стеклянная трубка от круглой колбы к приёмнику
fx, fy = FL['round'][0], FL['round'][1]
rx_, ry_ = FL['recv'][0], FL['recv'][1]
fls.append(RAW['raw_tube'](K2.spline([(fx, fy, TZ + 0.72), (fx + 0.1, fy, TZ + 0.88), (fx + 0.5, (fy + ry_) / 2, TZ + 0.7), (rx_, ry_, TZ + 0.35)], 4), 0.022, 8, cap=False))
B.add('flasks', K.merge(*fls), m['flask'], 'flasks')
B.add('flask_stand', K.merge(K.box((0.36, 0.24, 0.025), (fx, fy + 0.05, TZ + 0.012)), K.box((0.03, 0.03, 0.78), (fx + 0.14, fy + 0.15, TZ + 0.39)),
                             K.box((0.2, 0.03, 0.03), (fx + 0.06, fy + 0.13, TZ + 0.62)),
                             LR([(0.05, 0.0), (0.035, 0.12), (0.045, 0.2), (0.0, 0.2)], (fx, fy, TZ + 0.02), 16)), m['black'], 'Details')
B.add('shelf_back', K.merge(*[K.box((1.9, 0.26, 0.04), (-0.78, Y1 - 0.34, z)) for z in (1.25, 1.75)]), m['plank'])
B.add('shelf_boxes', K.merge(K.box((0.34, 0.2, 0.24), (-1.45, Y1 - 0.34, 1.39), r=0.01), K.box((0.26, 0.2, 0.18), (-0.2, Y1 - 0.34, 1.36), r=0.01),
                             K.box((0.3, 0.2, 0.28), (-0.7, Y1 - 0.34, 1.91), r=0.01)), m['steel_l'])

# ---------- перегонный куб: топка из блоков, медный котёл, шлем, лебединая шея ----------
FB, FH = 0.5, 0.58
B.add('firebox_core', K.merge(K.box((2 * FB - 0.08, 0.62, FH - PAD), (SX, SY + 0.15, PAD + (FH - PAD) / 2)),
                              *[K.box((0.24, 0.4, FH - PAD), (SX + s * 0.34, SY - 0.26, PAD + (FH - PAD) / 2)) for s in (-1, 1)],
                              K.box((0.5, 0.4, 0.14), (SX, SY - 0.26, FH - 0.07))), m['mortar'])
hole = lambda a, b, z: z < 0.42 and a < SX + 0.2 and b > SX - 0.2
B.add('firebox', K.merge(blocks(SX - FB, SX + FB, PAD, 2, SY - FB + 0.04, 'X', -1, bl=0.28, bh=0.265, skip=lambda a, b, z: z < 0.3 and a < SX + 0.15 and b > SX - 0.15),
                         blocks(SX - FB, SX + FB, PAD, 2, SY + FB - 0.04, 'X', 1, bl=0.5, bh=0.265),
                         blocks(SY - FB, SY + FB, PAD, 2, SX + FB - 0.04, 'Y', 1, bl=0.5, bh=0.265),
                         blocks(SY - FB, SY + FB, PAD, 2, SX - FB + 0.04, 'Y', -1, bl=0.5, bh=0.265)), BLK_F)
B.add('firebox_plate', K.box((1.04, 1.04, 0.04), (SX, SY, FH + 0.02), r=0.01), m['iron_c'])
B.node('fire', (SX, SY - 0.3, 0.2))
coals = K.merge(*[IT.xf(K2.chunk(0.085, rnd), Matrix.Translation((SX + dx, SY - 0.36 + dy, PAD + 0.06 + dz))) for dx, dy, dz in
                  ((-0.14, 0, 0), (0.0, -0.03, 0), (0.14, 0.02, 0), (-0.07, 0.12, 0.05), (0.08, 0.12, 0.06), (0.0, 0.05, 0.1))],
                K.box((0.44, 0.02, 0.32), (SX, SY - 0.17, PAD + 0.18)))
B.add('fire', coals, m['fire'], 'fire')
B.add('still_pot', LR([(0.40, 0.62), (0.51, 0.69), (0.54, 0.80), (0.54, 1.26), (0.49, 1.36), (0.22, 1.45)], (SX, SY, 0), 64), m['copper'])
B.add('still_dome', LR([(0.22, 1.42), (0.31, 1.52), (0.345, 1.67), (0.31, 1.82), (0.19, 1.95), (0.09, 2.04), (0.075, 2.12)], (SX, SY, 0), 64), m['copper'])
B.add('still_collar', K.merge(LR([(0.275, -0.025), (0.275, 0.02), (0.22, 0.035)], (SX, SY, 1.445), 64)), m['iron_c'])
B.add('still_gauge', K.merge(IT.xf(LR([(0.085, 0.0), (0.085, 0.05), (0.07, 0.05), (0.0, 0.045)], (0, 0, 0), 32),
                                   Matrix.Translation((SX - 0.12, SY - 0.51, 1.04)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(-12), 4, 'Y'))),
      K2.mat_x('white', name='B_gauge', dirt=0.0), 'Details')
CRr, C0, C1, PIT = 0.21, 0.66, 1.46, 0.23                        # змеевик: радиус, низ, верх, шаг
turns = (C1 - C0) / PIT
neck = K2.spline([(SX, SY, 2.08), (SX + 0.03, SY - 0.16, 2.28), (SX + 0.12, SY - 0.5, 2.22), (BX - 0.04, BY + 0.5, 1.72), (BX, BY + CRr + 0.02, C1 + 0.02)], 3)
B.add('still_neck', IT.bm_sweep([Vector(p) for p in neck], [0.08 - 0.04 * i / (len(neck) - 1) for i in range(len(neck))], seg=32, cap0=False, cap1=False, up=(1, 0, 0)), m['copper_p'])
B.add('neck_flange', K.HQ['raw_disc']((BX, BY + CRr + 0.02, C1 + 0.02), 0.065, 0.05, 'Y', 32), m['iron_c'])
# бочка с водой, змеевик над водой
B.add('barrel', LR([(0.335, 0.0), (0.385, 0.3), (0.39, 0.5), (0.345, 0.84), (0.305, 0.84), (0.32, 0.72)], (BX, BY, PAD), 64), m['barrel'])
hoop = lambda r0, r1, z: LR([(r0 + 0.014, z - 0.035), (r1 + 0.014, z + 0.03), (r1 - 0.01, z + 0.035)], (BX, BY, PAD), 64)
B.add('barrel_hoops', K.merge(hoop(0.357, 0.368, 0.16), hoop(0.378, 0.366, 0.64)), m['iron_c'])
B.add('water', LR([(0.322, 0.0), (0.0, 0.0)], (BX, BY, PAD + 0.735), 64), m['water'])
B.add('coil', IT.bm_helix(C0, C1, CRr, PIT, 0.04, seg=10, ppt=17, cx=BX, cy=BY, phase=math.radians(90) - 2 * math.pi * turns), m['copper_p'])
B.add('tap', K.merge(RAW['raw_tube']([(BX - 0.1, BY - 0.35, 0.36), (BX - 0.13, BY - 0.5, 0.36), (BX - 0.13, BY - 0.53, 0.3)], 0.026, 16),
                     K.box((0.1, 0.03, 0.03), (BX - 0.125, BY - 0.45, 0.41))), m['copper_p'], 'Details')


def bottle(c, r, h):
    """аптечная бутыль коричневого стекла, этикетка — нодами; 32 грани, без дна"""
    return LR([(r, 0.0), (r, h * 0.6), (r * 0.38, h * 0.78), (r * 0.38, h * 0.9)], c, 32)


def cork(c, r, h):
    return LR([(r * 0.46, h * 0.88), (r * 0.46, h), (0.0, h)], c, 16)


B.add('drip_bottle', bottle((BX - 0.13, BY - 0.54, PAD), 0.085, 0.2), m['pharm'])

# ---------- стеллаж готового (out_rack) ----------
RX, RY, RZ = 0.30, -1.55, 0.45
B.add('rack', K.merge(*[K.box((1.2, 0.1, 0.035), (RX, RY + dy, RZ - 0.018)) for dy in (-0.15, 0.0, 0.15)],
                      *[K.box((1.2, 0.18, 0.035), (RX, RY + dy, 0.16)) for dy in (-0.1, 0.1)],
                      K.box((1.2, 0.03, 0.08), (RX, RY + 0.21, RZ + 0.1)), K.box((1.2, 0.03, 0.08), (RX, RY - 0.21, RZ + 0.03))), m['plank'])
B.add('rack_legs', K.merge(*[K.box((0.06, 0.06, RZ + (0.16 if dy > 0 else 0.07)), (RX + dx, RY + dy, (RZ + (0.16 if dy > 0 else 0.07)) / 2)) for dx in (-0.57, 0.57) for dy in (-0.18, 0.18)]), m['frame'])
B.add('rack_crate', K.merge(K.box((0.5, 0.3, 0.2), (RX - 0.2, RY, 0.28), r=0.01)), m['plank_y'])
B.node('out_rack', (RX, RY, RZ))
for s in range(3):
    nd = 'out_rack_%d' % (s + 1)
    x = RX - 0.36 + s * 0.36
    B.node(nd, (0, 0, 0), parent='out_rack')
    B.it.nodes[nd].location = (x - RX, 0, 0)
    bpy.context.view_layer.update()
    pts = ((x - 0.08, RY + 0.03), (x + 0.08, RY - 0.03))
    B.add(nd, K.merge(*[bottle((px, py, RZ), 0.07, 0.34) for px, py in pts]), m['pharm'], nd)
    B.add(nd + '_cork', K.merge(*[cork((px, py, RZ), 0.07, 0.34) for px, py in pts]), K2.mat('plank_y'), nd)

# ---------- пустышки ----------
B.empty('use', (-1.25, -1.25, 0), K.FACE_N)
B.empty('worker_spot', (SX - 0.3, SY - 1.02, PAD), (0, 0, 180))
B.empty('steam', (PX, PY, 5.15))
B.empty('drip', (BX - 0.13, BY - 0.54, 0.29))
B.empty('bubble', (-0.75, 0.8, 4.0))
B.empty('ready', (RX, RY, 1.6))

KP.tris_by_node(B)
r = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name, o['node']) for o in B.it.parts), reverse=True)
print('PARTS', ' '.join('%s:%s=%d' % (nd, nm.split('.')[-1], k) for k, nm, nd in r[:16]))
B.save(os.path.join(HERE, 'chemlab.blend'))
