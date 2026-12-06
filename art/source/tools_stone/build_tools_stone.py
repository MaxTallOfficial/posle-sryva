# Самодельные инструменты тира 0 — первое, что герой делает на верстаке (шаги 2–3 обучения):
#   tool_axe_stone   — каменное рубило: плоский заострённый камень в расщепе кривой палки, ржавая проволока,
#                      поверх — жёлтая бечёвка; на топорище остался сучок. 0,7 м.
#   tool_pick_stone  — кирка-клевец: длинный острый камень поперёк в расщепе палки, сзади тупой камень-клин
#                      0,15 м (плечи головы ≈ 2 : 1, силуэт «Т»), проволока крест-накрест, на хвате синяя
#                      изолента #2E6BC6. 0,8 м, голова 0,43 м.
#   tool_shovel_wood — деревянная лопата: полотно — обрезок доски поддона (серая доска, торец крашен выгоревшим
#                      синим #4F739C, чёрный трафаретный штамп: рамка и под ней две цифры), низ стёсан на клин;
#                      доска в расщепе черенка-палки на проволоке, Т-ручка — вторая палка на проволоке. 1,2 м.
# Все три — «камень или доска в расщепе палки на проволоке» (Каталог 1.3, тир 0 самодельный); силуэты разные:
# топор — короткая рукоять с полотном вбок, кирка — Т с длинной головой, лопата — самая длинная, с полотном
# на конце и Т-ручкой на другом (Каталог 3.1, силуэтный тест группы).
#
# Запуск (из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/tools_stone/build_tools_stone.py --python-exit-code 1 -- [tool=axe|pick|shovel] [кадры]
#   "$B" -b art/source/tools_stone/tools_stone.blend --python art/source/tools_stone/export_tools_stone.py --python-exit-code 1
#       (→ контейнер инструментов героя art/export/tools_hero.glb и маска износа tools_hero_wear.png)
#   "$B" -b art/source/tools_stone/tools_stone.blend --python art/source/tools_stone/check_tools_stone_glb.py --python-exit-code 1
# Кадры (по умолчанию все): close work8 hit night8 day20 night20 sil dirs side rear stow bench icons points breaks
#                           group (общие: bench icons group — один раз на все три; hit — у топора и кирки)
# Куда рендерить: переменная TS_RENDERS (по умолчанию временная папка сборщика), подпапки axe / pick / shovel / all.
#
# Оси сборки (Blender). Начало координат — grip_r (хват правой руки, Каталог 1.6).
#   +Z — вдоль рукояти к рабочему концу (к камню, к полотну лопаты);
#   −Y — куда бьёт рабочая кромка: лезвие топора, остриё кирки; у лопаты −Y — ребро полотна, удар — в +Z;
#   ±X — плоские стороны полотна и головы.
# Оси .glb (договор с игрой) = ITEM_R · оси сборки, ITEM_R — 180° вокруг Y сборки. В glTF:
#   −Y — к рабочему концу, +Y — к концу рукояти; +Z — куда бьёт рабочая кромка; ±X — плоские стороны.
# Так предмет, положенный в осях пустышек out_top / out_top_2 верстака (поворот +90° вокруг Z glTF: +Y предмета
# → −X мира, +X предмета → вверх), ложится рукоятью влево, плашмя, лезвием к камере — как написано в договоре
# верстака («рукоятью (+Y предмета) влево (−X)»). Рабочий конец — справа, у тисков.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm, put, S, band
from lib.toon import toon_mat
from lib import look
import mathutils
DETAIL = look.ON      # стиль «фактуры»: детальнее геометрия (витки проволоки, ступени изоленты, сколы камня)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ONLY = None
for a in args:
    if a.startswith('tool='):
        ONLY = a.split('=')[1]
FRAMES = [a for a in args if '=' not in a]
OUT_ROOT = os.environ.get('TS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/tools_stone')
rad = math.radians
TOOLS = ('axe', 'pick', 'shovel')
NAMES = {'axe': 'tool_axe_stone', 'pick': 'tool_pick_stone', 'shovel': 'tool_shovel_wood'}
# Оси .glb = ITEM_R · оси сборки: поворот на 180° вокруг Y сборки (в glTF — вокруг Z). Рабочий конец уходит в −Z
# сборки (−Y glTF), лезвие остаётся в −Y сборки (+Z glTF), плоскости ±X меняются местами. Так предмет в осях
# out_top ложится рукоятью влево, плашмя, лезвием к камере (export_tools_stone.py выгружает уже в этих осях).
ITEM_R = Matrix.Rotation(math.pi, 4, 'Y')

sc = P.setup_scene((1920, 1080), 32)


# ======================================================================================================
# ---------- материалы ----------
def oattr(nt, name):
    return SH.obj_attr(nt, name)


def gattr(nt, name):
    return SH.geo_attr(nt, name)


def smooth01(nt, v, a, b):
    return maprange(nt, v, a, b, 0.0, 1.0)


def wear_out(nt, v):
    """Маска износа прочности (Каталог 1.4): узел WEAR — порог прочности, ниже которого пятно проявляется
    (0,5 — ниже 50 %, 0,25 — ниже 25 %, 0 — никогда). Выгрузка печёт её в отдельную серую карту."""
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = 'MAXIMUM'
    n.name = n.label = 'WEAR'
    put(nt, n.inputs[0], v)
    n.inputs[1].default_value = 0.0
    return n


STRETCH = {'X': (0.07, 1.0, 1.0), 'Y': (1.0, 0.07, 1.0), 'Z': (1.0, 1.0, 0.07)}
STRETCH2 = {'X': (0.04, 1.0, 1.0), 'Y': (1.0, 0.04, 1.0), 'Z': (1.0, 1.0, 0.04)}
AX = {'X': 0, 'Y': 1, 'Z': 2}


def stick_mat(name, base, dark, polish_col, bark_col, bark_dark, seed, axis='Z', bark=0.30, grain=0.13,
              knots=0.5, polish=(), extra=None, bump_amt=1.0, crack=None):
    """Ошкуренная палка: волокна вдоль axis, свой тон детали ('tone'), полосы недоснятой коры, затёртые руками
    места хвата (polish = [(от, до)] по оси: темнее пятнами, без коры), сучки, трещины вдоль волокон.
    extra(nt, po, c) → c. Износ «рабочее»: крупными пятнами, тише формы."""
    def build(nt, g):
        po = texco(nt, None).outputs['Object']
        t = oattr(nt, 'tone')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (7.3, 3.1, 5.7)))
        along = sepxyz(nt, po)[AX[axis]]
        c = mixc(nt, fm(nt, 'MULTIPLY', t, 0.35), base, dark)
        g1 = noise(nt, po2, 2.5, 3.0, (seed, 0.3, 0.0), stretch=STRETCH[axis])
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, g1, 0.36, 0.64), grain), c, dark)
        g2 = noise(nt, po2, 13.0, 2.0, (seed + 3.0, 1.1, 0.0), stretch=STRETCH[axis])
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, g2, 0.57, 0.64), grain * 0.8), c, dark)
        if knots:
            kn = noise(nt, po2, 6.0, 1.0, (seed + 7.0, 2.0, 0.5))
            c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, kn, 0.745, 0.765), knots), c,
                     mixc(nt, 1.0, dark, (0.62, 0.58, 0.55, 1), 'MULTIPLY'))
        pol = None
        for a, b in polish:
            m_ = band(nt, along, a, b, 0.02)
            pol = m_ if pol is None else fm(nt, 'MAXIMUM', pol, m_)
        if bark > 0:
            # недоснятая кора — редкие узкие полосы вдоль палки, не пятна
            bn = noise(nt, po2, 16.0, 2.0, (seed + 2.0, 5.0, 1.0), stretch=STRETCH2[axis])
            thr = 0.5 + (0.5 - bark) * 0.4
            bm_ = smooth01(nt, bn, thr, thr + 0.012)
            if pol is not None:
                bm_ = fm(nt, 'MULTIPLY', bm_, fm(nt, 'SUBTRACT', 1.0, pol))
            fis = noise(nt, po2, 15.0, 2.0, (seed, 3.0, 0.0), stretch=STRETCH[axis])
            bc = mixc(nt, smooth01(nt, fis, 0.45, 0.62), bark_col, bark_dark)
            c = mixc(nt, bm_, c, bc)
        if pol is not None:
            # места хвата: тёмная затёртость от рук пятнами (кора там стёрта)
            gp = smooth01(nt, noise(nt, po2, 9.0, 2.0, (seed + 13.0, 0.7, 0.0), stretch=STRETCH[axis]), 0.40, 0.60)
            c = mixc(nt, fm(nt, 'MULTIPLY', pol, fm(nt, 'ADD', 0.30, fm(nt, 'MULTIPLY', gp, 0.40))), c, polish_col)
        if extra:
            c = extra(nt, po, c)
        if crack:
            # износ: ниже 25 % прочности трещина вдоль расщепа уходит вниз по палке (по передней и задней сторонам)
            x_, y_, z_ = sepxyz(nt, po)
            nrm = sepxyz(nt, texco(nt, None).outputs['Normal'])
            wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 30.0, 1.0, (seed, 0, 0)), 0.5), 0.006)
            ln = smooth01(nt, fm(nt, 'ABSOLUTE', fm(nt, 'ADD', x_, wob)), 0.005, 0.002)
            side = smooth01(nt, fm(nt, 'ABSOLUTE', nrm[1]), 0.35, 0.6)
            wear_out(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', ln, side),
                                                band(nt, z_, crack[0], crack[1], 0.01)), 0.25))
        return c

    def bump(nt):
        po = texco(nt, None).outputs['Object']
        t = oattr(nt, 'tone')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (7.3, 3.1, 5.7)))
        g2 = noise(nt, po2, 13.0, 2.0, (seed + 3.0, 1.1, 0.0), stretch=STRETCH[axis])
        h = fm(nt, 'MULTIPLY', smooth01(nt, g2, 0.57, 0.64), -0.4 * bump_amt)
        if bark > 0:
            bn = noise(nt, po2, 16.0, 2.0, (seed + 2.0, 5.0, 1.0), stretch=STRETCH2[axis])
            thr = 0.5 + (0.5 - bark) * 0.4
            h = fm(nt, 'ADD', h, fm(nt, 'MULTIPLY', smooth01(nt, bn, thr, thr + 0.012), 0.6 * bump_amt))
        return h
    return toon_mat(name, build=build, bump=bump, bump_strength=0.5, bump_distance=0.002)


def endcap_mat(name, base, ring, dark, seed=0.0):
    """Торец палки (свежий срез): кольца по атрибуту 'capr' (0 в центре торца, 1 на краю), тёмная кайма коры."""
    def build(nt, g):
        po = texco(nt, None).outputs['Object']
        r = gattr(nt, 'capr')
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 60.0, 1.0, (seed, 0, 0)), 0.5), 0.12)
        rr = fm(nt, 'FRACT', fm(nt, 'MULTIPLY', fm(nt, 'ADD', r, wob), 4.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, rr, 0.72, 0.9), 0.55), base, ring)
        c = mixc(nt, smooth01(nt, r, 0.80, 0.92), c, dark)
        return mixc(nt, smooth01(nt, r, 0.14, 0.05), c, ring)
    return toon_mat(name, build=build)


def stone_mat(name, base, light, dark, seed, chip_amt=0.85, patch=0.35, gloss=0.0, extra=None):
    """Камень крупными гранями (плоское затенение): пятна темнее (patch), свой тон каждой грани ('facet'),
    светлая свежая сколотая кромка ('chip' — вершины у рабочей кромки), лёгкое зерно ≤ 5 %."""
    def build(nt, g):
        po = texco(nt, None).outputs['Object']
        n = noise(nt, po, 5.0, 2.0, (seed, seed * 1.3, 0.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, n, 0.52, 0.60), patch), base, dark)
        f = gattr(nt, 'facet')
        c = mixc(nt, f, mixc(nt, 1.0, c, (0.86, 0.86, 0.85, 1), 'MULTIPLY'),
                 mixc(nt, 1.0, c, (1.09, 1.09, 1.08, 1), 'MULTIPLY'))
        fine = noise(nt, po, 40.0, 2.0, (seed + 2.0, 0.0, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, fine, 0.45, 0.7), 0.35), c,
                 mixc(nt, 1.0, c, (0.92, 0.92, 0.9, 1), 'MULTIPLY'))
        ch = gattr(nt, 'chip')
        cn = noise(nt, po, 22.0, 1.0, (seed + 5.0, 1.0, 0.0))
        chm = fm(nt, 'MULTIPLY', smooth01(nt, fm(nt, 'ADD', ch, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', cn, 0.5), 0.3)),
                                          0.5, 0.62), chip_amt)
        c = mixc(nt, chm, c, light)
        # износ: ниже 50 % — выщербины по рабочей кромке
        nick = smooth01(nt, noise(nt, po, 45.0, 1.0, (seed + 11.0, 0.0, 2.0)), 0.56, 0.6)
        wear_out(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', smooth01(nt, ch, 0.35, 0.6), nick), 0.5))
        if extra:
            c = extra(nt, po, c)
        return c

    def bump(nt):
        po = texco(nt, None).outputs['Object']
        return fm(nt, 'MULTIPLY', noise(nt, po, 30.0, 2.0, (seed + 9.0, 0.0, 0.0)), 0.5)
    return toon_mat(name, build=build, gloss=gloss, bump=bump, bump_strength=0.25, bump_distance=0.0015)


def wire_mat(name, pitch=0.0075, base=None, crest=None, gap=None, rust=None, seed=0.0, attr=None, strands=3,
             rust_amt=0.6):
    """Ржавая вязальная проволока витками. Витки — по винтовой линии вокруг оси Z детали (attr=None) или вдоль
    петли (attr='u': координата поперёк ленты −1..1, strands — сколько проволочек в ленте). Гребни витков светлее
    (металл блестит на сгибах), между витками тёмная щель, ржавчина крупными пятнами."""
    base = base or hx('#4B3A2F')
    crest = crest or hx('#857B70')
    gap = gap or hx('#2A211B')
    rust = rust or hx('#8C4E2C')

    def phase(nt):
        po = texco(nt, None).outputs['Object']
        if attr:
            u = gattr(nt, attr)
            return po, fm(nt, 'MULTIPLY', fm(nt, 'ADD', u, 1.0), strands * 0.5)
        x, y, z = sepxyz(nt, po)
        around = fm(nt, 'DIVIDE', fm(nt, 'ARCTAN2', y, x), 2 * math.pi)
        return po, fm(nt, 'ADD', fm(nt, 'DIVIDE', z, pitch), around)

    def tri(nt):
        po, ph = phase(nt)
        s = fm(nt, 'FRACT', ph)
        return po, fm(nt, 'SUBTRACT', 1.0, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'MULTIPLY', s, 2.0), 1.0)))

    def build(nt, g):
        po, tr = tri(nt)
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, tr, 0.62, 0.95), 0.55), base, crest)
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, tr, 0.30, 0.05), 0.7), c, gap)
        rn = noise(nt, po, 9.0, 2.0, (seed, 2.0, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, rn, 0.50, 0.58), rust_amt), c, rust)
        # износ: ниже 50 % обмотка ослабла — витки разошлись пятнами (тёмные щели)
        ln_ = smooth01(nt, noise(nt, po, 14.0, 1.0, (seed + 6.0, 1.0, 0.0)), 0.55, 0.6)
        wear_out(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', ln_, smooth01(nt, tr, 0.35, 0.1)), 0.5))
        return c

    def bump(nt):
        po, tr = tri(nt)
        return fm(nt, 'SQRT', tr)
    return toon_mat(name, build=build, gloss=0.0, bump=bump, bump_strength=0.55, bump_distance=0.0016)


def twine_mat(name, base, dark, pitch=0.0095, seed=0.0):
    """Бечёвка витками по винтовой линии вокруг оси Z: жгуты с тёмной щелью, грязь пятнами."""
    def tri(nt):
        po = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, po)
        ph = fm(nt, 'ADD', fm(nt, 'DIVIDE', z, pitch), fm(nt, 'DIVIDE', fm(nt, 'ARCTAN2', y, x), 2 * math.pi))
        s = fm(nt, 'FRACT', ph)
        return po, fm(nt, 'SUBTRACT', 1.0, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'MULTIPLY', s, 2.0), 1.0)))

    def build(nt, g):
        po, tr = tri(nt)
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, tr, 0.35, 0.05), 0.75), base, dark)
        dn = noise(nt, po, 7.0, 2.0, (seed, 1.0, 3.0))
        wear_out(nt, fm(nt, 'MULTIPLY', smooth01(nt, noise(nt, po, 12.0, 1.0, (seed + 4.0, 0, 0)), 0.56, 0.6), 0.5))
        return mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, dn, 0.52, 0.62), 0.35), c, hx('#9C7E3E'))

    def bump(nt):
        po, tr = tri(nt)
        return fm(nt, 'SQRT', tr)
    return toon_mat(name, build=build, bump=bump, bump_strength=0.8, bump_distance=0.003)


