# Общий набор для оружия «После Срыва» (переделка 2026-12-06 по правилам качества): контейнеры items_p0, items_p1a,
# items_p2b, items_p2c, items_p2d подключают его так:
#   sys.path.insert(0, os.path.join(HERE, '..', 'items_p2c'));  import wpn_kit as W;  W.setup()
# Фактуры: воронение — steel_blued, полимер — polymer_stippled, дерево — wood_walnut (Gemini, 2026-12-06).
# Правила (решение пользователя 2026-12-06):
#   - круглое — не меньше 64 сегментов (мелочь диаметром < 1 см — 16; намеренно гранёное seg ≤ 6 не трогаем);
#   - материалы разведены по тону и рисунку: воронёная сталь (тёмно-синяя, светлые потёртости на кромках), светлая
#     сталь, дерево с волокном вдоль ложи, полимер с зерном, изолента, хомуты, ткань ремня с переплетением;
#   - настоящие части оружия: коробка, затвор, спуск со скобой, рукоять, магазин настоящей формы, приклад с
#     затыльником, цевьё, мушка и целик, антабки, ремень, дульный срез с каналом.
# lib/* не меняется: сегменты поднимаются подменой функций geo / items_s2 только в этом процессе Blender (как
# items_p2._round_patch, но с порогом 64).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco

rad = math.radians
FWD = (rad(90), 0, 0)          # оси muzzle: +Z пустышки (glTF) — вдоль ствола
SEG = 64
SMALL_R = 0.005                # радиус мелочи (диаметр < 1 см) — 16 сегментов
_ORIG = {}


def seg_for(seg, r):
    if seg <= 6:
        return seg
    return SEG if r >= SMALL_R else max(seg, 16)


def _patch():
    import lib.items_p2 as QQ
    if not _ORIG:
        _ORIG.update(lathe=QQ._ORIG['lathe'], sweep=QQ._ORIG['sweep'], torus=QQ._ORIG['torus'],
                     cbox=QQ._ORIG['cbox'])

    def lathe(profile, seg=24, axis='Z', mats=None, edges=None, cap0=True, cap1=True):
        r = max(p[0] for p in profile)
        return _ORIG['lathe'](profile, seg_for(seg, r), axis, mats, edges, cap0, cap1)

    def sweep(pts, rx, ry=None, seg=8, *a, **kw):
        rr = max(rx) if isinstance(rx, (list, tuple)) else rx
        if ry is not None:
            rr = max(rr, max(ry) if isinstance(ry, (list, tuple)) else ry)
        if seg > 6:
            seg = seg_for(seg, rr) if rr >= SMALL_R else max(seg, 16)
        return _ORIG['sweep'](pts, rx, ry, seg, *a, **kw)

    def torus(R, r, seg=24, rseg=8, *a, **kw):
        # кольцо: по кругу 64 при диаметре ≥ 4 см, иначе 24; сечение — 12 при толщине ≥ 1 см, тоньше — 6 (4 у валиков)
        return _ORIG['torus'](R, r, SEG if R >= 0.02 else max(seg, 24),
                              12 if r >= SMALL_R else (6 if r >= 0.0018 else 4), *a, **kw)

    def cbox(size, r, center=(0, 0, 0)):
        """фаска в 2 сегмента"""
        bm = _ORIG['cbox'](size, 1e-5, center)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
        elay = bm.faces.layers.float.get('edge')
        res = bmesh.ops.bevel(bm, geom=bm.edges[:], offset=max(r, 1e-4), segments=2, affect='EDGES', profile=0.5,
                              clamp_overlap=True)
        for f in res['faces']:
            f[elay] = 1.0
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm
    geo.bm_lathe, IT.bm_sweep, geo.bm_torus, IT.bm_cbox = lathe, sweep, torus, cbox


def sbox(size, center=(0, 0, 0)):
    """мелкая коробка без фаски (зубцы планки, насечки, рёбра радиатора) — 12 треугольников"""
    return IT.bm_box(size, 0.0, 1, center)


def tube16(pts, r, ry=None, up=(0, 0, 1), cap0=True, cap1=True):
    """трубка с сечением 16 (полоса, проволока, скоба — не тело вращения)"""
    return _ORIG['sweep'](pts, r, ry, 16, cap0, cap1, up)


