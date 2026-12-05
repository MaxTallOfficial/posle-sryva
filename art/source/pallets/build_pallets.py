# Стопка поддонов — точка ручной добычи (Каталог 2.7, ТЗ 7.4): два деревянных поддона один на другом,
# 1,2 × 0,8 × 0,3 м. Стадии: 2 поддона → 1 → нет (на земле труха — декаль decal).
#
# Запуск (из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/pallets/build_pallets.py --python-exit-code 1 -- [кадры]
# Выгрузка — общий контейнер ресурсов двора (валежник, старый забор, поддоны): art/export/yard_sources.glb,
#   "$B" -b --factory-startup --python art/source/yard_sources/export_yard_sources.py --python-exit-code 1
#   (команды проверки — в заголовке art/source/yard_sources/export_yard_sources.py)
# Кадры (по умолчанию все): closeup stamp work day8 day20 night20 sil dirs side rear stages points board
# Куда рендерить: переменная YARD_RENDERS (по умолчанию временная папка сборщика), подпапка pallets.
# Сборка ещё пишет art/source/pallets/pallet_stamp.png — трафарет клейма (рамка и «27», как на лопате).
#
# Образец из нашего мира — блочный поддон 1200 × 800: верхний настил из семи досок поперёк длинной стороны, под ним
# три доски-лаги вдоль, девять шашек-брусков, три нижние доски. Торцы досок крашены синим (так метят поддоны),
# на торцевых шашках чёрное трафаретное клеймо — рамка и под ней «27», как на полотне самодельной лопаты.
# Без латиницы и логотипов.
# К камере (юг, −Y) смотрит длинная сторона — та, где торцы досок настила: ряд синих торцов, под ним шашки
# с клеймами и тёмные проёмы между ними — так поддон узнаётся сразу.
# Верхний поддон сдвинут и повёрнут на 4°, у него сломана доска (светлый свежий излом).
# Тона: светлая серая доска / тёмные щели, проёмы и клейма / синие торцы (#4F739C, выгоревшие).
# Оси: перёд — −Y (юг, к камере), право — +X, верх — +Z. Корень — на земле в центре нижнего поддона.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'faces', 'check_mower')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz, vm
from lib.toon import toon_mat
from lib import look, look_s2
# стиль «фактуры» (направление D, 2026-12-06): доски и шашки — wood_bleached вдоль волокон (обесцвечена до серой);
# синие торцы, клеймо, гвозди, грязь — наши (оттенок и тёмное переносятся как есть)
look_s2.install()
_PB = dict(kind='gen', tile='wood_bleached', width=0.45, along='X', sat=0.3, base='#E0DCD1', k=1.0, lo=0.08,
           keep=(0.05, 0.05), cav=0.55, edge=0.25, bump=0.8)
_PU = dict(_PB, base='#C2BAAC')
_PK = dict(_PB, base='#BDB5A6')
look.set_model({'PalletBoard': _PB, 'PalletBoardTop': _PB, 'PalletUnder': _PU, 'PalletUnderTop': _PU,
                'PalletBlock': _PK, 'PalletBlockTop': _PK, 'FreshBreak': dict(kind='own'),
                'FreshBreakTop': dict(kind='own')})
GRAIN = 0.3 if look.ON else 1.0

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FRAMES = [a for a in args if '=' not in a]
MODEL = 'pallets'
OUT = os.path.join(os.environ.get('YARD_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/props_yard'),
                   MODEL)
os.makedirs(OUT, exist_ok=True)
rad = math.radians

sc = P.setup_scene((1920, 1080), 32)
SPACE = geo.empty('pv.space', size=0.1)
toon.set_space(SPACE)

# ---------- размеры одного поддона (метры, от низа, центр — 0) ----------
PL, PW = 1.2, 0.8                                   # длина (X) и ширина (Y)
T_BOT, H_BLK, T_LAG, T_TOP = 0.022, 0.082, 0.022, 0.024
Z_BLK = T_BOT                                        # низ шашек
Z_LAG = Z_BLK + H_BLK                                # низ лаг
Z_TOP = Z_LAG + T_LAG                                # низ настила
PH = Z_TOP + T_TOP                                   # высота поддона 0,150
COLS = (-0.5275, 0.0, 0.5275)                        # оси шашек и нижних досок по X
ROWS = (-0.3275, 0.0, 0.3275)                        # оси шашек и лаг по Y
BLK = 0.145                                          # шашка 0,145 × 0,145 в плане
TOP_W = (0.145, 0.12, 0.12, 0.145, 0.12, 0.12, 0.145)  # доски настила с запада на восток


def top_centers():
    gap = (PL - sum(TOP_W)) / (len(TOP_W) - 1)
    x, out = -PL / 2, []
    for w in TOP_W:
        out.append(x + w / 2)
        x += w + gap
    return out


TOP_X = top_centers()
KICK = 6                                             # доска, которую выбивает герой: крайняя восточная
BROKEN = 2                                           # у верхнего поддона сломана третья доска с запада

# ---------- клеймо: трафарет «рамка и под ней две цифры» ----------
# Тот же рисунок, что на полотне самодельной лопаты (art/source/tools_stone, STAMP_DIGITS = '27'): сплошная рамка
# 8,2 × 4,4 см, линия 5 мм, под ней «27» сегментным трафаретным шрифтом (сегменты не касаются), чёрный #1D1C1B.
# Лицевая грань шашки ниже (8,2 см против 9 см рисунка на лопате), поэтому размеры × 0,85, а толщина линий та же.
STAMP_W, STAMP_H = 192, 108                          # картинка = вся лицевая грань шашки 0,145 × 0,082
FACE_W, FACE_H = BLK, H_BLK
STAMP_DIGITS = '27'
DIGITS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc',
          '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}