def tape_mat(name, base, edge, scuff, pitch=0.024, seed=0.0, z_end=None):
    """Изолента внахлёст по винтовой линии: тёмная кромка каждого витка (ступенька нахлёста), потёртости светлее,
    грязь пятнами; z_end — верхний край обмотки, у него косой срез ленты."""
    def ph(nt):
        po = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, po)
        return po, z, fm(nt, 'FRACT', fm(nt, 'ADD', fm(nt, 'DIVIDE', z, pitch),
                                         fm(nt, 'DIVIDE', fm(nt, 'ARCTAN2', y, x), 2 * math.pi)))

    def build(nt, g):
        po, z, s = ph(nt)
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, s, 0.10, 0.02), 0.65), base, edge)
        sn = noise(nt, po, 6.0, 2.0, (seed, 4.0, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, sn, 0.58, 0.64), 0.45), c, scuff)
        gn = noise(nt, po, 4.0, 2.0, (seed + 3.0, 1.0, 0.0))
        # износ: ниже 50 % изолента отклеивается — край витков задирается пятнами
        wear_out(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', smooth01(nt, s, 0.2, 0.02),
                                            smooth01(nt, noise(nt, po, 8.0, 1.0, (seed + 5.0, 0, 0)), 0.5, 0.56)), 0.5))
        return mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, gn, 0.55, 0.65), 0.3), c, hx('#4A4A3A'))

    def bump(nt):
        po, z, s = ph(nt)
        return s
    return toon_mat(name, build=build, gloss=0.5, bump=bump, bump_strength=0.35, bump_distance=0.0015)


# ---------- цвета (sRGB) ----------
GRASS = '#7FA650'
STICK_A = dict(base=hx('#DCC6A0'), dark=hx('#B29A75'), polish_col=hx('#9C8466'), bark_col=hx('#6E5A48'),
               bark_dark=hx('#4E4034'))
STICK_P = dict(base=hx('#DAC5A2'), dark=hx('#AF9977'), polish_col=hx('#9A8367'), bark_col=hx('#6A5848'),
               bark_dark=hx('#4A3E33'))
STICK_S = dict(base=hx('#DDC8A3'), dark=hx('#B39D7C'), polish_col=hx('#9E8769'), bark_col=hx('#6F5B49'),
               bark_dark=hx('#4F4135'))
TWINE_Y = hx('#E9B637')
TAPE_B = hx('#2E6BC6')          # синяя изолента кирки (оранжевый занят тиром 3, Каталог 1.9)
PICK_STONE = '#D5CBB9'          # светлее на 10 % (ревью)
PICK_WEDGE = '#CEC4B3'
BOARD_GREY = '#C6C2B8'          # светлее травы на 15 %+ и в тени полотна (ч/б, 20 м)
PALLET_BLUE = '#4F739C'
STAMP_BLACK = hx('#1D1C1B')
MUD = hx('#6E5C46')
MUD_S = hx('#867057')  # земля на черенке светлее, чтобы палка не темнела на траве

M_END = endcap_mat('StickEnd', hx('#E3CB9C'), hx('#C9AC7A'), hx('#5E4B3B'))
M_WIRE = wire_mat('Wire', pitch=0.0095, seed=1.0)   # шаг витка ≥ 2 px атласа (241 px/м) — витки видны и в .glb
M_WIRE_LOOP = wire_mat('WireLoop', attr='u', strands=3, seed=4.0)


# ======================================================================================================
# ---------- геометрия ----------
def facet_layers(bm):
    fl = bm.faces.layers.float.get('facet') or bm.faces.layers.float.new('facet')
    cl = bm.verts.layers.float.get('chip') or bm.verts.layers.float.new('chip')
    return fl, cl


def spline(ctrl, t):
    """Катмулл-Ром по точкам ctrl [(t, value)], t — по возрастанию."""
    ts = [c[0] for c in ctrl]
    if t <= ts[0]:
        return ctrl[0][1]
    if t >= ts[-1]:
        return ctrl[-1][1]
    i = max(k for k in range(len(ts) - 1) if ts[k] <= t)
    p0 = ctrl[max(i - 1, 0)][1]; p1 = ctrl[i][1]; p2 = ctrl[i + 1][1]; p3 = ctrl[min(i + 2, len(ctrl) - 1)][1]
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


class Haft:
    """Палка вдоль Z: ось (x(z), y(z)) и полуоси сечения rx(z), ry(z) — сплайны по контрольным точкам."""
    def __init__(self, cx, cy, rx, ry, z0, z1, seed=1, jitter=0.02):
        self.cx, self.cy, self.rx, self.ry, self.z0, self.z1 = cx, cy, rx, ry, z0, z1
        self.seed, self.jitter = seed, jitter

    def c(self, z):
        return Vector((spline(self.cx, z), spline(self.cy, z), z))

    def frame(self, z, ref=Vector((1, 0, 0))):
        d = 0.004
        t = (self.c(z + d) - self.c(z - d)).normalized()
        u = (ref - t * ref.dot(t)).normalized()
        v = t.cross(u)
        return self.c(z), u, v, t

    def r(self, z):
        return spline(self.rx, z), spline(self.ry, z)


def ring(bm, c, u, v, rx, ry, seg, jit=None, phase=0.0):
    out = []
    for k in range(seg):
        a = 2 * math.pi * (k + phase) / seg
        j = jit[k] if jit else 1.0
        out.append(bm.verts.new(c + u * (rx * math.cos(a) * j) + v * (ry * math.sin(a) * j)))
    return out


def bridge(bm, a, b, flip=False):
    n = len(a)
    fs = []
    for k in range(n):
        j = (k + 1) % n
        q = (a[k], a[j], b[j], b[k])
        fs.append(bm.faces.new(tuple(reversed(q)) if flip else q))
    return fs


def fan_cap(bm, rng, center, reverse, mat=1):
    """Торец веером с центральной вершиной: атрибут 'capr' (0 в центре, 1 на краю) — кольца торца."""
    cl = bm.verts.layers.float['capr']
    cv = bm.verts.new(center)
    cv[cl] = 0.0
    for v in rng:
        v[cl] = 1.0
    n = len(rng)
    fs = []
    for k in range(n):
        j = (k + 1) % n
        f = bm.faces.new((rng[j], rng[k], cv) if reverse else (rng[k], rng[j], cv))
        f.material_index = mat
        fs.append(f)
    return fs


