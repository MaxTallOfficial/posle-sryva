# Общие помощники патронных прессов ур. 2–4 (ammo_press_2 / _3 / _4), круг качества 2026-12-07.
# Лежит в папке ammo_press_2 (общий lib/ не меняем); _3 и _4 подключают его так же:
#   sys.path.insert(0, os.path.join(HERE, '..', 'ammo_press_2')); import ap_kit as AP
# Что здесь:
#   install()      — ключи палитры прессов поверх K2.install_hq() (плитки Gemini из lib/tiles, наш износ);
#   rolled_m()     — тёмный горячий прокат steel_m / steel_my / steel_mz: рисунок окалины вдоль длинной оси куска;
#   рисунки нодами (регулярное — не плиткой): dots_xy (донца гильз и носики пуль в лотке), rivet_rows (заклёпки
#   рядами), winding (витки обмотки), stripes_diag (жёлто-чёрная разметка), ribs (рёбра пенала), holes_disc
#   (окна шкива — видно, что он крутится);
#   cull_where()   — пометить невидимые грани (внутренние стороны бокса), их удалит выгрузка до развёртки;
#   part_tris()    — печать треугольников по деталям (самые тяжёлые сверху).
import math
import bmesh
from mathutils import Vector, Matrix
from lib import build_kit as K, kit_p2 as K2, geo
from lib.nodes import hx, fm, mixc, maprange, sepxyz, combxyz, vm, noise


def install():
    """ключи прессов в K.PAL (вызывать после K.hq() и K2.install_hq())"""
    P = K.PAL
    # блоки ур. 2: литой бетон без «горошка» (concrete_poured), светлые; разводы вертикальные
    P['blk2'] = ('concrete_poured', '#C8BDAB', 0.2, 1.6, dict(under='#A89E8E', fade='#D2C8B8'),
                 dict(contrast=0.75, along='Z', bump=0.25))
    # блоки ур. 3: тёмные, под копотью (бокс снаряжения), тот же литой бетон
    P['blk3'] = ('concrete_poured', '#73726F', 0.2, 1.6, dict(under='#8A8985', fade='#82817D'),
                 dict(contrast=0.8, along='Z', bump=0.25))
    # раствор в швах кладки (сердечник стены за блоками): тёмный, ровный
    P['mortar'] = ('concrete_poured', '#55524D', 0.1, 2.0, dict(under='#4A4743', fade='#5C5954'), dict(contrast=0.4))
    # пол мастерской: бетон с масляными пятнами
    P['floor_o'] = ('concrete_oily', '#B3AFA7', 0.2, 2.4, dict(under='#9A968E', fade='#BDB9B1'), dict(contrast=0.7))
    # плита ур. 3–4: литой бетон
    P['slab_c'] = ('concrete_poured', '#B3AFA6', 0.2, 2.2, dict(under='#9C988F', fade='#BFBBB2'), dict(contrast=0.65))
    # станина ур. 2: тёмный горячий прокат с окалиной (читается как металл, не как бетон); у пяток — ржавчина
    for k, ax in (('st_m', 'X'), ('st_my', 'Y'), ('st_mz', 'Z')):
        P[k] = ('steel_millscale', '#4B525A', 0.2, 1.5,
                dict(under='#8D959C', fade='#59616A', peel=dict(thr=0.6, scale=2.2, col='#5E4A3E', soft=0.05, rim=0.1,
                                                                 mask=K2.heel_mask(0.1, 0.35))),
                dict(contrast=0.5, along=ax, bump=0.1))
    # светлая сталь рабочих частей (головка, матрицы, шток): прокат steel_r, светлее и с блеском
    P['steel_t'] = ('tin_plate', '#97A2AE', 0.08, 1.4, dict(under='#C9D3DC', fade='#A4AEB9'),
                    dict(contrast=0.35, along='X', bump=0.08, edge=0.6, edge_col='#DCE4EC'))
    # медь обмотки — медный лист copper_brushed (не перекрашенная жесть); витки — нодами (winding)
    P['copper_w'] = ('copper_brushed', '#D27A3E', 0.7, 0.7, dict(under='#5E8C7A', fade='#E08C52'),
                     dict(contrast=0.45, along='X', bump=0.1))
    # картон коробок: мягкий гофр, светлее (не доска); бечёвка — ровная, коричневая
    P['card_p'] = ('cardboard', '#CBA97A', 0.5, 0.9, dict(under='#B08E62', fade='#D8BA8E'), dict(contrast=0.5, bump=0.15))
    P['twine_p'] = ('rope_hemp', '#8A6A42', 0.4, 0.5, dict(under='#7A5C38', fade='#9A7A50'), dict(contrast=0.4, bump=0.2))
    # латунь гильз в лотке / в бункере / в чаше (донца — нодами dots_xy)
    P['brass_f'] = ('copper_brushed', '#C99C46', 0.25, 0.6, dict(under='#9A7A34', fade='#D6AE5A'),
                    dict(contrast=0.4, bump=0.0))
    # свинец пуль
    P['lead'] = ('steel_dull', '#6E7276', 0.1, 0.4, dict(under='#5A5E62', fade='#7A7E82'), dict(contrast=0.5, bump=0.0))
    # оцинковка (банки на полке, лоток, ведро брака)
    P['zinc_p'] = ('zinc_galvanized', '#A9B0B6', 0.05, 0.9, dict(under='#C4CBD0', fade='#B4BAC0'), dict(contrast=0.12, bump=0.05, edge=0.45, edge_col='#D6DCE0'))
    # дюраль ур. 3: светлый матовый лист, вмятин почти нет (не «снег»), продольный блеск — roll_streaks
    P['dural_ap'] = ('tin_plate', '#C2C7CB', 0.1, 3.2, dict(under='#A6ACB0', fade='#CDD1D4'),
                     dict(contrast=0.28, along='Y', bump=0.06))
    # легированная сталь: горячий прокат темнее и холоднее, пятна побежалости (сине-фиолетовые) крупными пятнами
    for k, ax in (('alloy_m', 'X'), ('alloy_my', 'Y'), ('alloy_mz', 'Z')):
        P[k] = ('steel_millscale', '#40454F', 0.3, 1.0,
                dict(under='#4A4660', fade='#4C525C', peel=dict(thr=0.64, scale=1.3, col='#56588A', soft=0.06, rim=0.0)),
                dict(contrast=0.7, along=ax, bump=0.1))
    # тёмный титан ур. 4: шлифованный титан (titanium_brushed). Плитка с «подушками» по краям — ширина 2,8 м,
    # чтобы на грань шкафа приходилось меньше одной подушки (мягкий перелив, а не сетка квадратов)
    # тёмный титан ур. 4: холодный графитово-синий, рисунок плитки почти погашен (крупно и слабо) — штрих шлифовки даёт
    # brushed() нодами: мелкий, прямой, строго вдоль одной оси; кромки светлее (edge)
    for k, ax in (('ti_ap', 'X'), ('ti_apz', 'Z')):
        P[k] = ('titanium_brushed', '#46505E', 0.1, 4.0, dict(under='#8E98A8', fade='#55606E'),
                dict(contrast=0.3, along=ax, bump=0.03, edge=0.55, edge_col='#A9B4C4'))
    # графит (пульт, гнёзда вырезов, пеналы): матовый полимер с зерном
    P['graph_s'] = ('polymer_stippled', '#34373C', 0.2, 0.5, dict(under='#2A2D31', fade='#3E4146'), dict(contrast=0.8, bump=0.3))
    # оливковая краска военных (табличка, цинки ур. 3)
    P['olive_p'] = ('paint_khaki_chipped', '#5E6A42', 0.25, 0.7, dict(under='#4A5034', fade='#6C7850'), dict(contrast=0.9))
    # белая порошковая краска (индикация ур. 4 — основа свечения)
    P['white_pc2'] = ('powder_white', '#EDEBE4', 0.15, 1.6, dict(under='#C6C3B8', fade='#F3EDD6'), dict(contrast=0.5, bump=0.05))


