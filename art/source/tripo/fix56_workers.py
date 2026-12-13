"""Семьи работников из приёмки 56: повар (ур. 2–3), носильщик, дровосек, рыбак. Параметры — в worker_*_fix.py.

L = −X, R = +X (как в worker_cook_1_fix.py), перёд = −Y. Части вырезаются плоскостями, дыры закрываются заплатами
цвета соседней поверхности."""
import bpy, math
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_point_line
from fix56_kit import *
from split_kit import flood, on_plane
from worker_kit import strays, new_wheel, slot_box


def cook(ident, shoulder, elbow, wrist_from_elbow, neck_z, wheel_top, slot, seed, hand_x):
    """как worker_cook_1: рука Arm_1 → Arm_2 → Hand, голова, 4 ролика заново, модель отражена по X"""
    root, body, bm, mat = start(ident)
    NS = V(-1, -1, 0).normalized(); PS = V(*shoulder) + NS * 0.03
    cut(bm, PS, NS, lambda c: (c - PS).length < 0.15)
    pl = on_plane(PS, NS)
    ids = flood(bm, seed, lambda e: pl(e) and (e.verts[0].co - PS).length < 0.15)
    print('ARM faces', len(ids), 'of', len(bm.faces)); assert len(ids) < 2500, 'рука не отделилась'
    arm = take(bm, lambda c, f: f.index in ids)
    PE = V(*elbow); NE = V(1, 0, -0.14).normalized()
    cut(arm, PE, NE, lambda c: (c - PE).length < 0.1)
    DW = V(-0.44, -0.36, 0.82).normalized(); PW = PE + DW * wrist_from_elbow
    cut(arm, PW, DW, lambda c: (c - PW).length < 0.08 and c.x > hand_x)
    hand = take(arm, lambda c, f: (c - PE).dot(NE) < 0 and ((c - PW).dot(DW) > 0 or c.x < hand_x))
    fore = take(arm, lambda c, f: (c - PE).dot(NE) < 0)
    upper = arm
    hl, hh = bounds(hand); BOWL = V((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, hh.z)
    wheels = {}
    for nm, sx, sy in (('Wheel_FL', -1, -1), ('Wheel_RL', -1, 1), ('Wheel_FR', 1, -1), ('Wheel_RR', 1, 1)):
        wheels[nm] = contact_wheel(bm, sx, sy, wheel_top, nm)
    head = bsplit(bm, (-0.6, -0.6, neck_z), (0.6, 0.6, 2.2), 'z', 'HeadPivot')
    P = {'body': bm, 'Hand': hand, 'Arm_2': fore, 'Arm_1': upper, 'HeadPivot': head}
    strays(P); capall(P)
    l, h = bounds(head); HP = V((l.x + h.x) / 2, (l.y + h.y) / 2, neck_z)
    WC = {}
    for nm in list(wheels):
        wheels[nm], WC[nm] = new_wheel(wheels[nm])
    for b in [bm, hand, fore, upper, head] + list(wheels.values()):
        mirror(b, (0, 0, 0), 0)
    mirror_ref()
    set_body(body, bm)
    for nm, W in wheels.items():
        side = {'L': 'R', 'R': 'L'}[nm[-1]]
        node(W, nm[:-1] + side, [mat], root, mx(WC[nm]))
    o1 = node(upper, 'Arm_1', [mat], root, mx(PS))
    o2 = node(fore, 'Arm_2', [mat], o1, mx(PE))
    o3 = node(hand, 'Hand', [mat], o2, mx(PW))
    empty('LadleBowl', o3, mx(BOWL))
    node(head, 'HeadPivot', [mat], root, mx(HP))
    empty('BatterySlot', root, mx(V(*slot)))
    done(ident)


def porter(ident, wheels, head_lo, head_hi, slot, cargo):
    """wheels: {имя: (x_in, y, z, r)}; голова-камера на стойке — выше head_lo.z"""
    root, body, bm, mat = start(ident)
    W = {nm: cyl_wheel(bm, *p, nm) for nm, p in wheels.items()}
    head = bsplit(bm, head_lo, head_hi, 'z', 'HeadPivot')
    capall({'body': bm, 'HeadPivot': head, **{n: w[0] for n, w in W.items()}})
    l, h = bounds(head); HP = V((l.x + h.x) / 2, (l.y + h.y) / 2, head_lo[2])
    set_body(body, bm)
    for nm, (b, C) in W.items():
        node(b, nm, [mat], root, C)
    node(head, 'HeadPivot', [mat], root, HP)
    empty('BatterySlot', root, V(*slot))
    empty('CargoTop', root, V(*cargo))
    done(ident)


def woodcutter(ident, wheels, neck_z, sh_y, el_y, cp_y, cp_z, el_z, back_y, new_slot):
    """рука вперёд: Arm_1 (плечо) → Arm_2 (локоть) → Coupling (муфта), голова, 4 колеса.
    new_slot — построить гнездо батареи на середине задней панели (fix_ru)."""
    root, body, bm, mat = start(ident)
    W = {nm: cyl_wheel(bm, *p, nm) for nm, p in wheels.items()}
    head = bsplit(bm, (-0.3, 0.15, neck_z), (0.3, 0.75, 2.0), 'z', 'HeadPivot')
    arm = bsplit(bm, (-0.14, -1.2, 0.62), (0.14, sh_y, 1.18), 'Y', 'arm')
    cut(arm, (0, el_y, 0), (0, 1, 0), lambda c: abs(c.y - el_y) < 0.1)
    fore = split(arm, lambda c: c.y < el_y, name='fore')
    cp = split(fore, lambda c: c.y < cp_y and c.z < cp_z,
               [((0, 0, cp_z), (0, 0, 1), lambda c: c.y < cp_y + 0.02 and abs(c.z - cp_z) < 0.06)], 'Coupling')
    capall({'body': bm, 'HeadPivot': head, 'Arm_1': arm, 'Arm_2': fore, 'Coupling': cp, **{n: w[0] for n, w in W.items()}})
    hl, hh = bounds(head); cl, ch = bounds(cp)
    CP = V((cl.x + ch.x) / 2, (cl.y + ch.y) / 2, cp_z)
    slot = V(0, back_y, 0.8)
    if new_slot:
        uvl = bm.loops.layers.uv.active
        near = lambda p: min((l for f in bm.faces for l in f.loops), key=lambda l: (l.vert.co - Vector(p)).length)[uvl].uv.copy()
        hit = [v.co.y for v in bm.verts if abs(v.co.x) < 0.12 and 0.7 < v.co.z < 0.95]
        y1 = max(hit)
        rim = near((0.17, y1, 1.0))
        dark = near((0, hh.y - 0.02, (hl.z + hh.z) / 2))
        B = slot_box(bm, (-0.11, y1 - 0.01, 0.70), (0.11, y1 + 0.055, 0.90), 0.022, '+y', rim, dark)
        slot = V(0, y1 + 0.02, 0.8)
    set_body(body, bm)
    if new_slot:
        node(B, 'Details', [mat], root, (0, 0, 0))
    for nm, (b, C) in W.items():
        node(b, nm, [mat], root, C)
    node(head, 'HeadPivot', [mat], root, V((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, neck_z))
    o1 = node(arm, 'Arm_1', [mat], root, V(0, sh_y, el_z))
    o2 = node(fore, 'Arm_2', [mat], o1, V(0, el_y, el_z))
    o3 = node(cp, 'Coupling', [mat], o2, CP)
    empty('ToolMount', o3, V(CP.x, CP.y, cl.z))
    empty('BatterySlot', root, slot)
    done(ident)


def seg_dist(c, a, b):
    """(расстояние до отрезка, доля вдоль него)"""
    p, t = intersect_point_line(c, a, b)
    q = a.lerp(b, min(max(t, 0), 1))
    return (c - q).length, t


def fisher(ident, pivot, tip, reel, reel_r, slot, neck_z, arm, t_cut=0.07):
    """удочка Rod (+ катушка Reel) поворачивается в плече вокруг вертикали, чтобы смотреть строго вперёд-вверх;
    рука с сетью Arm_1 → Arm_2 → Coupling; голова; модель отражена по X (fix_ru).
    arm: (x плеча, y локтя-границы, y начала муфты)"""
    root, body, bm, mat = start(ident)
    P0, P1, R = V(*pivot), V(*tip), V(*reel)
    d = (P1 - P0).normalized()
    cut(bm,P0 + d * t_cut, d, lambda c: seg_dist(c, P0, P1)[0] < 0.14 and abs((c - P0).dot(d) - t_cut) < 0.2)

    def is_reel(c):
        return (c - R).length < reel_r and seg_dist(c, P0, P1)[0] > 0.045 and c.x < P0.x + 0.06
    # после реза у плеча удочка с катушкой — отдельный кусок: берём заливкой от кончика
    CUT = P0 + d * t_cut; pl = on_plane(CUT, d)
    ids = flood(bm, P1, lambda e: pl(e) and (e.verts[0].co - CUT).length < 0.17)
    print('ROD faces', len(ids), 'of', len(bm.faces)); assert len(ids) < 3000, 'удочка не отделилась'
    rod = take(bm, lambda c, f: f.index in ids)
    rl = split(rod, is_reel, name='Reel')
    head = bsplit(bm, (-0.45, -0.1, neck_z), (0.45, 1.0, 2.3), 'z', 'HeadPivot')
    ax, ey, cy = arm
    a1 = bsplit(bm, (ax, -0.2, 0.68), (1.0, 0.75, 1.12), 'x', 'arm')
    cut(a1, (0, ey, 0), (0, 1, 0), lambda c: abs(c.y - ey) < 0.08)
    a2 = split(a1, lambda c: c.y < ey, name='Arm_2')
    cp = split(a2, lambda c: c.y < cy, [((0, cy, 0), (0, 1, 0), lambda c: abs(c.y - cy) < 0.06)], 'Coupling')
    parts = {'body': bm, 'Rod': rod, 'Reel': rl, 'HeadPivot': head, 'Arm_1': a1, 'Arm_2': a2, 'Coupling': cp}
    capall(parts)
    # поворот удочки с катушкой вокруг вертикали через плечо: кончик — прямо вперёд (−Y)
    ang = math.atan2(-(P1.x - P0.x), -(P1.y - P0.y))
    M = Matrix.Translation(P0) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-P0)
    rod.transform(M); rl.transform(M)
    print('ROD turned', round(math.degrees(ang), 1), 'tip', [round(v, 3) for v in M @ P1])
    RC = M @ R; TIP = max((v.co for v in rod.verts), key=lambda p: (p - P0).length).copy()
    hl, hh = bounds(head); cl, ch = bounds(cp); a2l, a2h = bounds(a2)
    for b in parts.values():
        mirror(b, (0, 0, 0), 0)
    mirror_ref()
    set_body(body, bm)
    o = node(rod, 'Rod', [mat], root, mx(P0))
    node(rl, 'Reel', [mat], o, mx(RC))
    empty('RodTip', o, mx(TIP))
    node(head, 'HeadPivot', [mat], root, mx(V((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, neck_z)))
    al, ah = bounds(a1)          # уже отражена
    o1 = node(a1, 'Arm_1', [mat], root, V(al.x if abs(al.x) < abs(ah.x) else ah.x, (al.y + ah.y) / 2, (al.z + ah.z) / 2))
    EL = V((a2l.x + a2h.x) / 2, ey, (a2l.z + a2h.z) / 2)
    CP = V((cl.x + ch.x) / 2, cy, (cl.z + ch.z) / 2)
    o2 = node(a2, 'Arm_2', [mat], o1, mx(V(a2h.x - 0.04, ey, EL.z)))
    o3 = node(cp, 'Coupling', [mat], o2, mx(CP))
    empty('ToolMount', o3, mx(V(CP.x, (cl.y + ch.y) / 2, CP.z)))
    empty('BatterySlot', root, mx(V(*slot)))
    done(ident)


def builder(ident, track_x, track_z, B, E, K, arm_box, head_lo, head_hi, slot, tip, sy=1.0, links=False):
    """гусеницы Track_L/R, стрела Arm_1 → рукоять Arm_2 → ковш Bucket, голова. arm_box: (y ковша-низа, y рукояти,
    z рукояти, y стрелы, z стрелы, |x| стрелы). links — добавить цилиндр подъёма и тягу ковша (fix_ru)."""
    root, body, bm, mat = start(ident)
    y_low, y_st, z_st, y_bm, z_bm, ax = arm_box
    B, E, K = V(*B), V(*E), V(*K)
    u1, u2 = (E - B).normalized(), (K - E).normalized()

    def inarm(c):
        return ((c.y < y_low and abs(c.x) < 0.45) or (c.y < y_st and c.z > z_st and abs(c.x) < 0.35)
                or (c.y < y_bm and z_bm < c.z < E.z + 0.2 and abs(c.x) < ax))
    arm = split(bm, inarm, [((0, y_st, 0), (0, 1, 0), lambda c: c.z > z_st - 0.05 and abs(c.x) < 0.38 and abs(c.y - y_st) < 0.1),
                            ((0, 0, z_bm), (0, 0, 1), lambda c: y_st - 0.05 < c.y < y_bm + 0.05 and abs(c.x) < ax + 0.04 and abs(c.z - z_bm) < 0.1)], 'arm')
    n = (u1 + u2).normalized()
    cut(arm, E, n, lambda c: (c - E).length < 0.25)
    fore = split(arm, lambda c: (c - E).dot(n) > 0, name='Arm_2')
    zk = K.z - 0.02
    buck = split(fore, lambda c: (c - K).dot(u2) > 0 or (c.z < zk and c.y < -0.5),
                 [(K, u2, lambda c: (c - K).length < 0.12)], 'Bucket')
    tracks = {nm: bsplit(bm, (-1, -1.6, -0.1) if s < 0 else (track_x, -1.6, -0.1),
                         (-track_x, 1.6, track_z) if s < 0 else (1, 1.6, track_z), 'Xz'.replace('z', 'Z') if s < 0 else 'xZ', nm)
              for nm, s in (('Track_L', -1), ('Track_R', 1))}
    head = bsplit(bm, head_lo, head_hi, 'z', 'HeadPivot')
    capall({'body': bm, 'Arm_1': arm, 'Arm_2': fore, 'Bucket': buck, 'HeadPivot': head, **tracks})
    if links:
        from fix_kit import cyl
        uvl = bm.loops.layers.uv.active
        uvl = arm.loops.layers.uv.active

        def uvat(p):
            return min((l for f in arm.faces for l in f.loops), key=lambda l: (l.vert.co - V(*p)).length)[uvl].uv.copy()

        def rod(dst, a, b, r, uv):
            side, caps, _, _ = cyl(dst, a, b, r, 8)
            lay = dst.loops.layers.uv.active
            for f in side + caps:
                for l in f.loops:
                    l[lay].uv = uv
        steel = uvat(E)
        a, b = V(0, y_st - 0.01, 0.66), B.lerp(E, 0.62) + V(0, -0.07, -0.05)
        rod(arm, a, a.lerp(b, 0.62), 0.05, steel)
        rod(arm, a.lerp(b, 0.55), b, 0.028, steel)
        for sx in (-0.11, 0.11):
            rod(fore, E.lerp(K, 0.72) + V(sx, 0, 0.02), K + V(sx, 0.06, -0.06), 0.022, steel)
        rod(fore, K + V(-0.14, 0, 0), K + V(0.14, 0, 0), 0.04, steel)
    hl, hh = bounds(head)
    centers = {nm: sum(bounds(b), V(0, 0, 0)) / 2 for nm, b in tracks.items()}
    set_body(body, bm)
    for nm, b in tracks.items():
        node(b, nm, [mat], root, centers[nm])
    o1 = node(arm, 'Arm_1', [mat], root, B)
    o2 = node(fore, 'Arm_2', [mat], o1, E)
    o3 = node(buck, 'Bucket', [mat], o2, K)
    empty('BucketTip', o3, V(*tip))
    node(head, 'HeadPivot', [mat], root, V((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, head_lo[2]))
    empty('BatterySlot', root, V(*slot))
    if sy != 1.0:
        scale_all(sy=sy)
    done(ident)