def bm_haft(h, zs, seg=8, cap0=True, cap1=True, cap0_cull=False, cap1_cull=False, end_round=(0.0, 0.0)):
    """Сетка палки по кольцам zs; торцы веером (материал 1). end_round — насколько торец скруглён (доля радиуса,
    на которую сужается крайнее кольцо)."""
    seg = max(seg, 64)                         # правило 2026-12-06: круглое — не меньше 64 граней
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    bm.verts.layers.float.new('capr')          # слои — до вершин: новый слой обнуляет ссылки на элементы
    sl = bm.verts.layers.float.new('seam')     # линия шва развёртки (одна образующая палки, сторона −X)
    rnd = random.Random(h.seed)
    jit = [1 + h.jitter * (rnd.random() - 0.5) * 2 for _ in range(seg)]
    rings = []
    for i, z in enumerate(zs):
        c, u, v, t = h.frame(z)
        rx, ry = h.r(z)
        k = 1.0
        if i == 0 and end_round[0]:
            k = 1 - end_round[0]
        if i == len(zs) - 1 and end_round[1]:
            k = 1 - end_round[1]
        jj = [1 + (x - 1) * (0.6 + 0.8 * rnd.random()) for x in jit]
        rg = ring(bm, c, u, v, rx * k, ry * k, seg, jj)
        rg[seg // 2][sl] = 1.0
        rings.append(rg)
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    if cap0:
        fs = fan_cap(bm, rings[0], h.c(zs[0]) + (h.c(zs[0]) - h.c(zs[1])).normalized() * 0.002, True)
        if cap0_cull:
            for f in fs:
                f[clay] = 1
    if cap1:
        fs = fan_cap(bm, rings[-1], h.c(zs[-1]) + (h.c(zs[-1]) - h.c(zs[-2])).normalized() * 0.002, False)
        if cap1_cull:
            for f in fs:
                f[clay] = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_band(h, z0, z1, off, seg=10, mid=0, sink=0.003, flare=0.0):
    """Обмотка поверх палки h от z0 до z1: открытая трубка с отступом off; края уходят в палку (sink)."""
    seg = max(seg, 64)
    bm = bmesh.new()
    geo.layers(bm)
    sl = bm.verts.layers.float.new('seam')
    e = min(0.006, (z1 - z0) * 0.2)
    zs = [(z0 - e * 0.3, -sink), (z0 + e, off)]
    for k in range(mid):
        zs.append((z0 + (z1 - z0) * (k + 1) / (mid + 1), off + flare))
    zs += [(z1 - e, off), (z1 + e * 0.3, -sink)]
    rings = []
    for z, o in zs:
        c, u, v, t = h.frame(z)
        rx, ry = h.r(z)
        rg = ring(bm, c, u, v, rx + o, ry + o, seg, None, 0.5)
        rg[seg // 2][sl] = 1.0
        rings.append(rg)
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_hull(points, flat_seed=0, chip=None):
    """Выпуклая оболочка точек — камень крупными гранями. chip(p) → 0..1 — свежая сколотая кромка у вершины."""
    bm = bmesh.new()
    geo.layers(bm)
    fl, cl = facet_layers(bm)
    vs = [bm.verts.new(p) for p in points]
    res = bmesh.ops.convex_hull(bm, input=vs)
    for v in [g for g in res.get('geom_interior', []) if isinstance(g, bmesh.types.BMVert)]:
        bm.verts.remove(v)
    for v in [g for g in res.get('geom_unused', []) if isinstance(g, bmesh.types.BMVert)]:
        if v.is_valid:
            bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    rnd = random.Random(flat_seed)
    for f in bm.faces:
        f[fl] = rnd.random()
    if chip:
        for v in bm.verts:
            v[cl] = chip(v.co)
    return bm


def bm_tube_frames(pts, rr, ra, seg=4, closed=True, attr='u', normals=None, uv=False):
    """Лента вдоль замкнутой ломаной pts: сечение — эллипс с полуосью ra поперёк ленты (вдоль normals[i])
    и rr по радиусу петли. Атрибут attr: координата поперёк ленты −1..1 (для проволочек вдоль петли)."""
    bm = bmesh.new()
    geo.layers(bm)
    ul = bm.verts.layers.float.new(attr)
    sl = bm.verts.layers.float.new('seam')       # шов развёртки: поперёк ленты у первой точки и вдоль по одной кромке
    n = len(pts)
    cen = sum(pts, Vector()) / n
    rings = []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
        nn = normals[i] if normals else Vector((0, 0, 1))
        w = (nn - t * nn.dot(t)).normalized()                # поперёк ленты
        r_ = t.cross(w).normalized()                          # по радиусу
        if r_.dot(p - cen) < 0:
            r_ = -r_
        rg = []
        for k in range(seg):
            a = 2 * math.pi * (k + 0.5) / seg
            v = bm.verts.new(p + w * (ra * math.cos(a)) + r_ * (rr * math.sin(a)))
            v[ul] = math.cos(a)
            if i == 0 or k == 0:
                v[sl] = 1.0
            rg.append(v)
        rings.append(rg)
    for i in range(n if closed else n - 1):
        bridge(bm, rings[i], rings[(i + 1) % n])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if uv:
        # готовая развёртка прямой лентой (по длине петли × по обхвату): у кольца-тора развёртка с швами
        # даёт дугу и дыру в атласе
        uvl = bm.loops.layers.uv.new('UVMap')
        idx = {v: (i, k) for i, rg in enumerate(rings) for k, v in enumerate(rg)}
        s_ = [0.0]
        for i in range(1, n + 1):
            s_.append(s_[-1] + (pts[i % n] - pts[i - 1]).length)
        girth = 2 * math.pi * math.sqrt((ra * ra + rr * rr) / 2)
        for f in bm.faces:
            ik = [idx[l.vert] for l in f.loops]
            wrap_i = closed and any(i == 0 for i, _ in ik) and any(i == n - 1 for i, _ in ik)
            wrap_k = any(k == 0 for _, k in ik) and any(k == seg - 1 for _, k in ik)
            for l, (i, k) in zip(f.loops, ik):
                ii = n if (wrap_i and i == 0) else i
                kk = seg if (wrap_k and k == 0) else k
                l[uvl].uv = (s_[ii], girth * kk / seg)
    return bm


def lash_loop(center, nrm, e1, a, b, rc=0.012, npts=16, rr=0.0035, ra=0.008):
    """Петля проволоки крест-накрест: скруглённый прямоугольник в плоскости с нормалью nrm, полуоси a (вдоль e1)
    и b (вдоль e2 = nrm × e1), радиус скругления rc."""
    e1 = Vector(e1).normalized()
    nrm = Vector(nrm).normalized()
    e2 = nrm.cross(e1).normalized()
    pts = []
    corners = ((a - rc, b - rc, 0), (-a + rc, b - rc, 90), (-a + rc, -b + rc, 180), (a - rc, -b + rc, 270))
    per = npts // 4
    for cx, cy, a0 in corners:
        for k in range(per):
            ang = math.radians(a0 + 90 * k / max(per - 1, 1))
            pts.append(Vector(center) + e1 * (cx + rc * math.cos(ang)) + e2 * (cy + rc * math.sin(ang)))
    return bm_tube_frames(pts, rr, ra, seg=5 if DETAIL else 4, normals=[nrm] * len(pts), uv=True)


# ---------- детальная геометрия (стиль «фактуры») ----------
def _uv_turns(bm, rings, s_, girth_of, ppt, seg):
    """развёртка по виткам: каждый виток — свой остров (u — длина вдоль витка, v — по обхвату/ширине)"""
    uvl = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
    idx = {v: (i, k) for i, rg in enumerate(rings) for k, v in enumerate(rg)}
    for f in bm.faces:
        ik = [idx.get(l.vert) for l in f.loops]
        if any(x is None for x in ik):
            continue
        i0 = min(i for i, _ in ik)
        turn = i0 // ppt
        base = s_[turn * ppt]
        wrap_k = any(k == 0 for _, k in ik) and any(k == seg - 1 for _, k in ik)
        for l, (i, k) in zip(f.loops, ik):
            kk = seg if (wrap_k and k == 0) else k
            l[uvl].uv = (s_[i] - base + turn * 0.0, girth_of(kk))


def bm_coil(h, z0, z1, wr=0.0027, seg=5, ppt=12, sink=0.0008):
    """обмотка витками настоящей проволоки (трубка по винтовой линии вокруг палки h)"""
    bm = bmesh.new()
    geo.layers(bm)
    pitch = 2 * wr * 1.06
    turns = max(1, int((z1 - z0 - 2 * wr) / pitch))
    n = turns * ppt + 1
    pts, cs = [], []
    for i in range(n):
        th = 2 * math.pi * i / ppt
        z = z0 + wr + pitch * i / ppt
        c, u, v, t = h.frame(z)
        rx, ry = h.r(z)
        pts.append(c + u * ((rx + wr - sink) * math.cos(th)) + v * ((ry + wr - sink) * math.sin(th)))
        cs.append(c)
    rings = []
    for i, p in enumerate(pts):
        tang = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        rad_ = p - cs[i]
        rad_ = (rad_ - tang * rad_.dot(tang)).normalized()
        b = tang.cross(rad_)
        rings.append([bm.verts.new(p + rad_ * (wr * math.cos(2 * math.pi * k / seg)) + b * (wr * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    for rg, rev in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(list(reversed(rg)) if rev else rg)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    s_ = [0.0]
    for i in range(1, n):
        s_.append(s_[-1] + (pts[i] - pts[i - 1]).length)
    girth = 2 * math.pi * wr
    _uv_turns(bm, rings, s_, lambda kk: girth * kk / seg, ppt, seg)
    return bm


def bm_tape_spiral(h, z0, z1, w=0.019, pitch=0.0105, t=0.0007, ppt=16, lift=0.0022):
    """изолента витками внахлёст: у нижней кромки каждого витка ступенька толщиной ленты; конец ленты отклеился"""
    bm = bmesh.new()
    geo.layers(bm)
    prof = [(-w / 2, 1.0 * t), (-w / 2 + 0.0009, 2.0 * t), (w / 2 - 0.0025, 1.6 * t), (w / 2, 1.0 * t)]
    turns = (z1 - z0 - w) / pitch
    n = int(turns * ppt) + 1
    tail = ppt // 4
    rings, s_ = [], [0.0]
    prev = None
    for i in range(n):
        th = 2 * math.pi * i / ppt
        zc = z0 + w / 2 + pitch * i / ppt
        up = max(0.0, (i - (n - 1 - tail)) / tail) ** 2 * lift
        rg = []
        for dz, dr in prof:
            z = zc + dz
            c, u, v, tt = h.frame(z)
            rx, ry = h.r(z)
            rg.append(bm.verts.new(c + u * ((rx + dr + up) * math.cos(th)) + v * ((ry + dr + up) * math.sin(th))))
        if prev is not None:
            s_.append(s_[-1] + (rg[2].co - prev[2].co).length)
        prev = rg
        rings.append(rg)
    for a, b in zip(rings, rings[1:]):
        for k in range(len(prof) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:                                   # наружу
        c_ = f.calc_center_median()
        if f.normal.dot(Vector((c_.x, c_.y, 0.0))) < 0:
            f.normal_flip()
    acc = [0.0]
    for (z_a, r_a), (z_b, r_b) in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(z_b - z_a, r_b - r_a))
    uvl = bm.loops.layers.uv.new('UVMap')
    idx = {v: (i, k) for i, rg in enumerate(rings) for k, v in enumerate(rg)}
    for f in bm.faces:
        ik = [idx[l.vert] for l in f.loops]
        turn = min(i for i, _ in ik) // ppt
        base = s_[turn * ppt]
        for l, (i, k) in zip(f.loops, ik):
            l[uvl].uv = (s_[i] - base, acc[k])
    return bm


def knap(bm, cell=0.020, depth=0.0024, cuts=3, seed=0.0, bevel=0.0015):
    """камень, сколотый отжимом: фаски по острым рёбрам, неглубокие чашки сколов с гребнями между ними"""
    bm.normal_update()
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(38)]
    if bevel > 0 and sharp:
        bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=1, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    moves = []
    for v in bm.verts:
        d, _ = mathutils.noise.voronoi(v.co / cell + off, distance_metric='DISTANCE')
        x = min(1.0, (d[1] - d[0]) / 0.45)
        hgt = x * x * (3 - 2 * x)
        moves.append((v, v.normal * (-depth * hgt)))
    for v, m in moves:
        v.co += m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    vol = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces)
    if vol < 0:                                          # наружу (после фасок recalc иногда выворачивает)
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def lash_strands(center, nrm, e1, a, b, rc=0.013, npts=20, rr=0.0026, offs=(-0.0052, 0.0, 0.0052)):
    """петля крест-накрест из трёх круглых проволок (вместо плоской ленты)"""
    out = None
    n_ = Vector(nrm).normalized()
    for o in offs:
        bm_ = lash_loop(Vector(center) + n_ * o, nrm, e1, a, b, rc=rc, npts=npts, rr=rr, ra=rr)
        if out is None:
            out = bm_
        else:
            geo.merge_into(out, bm_)
    return out


# ======================================================================================================
# ---------- общий конструктор деталей ----------
ROOTS, PIVOTS, EMPTIES, PARTS = {}, {}, {}, {k: [] for k in TOOLS}
rnd_tone = random.Random(11)


def make_root(tool):
    r = geo.empty('pv.' + NAMES[tool], size=0.15, props={'model_root': tool})
    ROOTS[tool] = r
    PIVOTS[tool] = {}
    EMPTIES[tool] = {}
    return r


def pivot(tool, node, loc=(0, 0, 0)):
    p = geo.empty('pv.%s.%s' % (tool, node), ROOTS[tool], loc, props={'export_node': node, 'model': tool})
    PIVOTS[tool][node] = p
    return p


def empty_pt(tool, name, loc, rot=(0, 0, 0)):
    e = geo.empty('pv.%s.%s' % (tool, name), ROOTS[tool], loc, rot, size=0.03,
                  props={'export_empty': name, 'model': tool})
    EMPTIES[tool][name] = e
    return e


def part(tool, name, bm, mats, node, uvw=1.0, smooth=True, strip=None, **props):
    """Деталь в осях предмета (локальные координаты = оси предмета: узоры материалов от узла не зависят);
    висит на точке своего узла, чтобы двигаться вместе с ним в позах поломки."""
    pv = PIVOTS[tool][node]
    pr = {'node': node, 'uvw': uvw, 'model': tool, 'tone': rnd_tone.random(), 'keep_bottom': 1}
    if strip:
        pr['strip_axis'] = strip
    pr.update(props)
    ob = geo.mk_obj('%s_%s' % (tool, name), bm, mats, None, smooth=smooth, wnormal=smooth, props=pr)
    ob.parent = pv
    ob.matrix_parent_inverse = pv.matrix_basis.inverted()
    ob.pass_index = 1
    PARTS[tool].append(ob)
    return ob


# ======================================================================================================
# ---------- tool_axe_stone ----------
def build_axe():
    t = 'axe'
    make_root(t)
    toon.set_space(ROOTS[t])
    # кривая палка: у комля загиб назад (+Y) на 3 см, посередине прямее; расщеп вверху раздвинут камнем по X
    h = Haft(cx=[(-0.29, 0.004), (0.0, 0.0), (0.2, -0.003), (0.43, 0.002)],
             cy=[(-0.29, 0.034), (-0.20, 0.016), (-0.08, 0.002), (0.0, 0.0), (0.14, -0.007), (0.30, -0.002),
                 (0.43, 0.004)],
             rx=[(-0.29, 0.031), (0.0, 0.028), (0.15, 0.028), (0.225, 0.040), (0.37, 0.040), (0.43, 0.035)],
             ry=[(-0.29, 0.031), (0.0, 0.028), (0.15, 0.028), (0.225, 0.031), (0.37, 0.031), (0.43, 0.028)],
             z0=-0.29, z1=0.43, seed=3)
    pivot(t, 'haft_b')
    pivot(t, 'haft_a', (0, 0, 0.305))
    pivot(t, 'head', (0, -0.04, 0.305))
    zs = [-0.285, -0.274, -0.21, -0.12, -0.03, 0.06, 0.13, 0.175, 0.215, 0.25, 0.31, 0.37, 0.405, 0.425]

    def split_line(nt, po, c):
        # расщеп: тёмная щель по передней и задней сторонам выше и ниже камня (там, где сходятся половинки)
        x, y, z = sepxyz(nt, po)
        nrm = sepxyz(nt, texco(nt, None).outputs['Normal'])
        side = smooth01(nt, fm(nt, 'ABSOLUTE', nrm[1]), 0.45, 0.7)
        line = smooth01(nt, fm(nt, 'ABSOLUTE', x), 0.0045, 0.0018)
        zone = fm(nt, 'MULTIPLY', band(nt, z, 0.12, 0.43, 0.01), fm(nt, 'SUBTRACT', 1.0, band(nt, z, 0.25, 0.36, 0.004)))
        crack_tail = fm(nt, 'MULTIPLY', band(nt, z, 0.07, 0.13, 0.02), smooth01(nt, fm(nt, 'ABSOLUTE', x), 0.003, 0.001))
        m_ = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', line, zone), crack_tail)
        c = mixc(nt, fm(nt, 'MULTIPLY', m_, fm(nt, 'MULTIPLY', side, 0.9)), c, hx('#2E241D'))
        # гнездо камня: тёмная щель расщепа на месте камня (камень её закрывает; видна, когда он вылетел)
        slot = fm(nt, 'MULTIPLY', band(nt, z, 0.247, 0.367, 0.006), smooth01(nt, fm(nt, 'ABSOLUTE', x), 0.031, 0.025))
        return mixc(nt, fm(nt, 'MULTIPLY', slot, side), c, hx('#241B15'))

    m_stick = stick_mat('AxeStick', seed=1.0, polish=((-0.27, -0.19), (-0.05, 0.05)), bark=0.13, extra=split_line,
                        crack=(0.0, 0.14),
                        **STICK_A)
    part(t, 'stick', bm_haft(h, zs, seg=10, end_round=(0.25, 0.0)), [m_stick, M_END], 'haft_b', strip='Z')
    # сучок на топорище: обломанная ветка, торчит назад-вверх; срез — светлый торец
    base = h.c(0.105)
    d = Vector((0.0, 0.74, 0.67)).normalized()
    bm = bmesh.new()
    geo.layers(bm)
    bm.verts.layers.float.new('capr')
    rnd = random.Random(5)
    rings = []
    L = 0.088
    for k, s in enumerate((0.0, 0.035, 0.065, L)):
        c = base + d * s
        u = Vector((1, 0, 0))
        v = d.cross(u)
        r = 0.018 - 0.006 * s / L
        rings.append(ring(bm, c, u, v, r, r * 0.92, 8, [1 + 0.06 * (rnd.random() - 0.5) for _ in range(8)]))
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    tip = base + d * (L + 0.004) + Vector((0, -0.004, 0.006))
    fan_cap(bm, rings[-1], tip, False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    m_knot = stick_mat('AxeKnot', seed=6.0, bark=0.42, axis='Y', **STICK_A)
    part(t, 'knot', bm, [m_knot, M_END], 'haft_b', uvw=0.8)

    # камень: рубило крупными сколами — линза, толще у палки, к лезвию (−Y) тоньше; контур неровный, обух (+Y)
    # небольшой и скруглённый; грани разного тона, светлая свежая кромка
    ZC = 0.305
    rnd = random.Random(21)
    outline = [(0.084, 0.010), (0.066, 0.033), (0.028, 0.044), (-0.030, 0.050), (-0.090, 0.058), (-0.150, 0.069),
               (-0.191, 0.066), (-0.211, 0.036), (-0.217, 0.002), (-0.212, -0.031), (-0.195, -0.060),
               (-0.156, -0.067), (-0.092, -0.055), (-0.030, -0.048), (0.030, -0.042), (0.066, -0.032),
               (0.087, -0.010)]

    def thick(y):          # полная толщина камня по X вдоль средней линии
        return spline([(-0.217, 0.004), (-0.19, 0.014), (-0.15, 0.028), (-0.09, 0.042), (-0.02, 0.050),
                       (0.05, 0.050), (0.09, 0.040)], y)

    def zmax(y):
        return spline([(-0.217, 0.064), (-0.15, 0.066), (-0.09, 0.056), (0.0, 0.047), (0.06, 0.036),
                       (0.09, 0.012)], y)
    pts = []
    for y, z in outline:
        tt = thick(y) * (0.30 if y > -0.185 else 0.45)
        for s_ in (-1, 1):
            pts.append(Vector((s_ * tt / 2 * (0.8 + 0.4 * rnd.random()), y, ZC + z)))
    for y in (0.065, 0.03, -0.01, -0.055, -0.10, -0.145, -0.18):
        zm = zmax(y)
        for zf in (-0.62, -0.22, 0.22, 0.62):
            for s_ in (-1, 1):
                k = 1.0 - 0.55 * zf * zf + (0.08 if zf > 0 else 0.0)        # верхняя половина чуть толще
                pts.append(Vector((s_ * thick(y) / 2 * k * (0.82 + 0.3 * rnd.random()),
                                   y + 0.016 * (rnd.random() - 0.5), ZC + zf * zm + 0.010 * (rnd.random() - 0.5))))

    SC = 1.15
    pts = [Vector((p.x, p.y * SC, ZC + (p.z - ZC) * SC)) for p in pts]

    def chip(co):
        return max(0.0, min(1.0, (-0.178 * SC - co.y) / 0.030))
    bm = bm_hull(pts, 3, chip)
    # тёмный сланец, кромка свежего скола — светлая полоса (видна с 8 м, как заточка у железного топора)
    m_stone = stone_mat('AxeStone', hx('#6E7376'), hx('#D3D2CA'), hx('#5B6063'), seed=2.0, chip_amt=0.95, patch=0.3)
    if DETAIL:
        knap(bm, cell=0.024, depth=0.0026, cuts=3, seed=3.0)
        ob = part(t, 'stone', bm, m_stone, 'head', uvw=1.5, smooth=True)
        ob.data.set_sharp_from_angle(angle=math.radians(34))
    else:
        part(t, 'stone', bm, m_stone, 'head', uvw=1.5, smooth=False)

    # обмотка: снизу камня — ржавая проволока, поверх неё посередине — жёлтая бечёвка (акцент); над камнем — проволока
    if DETAIL:
        part(t, 'wrap_low', bm_coil(h, 0.150, 0.247), M_WIRE, 'haft_a', uvw=1.0, uv_pre=1)
    else:
        part(t, 'wrap_low', bm_band(h, 0.150, 0.247, 0.0065, mid=1), M_WIRE, 'haft_a', uvw=1.0, strip='Z')
    m_tw = twine_mat('AxeTwine', TWINE_Y, hx('#8F6B22'), seed=1.0)
    part(t, 'twine', bm_band(h, 0.172, 0.222, 0.0125, mid=1), m_tw, 'haft_a', uvw=1.0, strip='Z')
    if DETAIL:
        part(t, 'wrap_top', bm_coil(h, 0.372, 0.412), M_WIRE, 'haft_a', uvw=1.0, uv_pre=1)
    else:
        part(t, 'wrap_top', bm_band(h, 0.372, 0.412, 0.0065, mid=0), M_WIRE, 'haft_a', uvw=1.0, strip='Z')

    empty_pt(t, 'grip_r', (0, 0, 0))
    empty_pt(t, 'grip_l', tuple(h.c(-0.235)))
    empty_pt(t, 'blade', (0, -0.217 * 1.15, ZC))
    # stow: точка касания спины (бок +X палки), оси гнезда back_tool: +Z — вверх по диагонали к правому плечу,
    # +Y — от спины наружу; поворот +90° вокруг Z предмета: полотно плашмя к спине, лезвие — от шеи вниз-вправо
    empty_pt(t, 'stow', tuple(h.c(0.06) + Vector((h.r(0.06)[0], 0, 0))), (0, 0, rad(90)))
    return h


# ======================================================================================================
# ---------- tool_pick_stone ----------
def build_pick():
    t = 'pick'
    make_root(t)
    toon.set_space(ROOTS[t])
    ZC = 0.355
    h = Haft(cx=[(-0.36, 0.003), (0.1, -0.002), (0.445, 0.001)],
             cy=[(-0.36, -0.007), (-0.12, 0.004), (0.15, -0.003), (0.445, 0.0)],
             rx=[(-0.36, 0.032), (0.0, 0.030), (0.24, 0.030), (0.305, 0.045), (0.405, 0.045), (0.445, 0.039)],
             ry=[(-0.36, 0.032), (0.0, 0.030), (0.24, 0.030), (0.305, 0.035), (0.405, 0.035), (0.445, 0.032)],
             z0=-0.36, z1=0.445, seed=7)
    pivot(t, 'haft_b')
    pivot(t, 'haft_a', (0, 0, ZC))
    pivot(t, 'head', (0, -0.09, ZC - 0.005))
    pivot(t, 'head_b', (0, 0.092, ZC + 0.002))
    zs = [-0.36, -0.351, -0.24, -0.10, 0.05, 0.17, 0.24, 0.275, 0.31, 0.36, 0.40, 0.43, 0.445]
    if DETAIL:
        zs = sorted(set(zs + [(a + b_) / 2 for a, b_ in zip(zs[2:-1], zs[3:]) if b_ - a > 0.06]))

    def split_line(nt, po, c):
        x, y, z = sepxyz(nt, po)
        nrm = sepxyz(nt, texco(nt, None).outputs['Normal'])
        side = smooth01(nt, fm(nt, 'ABSOLUTE', nrm[1]), 0.45, 0.7)
        line = smooth01(nt, fm(nt, 'ABSOLUTE', x), 0.0045, 0.0018)
        zone = fm(nt, 'MULTIPLY', band(nt, z, 0.20, 0.445, 0.01), fm(nt, 'SUBTRACT', 1.0, band(nt, z, 0.31, 0.40, 0.004)))
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', line, zone), fm(nt, 'MULTIPLY', side, 0.9)), c, hx('#2E241D'))

    m_stick = stick_mat('PickStick', seed=3.0, polish=((-0.06, 0.05),), bark=0.11, extra=split_line,
                        crack=(0.10, 0.25), **STICK_P)
    part(t, 'stick', bm_haft(h, zs, seg=18 if DETAIL else 10, end_round=(0.2, 0.0)), [m_stick, M_END], 'haft_b',
         strip='Z')
    # синяя изолента на хвате левой руки (у конца рукояти); край затёрт
    m_tape = tape_mat('PickTape', TAPE_B, hx('#173A73'), hx('#7FA6E3'), seed=2.0)
    if DETAIL:
        part(t, 'tape', bm_tape_spiral(h, -0.352, -0.205), m_tape, 'haft_b', uvw=1.0, uv_pre=1)
    else:
        part(t, 'tape', bm_band(h, -0.352, -0.205, 0.0028, mid=2, sink=0.001), m_tape, 'haft_b', uvw=1.0,
             strip='Z')

    # длинный острый камень поперёк расщепа: остриё вперёд (−Y) и чуть вниз, комель сзади упирается в противовес
    spine = [(0.050, 0.000, 0.022, 0.034), (0.020, 0.000, 0.024, 0.038), (-0.030, -0.001, 0.024, 0.039),
             (-0.090, -0.004, 0.021, 0.034), (-0.150, -0.010, 0.017, 0.027), (-0.205, -0.019, 0.012, 0.019),
             (-0.245, -0.027, 0.0075, 0.012)]
    TIP = Vector((0.0, -0.276, ZC - 0.036))
    bm = bmesh.new()
    geo.layers(bm)
    fl, cl = facet_layers(bm)
    rnd = random.Random(31)
    rings = []
    for i, (y, dz, hx_, hz_) in enumerate(spine):
        c = Vector((0.0, y, ZC + dz))
        rg = []
        for k in range(6):
            a = 2 * math.pi * (k + 0.5) / 6 + 0.25 * (rnd.random() - 0.5)
            j = 1 + 0.16 * (rnd.random() - 0.5)
            v = bm.verts.new(c + Vector((hx_ * math.cos(a) * j, 0.006 * (rnd.random() - 0.5), hz_ * math.sin(a) * j)))
            v[cl] = max(0.0, min(1.0, (-0.17 - y) / 0.06))
            rg.append(v)
        rings.append(rg)
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b, flip=True)
    tv = bm.verts.new(TIP)
    tv[cl] = 1.0
    for k in range(6):
        j = (k + 1) % 6
        bm.faces.new((rings[-1][j], rings[-1][k], tv))
    back = bm.verts.new(Vector((0.0, 0.062, ZC + 0.002)))
    for k in range(6):
        j = (k + 1) % 6
        bm.faces.new((rings[0][k], rings[0][j], back))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f[fl] = rnd.random()
    m_stone = stone_mat('PickStone', hx(PICK_STONE), hx('#F0E9DB'), hx('#B4AA99'), seed=5.0)
    if DETAIL:
        knap(bm, cell=0.022, depth=0.0024, cuts=3, seed=1.0)
        ob = part(t, 'stone', bm, m_stone, 'head', uvw=1.5, smooth=True)
        ob.data.set_sharp_from_angle(angle=math.radians(34))
    else:
        part(t, 'stone', bm, m_stone, 'head', uvw=1.5, smooth=False)
    # противовес: вытянутый тупой камень-клин сзади, по оси острия — голова читается «Т» (плечи ≈ 1,8 : 1);
    # узкий по X (плашмя, как остриё), торец стёсан тупо и сколот светлым
    wsp = [(0.026, 0.002, 0.016, 0.024), (0.052, 0.002, 0.0175, 0.027), (0.085, 0.003, 0.0165, 0.025),
           (0.115, 0.004, 0.0140, 0.021), (0.140, 0.005, 0.0115, 0.017)]
    W_END = Vector((0.0, 0.151, ZC + 0.005))
    bm = bmesh.new()
    geo.layers(bm)
    fl, cl = facet_layers(bm)
    rnd = random.Random(43)
    rings = []
    for i, (y, dz, hx_, hz_) in enumerate(wsp):
        c = Vector((0.0, y, ZC + dz))
        rg = []
        for k in range(6):
            a = 2 * math.pi * (k + 0.5) / 6 + 0.22 * (rnd.random() - 0.5)
            j = 1 + 0.14 * (rnd.random() - 0.5)
            v = bm.verts.new(c + Vector((hx_ * math.cos(a) * j, 0.005 * (rnd.random() - 0.5), hz_ * math.sin(a) * j)))
            v[cl] = max(0.0, min(1.0, (y - 0.115) / 0.03))
            rg.append(v)
        rings.append(rg)
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    # тупой торец: почти плоская сколотая грань с чуть выпуклой серединой
    ev = bm.verts.new(W_END)
    ev[cl] = 1.0
    for k in range(6):
        j = (k + 1) % 6
        bm.faces.new((rings[-1][k], rings[-1][j], ev))
    fv = bm.verts.new(Vector((0.0, 0.012, ZC + 0.002)))           # передний конец — внутри расщепа
    for k in range(6):
        j = (k + 1) % 6
        bm.faces.new((rings[0][j], rings[0][k], fv))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f[fl] = rnd.random()
    m_w = stone_mat('PickWedge', hx(PICK_WEDGE), hx('#EAE2D3'), hx('#ABA190'), seed=8.0, chip_amt=0.7, patch=0.3)
    if DETAIL:
        knap(bm, cell=0.020, depth=0.0022, cuts=3, seed=2.0)
        ob = part(t, 'wedge', bm, m_w, 'head_b', uvw=1.5, smooth=True)
        ob.data.set_sharp_from_angle(angle=math.radians(34))
    else:
        part(t, 'wedge', bm, m_w, 'head_b', uvw=1.5, smooth=False)

    # проволока: обмотка под головой и на концах расщепа + две петли крест-накрест через узел
    if DETAIL:
        part(t, 'wrap_low', bm_coil(h, 0.256, 0.305), M_WIRE, 'haft_a', uvw=1.0, uv_pre=1)
        part(t, 'wrap_top', bm_coil(h, 0.402, 0.438), M_WIRE, 'haft_a', uvw=1.0, uv_pre=1)
        for s in (1, -1):
            bm = lash_strands((0, 0.0, ZC), (0, 1, s), (1, 0, 0), 0.0490, 0.052)
            part(t, 'lash_%s' % ('a' if s > 0 else 'b'), bm, M_WIRE_LOOP, 'haft_a', uvw=0.9, uv_pre=1)
    else:
        part(t, 'wrap_low', bm_band(h, 0.256, 0.305, 0.0065, mid=1), M_WIRE, 'haft_a', uvw=1.0, strip='Z')
        part(t, 'wrap_top', bm_band(h, 0.402, 0.438, 0.0065, mid=0), M_WIRE, 'haft_a', uvw=1.0, strip='Z')
        for s in (1, -1):
            bm = lash_loop((0, 0.0, ZC), (0, 1, s), (1, 0, 0), 0.0490, 0.052, rc=0.013, npts=12)
            part(t, 'lash_%s' % ('a' if s > 0 else 'b'), bm, M_WIRE_LOOP, 'haft_a', uvw=0.7, uv_pre=1)

    empty_pt(t, 'grip_r', (0, 0, 0))
    empty_pt(t, 'grip_l', tuple(h.c(-0.28)))
    empty_pt(t, 'tip', tuple(TIP))
    empty_pt(t, 'stow', tuple(h.c(0.06) + Vector((h.r(0.06)[0], 0, 0))), (0, 0, rad(90)))
    return h


# ======================================================================================================
# ---------- tool_shovel_wood ----------
BOARD_T, BOARD_W = 0.034, 0.216
B_TOP, B_BOT, B_WEDGE, B_CHAM = 0.81, 1.17, 1.105, 1.125
CRACK_Y = 0.052
CHAM = 0.046                              # срез нижних углов: остриё, как у штыковой лопаты (не весло)
STAMP_Z, STAMP_Y = 1.025, 0.004          # центр рамки штампа на лицевой стороне (+X); под ней две цифры


def board_piece(y0, y1, outer_cham=None):
    """Кусок доски: y0..y1 по ширине, по Z от B_TOP до B_BOT; толщина по X, низ стёсан на клин (с B_WEDGE),
    наружный нижний угол срезан (outer_cham = ±1 — у какого края)."""
    rows = [B_TOP, B_TOP + 0.07, B_TOP + 0.15, 1.04, B_WEDGE, B_CHAM, B_BOT]

    def half_t(z):
        if z <= B_WEDGE:
            return BOARD_T / 2
        return BOARD_T / 2 - (BOARD_T / 2 - 0.0045) * (z - B_WEDGE) / (B_BOT - B_WEDGE)
    cols = [y0, y1]
    if y0 < -0.03 < y1:
        cols = [y0, -0.026, 0.026, y1]
    bm = bmesh.new()
    geo.layers(bm)
    grid = {}
    for s in (-1, 1):
        for i, z in enumerate(rows):
            for j, y in enumerate(cols):
                yy = y
                if outer_cham is not None and z == B_BOT:
                    if outer_cham < 0 and j == 0:
                        yy = y + CHAM
                    if outer_cham > 0 and j == len(cols) - 1:
                        yy = y - CHAM
                grid[(s, i, j)] = bm.verts.new((s * half_t(z), yy, z))
    ni, nj = len(rows), len(cols)
    for s in (-1, 1):
        for i in range(ni - 1):
            for j in range(nj - 1):
                q = [grid[(s, i, j)], grid[(s, i, j + 1)], grid[(s, i + 1, j + 1)], grid[(s, i + 1, j)]]
                bm.faces.new(q if s > 0 else list(reversed(q)))
    # кромки: верхний торец (i = 0), нижний (i = ni − 1), боковые (j = 0, j = nj − 1)
    for j in range(nj - 1):
        bm.faces.new([grid[(-1, 0, j)], grid[(-1, 0, j + 1)], grid[(1, 0, j + 1)], grid[(1, 0, j)]])
        bm.faces.new([grid[(1, ni - 1, j)], grid[(1, ni - 1, j + 1)], grid[(-1, ni - 1, j + 1)], grid[(-1, ni - 1, j)]])
    for i in range(ni - 1):
        bm.faces.new([grid[(1, i, 0)], grid[(1, i + 1, 0)], grid[(-1, i + 1, 0)], grid[(-1, i, 0)]])
        bm.faces.new([grid[(-1, i, nj - 1)], grid[(-1, i + 1, nj - 1)], grid[(1, i + 1, nj - 1)], grid[(1, i, nj - 1)]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def seg_rect(nt, u, v, x0, y0, x1, y1, soft=0.0012):
    """1 внутри прямоугольника [x0, x1] × [y0, y1] (мягкий край)."""
    return fm(nt, 'MULTIPLY', band(nt, u, x0, x1, soft), band(nt, v, y0, y1, soft))


# трафаретные цифры: 7 сегментов с перемычками (у трафарета сегменты не сливаются), высота 3,4 см
DIGITS = {'2': 'abged', '7': 'abc', '4': 'fgbc', '3': 'abgcd', '1': 'bc', '8': 'abcdefg', '6': 'afgedc'}


def digit_mask(nt, u, v, cu, cv, ch, w=0.019, hgt=0.034, th=0.0052, gap=0.0022):
    segs = []
    x0, x1 = cu - w / 2, cu + w / 2
    y0, y1, ym = cv - hgt / 2, cv + hgt / 2, cv
    S_ = {'a': (x0 + gap, y1 - th, x1 - gap, y1), 'd': (x0 + gap, y0, x1 - gap, y0 + th),
          'g': (x0 + gap, ym - th / 2, x1 - gap, ym + th / 2),
          'f': (x0, ym + gap, x0 + th, y1 - gap), 'b': (x1 - th, ym + gap, x1, y1 - gap),
          'e': (x0, y0 + gap, x0 + th, ym - gap), 'c': (x1 - th, y0 + gap, x1, ym - gap)}
    m_ = None
    for s in DIGITS[ch]:
        r = seg_rect(nt, u, v, *S_[s])
        m_ = r if m_ is None else fm(nt, 'MAXIMUM', m_, r)
    return m_


STAMP_DIGITS = '27'


def board_mat(name, seed):
    """Доска поддона: серое выветренное дерево, волокна вдоль Z; верхний торец и 4–5 см граней у него — выгоревший
    синий #4F739C (краска облезла пятнами); на лицевой стороне (+X) чёрный трафаретный штамп — рамка и под ней две
    цифры; две дырки от гвоздей с ржавыми подтёками; стёсанный клин внизу — свежее светлое дерево, кромка мохрится;
    по низу — засохшая земля."""
    def build(nt, g):
        po = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, po)
        nrm = sepxyz(nt, texco(nt, None).outputs['Normal'])
        t = oattr(nt, 'tone')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (3.1, 7.3, 5.7)))
        base, dark = hx(BOARD_GREY), hx('#8E8A82')
        c = mixc(nt, fm(nt, 'MULTIPLY', t, 0.25), base, dark)
        g1 = noise(nt, po2, 3.0, 3.0, (seed, 0.3, 0.0), stretch=(1.0, 1.0, 0.06))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, g1, 0.38, 0.62), 0.24), c, dark)
        g2 = noise(nt, po2, 14.0, 2.0, (seed + 3.0, 1.1, 0.0), stretch=(1.0, 1.0, 0.05))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, g2, 0.58, 0.64), 0.35), c, hx('#76726B'))
        # тёплые подпалины старого поддона крупными пятнами (тише формы)
        wn = noise(nt, po2, 2.2, 2.0, (seed + 9.0, 2.0, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', smooth01(nt, wn, 0.56, 0.66), 0.25), c, hx('#B09E86'))
        front = smooth01(nt, fm(nt, 'ABSOLUTE', nrm[0]), 0.6, 0.8)            # штамп на обеих плоскостях
        endf = smooth01(nt, fm(nt, 'SUBTRACT', 0.0, nrm[2]), 0.6, 0.8)        # верхний торец (смотрит в −Z)
        # синяя краска у верхнего торца: распылена, край неровный, облезла пятнами до серого дерева
        edge_n = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 18.0, 2.0, (seed + 1.0, 0.0, 0.0)), 0.5), 0.022)
        paint = smooth01(nt, fm(nt, 'ADD', z, edge_n), B_TOP + 0.047, B_TOP + 0.040)
        paint = fm(nt, 'MAXIMUM', paint, endf)
        peel = smooth01(nt, noise(nt, po, 9.0, 2.0, (seed + 4.0, 2.0, 0.0)), 0.60, 0.63)
        paint = fm(nt, 'MULTIPLY', paint, fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', peel, 0.85)))
        blue = mixc(nt, smooth01(nt, noise(nt, po, 5.0, 2.0, (seed + 6.0, 0, 0)), 0.4, 0.7), hx(PALLET_BLUE), hx('#5A7DA4'))
        c = mixc(nt, paint, c, blue)
        # штамп: рамка 9 × 5 см и под ней две цифры; краска трафарета местами стёрлась. На обеих плоскостях
        # (лицом вверх на верстаке лежит −X сборки, в руках к камере — +X), полотно вниз: «вверх» штампа — к черенку
        # (−Z), «вправо» — к −Y на стороне +X и к +Y на стороне −X (цифры читаются с обеих сторон, не зеркально)
        sgn = fm(nt, 'SUBTRACT', fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', nrm[0], 0.0), 2.0), 1.0)
        u = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', y, STAMP_Y), fm(nt, 'MULTIPLY', sgn, -1.0))
        v = fm(nt, 'SUBTRACT', 0.0, z)
        fu, fv = 0.0, -STAMP_Z
        outer = seg_rect(nt, u, v, fu - 0.041, fv - 0.022, fu + 0.041, fv + 0.022)
        inner = seg_rect(nt, u, v, fu - 0.041 + 0.005, fv - 0.022 + 0.005, fu + 0.041 - 0.005, fv + 0.022 - 0.005)
        frame_m = fm(nt, 'MULTIPLY', outer, fm(nt, 'SUBTRACT', 1.0, inner))
        dv = -(STAMP_Z + 0.047)
        d1 = digit_mask(nt, u, v, fu - 0.0125, dv, STAMP_DIGITS[0], w=0.017, hgt=0.030, th=0.0048)
        d2 = digit_mask(nt, u, v, fu + 0.0125, dv, STAMP_DIGITS[1], w=0.017, hgt=0.030, th=0.0048)
        stamp = fm(nt, 'MAXIMUM', frame_m, fm(nt, 'MAXIMUM', d1, d2))
        wear = smooth01(nt, noise(nt, po, 26.0, 2.0, (seed + 7.0, 1.0, 0.0)), 0.62, 0.70)
        stamp = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', stamp, front), fm(nt, 'SUBTRACT', 0.92, fm(nt, 'MULTIPLY', wear, 0.7)))
        c = mixc(nt, stamp, c, STAMP_BLACK)
        # дырки от гвоздей поддона у верхнего края, ржавые подтёки вниз по волокну
        holes = None
        for hy, hz in ((-0.074, B_TOP + 0.098), (0.080, B_TOP + 0.088)):
            du, dz = fm(nt, 'SUBTRACT', y, hy), fm(nt, 'SUBTRACT', z, hz)
            d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', du, du), fm(nt, 'MULTIPLY', dz, dz)))
            streak = fm(nt, 'MULTIPLY', smooth01(nt, fm(nt, 'ABSOLUTE', du), 0.007, 0.002),
                        fm(nt, 'MULTIPLY', smooth01(nt, dz, -0.004, 0.0), smooth01(nt, dz, 0.07, 0.01)))
            c = mixc(nt, fm(nt, 'MULTIPLY', streak, 0.45), c, hx('#7B5236'))
            hm = smooth01(nt, d, 0.0062, 0.0042)
            holes = hm if holes is None else fm(nt, 'MAXIMUM', holes, hm)
        sidef = smooth01(nt, fm(nt, 'ABSOLUTE', nrm[0]), 0.6, 0.8)
        c = mixc(nt, fm(nt, 'MULTIPLY', holes, sidef), c, hx('#2A2420'))
        # стёсанный клин: свежее светлое дерево, следы топора поперёк; кромка мохрится
        hewn = smooth01(nt, z, B_WEDGE + 0.002, B_WEDGE + 0.008)
        hc = mixc(nt, smooth01(nt, noise(nt, po, 30.0, 1.0, (seed, 3.0, 0.0), stretch=(1.0, 0.3, 1.0)), 0.4, 0.6),
                  hx('#D9C19A'), hx('#C7AC82'))
        c = mixc(nt, hewn, c, hc)
        fray = fm(nt, 'MULTIPLY', smooth01(nt, z, B_BOT - 0.016, B_BOT - 0.004),
                  smooth01(nt, noise(nt, po, 60.0, 1.0, (seed + 2.0, 0.0, 0.0), stretch=(1.0, 0.25, 1.0)), 0.45, 0.6))
        c = mixc(nt, fm(nt, 'MULTIPLY', fray, 0.7), c, hx('#EFE2C6'))
        # засохшая земля по низу полотна, крупными пятнами
        mn = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 7.0, 2.0, (seed + 5.0, 1.0, 2.0)), 0.5), 0.07)
        mud = smooth01(nt, fm(nt, 'ADD', z, mn), 1.095, 1.12)
        c = mixc(nt, fm(nt, 'MULTIPLY', mud, 0.78), c, MUD)
        # износ: ниже 50 % край полотна мохрится сильнее; ниже 25 % — трещина вдоль по линии раскола (CRACK_Y)
        fr2 = fm(nt, 'MULTIPLY', smooth01(nt, z, B_BOT - 0.05, B_BOT - 0.015),
                 smooth01(nt, noise(nt, po, 40.0, 1.0, (seed + 8.0, 0.0, 0.0), stretch=(1.0, 0.3, 1.0)), 0.5, 0.56))
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 25.0, 1.0, (seed + 3.0, 0, 0)), 0.5), 0.008)
        crk = fm(nt, 'MULTIPLY', smooth01(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'ADD', y, wob), CRACK_Y)), 0.004, 0.0015),
                 smooth01(nt, fm(nt, 'ABSOLUTE', nrm[0]), 0.6, 0.8))
        wear_out(nt, fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', fr2, 0.5), fm(nt, 'MULTIPLY', crk, 0.25)))
        return c

    def bump(nt):
        po = texco(nt, None).outputs['Object']
        t = oattr(nt, 'tone')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (3.1, 7.3, 5.7)))
        g2 = noise(nt, po2, 14.0, 2.0, (seed + 3.0, 1.1, 0.0), stretch=(1.0, 1.0, 0.05))
        return fm(nt, 'MULTIPLY', smooth01(nt, g2, 0.58, 0.64), -0.6)
    return toon_mat(name, build=build, bump=bump, bump_strength=0.5, bump_distance=0.002)