def rolled_m(B, nm, pieces, nd='base', prefix='st', extra=None, **kw):
    """горячий прокат: куски — по ключам <prefix>_m / _my / _mz по наибольшему размеру (окалина вдоль балки)"""
    groups = {0: [], 1: [], 2: []}
    for bm in pieces:
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
        ext = [hi[i] - lo[i] for i in range(3)]
        groups[ext.index(max(ext))].append(bm)
    keys = {'st': ('st_m', 'st_my', 'st_mz'), 'alloy': ('alloy_m', 'alloy_my', 'alloy_mz')}[prefix]
    out = []
    for ax in (0, 1, 2):
        if groups[ax]:
            mt = K2.mat_x(keys[ax], name='B_%s_%s' % (keys[ax], nm) if extra else None, extra=extra, **kw) if (extra or kw) \
                else K2.mat_x(keys[ax])
            out.append(B.add('%s_%s' % (nm, 'xyz'[ax]), K.merge(*groups[ax]), mt, nd))
    return out


# ---------- рисунки нодами ----------
def _circ(nt, a, b, pitch, x0=0.0, y0=0.0, stagger=False):
    """расстояние (в долях шага) до центра ближайшей ячейки квадратной (или со сдвигом рядов) сетки"""
    v = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', b, y0), pitch)
    u = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', a, x0), pitch)
    if stagger:
        row = fm(nt, 'FLOOR', v)
        u = fm(nt, 'ADD', u, fm(nt, 'MULTIPLY', fm(nt, 'MODULO', row, 2.0), 0.5))
    fu = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', u), 0.5)
    fv = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', v), 0.5)
    return vm(nt, 'LENGTH', combxyz(nt, fu, fv, 0.0)), fu, fv