def make_stamp():
    """Чёрный трафарет на шашке: рамка и под ней две цифры, как на лопате. Штрихи 5 мм — тоньше 1 см, поэтому
    только текстурой. Краска легла неровно и местами стёрлась."""
    h, w = STAMP_H, STAMP_W
    rnd = random.Random(11)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    U = (xx + 0.5) / w * FACE_W - FACE_W / 2                    # метры по грани, x вправо
    V = FACE_H / 2 - (yy + 0.5) / h * FACE_H                    # метры, вверх (строка 0 — верх)
    px = FACE_W / w

    def rect(x0, y0, x1, y1):
        return (np.clip((U - x0) / px + 0.5, 0, 1) * np.clip((x1 - U) / px + 0.5, 0, 1) *
                np.clip((V - y0) / px + 0.5, 0, 1) * np.clip((y1 - V) / px + 0.5, 0, 1))
    k = 0.85
    fu, fv, fw, fh, lw = 0.0, 0.017, 0.041 * k, 0.022 * k, 0.005
    a = rect(fu - fw, fv - fh, fu + fw, fv + fh) * (1 - rect(fu - fw + lw, fv - fh + lw, fu + fw - lw, fv + fh - lw))
    dv, dw, dh, th, gap = fv - 0.047 * k, 0.017 * k, 0.030 * k, 0.0048, 0.0022
    for cu, ch in zip((fu - 0.0125 * k, fu + 0.0125 * k), STAMP_DIGITS):
        x0, x1 = cu - dw / 2, cu + dw / 2
        y0, y1, ym = dv - dh / 2, dv + dh / 2, dv
        S_ = {'a': (x0 + gap, y1 - th, x1 - gap, y1), 'd': (x0 + gap, y0, x1 - gap, y0 + th),
              'g': (x0 + gap, ym - th / 2, x1 - gap, ym + th / 2),
              'f': (x0, ym + gap, x0 + th, y1 - gap), 'b': (x1 - th, ym + gap, x1, y1 - gap),
              'e': (x0, y0 + gap, x0 + th, ym - gap), 'c': (x1 - th, y0 + gap, x1, ym - gap)}
        for sname in DIGITS[ch]:
            a = np.maximum(a, rect(*S_[sname]))
    n1 = np.zeros((h, w), np.float32)                           # стёртые места
    for _ in range(9):
        cx, cy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(4, 11)
        n1 = np.maximum(n1, np.clip(1 - np.hypot(xx - cx, yy - cy) / r, 0, 1))
    a *= 0.95 - 0.7 * np.clip(n1 * 1.6, 0, 1)
    rgba = np.zeros((h, w, 4), np.float32)
    rgba[..., :3] = 0.0
    rgba[..., 3] = a
    return rgba


STAMP = make_stamp()
STAMP_IMG = bpy.data.images.new('pallet_stamp', STAMP_W, STAMP_H, alpha=True)
STAMP_IMG.colorspace_settings.name = 'sRGB'
STAMP_IMG.pixels.foreach_set(np.ascontiguousarray(STAMP[::-1]).astype(np.float32).ravel())
STAMP_IMG.update()
STAMP_IMG.filepath_raw = os.path.join(HERE, 'pallet_stamp.png')
STAMP_IMG.file_format = 'PNG'
STAMP_IMG.save()
STAMP_IMG.pack()

# ---------- материалы ----------
M = toon_mat
DIRT = hx('#5E5843')
MOSS = dict(dist=0.03, amt=0.55, brk=0.50, col=hx('#66733A'), col2=hx('#8A9448'), scale=5.0)
BLUE, BLUE_FADE, BLUE_DARK = hx('#4F739C'), hx('#6F8FB4'), hx('#3E5E86')
WOOD = (hx('#E0DCD1'), hx('#AFA79A'), hx('#ECE9E1'))        # светлая серая доска: основа / волокна / выгорело
NAIL, RUST = hx('#2B2622'), hx('#7A5136')