def build_shovel():
    t = 'shovel'
    make_root(t)
    toon.set_space(ROOTS[t])
    # черенок: прямая палка; внизу расщеп раздвинут доской (по X), ниже — две щеки-половинки по сторонам доски
    h = Haft(cx=[(-0.015, 0.002), (0.4, -0.004), (0.82, 0.0)], cy=[(-0.015, 0.004), (0.35, -0.004), (0.82, 0.0)],
             rx=[(-0.015, 0.026), (0.66, 0.026), (0.74, 0.030), (0.815, 0.0435)],
             ry=[(-0.015, 0.026), (0.66, 0.026), (0.815, 0.032)], z0=-0.015, z1=0.82, seed=9)
    pivot(t, 'haft_b')
    pivot(t, 'haft_a', (0, 0, B_TOP + 0.095))
    pivot(t, 'head_a', (0, 0, B_TOP))
    pivot(t, 'head_b', (0, 0.08, B_TOP))
    zs = [-0.012, 0.0, 0.10, 0.22, 0.34, 0.46, 0.58, 0.68, 0.76, 0.795, 0.818]

    def split_line(nt, po, c):
        x, y, z = sepxyz(nt, po)
        nrm = sepxyz(nt, texco(nt, None).outputs['Normal'])
        side = smooth01(nt, fm(nt, 'ABSOLUTE', nrm[1]), 0.45, 0.7)
        line = fm(nt, 'MULTIPLY', smooth01(nt, fm(nt, 'ABSOLUTE', x), 0.0045, 0.0018), band(nt, z, 0.68, 0.84, 0.01))
        c = mixc(nt, fm(nt, 'MULTIPLY', line, fm(nt, 'MULTIPLY', side, 0.9)), c, hx('#2E241D'))
        # засохшая земля по нижней трети черенка (у полотна): крупные пятна гуще книзу и редкие брызги выше
        patch = smooth01(nt, noise(nt, po, 6.0, 2.0, (21.0, 3.0, 0.0), stretch=(1.0, 1.0, 0.45)), 0.38, 0.52)
        low = smooth01(nt, z, 0.53, 0.76)
        mud = fm(nt, 'MULTIPLY', low, fm(nt, 'ADD', 0.15, fm(nt, 'MULTIPLY', patch, 0.55)))
        spl = fm(nt, 'MULTIPLY', smooth01(nt, noise(nt, po, 24.0, 1.0, (22.0, 1.0, 0.0)), 0.66, 0.70),
                 band(nt, z, 0.42, 0.62, 0.03))
        mud = fm(nt, 'MAXIMUM', mud, fm(nt, 'MULTIPLY', spl, 0.7))
        return mixc(nt, mud, c, MUD_S)

    m_shaft = stick_mat('ShovelShaft', seed=5.0, polish=((0.27, 0.40),), bark=0.12, extra=split_line,
                         crack=(0.55, 0.69), **STICK_S)
    part(t, 'shaft', bm_haft(h, zs, seg=10, cap0=True, cap1=True, cap1_cull=True), [m_shaft, M_END], 'haft_b',
         strip='Z')
    # щёки расщепа: половинки палки на обеих сторонах доски, концы сужаются
    for s in (1, -1):
        bm = bmesh.new()
        geo.layers(bm)
        rings = []
        for z, k in ((B_TOP - 0.005, 1.0), (B_TOP + 0.07, 1.0), (B_TOP + 0.14, 0.95), (B_TOP + 0.175, 0.7),
                     (B_TOP + 0.188, 0.35)):
            rg = []
            ry = 0.026 * (0.6 + 0.4 * k)
            rx = 0.026 * k
            for a in range(7):
                ang = math.radians(-90 + 180 * a / 6)
                rg.append(bm.verts.new((s * (BOARD_T / 2 - 0.001 + rx * math.cos(ang)), ry * math.sin(ang), z)))
            rings.append(rg)
        for a, b in zip(rings, rings[1:]):
            n = len(a)
            for k in range(n - 1):
                q = (a[k], a[k + 1], b[k + 1], b[k])
                bm.faces.new(q)
        bm.faces.new(list(rings[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        part(t, 'cheek_%s' % ('p' if s > 0 else 'n'), bm, m_shaft, 'haft_b', uvw=0.9)
    # Т-ручка: вторая палка поперёк верхнего конца, на проволоке крест-накрест
    th = Haft(cx=[(-0.112, 0.0), (0.112, 0.0)], cy=[(-0.112, 0.0), (0.112, 0.0)], rx=[(-0.112, 0.021), (0.112, 0.021)],
              ry=[(-0.112, 0.021), (0.112, 0.021)], z0=-0.112, z1=0.112, seed=13, jitter=0.05)
    bm = bm_haft(th, [-0.112, -0.104, -0.06, -0.02, 0.02, 0.06, 0.104, 0.112], seg=8, end_round=(0.18, 0.18))
    # палка Т построена вдоль Z — кладём её вдоль Y (поперёк черенка) и чуть выгибаем
    geo.xform(bm, Matrix.Rotation(rad(-90), 4, 'X'))
    for v in bm.verts:
        v.co.z += -0.006 * (1 - (v.co.y / 0.112) ** 2)
    m_t = stick_mat('ShovelT', seed=8.0, polish=((-0.09, 0.09),), bark=0.08, axis='Y', **STICK_S)
    part(t, 'grip_t', bm, [m_t, M_END], 'haft_b', uvw=1.0, strip='Y')
    for s in (1, -1):
        # петли прижаты к Т-ручке: снаружи не выходят за её палку (силуэт Т чистый)
        if DETAIL:
            bm = lash_strands((0, 0, 0.004), (0, 1, s), (1, 0, 0), 0.0262, 0.030, rc=0.010, npts=16, rr=0.0022,
                              offs=(-0.0045, 0.0, 0.0045))
        else:
            bm = lash_loop((0, 0, 0.004), (0, 1, s), (1, 0, 0), 0.0262, 0.030, rc=0.010, npts=12, rr=0.0028, ra=0.0065)
        part(t, 'tlash_%s' % ('a' if s > 0 else 'b'), bm, M_WIRE_LOOP, 'haft_b', uvw=0.9 if DETAIL else 0.7, uv_pre=1)

    # полотно: доска поддона в расщепе; узкая полоса справа (+Y) — по ней доска треснет вдоль (узел head_b)
    m_board = board_mat('Board', seed=3.0)
    m_crack = endcap_mat('BoardCrack', hx('#D9C6A2'), hx('#BFA781'), hx('#9C8A6E'), seed=2.0)
    bm = board_piece(-BOARD_W / 2, CRACK_Y, outer_cham=-1)
    part(t, 'board_a', bm, m_board, 'head_a', uvw=1.5, smooth=False)
    bm = board_piece(CRACK_Y, BOARD_W / 2, outer_cham=1)
    part(t, 'board_b', bm, m_board, 'head_b', uvw=1.5, smooth=False)

    # проволока: два бандажа вокруг доски и щёк расщепа (по выпуклому контуру сечения)
    def binding(z0, z1, off=0.004):
        pts2 = [(BOARD_T / 2, -BOARD_W / 2), (BOARD_T / 2, BOARD_W / 2), (-BOARD_T / 2, BOARD_W / 2),
                (-BOARD_T / 2, -BOARD_W / 2)]
        for s in (1, -1):
            for a in range(-60, 61, 30):
                ang = math.radians(a)
                pts2.append((s * (BOARD_T / 2 + 0.026 * math.cos(ang)), 0.026 * math.sin(ang)))
        # выпуклая оболочка в плане (x, y)
        P_ = sorted(set(pts2))

        def cross(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        lo, hi = [], []
        for p in P_:
            while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
                lo.pop()
            lo.append(p)
        for p in reversed(P_):
            while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
                hi.pop()
            hi.append(p)
        hull = lo[:-1] + hi[:-1]
        cen = (sum(p[0] for p in hull) / len(hull), sum(p[1] for p in hull) / len(hull))
        bm = bmesh.new()
        geo.layers(bm)
        rings = []
        e = 0.005
        for z, o in ((z0 - 0.002, -0.002), (z0 + e, off), (z1 - e, off), (z1 + 0.002, -0.002)):
            rg = []
            for px, py in hull:
                dx, dy = px - cen[0], py - cen[1]
                L = math.hypot(dx, dy)
                rg.append(bm.verts.new((px + dx / L * o, py + dy / L * o, z)))
            rings.append(rg)
        for a, b in zip(rings, rings[1:]):
            bridge(bm, a, b)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        # готовая развёртка прямой лентой: по обхвату × по высоте (открытая трубка иначе разворачивается кольцом)
        uvl = bm.loops.layers.uv.new('UVMap')
        m = len(hull)
        idx = {v: (j, k) for j, rg in enumerate(rings) for k, v in enumerate(rg)}
        su = [0.0]
        for k in range(1, m + 1):
            su.append(su[-1] + (rings[1][k % m].co - rings[1][k - 1].co).length)
        sv = [0.0]
        for j in range(1, len(rings)):
            sv.append(sv[-1] + (rings[j][0].co - rings[j - 1][0].co).length)
        for f in bm.faces:
            jk = [idx[l.vert] for l in f.loops]
            wrap = any(k == 0 for _, k in jk) and any(k == m - 1 for _, k in jk)
            for l, (j, k) in zip(f.loops, jk):
                l[uvl].uv = (su[m if (wrap and k == 0) else k], sv[j])
        return bm
    part(t, 'bind_a', binding(B_TOP + 0.030, B_TOP + 0.068), M_WIRE, 'haft_a', uvw=1.0, strip='Z', uv_pre=1)
    part(t, 'bind_b', binding(B_TOP + 0.123, B_TOP + 0.161), M_WIRE, 'haft_a', uvw=1.0, strip='Z', uv_pre=1)

    empty_pt(t, 'grip_r', (0, 0, 0))
    empty_pt(t, 'grip_l', tuple(h.c(0.34)))
    # удар лопаты — в +Z (в землю): у пустышки blade направление удара — её −Y, как у топора и кирки
    empty_pt(t, 'blade', (0, 0, B_BOT), (rad(-90), 0, 0))
    # step: куда ставится подошва — верхняя кромка полотна слева от черенка (−Y, не на трескающейся полосе);
    # оси: −Y пустышки — куда смотрит носок (через кромку, к лицевой стороне... от героя: −X предмета),
    # +Z пустышки — вверх для стопы (нажим — в +Z предмета, то есть в −Z пустышки)
    m_step = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1)))
    empty_pt(t, 'step', (0, -0.068, B_TOP), tuple(m_step.to_euler()))
    empty_pt(t, 'stow', tuple(h.c(0.60) + Vector((h.r(0.60)[0], 0, 0))), (0, 0, rad(90)))
    return h


HAFTS = {'axe': build_axe(), 'pick': build_pick(), 'shovel': build_shovel()}
for t in TOOLS:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in PARTS[t])
    print('TOOL', NAMES[t], 'PARTS', len(PARTS[t]), 'TRIS', tris)