def dots_xy(pitch, r_out=0.44, r_in=0.26, gap='#4A3818', hole='#3A2A1A', tip=None, x0=0.0, y0=0.0, stagger=True, jit=0.0):
    """лоток/бункер сверху: торцы гильз (кольцо латуни, тёмное дульце) или носики пуль (tip — светлый блик в центре);
    pitch — шаг, м; радиусы — в долях шага"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        if jit:                                       # россыпь, а не соты: сетку ведёт мягкий шум (ряды гнутся, шаг плавает)
            x = fm(nt, 'ADD', x, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 4.0 / pitch * 0.1, 1.0, (1.0, 5.0, 2.0)), 0.5), pitch * jit))
            y = fm(nt, 'ADD', y, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 4.0 / pitch * 0.1, 1.0, (7.0, 2.0, 9.0)), 0.5), pitch * jit))
        d, fu, fv = _circ(nt, x, y, pitch, x0, y0, stagger)
        g = maprange(nt, d, r_out - 0.03, r_out + 0.02, 0.0, 1.0)          # щели между гильзами
        c = mixc(nt, g, c, hx(gap))
        if tip:
            hl = maprange(nt, vm(nt, 'LENGTH', combxyz(nt, fm(nt, 'ADD', fu, 0.08), fm(nt, 'SUBTRACT', fv, 0.08), 0.0)),
                          0.05, r_in, 1.0, 0.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', hl, 0.8), c, hx(tip))
        else:
            h = maprange(nt, d, r_in, r_in - 0.04, 0.0, 1.0)              # дульце
            c = mixc(nt, h, c, hx(hole))
        return c
    return ex


def rivet_rows(rows, col_rim='#6E7276', col_cap='#E6E9EB'):
    """заклёпки рядами в текстуре: rows = [(ось вдоль 'x'|'y'|'z', ось поперёк, значение, шаг, радиус, сдвиг)]"""
    def ex(nt, p, n, c):
        xyz = dict(zip('xyz', sepxyz(nt, p)))
        m_rim, m_cap = None, None
        for al, ac, val, pitch, r, off in rows:
            a = xyz[al]
            u = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', a, off), pitch)), 0.5)
            u = fm(nt, 'MULTIPLY', u, pitch)
            v = fm(nt, 'SUBTRACT', xyz[ac], val)
            d = vm(nt, 'LENGTH', combxyz(nt, u, v, 0.0))
            rim = fm(nt, 'MULTIPLY', maprange(nt, d, r * 0.7, r * 0.85, 0.0, 1.0), maprange(nt, d, r, r * 1.15, 1.0, 0.0))
            cap = maprange(nt, vm(nt, 'LENGTH', combxyz(nt, fm(nt, 'ADD', u, r * 0.2), fm(nt, 'SUBTRACT', v, r * 0.2), 0.0)),
                           r * 0.15, r * 0.6, 1.0, 0.0)
            m_rim = rim if m_rim is None else fm(nt, 'MAXIMUM', m_rim, rim)
            m_cap = cap if m_cap is None else fm(nt, 'MAXIMUM', m_cap, cap)
        c = mixc(nt, fm(nt, 'MULTIPLY', m_rim, 0.85), c, hx(col_rim))
        return mixc(nt, fm(nt, 'MULTIPLY', m_cap, 0.6), c, hx(col_cap))
    return ex


def winding(x0, pitch, col='#5A2E16', w=0.16, axis='x'):
    """витки обмотки: тёмные щели между витками поперёк оси axis"""
    i = 'xyz'.index(axis)

    def ex(nt, p, n, c):
        a = sepxyz(nt, p)[i]
        s = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', a, x0), pitch))
        ln = fm(nt, 'MULTIPLY', maprange(nt, s, 0.0, w, 1.0, 0.0), 1.0)
        ln = fm(nt, 'MAXIMUM', ln, maprange(nt, s, 1.0 - w * 0.4, 1.0, 0.0, 1.0))
        hl = fm(nt, 'MULTIPLY', maprange(nt, s, w, 0.5, 0.0, 1.0), maprange(nt, s, 0.5, 0.9, 1.0, 0.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', hl, 0.25), c, mixc(nt, 1.0, c, (1.25, 1.15, 1.05, 1.0), 'MULTIPLY'))
        return mixc(nt, fm(nt, 'MULTIPLY', ln, 0.75), c, hx(col))
    return ex


def stripes_diag(mask_fn, pitch=0.16, col_a='#E8B41E', col_b='#222327', a='x', b='y', all3=False):
    """жёлто-чёрные полосы под 45° (разметка ГО) там, где mask_fn(nt, p) → 1"""
    def ex(nt, p, n, c):
        xyz = dict(zip('xyz', sepxyz(nt, p)))
        u = fm(nt, 'ADD', xyz[a], xyz[b])
        if all3:                                      # сумма трёх осей: полосы косые и на южных, и на восточных гранях
            u = fm(nt, 'ADD', fm(nt, 'ADD', xyz['x'], xyz['y']), xyz['z'])
        s = fm(nt, 'FRACT', fm(nt, 'DIVIDE', u, pitch))
        st = mixc(nt, maprange(nt, s, 0.48, 0.52, 0.0, 1.0), hx(col_a), hx(col_b))
        return mixc(nt, mask_fn(nt, p), c, st)
    return ex


def band_mask(axis, lo, hi, soft=0.004):
    def m(nt, p):
        v = sepxyz(nt, p)['xyz'.index(axis)]
        return fm(nt, 'MULTIPLY', maprange(nt, v, lo - soft, lo + soft, 0.0, 1.0), maprange(nt, v, hi - soft, hi + soft, 1.0, 0.0))
    return m


def ribs(axis='x', pitch=0.03, col='#202226', w=0.3):
    """рёбра пенала: тёмные щели поперёк оси"""
    i = 'xyz'.index(axis)

    def ex(nt, p, n, c):
        s = fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[i], pitch))
        ln = fm(nt, 'MULTIPLY', maprange(nt, s, 0.0, w * 0.5, 1.0, 0.0), 1.0)
        ln = fm(nt, 'MAXIMUM', ln, maprange(nt, s, 1.0 - w * 0.5, 1.0, 0.0, 1.0))
        return mixc(nt, fm(nt, 'MULTIPLY', ln, 0.7), c, hx(col))
    return ex


def holes_disc(c0, axis, r0, r1, n=4, col='#1C1E21', a0=0.0, mark=None):
    """окна в диске шкива (axis — ось диска 'x'|'y'|'z'): n окон между радиусами r0…r1; mark = (цвет, r) — метка
    краской на ободе (видно вращение)"""
    i = 'xyz'.index(axis)
    oth = [k for k in range(3) if k != i]

    def ex(nt, p, n_, c):
        s = sepxyz(nt, p)
        a = fm(nt, 'SUBTRACT', s[oth[0]], c0[oth[0]])
        b = fm(nt, 'SUBTRACT', s[oth[1]], c0[oth[1]])
        r = vm(nt, 'LENGTH', combxyz(nt, a, b, 0.0))
        ang = fm(nt, 'ADD', fm(nt, 'ARCTAN2', b, a), math.pi + a0)
        sec = fm(nt, 'FRACT', fm(nt, 'DIVIDE', ang, 2 * math.pi / n))
        win = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', maprange(nt, r, r0, r0 + 0.01, 0.0, 1.0), maprange(nt, r, r1 - 0.01, r1, 1.0, 0.0)),
                 fm(nt, 'MULTIPLY', maprange(nt, sec, 0.12, 0.16, 0.0, 1.0), maprange(nt, sec, 0.84, 0.88, 1.0, 0.0)))
        c = mixc(nt, win, c, hx(col))
        if mark:
            mc, mr = mark
            mm = fm(nt, 'MULTIPLY', maprange(nt, r, mr - 0.005, mr, 0.0, 1.0),
                    fm(nt, 'MULTIPLY', maprange(nt, sec, 0.47, 0.48, 0.0, 1.0), maprange(nt, sec, 0.52, 0.53, 1.0, 0.0)))
            c = mixc(nt, mm, c, hx(mc))
        return c
    return ex


def cull_where(bm, pred):
    """пометить 'cull' грани, для которых pred(центр, нормаль) — выгрузка удалит их до развёртки"""
    _, clay = geo.layers(bm)
    bm.normal_update()
    n = 0
    for f in bm.faces:
        if pred(f.calc_center_median(), f.normal):
            f[clay] = 1
            n += 1
    return n


def part_tris(B, top=30):
    rows = []
    for o in B.it.parts:
        me = o.data
        clay = me.attributes.get('cull')
        culled = 0
        if clay is not None:
            vals = [0] * len(me.polygons)
            clay.data.foreach_get('value', vals)
            culled = sum(len(p.vertices) - 2 for p, v in zip(me.polygons, vals) if v)
        rows.append((sum(len(p.vertices) - 2 for p in me.polygons), culled, o.name, o.get('node')))
    rows.sort(reverse=True)
    for t, cu, nm, nd in rows[:top]:
        print('PART %6d (cull %5d) %-40s %s' % (t, cu, nm, nd))
    print('PARTS TOTAL', sum(r[0] for r in rows), 'CULL', sum(r[1] for r in rows))


# ---------- кладка: лицевая шкурка блоков и разнотон нодами ----------
def block_skin(u0, u1, z0, rows, plane, side, axis='X', bl=0.4, bh=0.2, d=0.016, gap=0.006, holes=(), skip=()):
    """лицевая сторона кладки с перевязкой поверх сердечника стены: блок — низкая усечённая пирамидка (лицо + 4 скоса,
    10 треугольников; скосы ловят свет, щель — раствор сердечника). axis 'X' — стена вдоль X, лицо на y = plane,
    наружу side (±1 по Y); 'Y' — вдоль Y, лицо на x = plane. holes — проёмы (a0, a1, z_lo, z_hi)"""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    for i in range(rows):
        zl, zh = z0 + i * bh, z0 + (i + 1) * bh
        free = [(u0, u1)]
        for a0, a1, hl, hh in holes:
            if hl < zh - 0.02 and hh > zl + 0.02:
                nf = []
                for s, e in free:
                    if a1 <= s or a0 >= e:
                        nf.append((s, e))
                        continue
                    if a0 > s:
                        nf.append((s, a0))
                    if a1 < e:
                        nf.append((a1, e))
                free = nf
        for s, e in free:
            x = u0 - (0.0 if i % 2 == 0 else bl / 2)
            while x < e - 1e-4:
                a, b = max(x, s), min(x + bl, e)
                x += bl
                if b - a < 0.05 or (i, round((a + b) / 2, 1)) in skip:
                    continue
                o = [(a + gap, zl + gap), (b - gap, zl + gap), (b - gap, zh - gap), (a + gap, zh - gap)]
                k = d * 0.85
                q = [(a + gap + k, zl + gap + k), (b - gap - k, zl + gap + k), (b - gap - k, zh - gap - k), (a + gap + k, zh - gap - k)]

                def V(uv, dd):
                    u, z = uv
                    return bm.verts.new((u, plane + side * dd, z) if axis == 'X' else (plane + side * dd, u, z))
                lo = [V(p, 0.0) for p in o]
                hi = [V(p, d) for p in q]
                fs = [bm.faces.new(hi)]
                for j in range(4):
                    k2 = (j + 1) % 4
                    f = bm.faces.new((lo[j], lo[k2], hi[k2], hi[j]))
                    f[elay] = 1.0
                    fs.append(f)
                bm.normal_update()
                want = side * (fs[0].normal.y if axis == 'X' else fs[0].normal.x)
                if want < 0:
                    for f in fs:
                        f.normal_flip()
    return bm


def block_tint(u0, z0, bl=0.4, bh=0.2, axis='x', lo=0.82, hi=1.1):
    """разнотон кладки: у каждого блока своя яркость (тот же шаг и перевязка, что у block_skin / block_wall)"""
    def ex(nt, p, n, c):
        xyz = dict(zip('xyz', sepxyz(nt, p)))
        row = fm(nt, 'FLOOR', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', xyz['z'], z0 - 20 * bh), bh))
        odd = fm(nt, 'MODULO', row, 2.0)
        u = fm(nt, 'ADD', fm(nt, 'SUBTRACT', xyz[axis], u0 - 20 * bl), fm(nt, 'MULTIPLY', odd, bl / 2))
        col = fm(nt, 'FLOOR', fm(nt, 'DIVIDE', u, bl))
        w = nt.nodes.new('ShaderNodeTexWhiteNoise')
        w.noise_dimensions = '3D'
        nt.links.new(combxyz(nt, col, row, 3.0), w.inputs['Vector'])
        k = maprange(nt, w.outputs['Value'], 0.0, 1.0, lo, hi)
        return mixc(nt, 1.0, c, combxyz(nt, k, k, k), 'MULTIPLY')
    return ex


# ---------- рисунки-картинки (знак, трафарет) ----------
def wear_alpha(c, scale, seed, thr, amt):
    """трафаретная краска местами стёрлась"""
    c.a[..., 3] *= 1.0 - c.noise_mask(scale, seed, thr, 0.06) * amt
    return c


def blast_sign():
    """знак «взрывоопасно»: жёлтый ромб в чёрной кайме, чёрная вспышка с осколками (порох за дверью)"""
    import numpy as np
    from lib import items_s2 as IT
    c = IT.Canvas(256, 256, (0.91, 0.70, 0.12, 1.0))
    k = np.abs(c.u - 0.5) + np.abs(c.v - 0.5)
    ink = '#1E1F22'
    c._put(c._aa(np.abs(k - 0.43) - 0.018), ink)
    c._put(c._aa(0.485 - k), ink)                                            # углы пластины — чёрные
    ang = np.arctan2(c.v - 0.47, c.u - 0.5)
    r = np.sqrt((c.u - 0.5) ** 2 + (c.v - 0.47) ** 2)
    star = 0.125 + 0.065 * np.abs(((ang / (2 * math.pi) * 9) % 1.0) * 2 - 1)
    c._put(c._aa(r - star), ink)
    for a, d, s in ((0.5, 0.25, 0.026), (1.35, 0.27, 0.034), (2.2, 0.26, 0.028), (2.9, 0.25, 0.02), (0.05, 0.26, 0.02)):
        c.circle(0.5 + d * math.cos(a), 0.47 + d * math.sin(a), s, ink)
    return c.image('ap_blast_sign')


def stencil_bars(name, col='#E4E0D2', seed=3, emblem=False):
    """трафарет маркировки как на цинке ammo_ap: строка, четыре клетки, черта; emblem — знак подрядчика (двойной
    шеврон в рамке) слева"""
    from lib import items_s2 as IT
    c = IT.Canvas(512, 256, (0.9, 0.88, 0.82, 0.0))
    x = 0.04
    if emblem:
        c.rect(0.03, 0.14, 0.40, 0.88, col)
        c.a[..., 3] *= 1 - ((c.u > 0.055) & (c.u < 0.375) & (c.v > 0.19) & (c.v < 0.83))
        for dv in (0.0, 0.2):
            c.line([(0.10, 0.34 + dv), (0.215, 0.50 + dv), (0.33, 0.34 + dv)], 0.055, col)
        x = 0.47
    w = 0.96 - x
    c.rect(x, 0.64, x + w * 0.72, 0.84, col)
    for k in range(4):
        c.rect(x + w * 0.2 * k, 0.40, x + w * (0.2 * k + 0.14), 0.54, col)
    c.rect(x, 0.17, x + w, 0.27, col)
    wear_alpha(c, 9, seed, 0.72, 0.6)
    return c.image(name)


def decal_xz(img, x0, z0, w, h, side=-1):
    """картинка на грань, смотрящую в side·Y; x0, z0 — левый нижний угол, если смотреть на грань"""
    from lib import items_s2 as IT
    au = (1, 0, 0) if side < 0 else (-1, 0, 0)
    return lambda nt, p, n, c: IT.decal(nt, c, img, p, (x0, 0, z0), au, (0, 0, 1), w, h, normal_axis=(1, side), facing=0.3)


def decal_yz(img, y0, z0, w, h, side=1):
    from lib import items_s2 as IT
    au = (0, 1, 0) if side > 0 else (0, -1, 0)
    return lambda nt, p, n, c: IT.decal(nt, c, img, p, (0, y0, z0), au, (0, 0, 1), w, h, normal_axis=(0, side), facing=0.3)


# ---------- мелкие формы ----------
def cases(pts, r=0.026, h=0.1, tip=None, seg=16):
    """патроны/гильзы россыпью: pts = [(центр низа, направление)]; тело 16 граней без донца; tip — высота пули
    (материал 1), без tip — гильза с дульцем (донышко утоплено, материал 1)"""
    from lib import items_s2 as IT
    out = []
    for c, d in pts:
        if tip:
            prof = [(r * 1.12, 0.0), (r, h * 0.1), (r, h), (r * 0.72, h + tip * 0.55), (0.0, h + tip)]
            b = K.HQ['raw_lathe'](prof, seg, 'Z', [0, 0, 1, 1], None, True, False)
        else:
            prof = [(r, 0.0), (r, h), (r * 0.72, h), (0.0, h * 0.75)]
            b = K.HQ['raw_lathe'](prof, seg, 'Z', [0, 0, 1], None, False, False)
        q = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()
        b.transform(q)
        geo.move(b, Vector(c))
        out.append(b)
    return K.merge(*out)


def spring(c, r, h, turns=3, seg=32):
    """пружина опоры: гофр вращения 32 (витки — ступенями профиля), ось Z"""
    prof = []
    for i in range(turns * 2 + 1):
        prof.append((r if i % 2 == 0 else r * 0.72, h * i / (turns * 2)))
    b = K.HQ['raw_lathe'](prof, seg, 'Z', None, None, False, False)
    geo.move(b, Vector(c))
    return b


def rects_mask(rects, a='x', b='z', soft=0.003):
    """1 внутри любого из прямоугольников (a0, a1, b0, b1)"""
    def m(nt, p):
        s = dict(zip('xyz', sepxyz(nt, p)))
        out = None
        for a0, a1, b0, b1 in rects:
            k = fm(nt, 'MULTIPLY',
                   fm(nt, 'MULTIPLY', maprange(nt, s[a], a0 - soft, a0 + soft, 0.0, 1.0), maprange(nt, s[a], a1 - soft, a1 + soft, 1.0, 0.0)),
                   fm(nt, 'MULTIPLY', maprange(nt, s[b], b0 - soft, b0 + soft, 0.0, 1.0), maprange(nt, s[b], b1 - soft, b1 + soft, 1.0, 0.0)))
            out = k if out is None else fm(nt, 'MAXIMUM', out, k)
        return out
    return m


INK = dict(lo=0.03, hi=3.0)        # spec: свои рисунки поверх фактуры — без зажима «темнее/светлее»


# ---------- броневой лист с круглыми вырезами облегчения (ур. 4) ----------
def holed_plate(u0, u1, v0, v1, holes, plane, side, axis, t=0.04, cham=0.012, seg=64, rc=0.05):
    """лист толщиной t со скошенными углами rc и круглыми отверстиями holes [(u, v, r)]: лицо на plane, наружу side;
    axis 'X' — лист вдоль X (лицо ±Y), 'Y' — вдоль Y (лицо ±X); v — высота Z. Изнанки нет, у отверстий — стенка (светлую кромку даёт запекание)"""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new()
    elay, clay = geo.layers(bm)

    def P3(u, v, d):
        return Vector((u, plane - side * d, v)) if axis == 'X' else Vector((plane - side * d, u, v))
    out = [(u0 + rc, v0), (u1 - rc, v0), (u1, v0 + rc), (u1, v1 - rc), (u1 - rc, v1), (u0 + rc, v1), (u0, v1 - rc), (u0, v0 + rc)]
    cx, cy = (u0 + u1) / 2, (v0 + v1) / 2

    def shr(p, k):
        return (p[0] + (k if p[0] < cx else -k), p[1] + (k if p[1] < cy else -k))
    loops = [[shr(p, cham) for p in out]]
    for hu, hv, r in holes:
        loops.append([(hu + r * math.cos(-2 * math.pi * i / seg), hv + r * math.sin(-2 * math.pi * i / seg)) for i in range(seg)])
    flat = [p for lp in loops for p in lp]
    tri = tessellate_polygon([[Vector((a, b, 0)) for a, b in lp] for lp in loops])
    V0 = [bm.verts.new(P3(a, b, 0.0)) for a, b in flat]
    for f in tri:
        try:
            bm.faces.new([V0[i] for i in f])
        except ValueError:
            pass

    def strip(a, b, edge=0.0):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f[elay] = edge
    n0 = len(out)
    o1 = [bm.verts.new(P3(a, b, cham)) for a, b in out]
    o2 = [bm.verts.new(P3(a, b, t)) for a, b in out]
    strip(V0[:n0], o1, 1.0)
    strip(o1, o2)
    k = n0
    for hu, hv, r in holes:
        ring = [(hu + r * math.cos(-2 * math.pi * i / seg), hv + r * math.sin(-2 * math.pi * i / seg)) for i in range(seg)]
        a2 = [bm.verts.new(P3(a, b, t)) for a, b in ring]
        strip(V0[k:k + seg], a2)
        k += seg
    # нормали: лицо наружу, скосы — по ближайшей лицевой
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    big = max(bm.faces, key=lambda f: f.calc_area())
    want = big.normal.y * side if axis == 'X' else big.normal.x * side
    if want < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def heat_halo(holes, a='x', b='z', col='#4E4A78', col2='#4A6684', amt=0.6, w=0.05):
    """отлив титана у вырезов: сине-фиолетовый ореол (цвета нагрева) шириной w вокруг каждого отверстия"""
    def ex(nt, p, n, c):
        s = dict(zip('xyz', sepxyz(nt, p)))
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 5.0, 1.0, (2.0, 7.0, 1.0)), 0.5), w * 0.7)
        m1, m2 = None, None
        for hu, hv, r in holes:
            d = fm(nt, 'SUBTRACT', vm(nt, 'LENGTH', combxyz(nt, fm(nt, 'SUBTRACT', s[a], hu), fm(nt, 'SUBTRACT', s[b], hv), 0.0)), r)
            d = fm(nt, 'ADD', d, wob)
            k1 = maprange(nt, d, w * 0.25, w, 1.0, 0.0)
            k2 = maprange(nt, d, 0.0, w * 0.45, 1.0, 0.0)
            m1 = k1 if m1 is None else fm(nt, 'MAXIMUM', m1, k1)
            m2 = k2 if m2 is None else fm(nt, 'MAXIMUM', m2, k2)
        c = mixc(nt, fm(nt, 'MULTIPLY', m1, amt), c, hx(col))
        return mixc(nt, fm(nt, 'MULTIPLY', m2, amt * 0.8), c, hx(col2))
    return ex


def anodize(scale=0.8, col='#4F4C78', thr=(0.45, 0.7), amt=0.42, seed=0.0):
    """крупные мягкие переливы титана в сине-фиолетовый"""
    def ex(nt, p, n, c):
        k = maprange(nt, noise(nt, p, scale, 1.0, (seed, 3.0, seed * 2)), thr[0], thr[1], 0.0, amt)
        return mixc(nt, k, c, hx(col))
    return ex


def track(c, r0, r1, z0, z1, turns, a0=0.0, ppt=64, t=0.014):
    """спиральная дорожка вибробункера: полка от радиуса r0 (внутренний край) до r1 (стенка чаши), верх и кромка"""
    bm = bmesh.new()
    geo.layers(bm)
    n = int(ppt * turns)
    prev = None
    for i in range(n + 1):
        a = a0 + 2 * math.pi * turns * i / n
        z = z0 + (z1 - z0) * i / n
        ca, sa = math.cos(a), math.sin(a)
        cur = [bm.verts.new((c[0] + r * ca, c[1] + r * sa, zz)) for r, zz in ((r1, z), (r0, z), (r0, z - t * 2))]
        if prev:
            for k in (0, 1):
                f = bm.faces.new((prev[k], cur[k], cur[k + 1], prev[k + 1]))
        prev = cur
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def texco_obj(nt):
    """координаты в осях модели (для своих связей вне worn)"""
    from lib import toon
    from lib.nodes import texco
    return texco(nt, toon.SPACE).outputs['Object']


def fan_grille(nt, p, c, at, R, rings=6, col='#14161A'):
    """решётка вентилятора на задней стенке: чёрный круг с кольцами и крестовиной (рисунком)"""
    x, y, z = sepxyz(nt, p)
    a, b = fm(nt, 'SUBTRACT', x, at[0]), fm(nt, 'SUBTRACT', z, at[1])
    r = vm(nt, 'LENGTH', combxyz(nt, a, b, 0.0))
    ins = maprange(nt, r, R - 0.004, R + 0.004, 1.0, 0.0)
    s = fm(nt, 'FRACT', fm(nt, 'DIVIDE', r, R / rings))
    wire = maprange(nt, s, 0.72, 0.78, 0.0, 1.0)
    cr = fm(nt, 'MAXIMUM', maprange(nt, fm(nt, 'ABSOLUTE', a), 0.012, 0.016, 1.0, 0.0), maprange(nt, fm(nt, 'ABSOLUTE', b), 0.012, 0.016, 1.0, 0.0))
    wire = fm(nt, 'MAXIMUM', wire, cr)
    g = mixc(nt, wire, hx(col), hx('#7A7F88'))
    return mixc(nt, ins, c, g)


def subnode(B, nd, loc, parent, rot=(0, 0, 0)):
    """вложенный узел: loc — в осях модели. Building.node ставит точку поворота в осях РОДИТЕЛЯ (geo.empty), поэтому
    при абсолютных координатах шарнир вложенного узла уезжал (штурвал крутился бы вокруг точки вне двери)"""
    import bpy
    bpy.context.view_layer.update()
    pl = B.it.nodes[parent].matrix_world.translation
    return B.it.node(nd, tuple(Vector(loc) - pl), tuple(rot), parent)


# ---------- жёлоб по прямой ----------
def frame_to(p0, p1):
    """кадр: начало p0, +X — к p1, +Z — вверх от дна жёлоба; → (матрица, длина)"""
    p0, p1 = Vector(p0), Vector(p1)
    x = (p1 - p0).normalized()
    y = Vector((0, 0, 1)).cross(x).normalized()
    z = x.cross(y)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = p0
    return M, (p1 - p0).length


def channel(p0, p1, w=0.15, h=0.07, t=0.014, ties=()):
    """жёлоб-швеллер от p0 к p1: дно, два борта, поперечины снизу (доли длины)"""
    M, L = frame_to(p0, p1)
    b = K.merge(K.box((L, w, t), (L / 2, 0, -t / 2)), *[K.box((L, t, h + t), (L / 2, s * (w / 2 + t / 2), h / 2 - t / 2)) for s in (-1, 1)],
                *[K.box((0.03, w + 0.04, 0.03), (L * k, 0, -t - 0.013)) for k in ties])
    b.transform(M)
    return b


# ---------- рисунки вращения ----------
def swirl(c, z_min, amt=0.1, n=26):
    """проточка диска резцом: тонкие кольца (±amt) на верхней плоскости выше z_min"""
    def ex(nt, p, n_, c_):
        x, y, z = sepxyz(nt, p)
        r = vm(nt, 'LENGTH', combxyz(nt, fm(nt, 'SUBTRACT', x, c[0]), fm(nt, 'SUBTRACT', y, c[1]), 0.0))
        k = noise(nt, combxyz(nt, fm(nt, 'MULTIPLY', r, 60.0), 0.0, 0.0), 1.0, 2.0)
        k = maprange(nt, k, 0.3, 0.7, 1.0 - amt, 1.0 + amt * 0.6)
        return mixc(nt, maprange(nt, z, z_min - 0.01, z_min, 0.0, 1.0), c_, mixc(nt, 1.0, c_, combxyz(nt, k, k, k), 'MULTIPLY'))
    return ex


def rim_light(c, r0, r1, col='#A9B0B8', amt=0.7):
    """обод маховика протёрт ремнём до светлой стали (кольцо r0…r1 на торце, ось X)"""
    def ex(nt, p, n_, c_):
        x, y, z = sepxyz(nt, p)
        r = vm(nt, 'LENGTH', combxyz(nt, fm(nt, 'SUBTRACT', y, c[1]), fm(nt, 'SUBTRACT', z, c[2]), 0.0))
        return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, r, r1 - 0.02, r1 - 0.012, 0.0, 1.0), amt), c_, hx(col))
    return ex


def winding_round(c, n, col='#5A2E16', amt=0.75, slant=2.2):
    """лобовые части обмотки статора (ось X): n пучков по кругу с наклоном, тёмные щели между пучками, тонкие жилы"""
    def ex(nt, p, n_, c_):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'ARCTAN2', fm(nt, 'SUBTRACT', z, c[2]), fm(nt, 'SUBTRACT', y, c[1]))
        dx = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, c[0]))
        u = fm(nt, 'ADD', fm(nt, 'MULTIPLY', a, n / (2 * math.pi)), fm(nt, 'MULTIPLY', dx, slant * n / (2 * math.pi)))
        s = fm(nt, 'FRACT', fm(nt, 'ADD', u, 100.0))
        gap = fm(nt, 'MAXIMUM', maprange(nt, s, 0.0, 0.16, 1.0, 0.0), maprange(nt, s, 0.92, 1.0, 0.0, 1.0))
        c_ = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', s, 0.5)), 0.0, 0.3, 0.3, 0.0), 1.0), c_, hx('#F0A468'))
        return mixc(nt, fm(nt, 'MULTIPLY', gap, amt), c_, hx(col))
    return ex


def brushed(axis='x', amt=0.14, k=0.03, scale=26.0):
    """шлифовка металла: тонкие длинные штрихи вдоль оси (±amt)"""
    st = {'x': (k, 1.0, 1.0), 'y': (1.0, k, 1.0), 'z': (1.0, 1.0, k)}[axis]

    def ex(nt, p, n, c):
        v = maprange(nt, noise(nt, p, scale, 2.0, (4.0, 1.0, 2.0), stretch=st), 0.3, 0.7, 1.0 - amt, 1.0 + amt)
        return mixc(nt, 1.0, c, combxyz(nt, v, v, v), 'MULTIPLY')
    return ex


def patches(amt=0.07, scale=1.1):
    """крупный мягкий холодный перелив листового дюраля: светлее — теплее, темнее — голубее"""
    def ex(nt, p, n, c):
        k = maprange(nt, noise(nt, p, scale, 1.0, (7.0, 2.0, 5.0)), 0.3, 0.7, 0.0, 1.0)
        m = mixc(nt, k, (1.0 - amt * 1.3, 1.0 - amt, 1.0 - amt * 0.5, 1.0), (1.0 + amt, 1.0 + amt, 1.0 + amt * 0.9, 1.0))
        return mixc(nt, 1.0, c, m, 'MULTIPLY')
    return ex


# ---------- невидимые грани: стыки и утопленное ----------
def autocull(B, touch=0.006, step=0.07, skip=(), verbose=True):
    """пометить 'cull' грани, целиком закрытые соседними деталями: упёртые в чужую грань (ближе touch) или утопленные в
    чужое замкнутое тело. Проверка — по сетке точек грани (шаг step); закрывать может только деталь того же узла (base и
    Details — вместе), подвижное не прячет неподвижное. skip — детали, которых проверка не касается"""
    import bpy
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    grp = lambda o: 'base' if o['node'] in ('base', 'Details') else o['node']
    P = []
    for o in B.it.parts:
        me = o.data
        co = [v.co.copy() for v in me.vertices]
        ed = {}
        for p in me.polygons:
            for k in p.edge_keys:
                ed[k] = ed.get(k, 0) + 1
        closed = all(n == 2 for n in ed.values())
        lo = Vector([min(c[i] for c in co) - 0.01 for i in range(3)])
        hi = Vector([max(c[i] for c in co) + 0.01 for i in range(3)])
        P.append((o, BVHTree.FromPolygons(co, [tuple(p.vertices) for p in me.polygons]), lo, hi, closed, grp(o)))
    total, area = 0, 0.0
    for o in B.it.parts:
        nm = o.name.split('.', 1)[-1]
        if nm in skip:
            continue
        me = o.data
        at = me.attributes.get('cull') or me.attributes.new('cull', 'INT', 'FACE')
        cnt = 0
        me.calc_loop_triangles()
        tris = {}
        for t in me.loop_triangles:
            tris.setdefault(t.polygon_index, []).append([me.vertices[i].co for i in t.vertices])
        others = [q for q in P if q[5] == grp(o)]
        for p in me.polygons:
            if at.data[p.index].value or p.area < 1e-7:
                continue
            n = p.normal
            pts = []
            for a, b, c in tris.get(p.index, ()):
                k = max(2, min(14, int(max((b - a).length, (c - a).length, (c - b).length) / step) + 2))
                g = (a + b + c) / 3
                for i in range(k + 1):
                    for j in range(k + 1 - i):
                        q = a + (b - a) * (i / k) + (c - a) * (j / k)
                        pts.append(q + (g - q) * 0.04)
            ok = True
            for q in pts:
                s = q + n * 0.0006
                cov = False
                for ob, tree, lo, hi, closed, _ in others:
                    if not all(lo[i] <= s[i] <= hi[i] for i in range(3)):
                        continue
                    h = tree.ray_cast(s, n, 30.0)
                    if h[0] is None:
                        continue
                    if h[1].dot(n) < -0.5 and h[3] < touch:
                        cov = True
                    elif closed and ob is not o and h[1].dot(n) > 0.001:
                        h2 = tree.ray_cast(s, Vector((0.31, 0.22, 0.92)), 30.0)      # второй луч: точка правда внутри
                        cov = h2[0] is not None and h2[1].dot(Vector((0.31, 0.22, 0.92))) > 0
                    if cov:
                        break
                if not cov:
                    ok = False
                    break
            if ok and pts:
                at.data[p.index].value = 1
                cnt += 1
                area += p.area
        total += cnt
        if cnt and verbose:
            print('AUTOCULL %-34s %4d из %d' % (nm, cnt, len(me.polygons)))
    print('AUTOCULL TOTAL граней %d, площадь %.2f м2' % (total, area))


def fins(c, n=24, axis='x', col='#1E2226', amt=0.6):
    """рёбра охлаждения корпуса мотора (вдоль оси): тёмные щели и светлые гребни по углу вокруг оси"""
    i = 'xyz'.index(axis)
    o = [k for k in range(3) if k != i]

    def ex(nt, p, n_, c_):
        s_ = sepxyz(nt, p)
        a = fm(nt, 'ARCTAN2', fm(nt, 'SUBTRACT', s_[o[1]], c[o[1]]), fm(nt, 'SUBTRACT', s_[o[0]], c[o[0]]))
        f = fm(nt, 'FRACT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', a, n / (2 * math.pi)), 50.0))
        g = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', f, 0.5)), 0.3, 0.45, 0.0, 1.0)
        h = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', f, 0.5)), 0.0, 0.12, 1.0, 0.0)
        c_ = mixc(nt, fm(nt, 'MULTIPLY', h, 0.35), c_, hx('#7C8792'))
        return mixc(nt, fm(nt, 'MULTIPLY', g, amt), c_, hx(col))
    return ex


def brass_lumps():
    """латунная насыпь: спокойная поверхность, неровности пятнами и блик (без колец-донец)"""
    def ex(nt, p, n, c):
        k = maprange(nt, noise(nt, p, 9.0, 2.0, (3.0, 1.0, 5.0)), 0.35, 0.65, 0.78, 1.12)
        c = mixc(nt, 1.0, c, combxyz(nt, k, k, k), 'MULTIPLY')
        d = maprange(nt, noise(nt, p, 22.0, 1.0, (8.0, 2.0, 1.0)), 0.58, 0.68, 0.0, 0.35)
        return mixc(nt, d, c, hx('#6A4E1E'))
    return ex


# ---------- загрузка у земли (прессы ур. 3–4, 2026-12-07): ковш-скип, договор как у печей ----------
def press_skip(B, m, bucket_mat, H_low, H_high, motor_mat, W=0.42, Lb=0.36, Hb=0.32, Hf=0.17, drop=0.58, **kw):
    """скип из ../smelter_2/skip_kit.py (узлы skip, skip_bucket; пустышки skip_low, skip_high, load), бадья опрокидывается
    на восток (+X). Отличия: ручку лебёдки заменяет электромотор с восточной стороны барабана (не выходит за площадку),
    бадья — своего материала; оголовок (поперечина, щёки, шкив) и канат перенесены ПОД направляющие — над ними по всему
    ходу ничего нет, и бадья с люлькой ни во что не входят (нужен top_ext ≥ 0,45: каретка не доходит до шкива)."""
    import sys, os, bpy
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'smelter_2')
    if p not in sys.path:
        sys.path.append(p)
    sys.modules.pop('skip_kit', None)
    import skip_kit as SK
    sk = SK.build(B, m, H_low, H_high, (1, 0), rho=0.09, W=W, Lb=Lb, Hb=Hb, Hf=Hf, drop=drop, stripe=False, **kw)
    for o in list(B.it.parts):
        nm = o.name.split('.', 1)[-1]
        if nm in ('skip_crank', 'skip_head', 'skip_sheave', 'skip_cable'):
            B.it.parts.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        elif nm == 'skip_bucket':
            o.data.materials[0] = bucket_mat
        if nm in ('skip_bucket', 'skip_cradle', 'skip_carriage', 'skip_rails'):
            o['keep_bottom'] = 1
    D = Vector((sk['xc'], sk['Pf'].y - kw.get('winch_dy', 0.2), 0.16))
    mot = K.merge(K.HQ['raw_tube']([(D.x + 0.25, D.y, D.z + 0.02), (D.x + 0.43, D.y, D.z + 0.02)], 0.09, 32),
                  K.box((0.17, 0.14, 0.09), (D.x + 0.34, D.y, 0.045)))
    B.add('skip_motor', mot, motor_mat)
    # оголовок под рельсами
    xc, Pf, Pt, u = sk['xc'], sk['Pf'], sk['Pt'], sk['u']
    nrm = Vector((0, -u.z, u.y))
    C = Pt - nrm * 0.1 - u * 0.02                                   # ось шкива
    cross = Pt - nrm * 0.07
    head = K.merge(K.beam((xc - 0.15, cross.y, cross.z), (xc + 0.15, cross.y, cross.z), 0.06, 0.07),
                   *[K.beam(tuple(C - u * 0.07 + Vector((s * 0.045, 0, 0))), tuple(C + u * 0.07 + Vector((s * 0.045, 0, 0))), 0.025, 0.09) for s in (-1, 1)])
    B.add('skip_head', head, m['steel_d'], keep_bottom=1)
    sheave = K.merge(K.HQ['raw_lathe']([(0.0, -0.022), (0.09, -0.022), (0.09, 0.022), (0.0, 0.022)], 48),
                     K.HQ['raw_lathe']([(0.0, -0.058), (0.022, -0.058), (0.022, 0.058), (0.0, 0.058)], 16))
    sheave.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(sheave, C)
    B.add('skip_sheave', sheave, m['steel_l'], keep_bottom=1)
    top = C + nrm * 0.095
    cable = K.HQ['raw_tube']([Vector((xc, D.y, D.z + 0.105)), Vector((xc, Pf.y + 0.02, Pf.z + 0.03)), Vector((xc, top.y, top.z))], 0.014, 8, cap=False)
    B.add('skip_cable', cable, m['rubber'])
    return sk