def pallet_extra(nt, po, pr, c):
    """Синие торцы: краска на торце доски и полосой напыления 3–6 см на соседних гранях, неровный край,
    выгорела сверху, местами облезла до дерева. Свойства детали: 'half' — полдлины вдоль локальной X,
    'end0'/'end1' — крашен ли торец −X/+X. Гвозди (свойство 'nails'): тёмные шляпки с ржавым ободком
    на верхней грани над лагами ('nail_off' — сдвиг центра доски вдоль её длины, 'bw' — ширина)."""
    x, y, z = sepxyz(nt, po)
    half = SH.obj_attr(nt, 'half')
    t = SH.obj_attr(nt, 'tone')
    po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (4.3, 2.9, 6.1)))
    jit = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po2, 30.0, 2.0, (2.0, 5.0, 1.0)), 0.5), 0.05)
    band = fm(nt, 'ADD', 0.040, jit)
    d0 = fm(nt, 'ADD', x, half)                                  # расстояние от торца −X
    d1 = fm(nt, 'SUBTRACT', half, x)
    m0 = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'SUBTRACT', d0, band), 0.004, -0.004, 0.0, 1.0),
            SH.obj_attr(nt, 'end0'))
    m1 = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'SUBTRACT', d1, band), 0.004, -0.004, 0.0, 1.0),
            SH.obj_attr(nt, 'end1'))
    m = fm(nt, 'MAXIMUM', m0, m1)
    chips = maprange(nt, noise(nt, po2, 38.0, 2.0, (7.0, 1.0, 3.0)), 0.665, 0.68, 0.0, 1.0)
    m = fm(nt, 'MULTIPLY', m, fm(nt, 'SUBTRACT', 1.0, chips))
    nrm = texco(nt, None).outputs['Normal']
    nx, ny, nz = sepxyz(nt, nrm)
    top = maprange(nt, nz, 0.4, 0.8, 0.0, 1.0)
    endf = maprange(nt, fm(nt, 'ABSOLUTE', nx), 0.6, 0.9, 0.0, 1.0)
    pc = mixc(nt, fm(nt, 'MULTIPLY', top, 0.7), BLUE, BLUE_FADE)
    pc = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, noise(nt, po2, 9.0, 2.0, (1.0, 1.0, 1.0)), 0.4, 0.7, 0.0, 1.0),
                     0.35), pc, BLUE_FADE)
    pc = mixc(nt, fm(nt, 'MULTIPLY', endf, 0.25), pc, BLUE_DARK)
    c = mixc(nt, m, c, pc)
    # гвозди
    off = SH.obj_attr(nt, 'nail_off')
    bw = SH.obj_attr(nt, 'bw')
    dx = None
    for ry in ROWS:
        d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, fm(nt, 'SUBTRACT', ry, off)))
        dx = d if dx is None else fm(nt, 'MINIMUM', dx, d)
    dy = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', y), fm(nt, 'MULTIPLY', bw, 0.27)))
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', dx, dx), fm(nt, 'MULTIPLY', dy, dy)))
    on = fm(nt, 'MULTIPLY', SH.obj_attr(nt, 'nails'), maprange(nt, nz, 0.7, 0.9, 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, r, 0.0100, 0.0070, 0.0, 0.55), on), c, RUST)
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, r, 0.0066, 0.0052, 0.0, 0.95), on), c, NAIL)
    # клеймо на верхней грани досок board_* (свойство 'stamp_top'): тот же трафарет «рамка + 27», что на шашках и на
    # полотне самодельной лопаты — доска из стопки узнаётся в руках. Ширина доски 0,145 = ширине картинки; клеймо
    # у южного конца, за синей полосой; «верх» клейма — на север, читается с камеры
    cx = fm(nt, 'ADD', fm(nt, 'SUBTRACT', 0.0, half), 0.16)
    u = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', 0.0, y), FACE_W))
    v = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', x, cx), FACE_H))
    inside = fm(nt, 'MULTIPLY', maprange(nt, v, 0.0, 0.01, 0.0, 1.0), maprange(nt, v, 1.0, 0.99, 0.0, 1.0))
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = STAMP_IMG
    tx.interpolation = 'Linear'
    tx.extension = 'EXTEND'
    nt.links.new(combxyz(nt, fm(nt, 'MINIMUM', fm(nt, 'MAXIMUM', u, 0.002), 0.998),
                         fm(nt, 'MINIMUM', fm(nt, 'MAXIMUM', v, 0.002), 0.998), 0.0), tx.inputs['Vector'])
    st = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', tx.outputs['Alpha'], inside),
            fm(nt, 'MULTIPLY', SH.obj_attr(nt, 'stamp_top'), maprange(nt, nz, 0.7, 0.9, 0.0, 1.0)))
    c = mixc(nt, st, c, hx('#1D1C1B'))
    return c


def stamp_extra(nt, po, pr, c):
    """Клеймо на лицевых гранях торцевых шашек (смотрят на юг или север): картинка pallet_stamp; на северной
    грани u отражено, чтобы читалось снаружи не зеркально. 'stamp' = 0 — без клейма."""
    x, y, z = sepxyz(nt, po)
    nrm = texco(nt, None).outputs['Normal']
    nx, ny, nz = sepxyz(nt, nrm)
    side = maprange(nt, fm(nt, 'ABSOLUTE', ny), 0.6, 0.8, 0.0, 1.0)
    sgn = fm(nt, 'SUBTRACT', 0.0, fm(nt, 'SIGN', ny))            # юг (ny < 0): +1, север: −1
    u = fm(nt, 'ADD', 0.5, fm(nt, 'MULTIPLY', fm(nt, 'DIVIDE', x, FACE_W), sgn))
    v = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', z, FACE_H))
    ui = fm(nt, 'MINIMUM', fm(nt, 'MAXIMUM', u, 0.002), 0.998)
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = STAMP_IMG
    tx.interpolation = 'Linear'
    tx.extension = 'EXTEND'
    nt.links.new(combxyz(nt, ui, v, 0.0), tx.inputs['Vector'])
    m = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', tx.outputs['Alpha'], side), SH.obj_attr(nt, 'stamp'))
    return mixc(nt, m, c, hx('#1D1C1B'))


def wood(cols, extra, seed, tone_col, space):
    return SH.wood(cols[0], cols[1], cols[2], DIRT, 0.0, 0.12, grain=0.14 * GRAIN, gscale=3.2, seed=seed, tone=0.6,
                   tone_col=tone_col, edge_col=hx('#E8E4DC'), edge_thr=0.5, knots=0.45, fade_amt=0.45,
                   dirt_amt=0.75, cracks=dict(scale=5.0, width=0.02, region=0.58, col=hx('#6E675C'), amt=0.55),
                   moss=MOSS, stains=dict(scale=2.6, thr=0.66, col=hx('#ABA395'), amt=0.45), extra=extra,
                   space=space)