def icon_view(it, elev=33.0, roll=-40.0, dist=1.5):
    """значок оружия: смотрим на правый бок (−X), чуть сверху (вещь как будто лежит на левом боку и снята под
    57° сверху), ствол — по диагонали кадра дулом вверх-вправо. Пустышка icon_view (lib/icon_render.py)"""
    e = rad(elev)
    dv = Vector((-math.cos(e), 0.0, math.sin(e)))          # от предмета к камере
    fwd = -dv
    up = Vector((0, 0, 1)) - dv * dv.z
    up.normalize()
    right = fwd.cross(up)
    R = Matrix((right, up, -fwd)).transposed()               # столбцы: X — вправо, Y — вверх, Z — назад
    R = R @ Matrix.Rotation(rad(roll), 3, 'Z')
    it.empty('icon_view', tuple(dv * dist), R.to_euler())


def chunk(it, k=1.25):
    """утолщить оружие для изометрии: сечение (X и Z) × k вокруг оси хвата, длина (Y) — как есть. Детали, узлы и
    пустышки в осях предмета; дочерние детали узлов переподвешиваются (иначе сдвиг узла сдвинул бы их дважды)."""
    S = Matrix.Diagonal((k, 1.0, k, 1.0))
    for o in it.parts:
        o.data.transform(S)
    for pv in it.nodes.values():
        pv.location = Vector((pv.location.x * k, pv.location.y, pv.location.z * k))
    for e in it.empties.values():
        e.location = Vector((e.location.x * k, e.location.y, e.location.z * k))
    bpy.context.view_layer.update()
    Mw = it.root.matrix_world.copy()
    for o in it.parts:
        o.matrix_parent_inverse = o.parent.matrix_world.inverted() @ Mw
    bpy.context.view_layer.update()


def setup():
    Q.setup()
    _patch()


# ======================================================================================================
# ---------- материалы ----------
def _M(name, base, tile, build_extra=None, gloss=0.4, seed=0.0, nscale=10.0, fade=0.15, **g):
    spec = dict(sat=0.2, width=0.12, keep=(0.10, 0.06), edge=0.6, bump=0.6, contrast=1.8)
    spec.update(g)
    return Q._cache(name, lambda: K.M(name, K.gen(base, tile, **spec),
                                      build=K.worn(base, nscale=nscale, seed=seed, fade_amt=fade, extra=build_extra),
                                      gloss=gloss))


def brush(axis='Y', amt=0.14):
    return lambda nt, p, n, c: Q.brushed(nt, p, n, c, amt, axis)


def blued(name='Blued', base='#363D48', seed=1.0, axis='Y', extra=None):
    """воронёная сталь: тёмно-синяя, продольные риски, светлые потёртости воронения на кромках (edge_col)"""
    return _M(name, base, 'steel_blued', Q.chain(brush(axis, 0.12), extra),
              gloss=0.65, seed=seed, sat=0.6, width=0.14, edge=1.0, edge_col='#C4CCD6', edge_r=0.0022, contrast=1.6)


def parker(name='Parker', base='#55585A', seed=2.0, extra=None):
    """армейское фосфатирование: серо-зелёное матовое, зерно"""
    return _M(name, base, 'metal_cast_grey', extra, gloss=0.3,
              seed=seed, sat=0.15, width=0.08, edge=0.8, edge_col='#A8ACAA', contrast=2.0)


def bright(name='BrightSteel', base='#80858A', seed=3.0, axis='Y', extra=None):
    """светлая сталь: риски шлифовки, тёмные пятна"""
    return _M(name, base, 'metal_cast_grey', Q.chain(brush(axis, 0.22), Q.spots('#80868C', 0.20, 3.0, seed, 0.66),
                                                      extra),
              gloss=0.6, seed=seed, sat=0.12, width=0.12, edge=0.6, edge_col='#E6EAEE', contrast=1.3, fade=0.0)


