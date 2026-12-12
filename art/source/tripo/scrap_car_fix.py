"""scrap_car и scrap_car_s2 (приёмка 2026-12-12): бамперные обрубки и кирпичи с бруском убраны, стопки построены
заново (0,18 м), кузов опущен (4×1,8×1,4), салон тёмный. s2: кузов подогнан по X под силуэт scrap_car, аккумулятор
переставлен в передний угол отсека, пол салона — ровный металл. brun.sh scrap_car_fix.py IN OUT"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *
from loot_kit import sample
from mathutils.bvhtree import BVHTree
import bmesh

body, out = load()
s2 = body.parent.name == 'scrap_car_s2'
me = body.data

# стопки: картинка задней рамы — те же кирпичи у всех трёх ступеней
brick = mat('scrap_car_s4', 'brick', (0.044, 0.308, 0.093, 0.322), (0.36, 0.12))
mortar = flat('scrap_mortar', (0.16, 0.11, 0.08))


def in_brick(f):
    return all(1.23 < abs(v.co.x) < 1.67 and 0.42 < abs(v.co.y) < 0.95 and v.co.z < 0.372 for v in f.verts)


delete(body, in_brick)

# бамперные обрубки: расплавить в обвод угла
bm = bmesh.new()
bm.from_mesh(me)
stub = [v for v in bm.verts if abs(v.co.x) > 1.71 and abs(v.co.y) > 0.50 and 0.38 < v.co.z < 0.64]
for _ in range(80):
    bmesh.ops.smooth_vert(bm, verts=stub, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.to_mesh(me)
bm.free()
print('OPEN stubs', len(stub))
paint = flat('scrap_car_rust', sample(body, lambda c, n: abs(c.x) > 1.7 and abs(c.y) > 0.55 and 0.66 < c.z < 0.85), 0.16)
assign(body, lambda f: all(abs(v.co.x) > 1.70 and abs(v.co.y) > 0.50 and 0.37 < v.co.z < 0.65 for v in f.verts), paint)

if s2:                                                          # аккумулятор с середины отсека убрать
    delete(body, lambda f: all(1.36 < v.co.x < 1.97 and abs(v.co.y) < 0.24 and v.co.z > 0.955 for v in f.verts))

# салон тёмный (сиденья и руль не читаются пятнами)
if not s2:
    dark = flat('scrap_car_dark', (0.12, 0.085, 0.065))
    n = assign(body, lambda f: all(-1.02 < v.co.x < 0.88 and abs(v.co.y) < 0.73 and 0.28 < v.co.z < 1.34
                                   for v in f.verts), dark)
    print('DARK', n)


def warp_x(x):
    """узлы кузова s2 → те же узлы scrap_car: задняя стойка, крыша сзади и спереди, низ лобового"""
    src = (-2.0, -1.19, -0.84, 0.75, 1.03, 2.0)
    dst = (-2.0, -1.27, -0.94, 0.58, 0.88, 2.0)
    return float(np.interp(x, src, dst))


def press(z):
    """арки садятся на стопки 0,18 м, крыша — 1,4 м"""
    return 0.17 + (z - 0.35) * (1.40 - 0.17) / (1.50 - 0.35)


wide = 1.8 / (max(v.co.y for v in me.vertices) - min(v.co.y for v in me.vertices))
top = max(v.co.z for v in me.vertices if abs(v.co.x) < 0.5)
for v in me.vertices:
    x, y, z = v.co
    if s2:
        x = warp_x(x)
    v.co = (x, y * wide, press(z * (1.50 / top if top > 1.45 else 1)))
me.update()

parts = [body]
for sx in (-1, 1):
    for sy in (-1, 1):
        cx = 1.445 * sx
        parts += brick_stack(cx, 0.66 * sy, brick, mortar, bevel=0)

if s2:
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    bpy.context.view_layer.update()
    # пол салона: ровный голый металл поверх мятой заливки
    floor = mat('scrap_car_s4', 'floor', (0.285, 0.21, 0.36, 0.252), (0.6, 0.45))
    zs = []
    for x in (-0.6, -0.3, 0.3, 0.55):
        for y in (-0.4, 0.0, 0.4):
            h = tree.ray_cast(Vector((x, y, 0.9)), Vector((0, 0, -1)))
            if h[0] is not None:
                zs.append(h[0].z)
    fz = sorted(zs)[len(zs) * 3 // 4] + 0.012
    print('FLOOR', [round(z, 2) for z in zs], round(fz, 3))
    parts.append(box('floor', (1.86, 1.5, 0.035), (-0.08, 0, fz - 0.0175), floor, bevel=0.008, long=0))
    # аккумулятор у переднего борта и лобового проёма
    bx, by = 1.19, -0.45
    h = tree.ray_cast(Vector((bx, by, 1.3)), Vector((0, 0, -1)))
    low = h[0].z if h[0] is not None else 0.6
    topz = 1.02
    print('BATTERY floor', round(low, 3))
    case = flat('scrap_batt', (0.13, 0.14, 0.15))
    lid = flat('scrap_batt_lid', (0.45, 0.46, 0.45))
    lead = flat('scrap_batt_lead', (0.62, 0.60, 0.55))
    red = flat('scrap_batt_red', (0.55, 0.13, 0.08))
    parts.append(box('batt_case', (0.34, 0.24, 0.19), (bx, by, topz - 0.095), case, bevel=0.02))
    parts.append(box('batt_lid', (0.36, 0.26, 0.045), (bx, by, topz + 0.015), lid, bevel=0.012))
    for dx, m in ((-0.1, red), (0.1, lead)):
        parts.append(tube('batt_pole', (bx + dx, by, topz + 0.03), (bx + dx, by, topz + 0.085), 0.03, m, wall=0, n=8))
    for v in body.data.vertices:                                # остаток блока посреди отсека вдавить в пол
        if 1.30 < v.co.x < 1.86 and abs(v.co.y) < 0.27 and v.co.z > 0.605:
            v.co.z = 0.605
        elif 1.855 <= v.co.x < 1.915 and abs(v.co.y) < 0.2 and 0.45 < v.co.z < 0.95:
            v.co.x, v.co.z = 1.915, min(v.co.z, 0.8)
    assign(body, lambda f: all(1.30 < v.co.x < 1.87 and abs(v.co.y) < 0.27 and 0.55 < v.co.z < 0.62 for v in f.verts), paint)
    bm = bmesh.new()                                            # скаты от пола к кромке носа: кромка остаётся, скат ложится на пол
    bm.from_mesh(body.data)
    floorv = lambda v: v.co.x < 1.87 and abs(v.co.y) < 0.2 and 0.55 < v.co.z < 0.65
    lipv = lambda v: v.co.x > 1.85 and abs(v.co.y) < 0.2 and v.co.z > 0.7
    twin, moved = {}, []
    for f in [f for f in bm.faces if any(map(floorv, f.verts)) and any(map(lipv, f.verts))]:
        vs = []
        for v in f.verts:
            if lipv(v):
                if v not in twin:
                    twin[v] = bm.verts.new((v.co.x, v.co.y, 0.602))
                vs.append(twin[v])
            else:
                vs.append(v)
        moved.append((f, bm.faces.new(vs, f)))
    for old, new in moved:
        for a, b in zip(new.loops, old.loops):
            a.copy_from(b)
    bmesh.ops.delete(bm, geom=[f for f, _ in moved], context='FACES_ONLY')
    holes = [e for e in bm.edges if len(e.link_faces) == 1]
    print('OPEN wedge', len(moved), len(holes))
    bmesh.ops.triangle_fill(bm, edges=holes, use_beauty=True)
    bm.to_mesh(body.data)
    bm.free()
    assign(body, lambda f: all(1.30 < v.co.x < 1.92 and abs(v.co.y) < 0.27 and 0.55 < v.co.z < 0.62 for v in f.verts), paint)
    if topz - 0.19 > low + 0.01:                                # подставка под аккумулятором до дна отсека
        parts.append(box('batt_stand', (0.30, 0.22, topz - 0.19 - low + 0.02), (bx, by, (topz - 0.19 + low) / 2 - 0.01),
                         paint, bevel=0.006))

print('OPEN', open_edges(body))
assemble(parts, smooth=body)
point('hit', (0.95, -0.93, 0.9))
export(out)
