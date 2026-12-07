# Общие помощники станков ур. 3–5 (assembly_rig_3/4/5), круг качества 2026-12-07. Не в lib: lib общий для
# всех сборщиков и в этом заходе не меняется. Подключение из build_assembly_rig_N.py:
#   sys.path.insert(0, os.path.join(HERE, '..', 'assembly_rig_3'));  import rig_kit as RK
#
# Что здесь:
#   node_w     — узел с точкой поворота в осях модели (B.node берёт loc в осях родителя — у дочерних узлов
#                нужно вычитать положение родителя, иначе шарнир улетает: см. отчёт);
#   mill       — горячий прокат с окалиной (steel_m / steel_my / steel_mz по длинной оси куска);
#   prof_wall  — стена из профлиста (трапеция, двусторонняя: снаружи и изнутри);
#   telpher    — электроталь-тельфер на тележке по двутавру: trolley → hoist → chain (канат) → hook;
#   gear_flat  — плоская шестерня (знак на вывеске).
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler
from lib import build_kit as K, items_s2 as IT, shelter as SH, geo


def node_w(B, nd, loc, rot=(0.0, 0.0, 0.0), parent='base'):
    """узел nd в точке loc (оси модели) с поворотом rot (градусы, оси модели) под родителем parent"""
    bpy.context.view_layer.update()
    pm = B.it.nodes[parent].matrix_world.copy()
    pv = B.node(nd, (0, 0, 0), (0, 0, 0), parent)
    W = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
    pv.matrix_basis = pm.inverted() @ W
    bpy.context.view_layer.update()
    return pv


def mill(B, nm, pieces, nd='base', mats=None):
    """прокат с окалиной: куски по ключам steel_m / steel_my / steel_mz по наибольшему размеру (рисунок проката
    вдоль балки); mats — свои материалы по осям {0: …, 1: …, 2: …}"""
    groups = {0: [], 1: [], 2: []}
    for bm in pieces:
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
        ext = [hi[i] - lo[i] for i in range(3)]
        groups[ext.index(max(ext))].append(bm)
    out = []
    for ax, key in ((0, 'steel_m'), (1, 'steel_my'), (2, 'steel_mz')):
        if groups[ax]:
            mt = (mats or {}).get(ax) or K.mat(key)
            out.append(B.add('%s_%s' % (nm, 'xyz'[ax]), K.merge(*groups[ax]), mt, nd))
    return out


def tile(name, here=os.path.dirname(os.path.abspath(__file__))):
    """плитка с залеченным швом (heal_tiles.py) — полный путь без расширения вместо имени из lib/tiles"""
    return os.path.join(here, 'tiles', name)


def corr(W, L, period, height):
    """профлист без пометки 'edge' на гребнях: у широкого гребня скол по рёбрам ложится тёмным прямоугольником"""
    bm = SH.bm_corrugated(W, L, period, height, ny=1, lip=0.0)
    el = bm.faces.layers.float.get('edge')
    for f in bm.faces:
        f[el] = 0.0
    return bm


def report(B, n=14):
    """крупнейшие по треугольникам детали — где резать бюджет"""
    r = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name, o['node']) for o in B.it.parts), reverse=True)
    print('PARTS', ' '.join('%s:%s=%d' % (nd, nm.split('.')[-1], k) for k, nm, nd in r[:n]))


def pcb(cell=(0.085, 0.072)):
    """платы нодами: чёрные микросхемы и светлые дорожки по сетке ячеек в плоскости XZ"""
    from lib.nodes import fm, mixc, maprange, sepxyz, combxyz, hx

    def ex(nt, p, n, c):
        x, _, z = sepxyz(nt, p)
        u, v = fm(nt, 'DIVIDE', x, cell[0]), fm(nt, 'DIVIDE', z, cell[1])
        wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
        nt.links.new(combxyz(nt, fm(nt, 'FLOOR', u), fm(nt, 'FLOOR', v)), wn.inputs[0])
        du = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', u), 0.5))
        dv = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', v), 0.5))
        tr = fm(nt, 'MAXIMUM', fm(nt, 'GREATER_THAN', du, 0.455), fm(nt, 'GREATER_THAN', dv, 0.46))
        c = mixc(nt, fm(nt, 'MULTIPLY', tr, 0.6), c, hx('#B9C76A'))
        chip = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', du, 0.33), fm(nt, 'LESS_THAN', dv, 0.27))
        chip = fm(nt, 'MULTIPLY', chip, fm(nt, 'GREATER_THAN', wn.outputs['Value'], 0.35))
        return mixc(nt, chip, c, hx('#1E2226'))
    return ex


