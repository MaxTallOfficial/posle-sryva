# Скип-подъёмник для печей (smelter_2, smelter_3): бадья у земли, лебёдка поднимает её по направляющим к люку.
# Решение пользователя 2026-12-07, вариант (б) из «Промпт — продолжение моделей.md»: герой кладёт сырьё в бадью у `use`.
#
# Узлы (договор с игрой):
#   skip         — каретка с люлькой и бадьёй; точка поворота = skip_low (положение «внизу»); игра переносит узел
#                  по прямой от skip_low к skip_high (направляющие модели лежат на этой прямой);
#   skip_bucket  — бадья на шарнире у передней кромки (ребёнок skip, точка поворота та же, что у skip; ось шарнира
#                  горизонтальна, перпендикулярна направлению опрокидывания); опрокидывается к печи на 0…105°.
# Пустышки: skip_low, skip_high (положение шарнира бадьи внизу и вверху), load (центр зева бадьи внизу — сюда герой
# высыпает сырьё). Остальное (направляющие, лебёдка, канат, оголовок) — в base.
#
# Все числа в осях постройки (м). Направляющие идут вдоль +Y и поднимаются; бадья опрокидывается в сторону tdir
# (горизонтальный единичный вектор: (-1,0) — на запад, (0,1) — на север).
import math, bmesh
from mathutils import Vector, Matrix
from lib import build_kit as K, kit_p2 as K2, geo, items_s2 as IT


def _bevel(bm, r, seg=2):
    elay, clay = geo.layers(bm)
    res = bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=seg, affect='EDGES',
                          profile=0.5, clamp_overlap=True)
    for f in res['faces']:
        f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def subnode(B, nd, loc, parent, rot=(0, 0, 0)):
    """вложенный узел: loc — в осях модели (Building.node ставит точку поворота в осях РОДИТЕЛЯ)"""
    import bpy
    bpy.context.view_layer.update()
    pl = B.it.nodes[parent].matrix_world.translation
    return B.it.node(nd, tuple(Vector(loc) - pl), tuple(rot), parent)


