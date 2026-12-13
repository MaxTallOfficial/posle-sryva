"""Рудокоп, уровень 2 (worker_oreminer_2): узлы Track_L/R, Arm_1 → Arm_2 → Coupling, HeadPivot;
точки ToolMount, BatterySlot, OreHeap.

Что было не так (приёмка 2026-12-13): вагонетка завалена на 9° и сдвинута к −X; гусеницы несимметричны
(одна под вагонеткой); гнездо в углу. Сделано: вагонетка выровнена по борту, стоит по центру и расширена
по X в 1.2 раза; гусеница +X выпрямлена, поставлена на x = +0.5 и отражена на −X; брюхо заменено рамой
с двумя осями; гнездо перенесено на x = 0 задней стенки; общий масштаб под высоту 1.8.
brun.sh worker_oreminer_2_fix.py
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *
from split_kit import UVSource
from worker_kit import mirror_x
import bmesh
from mathutils import Matrix

ident = 'worker_oreminer_2'
root, body, bm, mat, _ = start(ident)
mats = [mat]
# выровнять по борту вагонетки, поставить на землю
bm.transform(V(-0.1616, 0.0851, 0.9832).normalized().rotation_difference(V(0, 0, 1)).to_matrix().to_4x4())
bm.transform(Matrix.Translation((0, 0, -min(v.co.z for v in bm.verts))))
src = UVSource(bm)
wall_uv = src.at((0.02, 0.871, 0.62)); metal_uv = src.at((0.45, 0.45, 0.22)); blue_uv = src.at((0.45, 0.35, 0.65))


def mid(vs):
    lo = [min(p[i] for p in vs) for i in range(3)]; hi = [max(p[i] for p in vs) for i in range(3)]
    return V((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)


# ---------------------------------------------------------------- низ: гусеница +X берётся, остальное долой
under = boxpart(bm, (-1.0, -0.6, -0.1), (1.0, 1.4, 0.505), 'Z', 'under', docap=False)
track = boxpart(under, (0.197, -0.6, -0.1), (1.0, 1.4, 0.6), 'x', 'Track', docap=False)
under.free()
# ---------------------------------------------------------------- голова и рука
head = boxpart(bm, (-0.3, -0.7, 1.237), (0.5, 0.15, 2.2), 'z', 'HeadPivot', docap=False)
arm1 = limb(bm, (0.10, -0.30, 0.87), (0, -1, 0), 0.21, (0.10, -0.79, 0.86), 'Arm_1', 4000)
J1 = ring_center(arm1, (0.10, -0.30, 0.87), (0, -1, 0))
arm2 = split(arm1, (0, -0.80, 0), (0, -1, 0)); J2 = ring_center(arm2, (0, -0.80, 0), (0, 1, 0))
coup = split(arm2, (0, -1.015, 0), (0, -1, 0)); J3 = ring_center(coup, (0, -1.015, 0), (0, 1, 0))
P = {'body': bm, 'HeadPivot': head, 'Arm_1': arm1, 'Arm_2': arm2, 'Coupling': coup, 'Track': track}
strays(P)
for n, b in P.items(): print('PART', n, 'faces', len(b.faces)); cap(b, name=n)
check_open('body', bm)

# ---------------------------------------------------------------- гусеница: курс, уклон, земля, ширина
low = lambda z=0.42: [v.co for v in track.verts if v.co.z < z]
y0, y1 = min(p.y for p in low()), max(p.y for p in low())
f, r = mid([p for p in low() if p.y < y0 + 0.2]), mid([p for p in low() if p.y > y1 - 0.2])
yaw = math.atan2(r.x - f.x, r.y - f.y)
bmesh.ops.rotate(track, cent=mid(low()), matrix=Matrix.Rotation(yaw, 3, 'Z'), verts=track.verts)
y0, y1 = min(v.co.y for v in track.verts), max(v.co.y for v in track.verts)
zf = min((v.co for v in track.verts if v.co.y < y0 + 0.3), key=lambda p: p.z).copy()
zr = min((v.co for v in track.verts if v.co.y > y1 - 0.3), key=lambda p: p.z).copy()
pitch = math.atan2(zr.z - zf.z, zr.y - zf.y)
bmesh.ops.rotate(track, cent=zf, matrix=Matrix.Rotation(-pitch, 3, 'X'), verts=track.verts)
C = mid([v.co for v in track.verts if v.co.z < zf.z + 0.3])
bmesh.ops.translate(track, vec=(0.50 - C.x, 0.35 - C.y, -min(v.co.z for v in track.verts)), verts=track.verts)
# лоскуты дна рамы, оставшиеся от реза: шире гусеницы и выше верхней ветви
L = [v.co.x for v in track.verts if v.co.z < 0.36]; cx, half = (min(L) + max(L)) / 2, (max(L) - min(L)) / 2 + 0.004
for x0, x1, z0 in ((cx + half, cx + 1.0, -0.2), (cx - 1.0, cx - half, -0.2)):
    c = cutter(track); prism(c, ((x0, -1.3), (x1, -1.3), (x1, 1.6), (x0, 1.6)), z0, 1.0, metal_uv)
    boolean_cut(track, mats, c)
split(track, (0, 0, 0.428), (0, 0, 1)).free()                    # над верхней ветвью
cap(track, name='Track top')
lay = track.loops.layers.uv.verify()
for f in track.faces:                                              # крышка реза — цветом траков, не тёмная
    if all(abs(v.co.z - 0.428) < 1e-4 for v in f.verts):
        for lp in f.loops: lp[lay].uv = metal_uv
bmesh.ops.translate(track, vec=(0.50 - cx, 0, 0), verts=track.verts)
lo, hi = bbox(track)
print('TRACK yaw', round(math.degrees(yaw), 1), 'pitch', round(math.degrees(pitch), 1), 'bbox', [round(c, 3) for c in lo], [round(c, 3) for c in hi])
top = hi.z
trL = track.copy(); mirror_x(trL)

# ---------------------------------------------------------------- верх: по центру, вагонетка шире, посадка на гусеницы
DX, DZ = -0.105, top + 0.008 - 0.505
bm.transform(Matrix.Diagonal((1.2, 1, 1, 1)) @ Matrix.Translation((DX, 0, DZ)))
for b in (head, arm1, arm2, coup): b.transform(Matrix.Translation((DX, 0, DZ)))
J1, J2, J3 = (p + V(DX, 0, DZ) for p in (J1, J2, J3))
wall_y = 0.871

# гнездо: из угла на середину задней стенки
XA, XB = (0.172 + DX) * 1.2, (0.50 + DX) * 1.2
slot = bm.copy()
c = cutter(slot); prism(c, ((XA, wall_y + 0.001), (XB, wall_y + 0.001), (XB, 1.2), (XA, 1.2)), 0.45 + DZ, 0.70 + DZ, wall_uv)
boolean_cut(slot, mats, c, 'INTERSECT')
c = cutter(bm); prism(c, ((XA, wall_y - 0.008), (XB, wall_y - 0.008), (XB, 1.2), (XA, 1.2)), 0.45 + DZ, 0.70 + DZ, wall_uv)
boolean_cut(bm, mats, c)
sl, sh = bbox(slot)
bmesh.ops.translate(slot, vec=(-(sl.x + sh.x) / 2, -0.004, 0), verts=slot.verts)
sl, sh = bbox(slot); print('SLOT', [round(c, 3) for c in sl], [round(c, 3) for c in sh])
merge_into(bm, slot); slot.free()

# задняя накладка под гнездо закрывает след старого короба (стенка чуть повёрнута — накладка тоже)
n0 = len(bm.verts)
add_box(bm, (-0.40, wall_y - 0.012, 0.515 + DZ), (0.40, wall_y + 0.008, 0.706 + DZ), blue_uv)
for x in (-0.36, 0.36):
    for z in (0.545, 0.670): add_cyl(bm, V(x, wall_y + 0.010, z + DZ), 'y', 0.016, 0.012, metal_uv, 8)
bm.verts.ensure_lookup_table()
for i in range(n0, len(bm.verts)): bm.verts[i].co.y -= 0.017 * bm.verts[i].co.x

# рама ходовой и две оси к гусеницам
add_box(bm, (-0.27, -0.02, top - 0.24), (0.27, 0.74, 0.515 + DZ), metal_uv)
for y in (0.08, 0.62):
    add_cyl(bm, V(0, y, top - 0.19), 'x', 0.05, 0.82, metal_uv, 10)
    for x in (-0.31, 0.31): add_cyl(bm, V(x, y, top - 0.19), 'x', 0.085, 0.04, metal_uv, 10)

# ---------------------------------------------------------------- масштаб под рост 1.8, узлы и точки
rim = [v.co for v in bm.verts if v.co.z > 1.12 + DZ]
RM = mid(rim); OH = V(0, RM.y, max(p.z for p in rim))
cl, ch = bbox(coup); TM = mid([v.co for v in coup.verts if v.co.y < cl.y + 0.02]); TM.y = cl.y
hl, hh = bbox(head); neck = [v.co for v in head.verts if v.co.z < hl.z + 0.02]; HP = mid(neck)
BS = V(0, (sl.y + sh.y) / 2 + 0.004, sh.z - 0.05)
TCR = mid([v.co for v in track.verts]); TCL = mid([v.co for v in trL.verts])
s = 1.8 / max(v.co.z for v in head.verts)
S = Matrix.Scale(s, 4)
for b in (bm, head, arm1, arm2, coup, track, trL): b.transform(S)
J1, J2, J3, OH, TM, HP, BS, TCR, TCL = (p * s for p in (J1, J2, J3, OH, TM, HP, BS, TCR, TCL))

node(trL, 'Track_L', mats, root, TCL)
node(track, 'Track_R', mats, root, TCR)
a1 = node(arm1, 'Arm_1', mats, root, J1)
a2 = node(arm2, 'Arm_2', mats, a1, J2)
cp = node(coup, 'Coupling', mats, a2, J3)
empty('ToolMount', cp, TM)
node(head, 'HeadPivot', mats, root, HP)
empty('BatterySlot', root, BS)
empty('OreHeap', root, OH)
print('JOINTS', {k: [round(c, 3) for c in v] for k, v in (('J1', J1), ('J2', J2), ('J3', J3), ('TM', TM), ('HP', HP), ('BS', BS), ('OH', OH))}, 'scale', round(s, 3))
done(ident, root, body, bm, mats)
