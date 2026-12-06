# Набор для транспорта (veh_buggy, veh_rover): гнутые трубы рамы, колёса (шина с протектором геометрией,
# диски разных типов), материалы шин с рисунком протектора, узлы колёс со своими шарнирами.
# Работает поверх build_kit (K.hq: круглое 64) — подключать после K.reset(); K.hq().
#
#   from lib import build_kit as K, veh_kit as V
#   V.wheel(B, 'wheel_fl', (x, y, R), R, w, rim='steel', tire='road', mats=m, parent='steer_fl')
import bpy, bmesh, math
from mathutils import Vector, Matrix
from . import build_kit as K, geo, items_s2 as IT
from .nodes import hx, fm, mixc, maprange, noise, sepxyz, texco

rad = math.radians
SEG = 64


# ---------- узлы ----------
def node(B, nd, loc, rot=(0, 0, 0), parent='base'):
    """узел с шарниром в осях предмета (loc — мировые координаты модели), в том числе вложенный: Building.node
    кладёт loc в оси родителя как есть, и у вложенного узла (колесо в поворотном кулаке, створка клетки на
    двери) шарнир уезжал на сумму координат. Здесь loc переводится в оси родителя."""
    pv = B.it.nodes[parent]
    bpy.context.view_layer.update()
    local = pv.matrix_world.inverted() @ (B.it.root.matrix_world @ Vector(loc))
    return B.node(nd, tuple(local), rot, parent)


def chain(*fs):
    """несколько extra(nt, p, n, c) подряд"""
    def f(nt, p, n, c):
        for g in fs:
            if g is not None:
                c = g(nt, p, n, c)
        return c
    return f


# ---------- трубы ----------
def bend_path(pts, rb, n=3):
    """скруглить углы ломаной pts дугами радиуса rb (n промежуточных точек на дугу)"""
    P = [Vector(p) for p in pts]
    if len(P) < 3 or rb <= 0:
        return [tuple(p) for p in P]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        d0, d1 = (a - b), (c - b)
        l0, l1 = d0.length, d1.length
        ang = d0.angle(d1, math.pi)
        if ang > math.radians(176) or l0 < 1e-6 or l1 < 1e-6:
            out.append(b)
            continue
        t = min(rb / math.tan(ang / 2), l0 * 0.45, l1 * 0.45)
        p0, p1 = b + d0.normalized() * t, b + d1.normalized() * t
        for k in range(n + 2):
            s = k / (n + 1)
            out.append(p0 * (1 - s) ** 2 + b * 2 * s * (1 - s) + p1 * s * s)
    out.append(P[-1])
    return [tuple(p) for p in out]


def pipe(pts, r, rb=0.12, n=1, cap=False, up=(0, 0, 1)):
    """труба рамы по ломаной с гнутыми углами (64 сегмента по кругу — K.hq); концы открыты — они уходят в стыки"""
    return K.tube(bend_path(pts, rb, n), r, cap=cap, up=up)


def mirror_x(pts):
    return [(-p[0], p[1], p[2]) for p in pts]