print('BUILD GEOMETRY DONE')


# ======================================================================================================
# ---------- сцена превью ----------
SH.make_shelter_ground()
OUTL = None


def outline_add(objs, idx, inner=True):
    coll = bpy.data.collections.get('Outlined')
    for o in objs:
        if o.type != 'MESH':
            continue
        o.pass_index = idx
        if inner and o.name not in coll.objects:
            coll.objects.link(o)


P.setup_outline([(PARTS[t], 1, True) for t in TOOLS])
HERO_M = toon_mat('HeroDummy', color=hx('#8D9196'), rim=1.0)


def _ik(S_, H, L1, L2, pole):
    d = min((H - S_).length, L1 + L2 - 1e-3)
    u = (H - S_).normalized()
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    hh = math.sqrt(max(L1 * L1 - a * a, 0.0))
    v = pole - u * pole.dot(u)
    v = v.normalized() if v.length > 1e-6 else Vector((0, 0, -1))
    return S_ + u * a + v * hh, S_ + u * d


def seg_box(a, b, w, d, name, parent, extra=0.0):
    M, L = SH.beam_frame(a, b)
    bm = geo.bm_roundbox((L + extra, w, d), min(w, d) * 0.35)
    ob = geo.mk_obj(name, bm, HERO_M, parent)
    ob.matrix_basis = M
    return ob