def titanium(name='Ti', base='#565B6A', seed=4.5, extra=None):
    """тир 3: тёмный титан — мягкий сине-фиолетовый отлив крупными пятнами, риски, светлые кромки"""
    def sheen(nt, p, n, c):
        c = mixc(nt, maprange(nt, noise(nt, p, 2.2, 1.0, (seed, 1, 2)), 0.45, 0.65, 0.0, 0.28), c, hx('#6A6498'))
        return mixc(nt, maprange(nt, noise(nt, p, 2.6, 1.0, (seed + 4, 3, 1)), 0.55, 0.72, 0.0, 0.22), c,
                    hx('#4A7298'))
    return _M(name, base, 'metal_cast_grey', Q.chain(brush('Y', 0.16), sheen, extra), gloss=0.6, seed=seed, sat=0.2,
              width=0.12, edge=0.9, edge_col='#C8CCDA', contrast=1.5)


def rusty(name='RustSteel', base='#8A8C8C', seed=4.0, extra=None):
    """самодельная сталь: серая с крупными пятнами ржавчины"""
    return _M(name, base, 'rust_iron', Q.chain(brush('Y', 0.1), Q.rust(0.75, 6.0, seed, '#8A4A26', 0.56), extra),
              gloss=0.35, seed=seed, sat=0.25, width=0.12, edge=0.7, edge_col='#C8CACA', contrast=1.8)


def wood(name='StockWood', base='#B4723E', seed=5.0, tile='wood_walnut', along='Y', width=0.30, extra=None,
         contrast=2.6):
    """дерево ложи: волокна вдоль ложи (трёхплоскостно, горизонталь картинки — по along), лак стёрт на кромках"""
    if tile == 'wood_walnut':             # волокна у картинки вертикальные: горизонталь — поперёк волокон
        along = {'Y': 'Z', 'Z': 'Y', 'X': 'Y'}[along]
        contrast = min(contrast, 1.5)
    return _M(name, base, tile, extra, gloss=0.45, seed=seed, sat=0.0, width=width, along=along, edge=0.5,
              edge_col='#E2B27A', contrast=contrast, bump=0.8, keep=(0.12, 0.06))


def polymer(name='Polymer', base='#3C4046', seed=6.0, extra=None):
    """полимер: зерно и точки, кромки чуть светлее (затёрто)"""
    return _M(name, base, 'polymer_stippled', extra, gloss=0.25, seed=seed, sat=0.0, width=0.06, edge=0.7,
              edge_col='#80868E', contrast=1.4, bump=0.7)