def prism_az(poly, b0, b1, r=0.008, seg=1):
    """многоугольник в плоскости (a, z), выдавлен вдоль b от b0 до b1 (оси локальные: a — к печи, b — вбок, z — вверх)"""
    bm = bmesh.new()
    geo.layers(bm)
    v0 = [bm.verts.new((a, b0, z)) for a, z in poly]
    v1 = [bm.verts.new((a, b1, z)) for a, z in poly]
    n = len(poly)
    bm.faces.new(v0[::-1])
    bm.faces.new(v1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _bevel(bm, r, seg) if r else bm


def build(B, m, H_low, H_high, tdir, rho=0.15, W=0.46, Lb=0.46, Hb=0.36, Hf=0.2, drop=0.4,
          foot_ext=0.2, top_ext=0.3, supports=(), ties=(), brace_to=None, stripe=True, winch_dy=0.2):
    H0, H1 = Vector(H_low), Vector(H_high)
    t = Vector((tdir[0], tdir[1], 0.0)).normalized()
    ang = math.degrees(math.atan2(t.y, t.x))
    Rz = Matrix.Rotation(math.radians(ang), 4, 'Z')

    def loc(H):          # локальные (a, b, z) бадьи → оси постройки
        return Matrix.Translation(H) @ Rz

    def Q(H):            # точка на оси направляющих под центром люльки
        c = H - t * (W / 2)
        return Vector((c.x, c.y, H.z - drop))
    Q0, Q1 = Q(H0), Q(H1)
    assert abs(Q0.x - Q1.x) < 1e-6 and Q1.y > Q0.y, 'направляющие должны идти вдоль +Y строго по прямой'
    xc = Q0.x
    u = (Q1 - Q0).normalized()
    th = math.atan2(u.z, u.y)
    nrm = Vector((0, -u.z, u.y))                 # нормаль к полотну направляющих (вверх-наружу)
    Pf = Q0 - u * foot_ext
    Pt = Q1 + u * top_ext
    assert Pf.z >= 0.04, 'пятка направляющих под землёй: %.3f' % Pf.z

    def at(s):           # точка оси направляющих по доле s пути каретки (0 — внизу, 1 — вверху)
        return Q0 + (Q1 - Q0) * s
    steel, iron, hy, hk, rub = m['steel_d'], m['iron_c'], m['hz_y'], m['hz_k'], m['rubber']

    # ---------- направляющие, шпалы, опоры, оголовок, лебёдка, канат (base) ----------
    rails = [K.beam(tuple(Pf + Vector((sx * rho, 0, 0))), tuple(Pt + Vector((sx * rho, 0, 0))), 0.07, 0.06, r=0.008)
             for sx in (-1, 1)]
    B.add('skip_rails', K.merge(*rails), iron)
    frame = [K.box((2 * rho + 0.26, 0.18, 0.05), (xc, Pf.y + 0.02, 0.025))]          # пятка на земле
    for s in ties:
        p = at(s) - nrm * 0.05
        frame.append(K.beam((xc - rho - 0.05, p.y, p.z), (xc + rho + 0.05, p.y, p.z), 0.045, 0.05))
    for s, zb in supports:
        p = at(s)
        top_z = p.z - 0.04
        ln = top_z - zb
        if ln > 0.05:
            for sx in (-1, 1):
                frame.append(K.box((0.065, 0.065, ln), (xc + sx * rho, p.y, zb + ln / 2)))
            if zb < 0.01:
                frame.append(K.box((2 * rho + 0.2, 0.14, 0.04), (xc, p.y, zb + 0.02)))
    if brace_to is not None:                       # раскос оголовка к соседней постройке
        for sx in (-1, 1):
            frame.append(K.beam((xc + sx * rho, Pt.y, Pt.z + 0.02), (brace_to[0] if brace_to[0] is not None else xc + sx * rho, brace_to[1], brace_to[2]), 0.05, 0.05))
    B.add('skip_frame', K.merge(*frame), steel)
    # оголовок: поперечина, стойки, блок
    top_cross = K.beam((xc - rho - 0.06, Pt.y, Pt.z), (xc + rho + 0.06, Pt.y, Pt.z), 0.06, 0.1)
    sh_c = Vector((xc, Pt.y, Pt.z + 0.16))
    cheeks = [K.box((0.03, 0.14, 0.26), (xc + sx * 0.06, Pt.y, Pt.z + 0.1)) for sx in (-1, 1)]
    B.add('skip_head', K.merge(top_cross, *cheeks), steel)
    sheave = K.merge(K.HQ['raw_lathe']([(0.0, -0.022), (0.1, -0.022), (0.1, 0.022), (0.0, 0.022)], 48),
                     K.HQ['raw_lathe']([(0.0, -0.05), (0.025, -0.05), (0.025, 0.05), (0.0, 0.05)], 16))
    sheave.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(sheave, sh_c)
    B.add('skip_sheave', sheave, m['steel_l'])
    # лебёдка у пятки
    D = Vector((xc, Pf.y - winch_dy, 0.16))
    wn = [K.box((0.5, 0.3, 0.1), (xc, D.y, 0.05))]
    wn += [K.box((0.04, 0.3, 0.26), (xc + sx * 0.23, D.y, 0.15)) for sx in (-1, 1)]
    B.add('skip_winch', K.merge(*wn), steel)
    drum = K.merge(K.HQ['raw_lathe']([(0.0, -0.2), (0.1, -0.2), (0.1, 0.2), (0.0, 0.2)], 48),
                   K.HQ['raw_lathe']([(0.0, -0.215), (0.15, -0.215), (0.15, -0.185), (0.0, -0.185)], 48),
                   K.HQ['raw_lathe']([(0.0, 0.185), (0.15, 0.185), (0.15, 0.215), (0.0, 0.215)], 48))
    drum.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(drum, D)
    B.add('skip_drum', drum, m['steel_l'])
    cable = K.HQ['raw_tube']([Vector((xc, D.y, D.z + 0.105)), Vector((xc, Pf.y + 0.02, Pf.z + 0.03)),
                               Vector((xc, Pt.y, Pt.z + 0.05))], 0.016, 8, cap=False)
    B.add('skip_cable', cable, m['rubber'])
    crank = K.merge(K.HQ['raw_tube']([(xc - 0.25, D.y, D.z), (xc - 0.36, D.y, D.z)], 0.018, 16),
                    K.box((0.03, 0.03, 0.2), (xc - 0.36, D.y, D.z + 0.08)),
                    K.HQ['raw_tube']([(xc - 0.36, D.y, D.z + 0.18), (xc - 0.46, D.y, D.z + 0.18)], 0.02, 16))
    B.add('skip_crank', crank, steel, 'Details')

    # ---------- каретка и люлька (узел skip, пока в положении «внизу») ----------
    B.node('skip', tuple(H0))
    B.node('skip_bucket', (0, 0, 0), parent='skip')                # точка поворота — та же, что у skip: смещение нулевое
    Cp = Q0 + nrm * 0.055
    plate = K.beam(tuple(Cp - u * 0.3), tuple(Cp + u * 0.3), 2 * rho + 0.09, 0.05)
    shoes = [K.beam(tuple(Q0 - u * 0.24 + Vector((sx * (rho + 0.055), 0, 0)) + nrm * 0.0),
                    tuple(Q0 + u * 0.24 + Vector((sx * (rho + 0.055), 0, 0)) + nrm * 0.0), 0.03, 0.12) for sx in (-1, 1)]
    # люлька: плита под бадьёй + проушины шарнира; локальные оси
    M0 = loc(H0)
    cradle = [K.box((W + 0.08, Lb + 0.12, 0.05), (-W / 2 + 0.0, 0, -0.025))]
    ears = [K.box((0.1, 0.04, 0.14), (-0.01, sb * (Lb / 2 + 0.06), 0.03)) for sb in (-1, 1)]
    cradle = [IT.xf(b, M0) for b in cradle + ears]
    pin = K.HQ['raw_tube']([Vector((0.0, -Lb / 2 - 0.1, 0.035)), Vector((0.0, Lb / 2 + 0.1, 0.035))], 0.028, 32)
    pin = IT.xf(pin, M0)
    # стойка и раскосы от каретки к люльке
    Uc = (M0 @ Vector((-W / 2, 0, -0.05)))
    E1 = (M0 @ Vector((-0.07, 0, -0.05)))
    E2 = (M0 @ Vector((-W + 0.07, 0, -0.05)))
    stay = [K.beam(tuple(Cp), tuple(Uc), 0.07, 0.07)]
    for E in (E1, E2):
        stay.append(K.beam(tuple(Cp + u * (0.12 if E is E1 else -0.12)), tuple(E), 0.045, 0.045))
    B.add('skip_carriage', K.merge(plate, *shoes, *stay), steel, 'skip')
    B.add('skip_cradle', K.merge(*cradle, pin), iron, 'skip')
    # ---------- бадья (узел skip_bucket): открытый ящик со скошенными боками, передняя кромка ниже ----------
    tw = 0.045
    floor = K.box((W, Lb, tw), (-W / 2, 0, tw / 2))
    back = K.box((tw, Lb, Hb), (-W + tw / 2, 0, Hb / 2), r=0.01)
    front = K.box((tw, Lb, Hf), (-tw / 2, 0, Hf / 2))
    poly = [(0.0, 0.0), (-W, 0.0), (-W, Hb), (-0.45 * W, Hb), (0.0, Hf)]
    sides = [prism_az(poly, sb * (Lb / 2 - tw), sb * Lb / 2) if sb > 0 else prism_az(poly, -Lb / 2, -Lb / 2 + tw) for sb in (1, -1)]
    lip = K.box((0.07, Lb + 0.02, 0.05), (0.0, 0, Hf + 0.005), r=0.01)
    body = [IT.xf(b, M0) for b in (floor, back, front, lip, *sides)]
    B.add('skip_bucket', K.merge(*body), steel, 'skip_bucket')
    # жёлто-чёрная полоса ГО по задней стенке снаружи (акцент)
    if stripe:
        py, pk = K2.hazard_band((-W - 0.006, -Lb / 2 + 0.03, Hb - 0.1), (-W - 0.006, Lb / 2 - 0.03, Hb - 0.1), 0.09, 0.012, 8, up=(1, 0, 0))
        B.add('skip_stripe_y', IT.xf(py, M0), hy, 'skip_bucket')
        B.add('skip_stripe_k', IT.xf(pk, M0), hk, 'skip_bucket')
    # пустышки
    B.empty('skip_low', tuple(H0))
    B.empty('skip_high', tuple(H1))
    mouth = H0 + t * (-W / 2) + Vector((0, 0, Hb))
    B.empty('load', tuple(mouth))
    return dict(u=u, theta=math.degrees(th), Q0=Q0, Q1=Q1, Pf=Pf, Pt=Pt, t=t, xc=xc, M0=M0, mouth=mouth)