HEROES = []


def make_hero(loc, yaw_deg, hand_r=None, hand_l=None, lean=8.0, foot_r=None, twist=0.0):
    """Болванка героя 1,75 м: перёд — её −Y, правая сторона — −X. hand_r / hand_l — точки мира, куда ложатся
    кисти (центр кулака на рукояти); foot_r — точка мира под правой подошвой (нога на ступеньке лопаты).
    Без рук в точках — руки опущены. twist — поворот плеч (градусы)."""
    loc = Vector(loc)
    yaw = rad(yaw_deg)
    root = geo.empty('HeroDummy', loc=loc, rot=(0, 0, yaw))
    RW = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    inv = RW.inverted()
    parts = []
    for sx in (-1, 1):
        hipj = Vector((sx * 0.088, 0, 0.86))
        if sx == -1 and foot_r is not None:
            F = inv @ Vector(foot_r)
            ank = F + Vector((0, 0.04, 0.07))
            K, A = _ik(hipj, ank, 0.44, 0.43, Vector((0, -1.0, 0.25)))
            parts.append(seg_box(hipj, K, 0.16, 0.19, 'HeroThigh', root, 0.08))
            parts.append(seg_box(K, A, 0.14, 0.16, 'HeroShin', root, 0.04))
            ft = geo.bm_roundbox((0.12, 0.24, 0.08), 0.03)
            parts.append(geo.mk_obj('HeroFoot', ft, HERO_M, root, A + Vector((0, -0.06, -0.035))))
        else:
            parts.append(geo.mk_obj('HeroLeg', geo.bm_roundbox((0.155, 0.21, 0.86), 0.06), HERO_M, root,
                                    (sx * 0.088, 0, 0.43)))
    HIPM = Matrix.Translation((0, 0, 0.86)) @ Matrix.Rotation(rad(twist), 4, 'Z') @ Matrix.Rotation(rad(lean), 4, 'X')
    hip = geo.empty('HeroHip', root)
    hip.matrix_basis = HIPM
    parts.append(geo.mk_obj('HeroPelvis', geo.bm_roundbox((0.36, 0.23, 0.16), 0.07), HERO_M, hip, (0, 0, 0.02)))
    parts.append(geo.mk_obj('HeroTorso', geo.bm_roundbox((0.44, 0.26, 0.56), 0.10), HERO_M, hip, (0, 0, 0.31)))
    parts.append(geo.mk_obj('HeroHead', geo.bm_ico(0.125, 3), HERO_M, hip, (0, -0.02, 0.77), wnormal=False))
    parts.append(geo.mk_obj('HeroPack', geo.bm_roundbox((0.32, 0.16, 0.40), 0.05), HERO_M, hip, (0, 0.2, 0.28)))
    for sx, H in ((-1, hand_r), (1, hand_l)):
        Sh = HIPM @ Vector((sx * 0.25, 0.0, 0.50))
        if H is None:
            Ht = Sh + Vector((sx * 0.07, 0.02, -0.56))
        else:
            Hc = inv @ Vector(H)
            Ht = Hc + (Sh - Hc).normalized() * 0.045
        E, Hh = _ik(Sh, Ht, 0.31, 0.30, Vector((sx * 0.8, 0.5, -1.0)))
        parts.append(seg_box(Sh, E, 0.105, 0.105, 'HeroArm', root, 0.06))
        parts.append(seg_box(E, Hh, 0.09, 0.09, 'HeroArm', root, 0.05))
        hb = geo.bm_roundbox((0.10, 0.085, 0.075), 0.03)
        M, _ = SH.beam_frame(E, Hh)
        M.translation = Hh + (Hh - E).normalized() * 0.045
        ob = geo.mk_obj('HeroHand', hb, HERO_M, root)
        ob.matrix_basis = M
        parts.append(ob)
    outline_add(parts, 2, True)
    lamp_d = bpy.data.lights.new('Lantern', 'SPOT')
    lamp_d.spot_size = rad(62)
    lamp_d.spot_blend = 0.45
    lamp_d.color = (1.0, 0.7, 0.4)
    lamp_d.energy = 0.0
    lamp = bpy.data.objects.new('Lantern', lamp_d)
    sc.collection.objects.link(lamp)
    fwd = Matrix.Rotation(yaw, 3, 'Z') @ Vector((0, -1, 0))
    lp = loc + Vector((0, 0, 1.25)) + fwd * 0.25
    lamp.location = lp
    lamp.rotation_euler = ((loc + fwd * 4.0) - lp).to_track_quat('-Z', 'Y').to_euler()
    aura_d = bpy.data.lights.new('Aura', 'POINT')
    aura_d.color = (1.0, 0.75, 0.48)
    aura_d.energy = 0.0
    aura_d.use_shadow = False
    aura = bpy.data.objects.new('Aura', aura_d)
    sc.collection.objects.link(aura)
    aura.location = loc + Vector((0, 0, 1.4))
    P.add_night_light(lamp_d, 450.0)
    P.add_night_light(aura_d, 55.0)
    hero = dict(root=root, parts=parts, lights=[(lamp, lamp_d), (aura, aura_d)], RW=RW, hip=HIPM)
    HEROES.append(hero)
    return hero


def kill_heroes():
    for hz in HEROES:
        for o in list(SH_desc(hz['root'])) + [hz['root']]:
            bpy.data.objects.remove(o, do_unlink=True)
        for ob, d in hz['lights']:
            P.ST['night_lights'] = [x for x in P.ST['night_lights'] if x[0] != d]
            bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.lights.remove(d)
    HEROES.clear()


def SH_desc(o):
    for c in o.children:
        yield c
        yield from SH_desc(c)


def socket_back(hero):
    """Гнездо back_tool на болванке (предположение для превью, договор с моделью героя): поверх рюкзака
    в центре спины; +Z — вверх по диагонали от левого бедра к правому плечу, +Y — от спины наружу, X = Y × Z."""
    z = Vector((-0.38, 0.0, 0.54)).normalized()
    y = Vector((0, 1, 0))
    x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = Vector((0.0, 0.29, 0.28))
    return hero['RW'] @ hero['hip'] @ M


def item_axes(tool, axis_item):
    gr = Vector(EMPTIES[tool]['grip_r'].location)
    gl = Vector(EMPTIES[tool]['grip_l'].location)
    zi = (gr - gl).normalized()
    ai = Vector(axis_item)
    ai = (ai - zi * ai.dot(zi)).normalized()
    return gr, gl, zi, ai


def place_by_grips(tool, hand_r, dir_z, axis_item, axis_world):
    """Предмет в руках: grip_r — в hand_r, ось grip_l → grip_r — вдоль dir_z, axis_item предмета — к axis_world.
    Возвращает (матрица корня, точка левой руки)."""
    gr, gl, zi, ai = item_axes(tool, axis_item)
    zw = Vector(dir_z).normalized()
    aw = Vector(axis_world)
    aw = (aw - zw * aw.dot(zw)).normalized()
    Bi = Matrix((ai.cross(zi), ai, zi)).transposed()
    Bw = Matrix((aw.cross(zw), aw, zw)).transposed()
    R = (Bw @ Bi.transposed()).to_4x4()
    M = Matrix.Translation(Vector(hand_r)) @ R @ Matrix.Translation(-gr)
    hand_l = M @ gl
    return M, hand_l


def set_root(tool, M):
    ROOTS[tool].matrix_world = M
    bpy.context.view_layer.update()


def stow_matrix(tool, hero):
    st = EMPTIES[tool]['stow']
    Ms = Matrix.Translation(st.location) @ st.rotation_euler.to_matrix().to_4x4()
    return socket_back(hero) @ Ms.inverted()


def item_bbox(tool):
    """Рамка предмета в его осях (по всем деталям, без поз поломки)."""
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    R = ROOTS[tool].matrix_world.inverted()
    for o in PARTS[tool]:
        mw = R @ o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def lay_flat(tool, at, yaw_deg=0.0, z=0.0):
    """Предмет лежит плашмя (крупные планы): +X сборки вверх, рабочий конец (+Z сборки) влево (−X мира),
    лезвие (−Y) к камере; центр рамки — в точке at, низ — на высоте z. На верстаке — наоборот, см. on_slot."""
    set_root(tool, Matrix.Identity(4))
    lo, hi = item_bbox(tool)
    cen = (lo + hi) / 2
    R = Matrix.Rotation(rad(yaw_deg), 4, 'Z') @ Matrix.Rotation(rad(-90), 4, 'Y')
    M = Matrix.Translation(Vector((at[0], at[1], z + (hi.x - lo.x) / 2))) @ R @ Matrix.Translation(-cen)
    set_root(tool, M)