# настил — светлый; лаги, нижние доски и шашки — темнее и грязнее (они в тени настила): щели и проёмы читаются
# тёмными, как велит тройка тонов «светлые доски / тёмные щели и клейма / синие торцы».
# У верхнего поддона — свои копии материалов с узором в координатах пустышки pv.space_top (стоит там же, где
# pv.space): при запекании верхний поддон вместе с ней отодвигается, и затенение нижнего поддона считается без
# верхнего — на стадии 1 настил нижнего не тёмный. Узор при этом не сдвигается.
WOOD_DARK = (hx('#C2BAAC'), hx('#999184'), hx('#D0CABE'))
SPACE_TOP = geo.empty('pv.space_top', size=0.1, props={'space_for': 'pallet_top'})


def make_mats(tag, space):
    return dict(
        top=M('PalletBoard' + tag, build=wood(WOOD, pallet_extra, 1.0, hx('#BFB7A8'), space)),
        under=M('PalletUnder' + tag, build=wood(WOOD_DARK, pallet_extra, 2.0, hx('#ADA597'), space)),
        block=M('PalletBlock' + tag, build=wood((hx('#BDB5A6'), hx('#968E80'), hx('#CCC6BA')), stamp_extra, 4.0,
                                                 hx('#ABA294'), space)),
        brk=M('FreshBreak' + tag, build=SH.wood(hx('#E9DCBC'), hx('#CDBA92'), hx('#F0E6CE'), DIRT, -1, -1,
                                                 grain=0.35, gscale=6.0, seed=6.0, tone=0.2, fade_amt=0.2,
                                                 dirt_amt=0.0, space=space)))


MATS_BOT = make_mats('', SPACE)
MATS_TOP = make_mats('Top', SPACE_TOP)
# ---------- помощники ----------
def bm_chamfer_box(size, r):
    """Коробка с фаской r на всех рёбрах (копия из build_fence_old.py): 44 треугольника, грани фаски — 'edge'."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    res = bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=1, affect='EDGES',
                          profile=0.5, clamp_overlap=True)
    for f in res['faces']:
        f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_box(size, cull_top=False, cull_bottom=False):
    """Простая коробка (12 треугольников) — шашки и лаги, у которых фаску не видно."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.normal_update()
    for f in bm.faces:
        if (cull_top and f.normal.z > 0.9) or (cull_bottom and f.normal.z < -0.9):
            f[clay] = 1
    return bm