def prof_wall(a0, a1, z0, z1, line, along='X', period=0.25, depth=0.035, gap=0.012):
    """стена из профлиста: от a0 до a1 вдоль оси along, высота z0…z1, на линии line (y для 'X', x для 'Y');
    две стороны (снаружи и изнутри) на расстоянии gap — у листа нет «дыры» сзади"""
    W, H = a1 - a0, z1 - z0
    out = []
    for s in (1, -1):
        bm = corr(W, H, period, depth)
        if s < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            geo.move(bm, Vector((0, 0, -gap)))
        # лист в XY (волны поперёк X, длина по Y) → вертикально: Y → Z, лицо (+Z) → −Y
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        if along == 'Y':
            bm.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))
            geo.move(bm, Vector((line, (a0 + a1) / 2, z0)))
        else:
            geo.move(bm, Vector(((a0 + a1) / 2, line, z0)))
        out.append(bm)
    return K.merge(*out)


def roof_prof(x0, x1, yf, yb, zf, zb, period=0.2, height=0.035, gap=0.008):
    """скат из профлиста (рёбра вдоль ската, одна полоса по длине — бюджет), двусторонний; от yf/zf к yb/zb"""
    ang = math.atan2(zf - zb, yb - yf)
    L = math.hypot(yb - yf, zf - zb)
    top, bot = corr(x1 - x0, L, period, height), corr(x1 - x0, L, period, height)
    bmesh.ops.reverse_faces(bot, faces=bot.faces[:])
    geo.move(bot, Vector((0, 0, -gap)))
    bm = K.merge(top, bot)
    return IT.xf(bm, Matrix.Translation(((x0 + x1) / 2, yf, zf)) @ Matrix.Rotation(-ang, 4, 'X'))


def hexnut(c, r, t, axis='Z'):
    """шестигранная гайка/головка болта (6 граней — по правилу качества не круглое)"""
    return K.HQ['raw_disc'](c, r, t, axis, 6)