# поза работы для каждого инструмента — кадр замаха: в игре это самый заметный миг и предупреждение об ударе.
# Топор и кирка: герой смотрит на восток (+X мира), камера видит правый бок и замах сбоку (подход к точке
# с востока или запада, ТЗ 6.1). Лопата: герой лицом к камере — сбоку полотно видно только ребром.
def work_pose(tool, at=(0.0, 0.0), yaw=None, phase='main'):
    """phase у лопаты: 'main' — «отвалить» (полотно лицом вверх, штамп к камере), 'step' — нажим ногой на step;
    у топора и кирки: 'main' — замах, 'hit' — миг удара (голова в стороне от тела)."""
    if yaw is None:
        yaw = 0.0 if tool == 'shovel' else 90.0
    loc = Vector((at[0], at[1], 0.0))
    RW = Matrix.Translation(loc) @ Matrix.Rotation(rad(yaw), 4, 'Z')
    R3 = RW.to_3x3()
    fwd, right, up = R3 @ Vector((0, -1, 0)), R3 @ Vector((-1, 0, 0)), Vector((0, 0, 1))
    gr, gl, zi, ai = item_axes(tool, (0, -1, 0))
    dist = (gr - gl).length
    if tool == 'axe' and phase == 'hit':
        # миг удара: топорище вытянуто вперёд на уровне пояса, лезвие смотрит влево — по ходу дуги справа налево
        hl = RW @ Vector((0.02, -0.26, 0.98))
        dz = (fwd * 0.95 - right * 0.18 + up * 0.03).normalized()
        hr = hl + dz * dist
        M, hl = place_by_grips(tool, hr, dz, (0, -1, 0), -right)
        hero = make_hero(loc, yaw, hand_r=hr, hand_l=hl, lean=8, twist=18)
    elif tool == 'pick' and phase == 'hit':
        # миг удара сверху: рукоять вперёд-вниз, остриё смотрит в землю перед героем
        hl = RW @ Vector((0.0, -0.30, 0.95))
        dz = (fwd * 0.80 - up * 0.60).normalized()
        hr = hl + dz * dist
        M, hl = place_by_grips(tool, hr, dz, (0, -1, 0), -up)
        hero = make_hero(loc, yaw, hand_r=hr, hand_l=hl, lean=18, twist=4)
    elif tool == 'axe':
        # замах для рубки сбоку: топорище горизонтально справа на высоте пояса, лезвие смотрит вперёд —
        # дуга пойдёт справа налево (Каталог 3.1)
        hl = RW @ Vector((-0.12, -0.22, 0.98))
        dz = (right * 0.66 - fwd * 0.72 + up * 0.10).normalized()
        hr = hl + dz * dist
        M, hl = place_by_grips(tool, hr, dz, (0, -1, 0), fwd)
        hero = make_hero(loc, yaw, hand_r=hr, hand_l=hl, lean=6, twist=-28)
    elif tool == 'pick':
        # замах для удара сверху: рукоять из-за правого плеча вверх-назад, остриё смотрит вперёд-вверх —
        # дуга пойдёт через верх вниз перед собой
        hl = RW @ Vector((-0.13, -0.12, 1.36))
        dz = (up * 0.78 - fwd * 0.62).normalized()
        hr = hl + dz * dist
        M, hl = place_by_grips(tool, hr, dz, (0, -1, 0), fwd * 0.62 + up * 0.78)
        hero = make_hero(loc, yaw, hand_r=hr, hand_l=hl, lean=-4, twist=-16)
    elif phase == 'main':
        # «отвалить»: Т-ручка прижата вниз к бедру, левая рука тянет черенок, полотно с землёй — лицом вверх
        hr = RW @ Vector((-0.12, -0.22, 0.84))
        tip = RW @ Vector((0.04, -1.10, 0.06))
        dz = hr - tip
        M, hl = place_by_grips(tool, hr, dz, (1, 0, 0), up)
        hero = make_hero(loc, yaw, hand_r=hr, hand_l=hl, lean=20, twist=-8)
    else:
        # копка: полотно воткнуто, правая нога на верхней кромке полотна (step), правая рука на Т-ручке,
        # левая — на середине черенка; лицевая сторона полотна (+X предмета, штамп) смотрит на героя
        hr = RW @ Vector((-0.06, -0.36, 1.00))
        blade_tip = RW @ Vector((0.02, -0.64, -0.05))
        dz = hr - blade_tip                    # у лопаты grip_l дальше по +Z, чем grip_r: ось grip_l → grip_r — к Т-ручке
        M, hl = place_by_grips(tool, hr, dz, (1, 0, 0), -fwd)
        step = M @ Vector(EMPTIES[tool]['step'].location)
        hero = make_hero(loc, yaw, hand_r=hr, hand_l=hl, lean=22, foot_r=step + fwd * 0.03, twist=-6)
    set_root(tool, M)
    return hero


ROOT_REST = {t: ROOTS[t].matrix_world.copy() for t in TOOLS}
PIV_REST = {(t, n): p.matrix_basis.copy() for t in TOOLS for n, p in PIVOTS[t].items()}


def reset_all(night=False):
    kill_heroes()
    for t in TOOLS:
        for n, p in PIVOTS[t].items():
            p.matrix_basis = PIV_REST[(t, n)].copy()
        set_root(t, Matrix.Translation((40.0 + 3 * TOOLS.index(t), 40.0, 0.0)))   # вне кадра
        for o in PARTS[t]:
            o.hide_render = False
    for o in bpy.data.objects:
        if o.get('marker'):
            bpy.data.objects.remove(o, do_unlink=True)
    P.set_mode(night)
    bpy.context.view_layer.update()


# сцена в .blend: три инструмента лежат на траве, рядом болванка с топором в позе удара
reset_all()
lay_flat('axe', (1.2, -0.3))
lay_flat('pick', (1.2, 0.2))
lay_flat('shovel', (1.2, 0.75))
work_pose('axe')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'tools_stone.blend'))
print('SAVED BLEND')


# ======================================================================================================
# ---------- кадры ----------
def want(k):
    return not FRAMES or k in FRAMES


def outdir(sub):
    d = os.path.join(OUT_ROOT, sub)
    os.makedirs(d, exist_ok=True)
    return d


def render(sub, name, **kw):
    P.render(os.path.join(outdir(sub), name + '.png'), **kw)
    return os.path.join(outdir(sub), name + '.png')


def frame_dir(width, target, yaw_deg):
    """Игровая камера (55°, 25°), повёрнутая вокруг цели на yaw_deg (180 — вид сзади)."""
    cam = P.ST['cam']
    cam.data.type = 'PERSP'
    cam.data.lens = 18 / math.tan(P.FOV / 2)
    dist = width / (2 * math.tan(P.FOV / 2))
    off = Matrix.Rotation(rad(yaw_deg), 3, 'Z') @ Vector((0, -dist * math.cos(P.PITCH), dist * math.sin(P.PITCH)))
    cam.location = Vector(target) + off
    cam.rotation_euler = (math.pi / 2 - P.PITCH, 0, rad(yaw_deg))