def bm_broken_board(L, w, h, rnd, teeth=6, depth=0.06):
    """Доска вдоль X, конец −X сломан: излом зубьями поперёк ширины, длинная щепа по южному краю; грани излома —
    материал 1 (свежая светлая древесина). Целый конец +X — прямой (он крашен синим)."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    hx_ = L / 2
    ys = [w / 2 - w * i / (teeth - 1) for i in range(teeth)]       # с +y на −y: обход против часовой сверху
    xs = [-hx_ + rnd.uniform(-depth * 0.5, depth * 0.5) for _ in ys]
    xs[-1] = -hx_ - depth * 1.4                                    # щепа по краю −y
    xs[-2] = -hx_ - depth * 0.6
    prof = [(hx_, -w / 2), (hx_, w / 2)] + list(zip(xs, ys))
    bot = [bm.verts.new((px_, py_, -h / 2)) for px_, py_ in prof]
    top = [bm.verts.new((px_, py_, h / 2 - (0.003 * rnd.random() if i > 1 else 0.0)))
           for i, (px_, py_) in enumerate(prof)]
    ft = bm.faces.new(top)
    fb = bm.faces.new(list(reversed(bot)))
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        if i >= 2 and j >= 2:                                      # между точками излома
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[ft, fb])
    return bm


VAR = {}


def new_variant(name):
    root = geo.empty('pv.' + name, size=0.3, props={'variant_root': name, 'model': MODEL})
    pv = {}
    for nd, par in (('pallet_bottom', None), ('pallet_top', None), ('board_bottom', 'pallet_bottom'),
                    ('board_top', 'pallet_top'), ('decal', None)):
        pv[nd] = geo.empty('pv.%s.%s' % (name, nd), pv[par] if par else root,
                           props={'export_node': nd, 'model': MODEL, 'variant': name,
                                  'export_parent': par or ''})
    VAR[name] = dict(root=root, pv=pv, rnd=random.Random(len(name) * 13))
    return VAR[name]


def part(v, name, bm, mats, node, uvw=1.0, M=None, smooth=False, wnormal=False, **props):
    pr = {'node': node, 'uvw': uvw, 'model': MODEL, 'variant': v['root']['variant_root'], 'tone': v['rnd'].random()}
    pr.update(props)
    ob = geo.mk_obj(name, bm, mats, v['pv'][node], smooth=smooth, wnormal=wnormal, props=pr)
    if M is not None:
        bpy.context.view_layer.update()
        ob.matrix_basis = v['pv'][node].matrix_world.inverted() @ M
    return ob


def board(v, name, PM, p0, p1, w, h, node, mat, r=0.005, ends=(1, 1), nails=0, nail_off=0.0, uvw=1.0, **props):
    """Доска между p0 и p1 (в осях поддона PM); волокна вдоль локальной X; торцы ends крашены синим."""
    Mw, L = SH.beam_frame(PM @ Vector(p0), PM @ Vector(p1))
    bm = bm_chamfer_box((L, w, h), r)
    return part(v, name, bm, mat, node, uvw=uvw, M=Mw, beam=1, half=L / 2, end0=ends[0], end1=ends[1],
                nails=nails, nail_off=nail_off, bw=w, **props)


def build_pallet(v, node, PM, MT, broken=None, kick_node=None, seed=0):
    """Один поддон в осях PM (низ поддона, центр): нижние доски, шашки, лаги, настил."""
    rnd = random.Random(seed)
    for x in COLS:                                               # нижние доски вдоль Y
        board(v, 'BottomBoard', PM, (x, -PW / 2, T_BOT / 2), (x, PW / 2, T_BOT / 2), BLK, T_BOT, node, MT['under'],
              r=0.004, uvw=0.8)
    for x in COLS:                                               # шашки: верх и низ закрыты досками
        for j, y in enumerate(ROWS):
            outer = j != 1
            bm = bm_box((BLK, BLK, H_BLK), cull_top=True, cull_bottom=True)
            part(v, 'Block', bm, MT['block'], node, uvw=(3.6 if j == 0 else 1.5 if j == 2 else 0.4),
                 M=PM @ Matrix.Translation((x + rnd.uniform(-0.004, 0.004), y, Z_BLK + H_BLK / 2)),
                 stamp=1 if outer else 0)
    for y in ROWS:                                               # лаги вдоль X: простые коробки
        bm = bm_box((PL, BLK, T_LAG))
        part(v, 'Lag', bm, MT['under'], node, uvw=0.7, M=PM @ Matrix.Translation((0, y, Z_LAG + T_LAG / 2)),
             beam=1, half=PL / 2, end0=1, end1=1, nails=0, nail_off=0.0, bw=BLK)
    for i, (x, w) in enumerate(zip(TOP_X, TOP_W)):              # настил: семь досок вдоль Y
        nd = kick_node if (kick_node and i == KICK) else node
        if broken is not None and i == broken:
            y0 = -0.10                                           # южная часть доски отломана
            L = PW / 2 - y0
            Mw, _ = SH.beam_frame(PM @ Vector((x, y0, Z_TOP + T_TOP / 2)), PM @ Vector((x, PW / 2, Z_TOP + T_TOP / 2)))
            bm = bm_broken_board(L, w, T_TOP, random.Random(seed + 5))
            part(v, 'BrokenBoard', bm, [MT['top'], MT['brk']], node, uvw=1.2, M=Mw, beam=1, half=L / 2, end0=0,
                 end1=1, nails=1, nail_off=(y0 + PW / 2) / 2, bw=w)
            continue
        kick = nd == kick_node                              # низ доски, которую отрывают, видно — не удаляем
        board(v, 'TopBoard', PM, (x, -PW / 2, Z_TOP + T_TOP / 2), (x, PW / 2, Z_TOP + T_TOP / 2), w, T_TOP, nd,
              MT['top'], r=0.005, nails=1, uvw=2.4 if kick else 1.15, stamp_top=1 if kick else 0,
              **({'shrink_down': 1} if kick else {}))


# ======================================================================================================
V = new_variant('pallets')
PM_BOT = Matrix.Identity(4)
PM_TOP = Matrix.Translation((0.035, 0.03, PH)) @ Matrix.Rotation(rad(4.0), 4, 'Z')
# узлы стадий: шарнир каждого поддона — в его низу по центру; доска, которую выбивает герой, — дочерний узел
HINGE = Vector((TOP_X[KICK], ROWS[2], Z_TOP))                  # на северной лаге: южный конец доски поднимается
V['pv']['pallet_bottom'].matrix_basis = PM_BOT
V['pv']['pallet_top'].matrix_basis = PM_TOP
V['pv']['board_bottom'].matrix_basis = Matrix.Translation(HINGE)
V['pv']['board_top'].matrix_basis = Matrix.Translation(HINGE)
bpy.context.view_layer.update()
build_pallet(V, 'pallet_bottom', PM_BOT, MATS_BOT, kick_node='board_bottom', seed=3)
build_pallet(V, 'pallet_top', PM_TOP, MATS_TOP, broken=BROKEN, kick_node='board_top', seed=8)
V['size'] = (1.30, 0.95)
# use — с востока (Каталог: «наступает левой ногой на поддон, выбивает доску пяткой»): герой в профиль к камере,
# лицом к выбиваемой доске (крайняя восточная доска настила), руки и доска видны
USE = (Vector((PL / 2 + 0.42, -0.20, 0.0)), Vector((TOP_X[KICK], -0.20, 0.0)))
STEP = {'pallet_bottom': PM_BOT @ Vector((TOP_X[KICK - 1], ROWS[1], PH)),
        'pallet_top': PM_TOP @ Vector((TOP_X[KICK - 1], ROWS[1], PH))}

# ---------- декаль «нет поддонов»: труха на земле ----------
DEC_W, DEC_H, DEC_SIZE = 512, 384, (1.5, 1.125)


def vnoise(h, w, cells, rnd):
    gy, gx = cells
    g = np.array([[rnd.random() for _ in range(gx + 3)] for _ in range(gy + 3)], dtype=np.float32)
    ys = np.linspace(1, gy + 1, h, endpoint=False)
    xs = np.linspace(1, gx + 1, w, endpoint=False)
    yi, xi = ys.astype(int), xs.astype(int)
    ty, tx = ys - yi, xs - xi
    ty = ty * ty * (3 - 2 * ty)
    tx = tx * tx * (3 - 2 * tx)
    a = g[np.ix_(yi, xi)]; b = g[np.ix_(yi, xi + 1)]; c = g[np.ix_(yi + 1, xi)]; d = g[np.ix_(yi + 1, xi + 1)]
    return (a * (1 - tx) + b * tx) * (1 - ty[:, None]) + (c * (1 - tx) + d * tx) * ty[:, None]


def srgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


def make_decal(seed):
    """Отпечаток трёх нижних досок (полосы бледной примятой травы с тёмным сырым краем), труха — несколько мягких
    бурых пятен гнилого дерева с отдельными крошками, светлые щепки и пара синих щепок с торцов. Крупными
    пятнами, без ряби: мелкий шум только по краю пятен."""
    rnd = random.Random(seed)
    h, w = DEC_H, DEC_W
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (xx + 0.5) / w * DEC_SIZE[0] - DEC_SIZE[0] / 2
    Y = DEC_SIZE[1] / 2 - (yy + 0.5) / h * DEC_SIZE[1]
    n1 = vnoise(h, w, (6, 8), rnd)
    n2 = vnoise(h, w, (18, 24), rnd)
    col = np.zeros((h, w, 3), np.float32)
    col[:] = srgb('#C4B781')
    alpha = np.zeros((h, w), np.float32)
    for x in COLS:                                               # отпечатки досок
        dx = np.abs(X - x) + (n2 - 0.5) * 0.016
        dy = np.abs(Y) + (n2 - 0.5) * 0.024
        inside = np.clip((BLK / 2 + 0.008 - dx) / 0.016, 0, 1) * np.clip((PW / 2 + 0.01 - dy) / 0.03, 0, 1)
        edge = inside * np.clip(1 - np.abs(dx - BLK / 2) / 0.012, 0, 1)
        col = col * (1 - edge[..., None] * 0.55) + srgb('#6E6040') * edge[..., None] * 0.55
        alpha = np.maximum(alpha, inside * (0.62 + 0.18 * n1))
    # труха: мягкие бурые пятна у досок, где гнили низы
    rot = np.zeros((h, w), np.float32)
    for cx, cy, rx, ry in ((-0.52, -0.22, 0.13, 0.09), (0.04, 0.18, 0.15, 0.10), (0.50, -0.30, 0.10, 0.08),
                           (-0.30, 0.30, 0.09, 0.07)):
        d = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2) + (n2 - 0.5) * 0.5
        rot = np.maximum(rot, np.clip((1.0 - d) / 0.35, 0, 1))
    cc = srgb('#8E7858') * (1 - (n1[..., None] - 0.5) * 0.25)
    col = col * (1 - rot[..., None]) + cc * rot[..., None]
    alpha = np.maximum(alpha, rot * 0.85)
    for k in range(40):                                          # отдельные крошки вокруг пятен
        cx, cy = rnd.uniform(-0.66, 0.66), rnd.uniform(-0.46, 0.46)
        r = rnd.uniform(0.006, 0.013)
        m = np.clip((r - np.hypot(X - cx, Y - cy)) / 0.003 + 0.5, 0, 1)
        c = srgb('#7A6548') if k % 3 else srgb('#A89070')
        col = col * (1 - m[..., None]) + c * m[..., None]
        alpha = np.maximum(alpha, m * 0.9)
    for k in range(13):                                          # щепки: светлые и синие
        cx, cy = rnd.uniform(-0.65, 0.65), rnd.uniform(-0.5, 0.45)
        ang = rnd.uniform(0, math.pi)
        L = rnd.uniform(0.05, 0.14)
        wd = rnd.uniform(0.006, 0.011)
        dxv, dyv = math.cos(ang), math.sin(ang)
        along = (X - cx) * dxv + (Y - cy) * dyv
        across = -(X - cx) * dyv + (Y - cy) * dxv
        taper = np.clip(1 - np.abs(along) / (L / 2), 0, 1) ** 0.4
        m = np.clip(1 - np.abs(across) / (wd * taper + 1e-4), 0, 1) * (np.abs(along) < L / 2)
        c = srgb('#4F739C') if k % 5 == 0 else srgb('#D8D0BE')
        col = col * (1 - m[..., None]) + c * m[..., None]
        alpha = np.maximum(alpha, m * 0.92)
    return np.concatenate([col, alpha[..., None]], axis=2)


DEC_IMG = bpy.data.images.new('pallets_decal', DEC_W, DEC_H, alpha=True)
DEC_IMG.colorspace_settings.name = 'sRGB'
DEC_IMG.pixels.foreach_set(np.ascontiguousarray(make_decal(7)[::-1]).astype(np.float32).ravel())
DEC_IMG.update()
DEC_IMG.pack()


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
    return m


M_DECAL = decal_mat()
for nm, v in VAR.items():
    w, d = DEC_SIZE
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((x, y, 0.004)) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    f = bm.faces.new(vs)
    for l in f.loops:
        l[uvl].uv = (0.0 if l.vert.co.x < 0 else 1.0, 0.0 if l.vert.co.y < 0 else 1.0)
    ob = geo.mk_obj('Decal', bm, M_DECAL, v['pv']['decal'], smooth=False, wnormal=False,
                    props={'node': 'decal', 'model': MODEL, 'variant': nm, 'decal': 1})
    ob.visible_shadow = False
    ob.hide_render = True

# ---------- пустышки ----------
for nm, v in VAR.items():
    loc, look = USE
    d = look - loc
    geo.empty('pv.%s.use' % nm, v['root'], loc, (0, 0, math.atan2(d.x, -d.y)),
              props={'export_empty': 'use', 'model': MODEL, 'variant': nm})
    for key, p in STEP.items():
        geo.empty('pv.%s.step_%s' % (nm, key.split('_')[1]), v['root'], p, (0, 0, 0),
                  props={'export_empty': 'step_' + key.split('_')[1], 'model': MODEL, 'variant': nm})

PLACE = {'pallets': Vector((0.0, 0.0, 0.0))}
for nm, v in VAR.items():
    v['root'].location = PLACE[nm]
bpy.context.view_layer.update()


def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


BODY = ('pallet_bottom', 'pallet_top', 'board_bottom', 'board_top')


def meshes(nm, nodes=BODY):
    return [o for o in desc(VAR[nm]['root']) if o.type == 'MESH' and o.get('node') in nodes]


for nm in VAR:
    t = {}
    for o in meshes(nm, BODY):
        t[o['node']] = t.get(o['node'], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('TRIS', nm, t, 'TOTAL', sum(t.values()))

# ---------- сцена превью ----------
SH.make_shelter_ground()
UA = VAR['pallets']['root'].matrix_world
HERO_LOC = UA @ USE[0]
SH.make_hero_posed(HERO_LOC, UA @ USE[1], hands=UA @ Vector((TOP_X[KICK] + 0.02, -0.30, 0.62)), lean_deg=32)
OUTL = [(meshes('pallets'), 1, True), (list(desc(P.ST['hero'])), 2, True)]
P.setup_outline(OUTL)
for o in meshes('pallets', ('decal',)):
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


def pose_reset(night=False, stage=2):
    """stage: 2 — оба поддона, 1 — только нижний, 0 — нет (декаль)."""
    for o in bpy.data.objects:
        if o.name in REST:
            o.matrix_basis = REST[o.name][0].copy()
            o.hide_render = REST[o.name][1]
    for nm in VAR:
        for o in meshes(nm, ('pallet_top', 'board_top')):
            o.hide_render = stage < 2
        for o in meshes(nm, ('pallet_bottom', 'board_bottom')):
            o.hide_render = stage < 1
        for o in meshes(nm, ('decal',)):
            o.hide_render = stage != 0
    P.set_mode(night)
    bpy.context.view_layer.update()


def frame_dir(width, target, yaw_deg):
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


def region(nm, pad=0.10, z=0.35):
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
    """Ч/б-проверка 20 м: яркость (Rec. 709 по sRGB) вещи по маске силуэта против травы рядом на солнечной стороне."""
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
        Yb = _box_blur(Y, 6)                                  # «размыто»: средняя яркость пятна вещи
        er = _box_blur(m.astype(np.float32), 4) > 0.999       # без каймы 4 px: контур в игре только при наведении
        objb = Yb[er]
        gl = []
        for p_ in gpts:
            x, y = P.to_pixels(p_)
            gl.append(float(np.median(Y[y - 3:y + 4, x - 3:x + 4])))
        g = float(np.median(gl))
        print('BW_CHECK %s obj luma median %.0f p25 %.0f p75 %.0f | grass %.0f | contrast median %+.0f%% p25 %+.0f%% '
              'p75 %+.0f%%' % (nm, np.median(obj) * 255, np.percentile(obj, 25) * 255,
                               np.percentile(obj, 75) * 255, g * 255, (np.median(obj) / g - 1) * 100,
                               (np.percentile(obj, 25) / g - 1) * 100, (np.percentile(obj, 75) / g - 1) * 100))
        print('BW_CHECK %s blurred: median %+.0f%% p25 %+.0f%% p75 %+.0f%%' % (
            nm, (np.median(objb) / g - 1) * 100, (np.percentile(objb, 25) / g - 1) * 100,
            (np.percentile(objb, 75) / g - 1) * 100))
    x0, y0, x1, y1 = box
    gcrop = Y[y0:y1, x0:x1]
    gb = _box_blur(gcrop, 5)
    row = np.concatenate([gcrop, np.ones((gcrop.shape[0], 12)), gb], axis=1)
    row = np.repeat(np.repeat(row, 2, axis=0), 2, axis=1)
    rgba = np.ones(row.shape + (4,), dtype=np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = row
    P._save(rgba, dst)


ALL = meshes('pallets')
CENTER = Vector((0.0, 0.0, 0.0))
REG_ALL = region('pallets') + [HERO_LOC + Vector((0, 0, 1.8))]
GRASS = {nm: [VAR[nm]['root'].matrix_world @ Vector((x, y, 0)) for x, y in ((-0.5, -0.95), (0.0, -1.05), (0.4, -0.95))]
         for nm in VAR}

if want('closeup'):
    pose_reset()
    P.ST['hero'].location.z = -50                         # крупный план — без героя (он в кадре work)
    P.frame(2.0, CENTER + Vector((0.0, 0.0, 0.15)))
    render('01_closeup')
if want('stamp'):
    pose_reset()
    P.ST['hero'].location.z = -50
    P.look_at(Vector((-0.40, -1.75, 0.62)), Vector((-0.30, -0.40, 0.14)), fov_deg=30)
    render('01b_stamp_ends')
if want('work'):
    pose_reset()
    P.frame(2.6, HERO_LOC + Vector((-0.55, 0.15, 0.55)))
    render('02_work_hands')
if want('day8'):
    pose_reset()
    P.frame(8.0, CENTER + Vector((0.2, 0.0, 0.4)))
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
                     [(k, GRASS[k], region(k, 0.02)) for k in VAR])
            os.remove(path('_sil20'))
            os.remove(path('_day20'))
if want('sil'):
    pose_reset()
    P.frame(3.2, CENTER + Vector((0.3, 0, 0.4)))
    P.silhouette(True, keep=ALL)
    render('08_silhouette')
    P.silhouette(False)
if want('dirs'):
    tiles_day, tiles_sil = [], []
    for hd in (0, 45, 90, 135, 180, 225, 270, 315):
        pose_reset()
        VAR['pallets']['root'].rotation_euler = (0, 0, rad(hd))
        P.ST['hero'].location.z = -50
        bpy.context.view_layer.update()
        P.frame(20.0, CENTER)
        reg = [Vector((x, y, z)) for x in (-0.85, 0.85) for y in (-0.85, 0.85) for z in (0, 0.5)]
        render('_dir_%03d' % hd)
        crop_around(path('_dir_%03d' % hd), path('_dir_%03d_c' % hd), reg, pad=6, scale=3)
        tiles_day.append(path('_dir_%03d_c' % hd))
        P.silhouette(True, keep=ALL)
        render('_dirsil_%03d' % hd)
        P.silhouette(False)
        crop_around(path('_dirsil_%03d' % hd), path('_dirsil_%03d_c' % hd), reg, pad=6, scale=3)
        tiles_sil.append(path('_dirsil_%03d_c' % hd))
    P.montage(tiles_day, 4, path('09_dirs20_day'))
    P.montage(tiles_sil, 4, path('10_dirs20_sil'))
    pose_reset()
    for f_ in os.listdir(OUT):
        if f_.startswith('_dir'):
            os.remove(os.path.join(OUT, f_))
if want('side'):
    pose_reset()
    P.look_at(CENTER + Vector((-3.6, -2.6, 0.35)), CENTER + Vector((0.0, 0.0, 0.18)), fov_deg=36)
    render('11_side_ground')
if want('rear'):
    pose_reset()
    frame_dir(4.0, CENTER + Vector((0, 0, 0.2)), 180)
    render('13_rear')
if want('stages'):
    tiles = []
    for st in (2, 1, 0):
        pose_reset(stage=st)
        P.frame(4.2, CENTER + Vector((0.25, 0.0, 0.2)))
        render('_stage_%d' % st)
        tiles.append(path('_stage_%d' % st))
    P.montage(tiles, 3, path('15_stages_2_1_0'))
    for f_ in tiles:
        os.remove(f_)
    pose_reset()
if want('board'):                                          # доска для самодельной лопаты: как окрашена
    pose_reset(stage=1)
    P.ST['hero'].location.z = -50
    P.look_at(Vector((0.95, -1.05, 0.55)), Vector((0.50, -0.32, 0.12)), fov_deg=30)
    render('17_board_for_shovel')
    pose_reset()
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
    tiles = []
    for st, keys in ((2, ('use', 'step_top', 'board_top')), (1, ('use', 'step_bottom', 'board_bottom'))):
        pose_reset(stage=st)
        mk = []
        for key in keys:
            if key.startswith('board'):
                ue = VAR['pallets']['pv'][key]
            else:
                ue = [o for o in desc(VAR['pallets']['root']) if o.get('export_empty') == key][0]
            loc = ue.matrix_world.translation
            mk.append(geo.mk_obj('Marker', geo.bm_ico(0.03, 2), em, None, loc, wnormal=False))
            if key == 'use':
                fwd = ue.matrix_world.to_3x3() @ Vector((0, -1, 0))
                mk.append(geo.mk_obj('Marker_dir', geo.bm_tube([loc + Vector((0, 0, 0.02)),
                                                                loc + fwd * 0.40 + Vector((0, 0, 0.02))], 0.013,
                                                               seg=6), em, None, smooth=False, wnormal=False))
            cu = bpy.data.curves.new('Label', 'FONT')
            cu.body = key
            cu.size = 0.07
            lab = bpy.data.objects.new('Label', cu)
            sc.collection.objects.link(lab)
            lab.data.materials.append(tmat)
            off = {'use': (0.05, -0.10, 0.03), 'step_top': (0.05, -0.02, 0.05), 'step_bottom': (0.05, -0.02, 0.05),
                   'board_top': (-0.34, 0.05, 0.06), 'board_bottom': (-0.40, 0.05, 0.06)}[key]
            lab.location = loc + Vector(off)
            lab.rotation_euler = (math.pi / 2 - P.PITCH, 0, 0)
            lab.visible_shadow = False
            mk.append(lab)
        P.ST['hero'].location.z = -50
        P.frame(3.0, CENTER + Vector((0.25, -0.15, 0.2)))
        render('_points_%d' % st)
        tiles.append(path('_points_%d' % st))
        for o in mk:
            bpy.data.objects.remove(o, do_unlink=True)
    P.montage(tiles, 2, path('16_points'))
    for f_ in tiles:
        os.remove(f_)
    pose_reset()
print('BUILD DONE')