def gear_flat(c, R, teeth=10, t=0.02, axis='Y', depth=0.22):
    """плоская шестерня с отверстием-ступицей не делается (знак): зубчатый контур, толщина t, лицо по −axis"""
    bm = bmesh.new()
    geo.layers(bm)
    n = teeth * 4
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = R if (i % 4) in (1, 2) else R * (1.0 - depth)
        pts.append((r * math.cos(a), r * math.sin(a)))
    top = [bm.verts.new((x, y, t / 2)) for x, y in pts]
    bot = [bm.verts.new((x, y, -t / 2)) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    elif axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(bm, Vector(c))
    return bm


def ibeam(p0, p1, h=0.3, w=0.2, tw=0.05, tf=0.03):
    """двутавр от p0 до p1 (горизонтальный): стенка и две полки; p0/p1 — середина низа нижней полки"""
    p0, p1 = Vector(p0), Vector(p1)
    up = Vector((0, 0, 1))
    web = K.beam(tuple(p0 + up * (h / 2)), tuple(p1 + up * (h / 2)), tw, h - 2 * tf, up=(0, 0, 1))
    # у beam сечение w × h: ширина поперёк, высота по up
    lo = K.beam(tuple(p0 + up * (tf / 2)), tuple(p1 + up * (tf / 2)), w, tf)
    hi = K.beam(tuple(p0 + up * (h - tf / 2)), tuple(p1 + up * (h - tf / 2)), w, tf)
    return [web, lo, hi]


def telpher(B, m, c, axis='X', sfx='', hook_z=1.85, flip=1, style='drum'):
    """Электроталь-тельфер (канатная, как в цехах) под нижней полкой двутавра.
    c — середина низа нижней полки балки над крюком; axis — вдоль какой оси балка; flip — с какой стороны мотор.
    style: 'drum' — открытый барабан с редуктором и мотором (ур. 3–4); 'shell' — гладкий кожух сервисного стенда с
    огоньком (ур. 5, нужен m['lamp']).
    m: 'body' (корпус), 'motor', 'frame' (тележка, обойма), 'rope', 'hook', 'cable', 'pendant'.
    Узлы: trolley<sfx> (ездит вдоль балки) → hoist<sfx> (корпус) → chain<sfx> (канат, имя по договору) →
    hook<sfx> (обойма с крюком)."""
    R = Matrix.Rotation(math.radians(90), 4, 'Z') if axis == 'Y' else Matrix.Identity(4)
    M = Matrix.Translation(c) @ R
    P = lambda v: tuple(M @ Vector(v))
    X = lambda bm: IT.xf(bm, M)
    f = flip
    # тележка: две щеки по бокам полки, гайки осей; сами колёса закрыты щеками и полкой — их нет
    node_w(B, 'trolley' + sfx, P((0, 0, 0)))
    pl = [K.box((0.44, 0.03, 0.30), (0, s * 0.125, -0.02)) for s in (-1, 1)]
    nuts = [K.HQ['raw_disc']((dx, s * 0.148, 0.075), 0.045, 0.02, 'Y', 16) for dx in (-0.14, 0.14) for s in (-1, 1)]
    hang = [K.box((0.06, 0.24, 0.05), (dx, 0, -0.17)) for dx in (-0.16, 0.16)]
    B.add('trolley' + sfx, X(K.merge(*pl, *nuts, *hang)), m['frame'], 'trolley' + sfx)
    hz = -0.36
    node_w(B, 'hoist' + sfx, P((0, 0, -0.19)), parent='trolley' + sfx)
    if style == 'drum':             # барабан, мотор, редуктор, коробка пускателя
        drum = K.cyl((-0.30, 0, hz), (0.30, 0, hz), 0.165, cap=False)
        gbox = K.box((0.16, 0.36, 0.40), (-f * 0.39, 0, hz + 0.01), r=0.03)
        flg = K.disc((f * 0.30, 0, hz), 0.19, 0.03, 'X')
        B.add('hoist_body' + sfx, X(K.merge(drum, gbox, flg)), m['body'], 'hoist' + sfx)
        mot = K.cyl((f * 0.30, 0, hz - 0.02), (f * 0.64, 0, hz - 0.02), 0.13)
        sw = K.box((0.2, 0.12, 0.2), (0.0, -0.21, hz + 0.02), r=0.02)
        B.add('hoist_motor' + sfx, X(K.merge(mot, sw)), m['motor'], 'hoist' + sfx)
        py = -0.27
    else:                           # кожух-«капля»: скруглённый короб, тёмный торец мотора, огонёк вдоль бока
        B.add('hoist_body' + sfx, X(K.box((0.78, 0.36, 0.36), (f * 0.04, 0, hz), r=0.11)), m['body'], 'hoist' + sfx)
        B.add('hoist_motor' + sfx, X(K.merge(K.cyl((f * 0.40, 0, hz), (f * 0.52, 0, hz), 0.12),
                                             K.box((0.16, 0.06, 0.14), (-0.1, -0.2, hz)))), m['motor'], 'hoist' + sfx)
        B.add('hoist_lamp' + sfx, X(K.box((0.3, 0.37, 0.035), (f * 0.2, 0, hz + 0.04))), m['lamp'], 'hoist' + sfx)
        py = -0.22
    # кабель пульта: от коробки пускателя вниз, пульт на высоте руки
    pts = [(0.0 if style == 'drum' else -0.1, py, hz - 0.02), (0.02, py - 0.02, hz - 0.5), (0.0, -0.3, 1.45 - c[2])]
    cab = K.HQ['raw_tube']([tuple(Vector(p)) for p in pts], 0.009, 8, cap=False)
    pend = K.box((0.08, 0.07, 0.24), (0.0, -0.3, 1.33 - c[2]), r=0.02)
    B.add('pendant' + sfx, X(K.merge(cab, pend)), m['pendant'], 'hoist' + sfx)
    # канат: две ветви от барабана до обоймы
    z_top, z_bot = hz - 0.15, hook_z - c[2] + 0.22
    node_w(B, 'chain' + sfx, P((0, 0, z_top)), parent='hoist' + sfx)
    ropes = [K.HQ['raw_tube']([(dx, 0, z_top + 0.02), (dx, 0, z_bot)], 0.012, 12, cap=False) for dx in (-0.06, 0.06)]
    B.add('chain' + sfx, X(K.merge(*ropes)), m['rope'], 'chain' + sfx)
    # обойма с блоком и крюк
    hz0 = hook_z - c[2]
    node_w(B, 'hook' + sfx, P((0, 0, z_bot)), parent='chain' + sfx)
    blk = K.box((0.22, 0.15, 0.22), (0, 0, hz0 + 0.14), r=0.03)
    B.add('hook_block' + sfx, X(blk), m['body'], 'hook' + sfx)
    hk = IT.bm_sweep([Vector(p) for p in ((0, 0, hz0 + 0.04), (0, 0, hz0 - 0.08), (0.02, 0, hz0 - 0.135), (0.06, 0, hz0 - 0.16),
                                           (0.105, 0, hz0 - 0.135), (0.12, 0, hz0 - 0.09), (0.11, 0, hz0 - 0.05))],
                     0.024, seg=16, up=(0, 1, 0))
    B.add('hook' + sfx, X(hk), m['hook'], 'hook' + sfx)
    return P((0, 0, hz0))


def rivet(c, r=0.018, axis='-Y'):
    """заклёпка-«пятак»: низкий конус 16 граней без донышка (их десятки — 16 тр. на штуку); axis — куда смотрит"""
    s = -1.0 if axis.startswith('-') else 1.0
    ax = axis[-1]
    bm = K.HQ['raw_lathe']([(r, 0.0), (r * 0.55, s * r * 0.45), (0.0, s * r * 0.6)], 16, ax, None, None, False, False)
    geo.move(bm, Vector(c))
    return bm


def rivet_row(p0, p1, n, r=0.018, axis='-Y'):
    p0, p1 = Vector(p0), Vector(p1)
    return K.merge(*[rivet(tuple(p0.lerp(p1, (i + 0.5) / n)), r, axis) for i in range(n)])


def hazard_stripes(period=0.22, col='#222327', soft=0.004, amt=1.0):
    """жёлто-чёрная разметка ГО нодами: диагональные полосы по (x + y + z) / period поверх цвета материала"""
    from lib.nodes import fm, mixc, maprange, sepxyz, hx

    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        v = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', fm(nt, 'ADD', x, y), z), period))
        k = fm(nt, 'MULTIPLY', maprange(nt, v, 0.5 - soft * 4, 0.5 + soft * 4, 0.0, 1.0),
               maprange(nt, v, 1.0 - soft * 4, 1.0, 1.0, 0.0))
        return mixc(nt, fm(nt, 'MULTIPLY', k, amt), c, hx(col))
    return ex


def grid_lines(ax, pitch, w, col, amt=1.0, off=(0.0, 0.0), k=(1.0, 1.0)):
    """сетка линий нодами по осям ax (например 'xy'): шаг pitch, ширина w; k — поправка масштаба оси (наклонная панель)"""
    from lib.nodes import fm, mixc, sepxyz, hx

    def ex(nt, p, n, c):
        s_ = dict(zip('xyz', sepxyz(nt, p)))
        m_ = None
        for a, pt, o, kk in zip(ax, pitch, off, k):
            v = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', s_[a], kk), o + 100 * pt), pt))
            g = fm(nt, 'LESS_THAN', v, w / pt)
            m_ = g if m_ is None else fm(nt, 'MAXIMUM', m_, g)
        return mixc(nt, fm(nt, 'MULTIPLY', m_, amt), c, hx(col))
    return ex


def floor_frames(centers, half, w=0.07, col='#E8E6DC', amt=0.85, gap=0.45):
    """разметка мест на полу краской (нодами): прямоугольник с разрывами посередине сторон — «уголки» вокруг места
    работника; потёртости — шумом"""
    from lib.nodes import fm, mixc, maprange, sepxyz, hx, noise

    def ex(nt, p, n, c):
        x, y, _ = sepxyz(nt, p)
        tot = None
        for cx, cy in centers:
            dx = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, cx))
            dy = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, cy))
            rx, ry = fm(nt, 'DIVIDE', dx, half[0]), fm(nt, 'DIVIDE', dy, half[1])
            ins = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', dx, half[0]), fm(nt, 'LESS_THAN', dy, half[1]))
            inn = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', dx, half[0] - w), fm(nt, 'LESS_THAN', dy, half[1] - w))
            ln = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', ins, inn),
                    fm(nt, 'GREATER_THAN', fm(nt, 'MINIMUM', rx, ry), gap))
            tot = ln if tot is None else fm(nt, 'MAXIMUM', tot, ln)
        wear = maprange(nt, noise(nt, p, 5.0, 3.0, (2.0, 7.0, 0.0)), 0.36, 0.5, 0.35, 1.0)
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', tot, wear), amt), c, hx(col))
    return ex