def checker(pitch=0.0035, amt=0.45, col='#14100C'):
    """насечка рукояти: косая сетка"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'DIVIDE', fm(nt, 'ADD', y, z), pitch / math.pi)))
        b = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', y, z), pitch / math.pi)))
        m = fm(nt, 'MINIMUM', a, b)
        return mixc(nt, maprange(nt, m, 0.25, 0.0, 0.0, amt), c, hx(col))
    return f


def tape(name='Tape', base='#2C2E33', axis='Y', pitch=0.010, seed=7.0, shine='#8A8E96'):
    """изолента: витки с тёмной бороздкой, блик-полоса"""
    return _M(name, base, 'rubber_black', Q.chain(Q.turns(axis, pitch, '#0C0D0F', 0.6, 1.0),
                                                   Q.spots(shine, 0.45, 9.0, seed, 0.66)),
              gloss=0.7, seed=seed, sat=0.3, width=0.05, edge=0.4, edge_col='#9A9EA6', contrast=1.6)


def tape_col(name, base, axis='Y', pitch=0.010, seed=8.0):
    return _M(name, base, 'plastic_ivory', Q.chain(Q.turns(axis, pitch, '#000000', 0.45, 1.0),
                                                    Q.spots('#FFFFFF', 0.25, 9.0, seed, 0.68)),
              gloss=0.6, seed=seed, sat=0.0, width=0.05, edge=0.3, contrast=1.6)


def strap(name='Strap', base='#5E6844', seed=9.0):
    """ремень: тканая стропа — переплетение, светлая потёртость"""
    return _M(name, base, 'linen_weave', Q.chain(Q.weave(0.0025, 0.25), Q.spots('#8A9468', 0.35, 4.0, seed, 0.62)),
              gloss=0.15, seed=seed, sat=0.0, width=0.05, edge=0.3, contrast=2.2, bump=0.8)


def rubber_pad(name='ButtPadRubber'):
    """затыльник: резина с поперечными рёбрами"""
    def f(nt, p, n, c):
        z = sepxyz(nt, p)[2]
        d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', z, 0.008)), 0.5))
        return mixc(nt, maprange(nt, d, 0.30, 0.42, 0.0, 0.7), c, hx('#0E0F11'))
    return _M(name, '#2E3034', 'rubber_black', f, gloss=0.15, sat=0.2, width=0.06, edge=0.4, edge_col='#5A5E64',
              contrast=2.0)


def plastic(name, base, seed=11.0, extra=None, gloss=0.45, contrast=1.3):
    """пластик без «мрамора»: фактура слабее, чем у Q.plastic (там контраст 2,0 даёт тёмные разводы на белом)"""
    return _M(name, base, 'plastic_ivory', extra, gloss=gloss, seed=seed, nscale=7.0, fade=0.2, sat=0.0, width=0.10,
              keep=(0.06, 0.05), edge=0.5, contrast=contrast)


def white_shell(name='ShellWhite', base='#E4E2DA', seed=10.0):
    return Q.plastic(name, base, seed=seed, extra=Q.spots('#AFAA9E', 0.5, 7.0, seed, 0.62))


def bore_mat():
    return Q.flat('Bore', '#0E0E10')


# ======================================================================================================
# ---------- части ----------
def bore(it, y, z, r, x=0.0, nd='Body', depth=0.012):
    """дульный срез: тёмный канал — короткая трубка внутрь с донцем (видно отверстие с любого угла)"""
    bm = Q.cyl(r, y - 0.0004, y + depth, axis='Y', at=(x, 0, z), cap0=False, cap1=True)
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return it.part('Bore', bm, bore_mat(), nd, uvw=0.2)


def barrel(r, y0, y1, z, x=0.0, r2=None, cap0=True, cap1=False):
    return Q.cyl(r, y0, y1, axis='Y', at=(x, 0, z), r2=r2, cap0=cap0, cap1=cap1)


def crown(it, y, z, r_out, r_in, m, nd='Body', x=0.0, chamfer=0.0015):
    """дульный срез ствола: кольцо с фаской и канал"""
    prof = [(r_out, y + 0.004), (r_out, y + chamfer), (r_out - chamfer, y), (r_in + chamfer, y)]
    it.part('Crown', Q.lathe_at(prof, axis='Y', at=(x, 0, z), cap0=False, cap1=False), m, nd, uvw=0.2)
    bore(it, y, z, r_in, x, nd)


def guard_trigger(it, y_front, y_back, z_top, depth=0.034, m=None, nd='Details', w=0.0055, trig=True):
    """спусковая скоба (гнутая полоса с плоским низом) и спуск — настоящей формы"""
    m = m or blued('BluedSmall')
    pts = [(0, y_front, z_top + 0.004), (0, y_front - 0.002, z_top - depth * 0.55),
           (0, y_front + 0.006, z_top - depth * 0.92), (0, y_front + 0.016, z_top - depth),
           (0, y_back - 0.004, z_top - depth), (0, y_back, z_top - depth * 0.8), (0, y_back + 0.002, z_top + 0.002)]
    it.part('Guard', tube16(pts, w, w * 0.5, up=(1, 0, 0)), m, nd, uvw=0.4)
    if trig:
        yc = y_front + (y_back - y_front) * 0.42
        tr = [(0, yc, z_top + 0.002), (0, yc - 0.003, z_top - 0.010), (0, yc + 0.001, z_top - 0.020),
              (0, yc + 0.007, z_top - 0.025)]
        it.part('Trigger', K.tube(tr, 0.0040, 0.0022, seg=16, up=(1, 0, 0)), m, nd, uvw=0.3)


def front_sight(it, y, z, h=0.016, m=None, nd='Details', post=True, ears=False):
    m = m or blued('BluedSmall')
    it.part('FrontSight', Q.side([(y - 0.010, z), (y + 0.012, z), (y + 0.006, z + h * 0.45), (y + 0.002, z + h),
                                  (y - 0.004, z + h), (y - 0.006, z + h * 0.45)], 0.0035, 0.001, 1), m, nd, uvw=0.2)
    if ears:
        for sx in (-1, 1):
            it.part('SightEar', Q.side([(y - 0.008, z), (y + 0.008, z), (y + 0.004, z + h * 1.1),
                                        (y - 0.004, z + h * 1.1)], 0.0018, 0.001, 1), m, nd, uvw=0.1)
            it.parts[-1].data.transform(K.T(sx * 0.008, 0, 0))


def rear_sight(it, y, z, m=None, nd='Details', h=0.012, w=0.022):
    """целик: плита с прорезью"""
    m = m or blued('BluedSmall')
    for sx in (-1, 1):
        it.part('RearSight', K.box((w * 0.36, 0.010, h), 0.0015, (sx * w * 0.32, y, z + h / 2)), m, nd, uvw=0.1)
    it.part('RearBase', K.box((w, 0.016, 0.004), 0.0012, (0, y, z + 0.002)), m, nd, uvw=0.1)


def swivel(it, y, z, x=0.0, nd='Details', m=None, down=True):
    """антабка: петля под ремень на основании"""
    m = m or blued('BluedSmall')
    s = -1 if down else 1
    it.part('Swivel', K.ring(0.009, 0.0020, 24, 8, (x, y, z + s * 0.012), Matrix.Rotation(rad(90), 4, 'Y')), m, nd,
            uvw=0.2)
    it.part('SwivelBase', Q.cyl(0.0045, z + s * 0.002, z - s * 0.004, seg=16, at=(x, y, 0)), m, nd, uvw=0.1)
    return (x, y, z + s * 0.020)


def sling(it, a, b, sag=0.10, w=0.012, t=0.0022, m=None, nd='Details', side=-1):
    """ремень между антабками a и b: провисает вниз, чуть отведён вправо (side × X)"""
    m = m or strap()
    a, b = Vector(a), Vector(b)
    pts = []
    n = 14
    for i in range(n + 1):
        k = i / n
        p = a.lerp(b, k)
        p.z -= sag * 4 * k * (1 - k)
        p.x += side * 0.006 * 4 * k * (1 - k)
        pts.append(tuple(p))
    it.part('Sling', _ORIG['sweep'](pts, w, t, 8, True, True, (1, 0, 0)), m, nd, uvw=1.0)


def hose_clamp(it, y, z, r, axis='Y', x=0.0, m=None, nd='Details', w=0.006):
    """хомут: стальная лента с замком-винтом сбоку"""
    m = m or bright('ClampSteel', '#C2C6C8', 12.0)
    it.part('Clamp', Q.cyl(r + 0.0012, y - w / 2, y + w / 2, axis='Y', at=(x, 0, z), cap0=False, cap1=False), m, nd,
            uvw=0.2)
    it.part('ClampLock', K.box((0.008, w + 0.004, 0.008), 0.0015, (x - r - 0.003, y, z + 0.002)), m, nd, uvw=0.1)
    Q.hexbolt(it, (x - r - 0.003, y, z + 0.007), 'Z', r=0.0022, h=0.004, nd=nd, m=m, seg=6)


def wrap_simple(it, nd, a, b, r, m, axis='Z', at=(0, 0, 0), step=0.003, name='Wrap', ripple=0.12):
    """обмотка (паракорд, изолента) поверх трубы: цилиндр r + step со скошенными краями и редкими валиками через
    ripple; витки — в текстуре материала (turns). Экономнее Q.wrap (там рельеф на каждом витке)."""
    R = r + step
    sg = 1 if b > a else -1
    n = max(1, int(abs(b - a) / ripple))
    prof = [(r, a), (R, a + sg * step)]
    for i in range(1, n):
        t = a + (b - a) * i / n
        prof += [(R, t - sg * 0.003), (R + step * 0.35, t), (R, t + sg * 0.003)]
    prof += [(R, b - sg * step), (r, b)]
    return it.part(name, Q.lathe_at(prof, axis=axis, at=at, cap0=False, cap1=False), m, nd, uvw=1.0)


def tape_wrap(it, y0, y1, z, r, m, x=0.0, nd='Body', step=0.0018):
    """обмотка изолентой поверх трубы (витки — рельефом и в текстуре)"""
    return Q.wrap(it, nd, y0, y1, r, m, axis='Y', at=(x, 0, z), seg=64, step=step, name='Tape')


def weld(it, y, z, r, m=None, x=0.0, nd='Details'):
    """сварной шов вокруг трубы: валик"""
    m = m or rusty('WeldSteel', '#6E6A64', 13.0)
    it.part('Weld', K.ring(r, 0.0022, 64, 8, (x, y, z), Matrix.Rotation(rad(90), 4, 'X')), m, nd, uvw=0.2)


def serrations(it, y0, y1, z0, z1, x, n, m, nd='Details', depth=0.0012):
    """насечки затвора: рёбра поперёк по боку x (знак — сторона)"""
    for k in range(n):
        y = y0 + (y1 - y0) * k / max(1, n - 1)
        it.part('Serration', sbox((depth * 2, 0.0022, z1 - z0), (x, y, (z0 + z1) / 2)), m, nd, uvw=0.05)


def rail(it, y0, y1, z, w=0.022, m=None, nd='Body', teeth=True):
    """планка Пикатинни: основание и зубцы"""
    m = m or blued('RailSteel', '#3C4450', 14.0)
    L = abs(y1 - y0)
    it.part('Rail', K.box((w, L, 0.006), 0.0015, (0, (y0 + y1) / 2, z + 0.003)), m, nd, uvw=0.5)
    if teeth:
        n = int(L / 0.010)
        for k in range(n):
            y = min(y0, y1) + 0.005 + k * L / n
            it.part('RailTooth', sbox((w * 1.15, 0.005, 0.004), (0, y, z + 0.008)), m, 'Details', uvw=0.05)


def scope(it, y_eye, y_obj, z, r_tube=0.013, r_obj=0.022, r_eye=0.019, m=None, m_ring=None, nd='Body', turrets=True,
          lens_mat=None, rings=None, ring_base_z=None):
    """оптический прицел: окуляр, труба, объектив, маховички, кольца на основаниях"""
    m = m or polymer('ScopeBody', '#2E3238', 15.0)
    L = y_eye - y_obj        # y_eye > y_obj (окуляр сзади)
    prof = [(0.0, y_eye + 0.002), (r_eye * 0.85, y_eye + 0.002), (r_eye, y_eye - 0.004), (r_eye, y_eye - L * 0.16),
            (r_tube, y_eye - L * 0.26), (r_tube, y_obj + L * 0.30), (r_obj, y_obj + L * 0.12), (r_obj, y_obj + 0.003),
            (r_obj - 0.002, y_obj)]
    it.part('Scope', Q.lathe_at(prof, axis='Y', at=(0, 0, z), cap1=False), m, nd, uvw=1.2)
    it.part('Lens', K.disc(r_obj - 0.0025, y_obj + 0.0015, 64, up=False, axis='Y', cx=z, cy=0.0),
            lens_mat or lens(), nd, uvw=0.4, smooth=False)
    it.part('EyeLens', K.disc(r_eye * 0.8, y_eye + 0.0025, 64, up=True, axis='Y', cx=z, cy=0.0), lens_mat or lens(),
            nd, uvw=0.2, smooth=False)
    ymid = (y_eye + y_obj) / 2
    if turrets:
        it.part('Turret', Q.cyl(0.010, z + r_tube - 0.002, z + r_tube + 0.014, at=(0, ymid, 0)), m, 'Details',
                uvw=0.2)
        it.part('TurretSide', Q.cyl(0.010, -r_tube + 0.002, -r_tube - 0.014, axis='X', at=(0, ymid, z)), m,
                'Details', uvw=0.2)
    m_ring = m_ring or blued('ScopeRing', '#3C4450', 16.0)
    for y in (rings or (y_eye - L * 0.34, y_obj + L * 0.36)):
        it.part('ScopeRing', Q.cyl(r_tube + 0.003, y - 0.007, y + 0.007, axis='Y', at=(0, 0, z), cap0=False,
                                   cap1=False), m_ring, nd, uvw=0.2)
        zb = ring_base_z if ring_base_z is not None else z - r_tube - 0.012
        it.part('RingBase', K.box((0.020, 0.014, (z - r_tube) - zb + 0.002), 0.002,
                                  (0, y, (zb + z - r_tube) / 2)), m_ring, nd, uvw=0.1)


def lens(name='Lens2'):
    """стекло объектива: тёмно-синее с бликом-серпом в текстуре"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, p)
        c = mixc(nt, maprange(nt, K.radial(nt, p, 'Y', (0.0, 0.0)), 0.0, 0.03, 0.0, 1.0), hx('#5AA8D0'), hx('#16222E'))
        return c
    return Q._cache(name, lambda: K.own(name, build, gloss=1.0))