def world_pts(objs):
    pts = []
    for o in objs:
        mw = o.matrix_world
        vs = o.data.vertices
        for i in range(0, len(vs), max(1, len(vs) // 40)):
            pts.append(mw @ vs[i].co)
    return pts


def crop_around(src, dst, pts, pad=40, scale=3):
    px = [P.to_pixels(p) for p in pts]
    W, H = sc.render.resolution_x, sc.render.resolution_y
    x0 = max(0, min(p[0] for p in px) - pad); x1 = min(W, max(p[0] for p in px) + pad)
    y0 = max(0, min(p[1] for p in px) - pad); y1 = min(H, max(p[1] for p in px) + pad)
    P.crop(src, dst, (x0, y0, x1, y1), scale)
    return (x0, y0, x1, y1)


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


def bw_pair(src, dst, box, blur=4, scale=2):
    """Ч/б-проверка: яркость (Rec. 709 по sRGB) — резкий и размытый кадр рядом."""
    a = P._load(src)[:, :, :3]
    x0, y0, x1, y1 = box
    g = luma(a)[y0:y1, x0:x1]
    gb = _box_blur(g, blur)
    row = np.concatenate([g, np.ones((g.shape[0], 10)), gb], axis=1)
    row = np.repeat(np.repeat(row, scale, axis=0), scale, axis=1)
    rgba = np.ones(row.shape + (4,), dtype=np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = row
    P._save(rgba, dst)


FLAT = {}


def flat_mat(key, col):
    if key not in FLAT:
        m = bpy.data.materials.new('Flat_' + key)
        nt = m.node_tree
        nt.nodes.clear()
        e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = col
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(e.outputs[0], o.inputs['Surface'])
        FLAT[key] = m
    return FLAT[key]


def mass_masks(tool, sub, name, occluders=()):
    """Маски крупных масс предмета (палка, голова/полотно, проволока, акцент) — плоские цвета без контура;
    occluders (руки героя) — чёрным: что ими закрыто, в маску не попадает."""
    groups = {'stick': (1, 0, 0, 1), 'head': (0, 1, 0, 1), 'wire': (0, 0, 1, 1), 'accent': (1, 1, 0, 1)}

    def grp(o):
        n = o.name
        if any(k in n for k in ('twine', 'tape')):
            return 'accent'
        if any(k in n for k in ('wrap', 'lash', 'bind')):
            return 'wire'
        if any(k in n for k in ('stone', 'wedge', 'board')):
            return 'head'
        return 'stick'
    saved = {}
    keep = set(PARTS[tool]) | set(occluders)
    hidden = [o for o in bpy.data.objects if o.type == 'MESH' and o not in keep and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    for o in occluders:
        saved[o.name] = [s.material for s in o.material_slots]
        for s in o.material_slots:
            s.material = flat_mat('black', (0, 0, 0, 1))
    for o in PARTS[tool]:
        saved[o.name] = [s.material for s in o.material_slots]
        g = grp(o)
        for s in o.material_slots:
            s.material = flat_mat(g, groups[g])
    bg = P.ST['bg']
    old = (tuple(bg.inputs['Color'].default_value), bg.inputs['Strength'].default_value)
    bg.inputs['Color'].default_value = (0, 0, 0, 1)
    sc.render.use_compositing = False
    sc.render.use_freestyle = False
    sc.view_settings.view_transform = 'Standard'
    path = render(sub, name)
    for o in list(PARTS[tool]) + list(occluders):
        for s, m in zip(o.material_slots, saved[o.name]):
            s.material = m
    for o in hidden:
        o.hide_render = False
    bg.inputs['Color'].default_value = old[0]
    bg.inputs['Strength'].default_value = old[1]
    sc.render.use_compositing = True
    sc.render.use_freestyle = True
    a = P._load(path)[:, :, :3]
    os.remove(path)
    masks = {}
    for g, col in groups.items():
        m = np.all(np.abs(a - np.array(col[:3])) < 0.25, axis=2)
        masks[g] = m
    return masks


def erode(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out &= np.roll(np.roll(m, dy, axis=0), dx, axis=1)
    return out


def measure(tool, sub, day_png, tag, occluders=()):
    """Яркость масс предмета против травы (медиана, 0–255) — по дневному кадру и маскам масс; трава — полосы
    у левого и правого края кадра (там только земля убежища)."""
    masks = mass_masks(tool, sub, '_mask_' + tag, occluders)
    a = P._load(day_png)[:, :, :3]
    Y = luma(a) * 255
    res = {}
    W = Y.shape[1]
    gr = np.concatenate([Y[100:-100, 40:260].ravel(), Y[100:-100, W - 260:W - 40].ravel()])
    res['grass'] = float(np.median(gr)) if gr.size else -1
    for g, m in masks.items():
        mm = erode(m, 3)
        if mm.sum() < 20:
            mm = erode(m, 2)
        if mm.sum() < 8:
            mm = erode(m, 1)
        v = Y[mm]
        if v.size:
            res[g] = (float(np.percentile(v, 75)), float(np.median(v)), int(v.size))
    line = 'LUMA %s %s grass %.0f' % (NAMES[tool], tag, res['grass'])
    for g in ('stick', 'head', 'wire', 'accent'):
        if g in res:
            p75, med, n = res[g]
            line += ' | %s p75 %.0f (%+.0f%%) med %.0f (%+.0f%%) n=%d' % (g, p75, (p75 / res['grass'] - 1) * 100, med,
                                                                         (med / res['grass'] - 1) * 100, n)
    print(line)
    with open(os.path.join(outdir(sub), 'luma_%s.txt' % tag), 'w') as f:
        f.write(line + '\n')
    return res


def hero_pts(hero, tool):
    return world_pts([o for o in hero['parts']] + PARTS[tool])


LABEL_M = None


def markers(points, size=0.012, label_size=0.035, offs=None):
    """Метки пустышек: шарик и подпись (для кадров точек)."""
    global LABEL_M
    em = flat_mat('marker', (1.0, 0.85, 0.1, 1))
    if LABEL_M is None:
        LABEL_M = flat_mat('label', (0.02, 0.02, 0.05, 1))
    out = []
    cam = P.ST['cam']
    bpy.context.view_layer.update()
    cr = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
    cu_ = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
    for nm, loc0, d in points:
        # метка и подпись — ближе к камере по лучу зрения: в кадре на том же месте, но не прячутся за палкой
        loc = Vector(loc0) + (cam.matrix_world.translation - Vector(loc0)).normalized() * 0.09
        s_ = geo.mk_obj('Marker_' + nm, geo.bm_ico(size, 2), em, None, loc, wnormal=False, props={'marker': 1})
        s_.pass_index = 0
        out.append(s_)
        if d is not None:
            ar = geo.bm_tube([loc, loc + Vector(d) * 0.07], size * 0.35, seg=6)
            a_ = geo.mk_obj('Marker_dir_' + nm, ar, em, None, smooth=False, wnormal=False, props={'marker': 1})
            out.append(a_)
        cu = bpy.data.curves.new('Label_' + nm, 'FONT')
        cu.body = nm
        cu.size = label_size
        lab = bpy.data.objects.new('Label_' + nm, cu)
        lab['marker'] = 1
        sc.collection.objects.link(lab)
        lab.data.materials.append(LABEL_M)
        vs = {'stow': 0.9, 'grip_r': -1.5}.get(nm, -0.35)           # stow и grip_r рядом — подписи над и под
        o = cr * (1.6 * size) + cu_ * (vs * label_size) if not offs or nm not in offs else Vector(offs[nm])
        lab.location = Vector(loc) + o
        lab.rotation_euler = P.ST['cam'].rotation_euler.copy()
        lab.visible_shadow = False
        out.append(lab)
    return out


CLOSE_W = {'axe': 1.15, 'pick': 1.25, 'shovel': 1.75}
SPAN = {'axe': 0.71, 'pick': 0.81, 'shovel': 1.19}

for t in TOOLS:
    if ONLY and t != ONLY:
        continue
    sub = t
    nm = NAMES[t]
    if want('close'):
        reset_all()
        lay_flat(t, (0.0, 0.0), yaw_deg=8)
        P.frame(CLOSE_W[t], (0.0, -0.02, 0.0))
        p1 = render(sub, '01_close_day')
        measure(t, sub, p1, 'lying')
        cen = sum(world_pts(PARTS[t]), Vector()) / len(world_pts(PARTS[t]))
        P.look_at(cen + Vector((-0.75, -1.45, 0.62)) * SPAN[t], cen, fov_deg=34)
        render(sub, '01b_close_low34')
    if want('work8'):
        reset_all()
        hz = work_pose(t)
        P.frame(3.8, (0.0, -0.55, 0.45) if t == 'shovel' else (0.0, -0.2, 0.8))   # у лопаты полотно у ног — в кадре
        render(sub, '02_work_3.8m_day')
        P.frame(8.0, (0.0, 0.0, 0.7))
        p8 = render(sub, '03_work_8m_day')
        crop_around(p8, os.path.join(outdir(sub), '03_work_8m_day_crop_x2.png'), hero_pts(hz, t), pad=30, scale=2)
        measure(t, sub, p8, '8m', hz['parts'])
    if want('work8') and t == 'shovel':
        reset_all()
        work_pose(t, phase='step')
        P.frame(3.8, (0.0, -0.3, 0.6))
        render(sub, '02b_step_3.8m_day')
        P.look_at((-3.6, -1.6, 0.55), (0.0, -0.4, 0.55), fov_deg=34)
        render(sub, '02c_step_side_ground')
    if want('hit') and t in ('axe', 'pick'):
        reset_all()
        hz = work_pose(t, phase='hit')
        P.frame(3.8, (0.3, -0.2, 0.8))
        render(sub, '15_hit_3.8m_day')
        P.frame(8.0, (0.0, 0.0, 0.7))
        p8 = render(sub, '15b_hit_8m_day')
        crop_around(p8, os.path.join(outdir(sub), '15b_hit_8m_day_crop_x2.png'), hero_pts(hz, t), pad=30, scale=2)
        measure(t, sub, p8, '8m_hit', hz['parts'])
        P.frame(20.0, (0.0, 0.0, 0.7))
        p20 = render(sub, '15c_hit_20m_day')
        box = crop_around(p20, os.path.join(outdir(sub), '15c_hit_20m_day_crop_x4.png'), hero_pts(hz, t), pad=22,
                          scale=4)
        bw_pair(p20, os.path.join(outdir(sub), '15c_hit_20m_day_bw.png'), box, blur=2, scale=4)
    if want('night8'):
        reset_all(night=True)
        work_pose(t)
        P.frame(8.0, (0.0, 0.0, 0.7))
        render(sub, '04_work_8m_night')
    for key, night, fn in (('day20', False, '05_work_20m_day'), ('night20', True, '06_work_20m_night')):
        if want(key):
            reset_all(night=night)
            hz = work_pose(t)
            P.frame(20.0, (0.0, 0.0, 0.7))
            p20 = render(sub, fn)
            box = crop_around(p20, os.path.join(outdir(sub), fn + '_crop_x4.png'), hero_pts(hz, t), pad=22, scale=4)
            if not night:
                bw_pair(p20, os.path.join(outdir(sub), fn + '_bw.png'), box, blur=2, scale=4)
                measure(t, sub, p20, '20m', hz['parts'])
    if want('sil'):
        reset_all()
        lay_flat(t, (0.0, 0.0), yaw_deg=8)
        P.frame(CLOSE_W[t], (0.0, -0.02, 0.0))
        P.silhouette(True, keep=PARTS[t])
        render(sub, '07_silhouette')
        P.silhouette(False)
        reset_all()
        hz = work_pose(t)
        P.frame(3.0, (0.0, -0.2, 0.9))
        P.silhouette(True, keep=PARTS[t] + hz['parts'])
        render(sub, '07b_silhouette_in_hands')
        P.silhouette(False)
    if want('dirs'):
        tiles_d, tiles_s = [], []
        for yawd in (0, 45, 90, 135, 180, 225, 270, 315):
            reset_all()
            hz = work_pose(t, yaw=(0.0 if t == 'shovel' else 90.0) + yawd)
            P.frame(20.0, (0.0, 0.0, 0.7))
            pts = hero_pts(hz, t)
            cen = sum(pts, Vector()) / len(pts)
            reg = [cen + Vector((x, y, z)) for x in (-1.3, 1.3) for y in (-1.3, 1.3) for z in (-0.8, 1.1)]
            tmp = render(sub, '_d%03d' % yawd)
            crop_around(tmp, tmp.replace('.png', '_c.png'), reg, pad=0, scale=2)
            tiles_d.append(tmp.replace('.png', '_c.png'))
            P.silhouette(True, keep=PARTS[t] + hz['parts'])
            tmp2 = render(sub, '_s%03d' % yawd)
            P.silhouette(False)
            crop_around(tmp2, tmp2.replace('.png', '_c.png'), reg, pad=0, scale=2)
            tiles_s.append(tmp2.replace('.png', '_c.png'))
        P.montage(tiles_d, 4, os.path.join(outdir(sub), '08_dirs20_day.png'))
        P.montage(tiles_s, 4, os.path.join(outdir(sub), '09_dirs20_sil.png'))
        for f_ in os.listdir(outdir(sub)):
            if f_.startswith('_'):
                os.remove(os.path.join(outdir(sub), f_))
    if want('side'):
        reset_all()
        work_pose(t)
        P.look_at((0.1, -6.6, 0.55), (0.1, 0.0, 1.0), fov_deg=34)       # во весь рост: кирка поднята выше головы
        render(sub, '10_side_ground')
    if want('rear'):
        reset_all()
        work_pose(t)
        frame_dir(3.8, (0.0, 0.0, 0.8), 180)
        render(sub, '11_rear_3.8m')
    if want('stow'):
        reset_all()
        h1 = make_hero((-0.55, 0.0, 0.0), 0.0)                  # лицом к камере — так герой стоит в игре
        set_root(t, stow_matrix(t, h1))
        r1 = ROOTS[t].matrix_world.copy()
        zs_ = [(o.matrix_world @ v.co).z for o in PARTS[t] for v in o.data.vertices]
        gz = (ROOTS[t].matrix_world @ Vector(EMPTIES[t]['grip_r'].location)).z
        line = 'STOW %s низ предмета %.2f м, верх %.2f м, grip_r (конец рукояти) %.2f м над землёй' % (
            NAMES[t], min(zs_), max(zs_), gz)
        print(line)
        with open(os.path.join(outdir(sub), 'stow_heights.txt'), 'w') as f:
            f.write(line + '\n')
        h2 = make_hero((0.55, 0.0, 0.0), 180.0)                 # спиной к камере — видно, как висит
        # второй экземпляр предмета — копии деталей на втором герое
        dup = []
        M2 = stow_matrix(t, h2)
        for o in PARTS[t]:
            c = o.copy()
            c.data = o.data
            sc.collection.objects.link(c)
            c.parent = None
            c.matrix_world = M2 @ r1.inverted() @ o.matrix_world
            c['marker'] = 1
            dup.append(c)
        outline_add(dup, 3, True)
        P.frame(3.8, (0.0, 0.0, 1.0))
        render(sub, '12_stow_back_3.8m')
        P.frame(8.0, (0.0, 0.0, 0.8))
        render(sub, '12b_stow_back_8m')
        P.look_at((2.9, 2.4, 1.6), (0.55, 0.0, 1.05), fov_deg=34)
        render(sub, '12c_stow_back_persp')
    if want('points'):
        reset_all()
        lay_flat(t, (0.0, 0.0), yaw_deg=0)
        P.frame(CLOSE_W[t], (0.0, -0.02, 0.0))
        pts = []
        R = ROOTS[t].matrix_world
        for en, e in EMPTIES[t].items():
            M = R @ Matrix.Translation(e.location) @ e.rotation_euler.to_matrix().to_4x4()
            d = M.to_3x3() @ Vector((0, -1, 0))
            if en in ('grip_r', 'grip_l'):
                d = None
            pts.append((en, M.translation, d))
        mk = markers(pts, size=0.010 * CLOSE_W[t], label_size=0.032 * CLOSE_W[t])
        render(sub, '13_points')
        for o in mk:
            bpy.data.objects.remove(o, do_unlink=True)
    if want('breaks'):
        reset_all()
        lay_flat(t, (0.0, 0.0), yaw_deg=0)
        pv = PIVOTS[t]
        if t == 'axe':
            pv['head'].matrix_basis = Matrix.Translation((0.0, -0.13, 0.12)) @ PIV_REST[(t, 'head')] @ \
                Matrix.Rotation(rad(-35), 4, 'X')
            pv['haft_a'].matrix_basis = Matrix.Translation((0.0, 0.0, 0.05)) @ PIV_REST[(t, 'haft_a')]
        elif t == 'pick':
            pv['head'].matrix_basis = Matrix.Translation((0.0, -0.10, 0.10)) @ PIV_REST[(t, 'head')] @ \
                Matrix.Rotation(rad(25), 4, 'X')
            pv['head_b'].matrix_basis = Matrix.Translation((0.0, 0.08, 0.09)) @ PIV_REST[(t, 'head_b')]
            pv['haft_a'].matrix_basis = Matrix.Translation((0.0, 0.0, 0.05)) @ PIV_REST[(t, 'haft_a')]
        else:
            pv['head_b'].matrix_basis = PIV_REST[(t, 'head_b')] @ Matrix.Rotation(rad(-14), 4, 'X') @ \
                Matrix.Translation((0.0, 0.02, 0.0))
            pv['haft_a'].matrix_basis = Matrix.Translation((0.0, 0.0, -0.06)) @ PIV_REST[(t, 'haft_a')]
        bpy.context.view_layer.update()
        P.frame(CLOSE_W[t] * 1.15, (0.0, -0.02, 0.0))
        render(sub, '14_breaks')

# ---------- общие кадры: верстак, значки, группа ----------
def import_glb(path, idx):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    coll = bpy.data.collections.get('Outlined')
    for o in new:
        if o.type == 'MESH':
            o.pass_index = idx
            if not o.name.startswith('Details'):
                coll.objects.link(o)
    for m in list({s.material for o in new if o.type == 'MESH' for s in o.material_slots}):
        nt = m.node_tree
        b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = nt.nodes.new('ShaderNodeGroup')
        g.node_tree = toon.get_toon()
        for k in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
            g.inputs[k].default_value = 0.0
        bc = b.inputs['Base Color']
        if bc.is_linked:
            nt.links.new(bc.links[0].from_socket, g.inputs['Color'])
        if b.inputs['Normal'].is_linked:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, g.inputs['Normal'])
        nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        for i in (1, 2, 3):
            cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'COMPARE'
            nt.links.new(oi.outputs['Object Index'], cm.inputs[0]); cm.inputs[1].default_value = i
            cm.inputs[2].default_value = 0.1
            ao_ = nt.nodes.new('ShaderNodeOutputAOV'); ao_.aov_name = 'm%d' % i
            nt.links.new(cm.outputs[0], ao_.inputs['Value'])
    return new


def on_slot(tool, slot_obj):
    """Как игра кладёт предмет в out_top: в осях пустышки (оси .glb = ITEM_R · оси сборки), центром рамки
    на точку, поднят на полтолщины (толщина — по X предмета, он смотрит вверх)."""
    set_root(tool, Matrix.Identity(4))
    lo, hi = item_bbox(tool)                          # в осях сборки
    cen = ITEM_R @ ((lo + hi) / 2)                    # центр рамки в осях .glb
    Ms = slot_obj.matrix_world.copy()
    Ms = Matrix.Translation(Ms.to_translation()) @ Ms.to_quaternion().to_matrix().to_4x4()
    set_root(tool, Ms @ Matrix.Translation(Vector(((hi.x - lo.x) / 2, 0, 0))) @ Matrix.Translation(-cen) @ ITEM_R)


WB_GLB = os.path.join(HERE, '..', '..', 'export', 'workbench_1.glb')
if not ONLY and want('bench') and os.path.exists(WB_GLB):
    reset_all()
    wb = import_glb(WB_GLB, 3)
    slots = {o.name.split('.')[0]: o for o in wb if o.type == 'EMPTY'}
    print('WB SLOTS', sorted(slots))
    hz = make_hero((1.20, -0.88, 0.0), math.degrees(math.atan2(0.80 - 1.20, -(-0.55 + 0.88))))   # у use верстака
    on_slot('axe', slots['out_top'])
    on_slot('pick', slots['out_top_2'])
    P.frame(3.8, (0.30, -0.25, 0.95))
    render('all', '20_bench_axe_pick_3.8m')
    P.frame(8.0, (0.45, -0.05, 0.85))
    p8 = render('all', '21_bench_axe_pick_8m')
    crop_around(p8, os.path.join(outdir('all'), '21_bench_axe_pick_8m_crop_x2.png'),
                world_pts(PARTS['axe'] + PARTS['pick']), pad=60, scale=2)
    reset_all()
    on_slot('shovel', slots['out_top'])
    P.frame(3.8, (0.30, -0.25, 0.95))
    render('all', '22_bench_shovel_3.8m')
    P.frame(8.0, (0.45, -0.05, 0.85))
    p8 = render('all', '23_bench_shovel_8m')
    crop_around(p8, os.path.join(outdir('all'), '23_bench_shovel_8m_crop_x2.png'),
                world_pts(PARTS['shovel']), pad=60, scale=2)
    for o in wb:
        bpy.data.objects.remove(o, do_unlink=True)

if not ONLY and want('icons'):
    # значок: 3/4 спереди-слева, сверху 35° (Каталог 1.7) — предмет стоит рабочим концом вверх, как в осях
    tiles_c, tiles_s = [], []
    for t in TOOLS:
        reset_all()
        set_root(t, Matrix.Identity(4))
        lo, hi = item_bbox(t)
        cen = (lo + hi) / 2
        L = (hi - lo).length
        d = Vector((-math.cos(rad(35)) * math.sin(rad(45)), -math.cos(rad(35)) * math.cos(rad(45)), math.sin(rad(35))))
        sc.render.resolution_x, sc.render.resolution_y = 900, 900
        P.look_at(cen + d * L * 2.3, cen, fov_deg=26)
        P.ST['ground'].hide_render = True
        tiles_c.append(render('all', '_icon_%s' % t))
        P.silhouette(True, keep=PARTS[t])
        tiles_s.append(render('all', '_iconsil_%s' % t))
        P.silhouette(False)
        P.ST['ground'].hide_render = False
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    P.montage(tiles_c, 3, os.path.join(outdir('all'), '24_icons.png'))
    P.montage(tiles_s, 3, os.path.join(outdir('all'), '25_icons_sil.png'))
    for f_ in os.listdir(outdir('all')):
        if f_.startswith('_'):
            os.remove(os.path.join(outdir('all'), f_))

if not ONLY and want('group'):
    # силуэтный тест группы: три инструмента лежат рядом (как на земле) и три героя с ними в работе — 8 м
    reset_all()
    lay_flat('axe', (-1.08, 0.0), yaw_deg=0)
    lay_flat('pick', (-0.17, 0.0), yaw_deg=0)
    lay_flat('shovel', (1.0, 0.0), yaw_deg=0)
    P.frame(3.5, (0.1, 0.0, 0.0))
    render('all', '26_group_lying_day')
    P.silhouette(True, keep=PARTS['axe'] + PARTS['pick'] + PARTS['shovel'])
    render('all', '27_group_lying_sil')
    P.silhouette(False)
    reset_all()
    hs = [work_pose('axe', at=(-2.2, 0.0)), work_pose('pick', at=(0.0, 0.0)), work_pose('shovel', at=(2.2, 0.0))]
    P.frame(8.0, (0.35, 0.0, 0.7))
    render('all', '28_group_work_8m_day')
    keep = PARTS['axe'] + PARTS['pick'] + PARTS['shovel'] + [o for h_ in hs for o in h_['parts']]
    P.silhouette(True, keep=keep)
    render('all', '29_group_work_8m_sil')
    P.silhouette(False)
    reset_all()
    hs = []
    for k, t in enumerate(TOOLS):
        h_ = make_hero(((k - 1) * 1.6, 0.0, 0.0), 0.0)
        set_root(t, stow_matrix(t, h_))
        hs.append(h_)
    P.frame(8.0, (0.0, 0.0, 0.8))
    render('all', '30_group_stow_8m_day')
print('BUILD DONE')