def inside_out(bm):
    """грани внутрь: стекло видно только с дальней стороны (материал односторонний) — содержимое колпака открыто
    с любого поворота постройки"""
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def lathe(prof, c=(0.0, 0.0, 0.0), seg=64):
    """тело вращения без крышек на открытых концах профиля (K2.lathe_raw закрывает их невидимым кругом — по 62 тр.)"""
    bm = K.HQ['raw_lathe'](prof, seg, 'Z', None, None, False, False)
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


def per_island(lo=0.92, hi=1.08):
    """свой оттенок у каждого листа (остров сетки)"""
    from lib.nodes import mixc, maprange, combxyz

    def ex(nt, p, n, c):
        g = nt.nodes.new('ShaderNodeNewGeometry')
        k = maprange(nt, g.outputs['Random Per Island'], 0.0, 1.0, lo, hi)
        return mixc(nt, 1.0, c, combxyz(nt, k, k, k), 'MULTIPLY')
    return ex


def seam_work(a0, pitch, ax='x', heat=0.0, rivet=0.0, inset=0.045, vpitch=0.3, vax='z', vk=1.0, light='#8C929A', dark='#22252B', only=None):
    """вдоль швов листов (шаг pitch по оси ax от a0): цвета побежалости от сварки (heat — сила) и ряды заклёпок нодами
    (rivet — радиус шляпки; inset — отступ от шва; шаг vpitch по оси vax). only — 'x'/'y': на гранях с такой нормалью."""
    from lib.nodes import fm, mixc, maprange, sepxyz, noise, hx

    def ex(nt, p, n, c):
        s_ = dict(zip('xyz', sepxyz(nt, p)))
        u = fm(nt, 'DIVIDE', fm(nt, 'ADD', fm(nt, 'SUBTRACT', s_[ax], a0), 50 * pitch), pitch)
        d = fm(nt, 'MULTIPLY', fm(nt, 'PINGPONG', u, 0.5), pitch)             # расстояние до ближайшего шва, м
        msk = 1.0
        if only:
            g = dict(zip('xyz', sepxyz(nt, nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])))[only]
            msk = fm(nt, 'GREATER_THAN', fm(nt, 'ABSOLUTE', g), 0.7)
        if heat > 0:
            w = fm(nt, 'ADD', d, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 2.2, 2.0, (4.0, 1.0, 6.0)), 0.5), 0.12))
            for lo, hi, col in ((0.05, 0.1, '#5A6878'), (0.012, 0.05, '#857A66')):      # без пурпура: синевато-серая и тёплая серо-бурая
                c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, lo, hi, heat, 0.0), msk), c, hx(col))
        if rivet > 0:
            v = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', s_[vax], vk), 60 * vpitch), vpitch)), 0.5), vpitch)
            uu = fm(nt, 'SUBTRACT', d, inset)
            for off, r, col, am in ((-0.004, rivet * 1.15, dark, 0.4), (0.0, rivet, light, 0.7)):
                q = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'POWER', uu, 2.0), fm(nt, 'POWER', fm(nt, 'ADD', v, off), 2.0)))
                c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, q, r - 0.004, r, am, 0.0), msk), c, hx(col))
        return c
    return ex