def lens_hi(name, cx, cz, r, axis='Y'):
    """стекло с бликом: тёмное, светлый серп сверху-слева (по координатам центра)"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, p)
        dx = fm(nt, 'SUBTRACT', x, cx + r * 0.35)
        dz = fm(nt, 'SUBTRACT', z, cz + r * 0.35)
        d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', dx, dx), fm(nt, 'MULTIPLY', dz, dz)))
        c = mixc(nt, maprange(nt, d, r * 0.9, r * 0.2, 0.0, 1.0), hx('#14202C'), hx('#3E7EA8'))
        return mixc(nt, maprange(nt, d, r * 0.30, r * 0.18, 0.0, 1.0), c, hx('#D8F0FA'))
    return Q._cache(name, lambda: K.own(name, build, gloss=1.0))


def mag_box(y0, z0, y1, z1, t, curve=0.0, lip=0.004, base=True):
    """коробчатый магазин по боковому силуэту: верх (y0..y1, z0), вниз до z1 с изгибом вперёд (−Y) curve;
    у дна — утолщённая крышка"""
    pts = [(y0, z0), (y1, z0)]
    n = 6
    for i in range(1, n + 1):
        k = i / n
        pts.append((y1 - curve * k * k, z0 + (z1 - z0) * k))
    for i in range(n, 0, -1):
        k = i / n
        pts.append((y0 - curve * k * k - 0.006 * k, z0 + (z1 - z0) * k))
    return Q.side(pts, t, 0.003, 2)


def mag_base(it, y0, y1, z, t, m, nd, curve=0.0):
    """крышка магазина: утолщение у дна"""
    return it.part('MagBase', K.box((t * 2 + 0.004, abs(y1 - y0) + 0.012, 0.008), 0.0025,
                                    (0, (y0 + y1) / 2 - curve - 0.003, z)), m, nd, uvw=0.2)


def grip_profile(y_top_f, y_top_b, z_top, z_bot, rake=0.020, fw=0.0):
    """пистолетная рукоять (контур YZ): передний край с упорами для пальцев, задний — с выступом под ладонь"""
    h = z_top - z_bot
    return [(y_top_f, z_top), (y_top_b, z_top), (y_top_b + 0.004 + rake * 0.2, z_top - h * 0.15),
            (y_top_b + rake + 0.004, z_top - h * 0.55), (y_top_b + rake + 0.002, z_bot + 0.006),
            (y_top_b + rake - 0.008, z_bot), (y_top_f + rake - 0.002, z_bot), (y_top_f + rake * 0.9 - 0.004, z_bot + h * 0.2),
            (y_top_f + rake * 0.7 - 0.002, z_bot + h * 0.4), (y_top_f + rake * 0.55 - 0.005, z_bot + h * 0.55),
            (y_top_f + rake * 0.35 - 0.002, z_bot + h * 0.72), (y_top_f + rake * 0.1 - 0.004, z_top - h * 0.12)]


def stock_profile(y0, y1, z_top, z_bot, comb=0.0, wrist=0.032, toe=0.0):
    """приклад винтовки (контур YZ): шейка у рукояти, гребень, затыльник; y0 — у коробки, y1 — затыльник"""
    L = y1 - y0
    return [(y0, z_top), (y0 + L * 0.35, z_top + comb * 0.6), (y1 - 0.006, z_top + comb), (y1, z_top + comb - 0.006),
            (y1, z_bot + 0.004), (y1 - 0.008, z_bot - toe), (y0 + L * 0.55, z_bot + (z_top - z_bot) * 0.20),
            (y0 + L * 0.25, z_top - wrist - 0.006), (y0 + 0.010, z_top - wrist)]