# ---------- колёса ----------
def tire_mesh(R, w, rr, lug=0.0, n_lug=16, chevron=0.0, square=True, balloon=0.0):
    """шина вокруг оси X с центром в начале: R — наружный радиус, w — ширина, rr — радиус посадки на диск.
    lug — высота грунтозацепов (протектор геометрией: радиус полосы протектора меняется по углу, силуэт
    зубчатый); chevron — сдвиг зацепов по ширине («ёлочка»); balloon — выпуклость боковины (шины низкого
    давления). 64 сегмента по кругу."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    hw = w / 2
    sh = min(0.06, w * 0.12)                    # плечо
    mid = rr + (R - rr) * 0.5
    prof = [(rr, -hw + 0.02, 0), (mid, -hw - balloon, 0), (R - sh * 0.6, -hw + sh * 0.2, 1), (R, -hw + sh, 2),
            (R, hw - sh, 2), (R - sh * 0.6, hw - sh * 0.2, 1), (mid, hw + balloon, 0), (rr, hw - 0.02, 0)]
    if balloon <= 0:                            # прямая боковина — без среднего кольца (−256 треугольников)
        prof = [q for k, q in enumerate(prof) if k not in (1, 6)]
    rings = []
    for r, x, kind in prof:
        ring = []
        for i in range(SEG):
            th = 2 * math.pi * i / SEG
            rad_ = r
            if lug and kind:
                ph = th * n_lug / (2 * math.pi) + chevron * abs(x) / hw
                f = (ph % 1.0)
                on = (f < 0.5) if square else (0.5 + 0.5 * math.cos(2 * math.pi * f) > 0.5)
                rad_ = r + (lug if on else 0.0) * (1.0 if kind == 2 else 0.5)
            ring.append(bm.verts.new((x, rad_ * math.cos(th), rad_ * math.sin(th))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(SEG):
            j = (i + 1) % SEG
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            if prof[k][2] == 1 or prof[k + 1][2] == 1:
                f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def rim_mesh(rr, w, kind='steel', dish=0.05):
    """диск вокруг оси X, лицо — к +X (наружу колеса справа; слева колесо зеркалится): обод, лицо диска со
    ступицей; рисунок отверстий/спиц — в текстуре материала (rim_extra)"""
    hw = w / 2 - 0.02
    if kind == 'wide':                         # широкий стальной диск с бэдлоком (кольцо болтов — в текстуре)
        prof = [(rr * 0.30, hw - dish), (rr * 0.88, hw - dish), (rr + 0.014, hw + 0.012), (rr * 0.97, -hw)]
    else:
        prof = [(rr * 0.30, hw - dish), (rr * 0.84, hw - dish), (rr + 0.010, hw), (rr * 0.96, -hw)]
    bm = geo.bm_lathe([(0.0, prof[0][1])] + [(r, x) for r, x in prof], seg=SEG, axis='X', cap0=False, cap1=False)
    return bm


def place(bm, c, side):
    """колесо в осях колеса (лицо диска к +X) → на место: side = +1 справа (лицо к +X), −1 слева (к −X)"""
    if side < 0:
        bm.transform(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    geo.move(bm, Vector(c))
    return bm


def tread_extra(c, R, w, n_lug=16, chevron=0.0, groove='#151515', side_col='#3A3A3A', letters=True):
    """рисунок шины в координатах предмета: тёмные канавки между зацепами на беговой дорожке (совпадают с
    геометрией tire_mesh), светлее — затёртая боковина с рельефным кольцом надписи"""
    cx, cy, cz = c
    hw = w / 2

    def f(nt, p, n, col):
        x, y, z = sepxyz(nt, p)
        dx = fm(nt, 'SUBTRACT', x, cx)
        dy, dz = fm(nt, 'SUBTRACT', y, cy), fm(nt, 'SUBTRACT', z, cz)
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', dy, dy), fm(nt, 'MULTIPLY', dz, dz)))
        th = fm(nt, 'ARCTAN2', dz, dy)
        ph = fm(nt, 'ADD', fm(nt, 'MULTIPLY', th, n_lug / (2 * math.pi)),
                fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', dx), chevron / hw))
        fr = fm(nt, 'FRACT', ph)
        edge = fm(nt, 'MINIMUM', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fr, 0.5)), fm(nt, 'ABSOLUTE', fr))
        on_tread = maprange(nt, fm(nt, 'ABSOLUTE', dx), hw * 0.92, hw * 0.80, 0.0, 1.0)
        top = maprange(nt, r, R * 0.90, R * 0.96, 0.0, 1.0)
        g = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', on_tread, top), maprange(nt, edge, 0.06, 0.02, 0.0, 0.85))
        col = mixc(nt, g, col, hx(groove))
        # боковина: кольцо «надписи» (пунктир) — затёрто светлее
        if letters:
            band = fm(nt, 'MULTIPLY', maprange(nt, r, R * 0.72, R * 0.74, 0.0, 1.0),
                      maprange(nt, r, R * 0.80, R * 0.78, 0.0, 1.0))
            dash = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'MULTIPLY', th, 23.0))), 0.35, 0.55, 0.0, 1.0)
            side = maprange(nt, fm(nt, 'ABSOLUTE', dx), hw * 0.7, hw * 0.9, 0.0, 1.0)
            col = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', band, dash), fm(nt, 'MULTIPLY', side, 0.45)), col,
                       hx(side_col))
        return col
    return f


def rim_extra(c, rr, kind='steel', holes=6, col_hole='#16181A', col_hub='#2A2C2E'):
    """рисунок лица диска (в координатах предмета, ось колеса — X): steel — круглые отверстия по кругу;
    spokes — тёмные окна между спицами; wide — кольцо болтов бэдлока; всем — тёмная ступица"""
    cx, cy, cz = c

    def f(nt, p, n, col):
        x, y, z = sepxyz(nt, p)
        dy, dz = fm(nt, 'SUBTRACT', y, cy), fm(nt, 'SUBTRACT', z, cz)
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', dy, dy), fm(nt, 'MULTIPLY', dz, dz)))
        th = fm(nt, 'ARCTAN2', dz, dy)
        if kind == 'steel':
            m = 0.0
            for k in range(holes):
                a = 2 * math.pi * k / holes
                hy, hz = rr * 0.58 * math.cos(a), rr * 0.58 * math.sin(a)
                d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', dy, hy), fm(nt, 'SUBTRACT', dy, hy)),
                                      fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', dz, hz), fm(nt, 'SUBTRACT', dz, hz))))
                col = mixc(nt, maprange(nt, d, rr * 0.15, rr * 0.12, 0.0, 1.0), col, hx(col_hole))
        elif kind == 'spokes':
            s = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'MULTIPLY', th, holes / 2.0)))
            win = fm(nt, 'MULTIPLY', maprange(nt, s, 0.55, 0.70, 0.0, 1.0),
                     fm(nt, 'MULTIPLY', maprange(nt, r, rr * 0.32, rr * 0.36, 0.0, 1.0),
                        maprange(nt, r, rr * 0.80, rr * 0.76, 0.0, 1.0)))
            col = mixc(nt, win, col, hx(col_hole))
        elif kind == 'wide':
            s = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'MULTIPLY', th, holes / 2.0)))
            ring = fm(nt, 'MULTIPLY', maprange(nt, r, rr * 0.86, rr * 0.88, 0.0, 1.0), maprange(nt, r, rr * 0.95, rr * 0.93, 0.0, 1.0))
            col = mixc(nt, fm(nt, 'MULTIPLY', ring, maprange(nt, s, 0.12, 0.05, 0.0, 0.9)), col, hx('#C8CACC'))
        hub = maprange(nt, r, rr * 0.24, rr * 0.20, 0.0, 1.0)
        return mixc(nt, hub, col, hx(col_hub))
    return f


def wheel(B, node, c, R, w, rr, side, m_tire, m_rim, m_hub, parent='base', lug=0.0, n_lug=16, chevron=0.0,
          rim='steel', balloon=0.0, nuts=5, details='Details'):
    """колесо целиком на своём узле (шарнир — центр ступицы, вращение вокруг X): шина, диск, колпачок
    ступицы и гайки (гайки — в Details не кладём: они вращаются с колесом)"""
    globals()['node'](B, node, c, parent=parent)
    B.add(node + '_tire', place(tire_mesh(R, w, rr, lug, n_lug, chevron, balloon=balloon), c, side), m_tire, node,
          uvw=1.0, smooth=True)
    B.add(node + '_rim', place(rim_mesh(rr, w, rim), c, side), m_rim, node, uvw=0.8, smooth=True)
    hw = w / 2 - 0.02
    cap = geo.bm_lathe([(rr * 0.20, hw - 0.04), (rr * 0.20, hw - 0.002), (0.0, hw + 0.022)],
                       seg=SEG, axis='X', cap0=False, cap1=False)
    B.add(node + '_hub', place(cap, c, side), m_hub, node, uvw=0.3, smooth=True)
    # изнутри колесо закрыто: тарелка щита тормоза (конус от обода внутрь) и торец барабана — колесо не
    # просвечивает со стороны машины (192 треугольника)
    B.add(node + '_drum', place(inner_dish(rr, w), c, side), m_hub, node, uvw=0.4, smooth=True)
    if nuts:
        nb = []
        for k in range(nuts):
            a = 2 * math.pi * k / nuts + 0.3
            nb.append(K.HQ['raw_lathe']([(0.0, hw - 0.03), (rr * 0.045, hw - 0.03), (rr * 0.045, hw + 0.005),
                                         (0.0, hw + 0.006)], 6, 'X'))
            geo.move(nb[-1], Vector((0, rr * 0.32 * math.cos(a), rr * 0.32 * math.sin(a))))
        B.add(node + '_nuts', place(K.merge(*nb), c, side), m_hub, node, uvw=0.1, smooth=False)


def inner_dish(rr, w):
    """закрытие колеса изнутри (в осях колеса, внутренняя сторона — −X): конус от обода (r = 0,97·rr) к барабану
    (r = 0,55·rr, утоплен на 9 см) и торец барабана; нормали — наружу, к −X"""
    hw = w / 2
    bm = bmesh.new()
    geo.layers(bm)
    x0, x1 = -hw + 0.035, -hw + 0.125
    a = [bm.verts.new((x0, rr * 0.97 * math.cos(2 * math.pi * i / SEG), rr * 0.97 * math.sin(2 * math.pi * i / SEG)))
         for i in range(SEG)]
    b = [bm.verts.new((x1, rr * 0.55 * math.cos(2 * math.pi * i / SEG), rr * 0.55 * math.sin(2 * math.pi * i / SEG)))
         for i in range(SEG)]
    for i in range(SEG):
        j = (i + 1) % SEG
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(b)
    for f in bm.faces:
        f.normal_update()
        if f.normal.x > 0:
            f.normal_flip()
    return bm


def arc_sheet(c, R, a0, a1, width, thick, n=32):
    """крыло-дуга над колесом: лист шириной width (по X) и толщиной thick (наружу), по дуге радиуса R вокруг оси
    колеса c (ось X); угол от переднего горизонта (−Y) к верху: точка (cx, cy − R·cos a, cz + R·sin a), a0..a1 в
    градусах; n сегментов на дугу (правило: не меньше 28–32), гладкое затенение"""
    cx, cy, cz = c
    bm = bmesh.new()
    geo.layers(bm)
    rings = []
    for k in range(n + 1):
        a = rad(a0 + (a1 - a0) * k / n)
        d = Vector((0.0, -math.cos(a), math.sin(a)))
        rings.append([bm.verts.new(Vector((cx + dx, cy, cz)) + d * (R + dr))
                      for dx, dr in ((-width / 2, 0.0), (width / 2, 0.0), (width / 2, thick), (-width / 2, thick))])
    for k in range(n):
        p, q = rings[k], rings[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((p[i], p[j], q[j], q[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def tire_mat(key, name, c, R, w, n_lug=16, chevron=0.0, **kw):
    return K.mat(key, name=name, extra=tread_extra(c, R, w, n_lug, chevron, **kw))


def rim_mat(key, name, c, rr, kind='steel', holes=6, **kw):
    return K.mat(key, name=name, extra=rim_extra(c, rr, kind, holes, **kw))


def tris_by_node(B):
    """треугольники по узлам → печать TRIS_NODE (для отчёта)"""
    acc = {}
    for o in B.it.parts:
        acc[o['node']] = acc.get(o['node'], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    for k, v in sorted(acc.items(), key=lambda kv: -kv[1]):
        print('TRIS_NODE', k, v)
    print('TRIS_TOTAL', sum(acc.values()))
    return acc


# ---------- корпус ----------
def rounded(poly, r=0.04, n=2):
    """скруглить углы контура [(a, b)] дугами по n точек"""
    out = []
    m = len(poly)
    for i in range(m):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % m])
        d0, d1 = (p0 - p1), (p2 - p1)
        l0, l1 = d0.length, d1.length
        rr = min(r, l0 * 0.45, l1 * 0.45)
        if rr < 1e-5:
            out.append(tuple(p1))
            continue
        a, b = p1 + d0.normalized() * rr, p1 + d1.normalized() * rr
        for k in range(n + 1):
            t = k / n
            q = a * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + b * t * t
            out.append((q.x, q.y))
    return out


def slab_x(profile, half_w, r=0.05, bevel=0.04, x0=0.0):
    """объём по боковому профилю [(y, z)], толщина 2·half_w по X, скруглённые углы профиля и фаска по краям
    (кабина, капот, корпус)"""
    pr = rounded(profile, r, 2) if r else list(profile)
    bm = IT.bm_slab(pr, half_w - bevel * 0.6, bevel, lambda a, b: half_w)
    # bm_slab помечает 'edge' (сколы по кромкам) и большие боковые грани — износ ложился пятнами-«камуфляжем»
    # на 70 % площади кабины; оставляем метку только на фаске (нормаль наискось к оси X)
    elay = bm.faces.layers.float.get('edge')
    if elay is not None:
        for f in bm.faces:
            f.normal_update()
            f[elay] = 1.0 if 0.2 < abs(f.normal.x) < 0.93 else 0.0
    if x0:
        geo.move(bm, Vector((x0, 0, 0)))
    return bm


def rivet_extra(z_lines=(), y_lines=(), x_lines=(), pitch=0.09, r=0.011, col='#8E959A'):
    """ряды заклёпок в текстуре (дюраль на заклёпках): точки с шагом pitch вдоль швов z = const (по Y на боках,
    по X на торцах — выбор по нормали), y = const и x = const (вертикальные швы, шаг по Z)"""
    def dots(nt, d, al):
        t = fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', al, pitch)), 0.5)),
               pitch)
        dd = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', d, d), fm(nt, 'MULTIPLY', t, t)))
        return maprange(nt, dd, r, r * 0.7, 0.0, 0.8)

    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        nx, ny, nz = sepxyz(nt, texco(nt, None).outputs['Normal'])      # n у worn — шум, нормаль берём сами
        side = maprange(nt, fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', nx), fm(nt, 'ABSOLUTE', ny)), -0.05, 0.05, 0.0, 1.0)
        for L in z_lines:
            d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, L))
            m = fm(nt, 'ADD', fm(nt, 'MULTIPLY', dots(nt, d, y), side),
                   fm(nt, 'MULTIPLY', dots(nt, d, x), fm(nt, 'SUBTRACT', 1.0, side)))
            c = mixc(nt, m, c, hx(col))
        for L in y_lines:
            c = mixc(nt, fm(nt, 'MULTIPLY', dots(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, L)), z), side), c, hx(col))
        for L in x_lines:
            c = mixc(nt, fm(nt, 'MULTIPLY', dots(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, L)), z),
                            fm(nt, 'SUBTRACT', 1.0, side)), c, hx(col))
        return c
    return f


def mat_clean(key, name, dirt=0.25, fade=0.25, extra=None, emit=None, zlow=0.0, zhigh=0.45, edge_thr=0.56,
              dirt_col=None, peel=None, nscale=0.9, fine_amt=0.5, **over):
    """материал палитры K.PAL с меньшей долей грязи и выгорания, чем K.mat (0,7 и 0,6): крупные облачные пятна
    износа на большой светлой площади (дюраль кабины) читаются как камуфляж — здесь они слабее"""
    from .toon import toon_mat, worn
    from . import look
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    tile, base, sat, width, w, sp = K.PAL[key]
    spec = K.gen(base, tile, sat=sat, width=width, **sp)
    if K.HQ.get('contrast') and 'contrast' not in spec:
        spec['contrast'] = K.HQ['contrast']
    spec.update(over)
    K.SPEC[name] = spec
    look.set_model(K.SPEC)
    if peel:
        peel = dict(peel)
        peel['col'] = hx(peel['col']) if isinstance(peel['col'], str) else peel['col']
    b = worn(hx(base), hx(w['under']), hx(w['fade']), hx(dirt_col or K.DIRT), zlow, zhigh, edge_thr=edge_thr,
             seed=(hash(name) % 97) * 0.37, nscale=nscale, fade_amt=fade, dirt_amt=dirt, peel=peel, extra=extra,
             fine_amt=fine_amt)
    m = toon_mat(name, build=b, gloss=0.0, rim=0.0)
    if emit:
        g = m.node_tree.nodes['TOON']
        g.inputs['Emit'].default_value = hx(emit[0])
        g.inputs['EmitStrength'].default_value = emit[1]
    return m
