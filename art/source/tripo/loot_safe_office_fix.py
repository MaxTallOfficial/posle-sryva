"""Офисный сейф: кривой корпус собран заново ровным бруском 0,50×0,45×1,20. Дверцы door и door_low — ровные плиты
с фактурой модели (дверь у Tripo повёрнута на 3,7° и волнистая); клавиатура, ручка, замок и петли — с модели,
переставлены на плоскость плиты.
art/source/lib/brun.sh art/source/tripo/loot_safe_office_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *
import fix56_kit

root, body, mat = prep6('loot_safe_office', shear=True)
yf = front_y(body, 0.0, 0.53)
yd = front_y(body, -0.08, 0.58)
print('YF frame', [round(front_y(body, x, z), 3) for x, z in ((0.228, 0.3), (0.228, 0.9), (0, 0.53))],
      'door', [round(front_y(body, x, z), 3) for x, z in ((-0.1, 0.55), (-0.1, 1.05), (-0.1, 0.2), (0.1, 0.4))])
steel = tone(body, lambda c, n: n.y < -0.9 and 0.2 < c.z < 1.1 and abs(c.x) > 0.21)
base = tone(body, lambda c, n: c.z < 0.05 and abs(n.z) < 0.5)
HW = 0.203
rects = {'door': (-HW, HW, 0.462, 1.158), 'door_low': (-HW, HW, 0.102, 0.42)}
# выступающее на дверцах: (x0, x1, z0, z1) — клавиатура, ручка, замок, петли
PARTS = {'door': [(0.058, 0.198, 0.826, 0.974), (0.012, 0.196, 0.708, 0.794), (-0.235, -0.172, 0.972, 1.102), (-0.235, -0.172, 0.540, 0.668)],
         'door_low': [(0.093, 0.194, 0.264, 0.348), (-0.235, -0.172, 0.232, 0.364)]}
front = min(yf, yd - 0.001)
Y0 = front - 0.002                      # плоскость обеих дверец
bm = newbm(body)


def surface_fit(rc, holes):
    """поверхность дверцы y = f(x, z) по лучам; выступающие детали и царапины в подгонку не идут"""
    x0, x1, z0, z1 = rc
    S = []
    for x in np.linspace(x0 + 0.02, x1 - 0.02, 60):
        for z in np.linspace(z0 + 0.025, z1 - 0.025, 80):
            if not any(a - 0.008 < x < b + 0.008 and c - 0.008 < z < d + 0.008 for a, b, c, d in holes):
                S.append((x, z, front_y(body, x, z)))
    S = np.array(S)
    A = np.stack([np.ones(len(S)), S[:, 0], S[:, 1], S[:, 0] * S[:, 1], S[:, 0] ** 2, S[:, 1] ** 2], 1)
    use = np.ones(len(S), bool)
    for _ in range(5):
        k = np.linalg.lstsq(A[use], S[use, 2], rcond=None)[0]
        res = S[:, 2] - A @ k
        use = np.abs(res) < max(0.0015, 2 * res[use].std())
    print('FIT y range', round(float(S[:, 2].min()), 3), round(float(S[:, 2].max()), 3), 'rms', round(float(res[use].std()), 4))
    return lambda x, z: float(k @ (1, x, z, x * z, x * x, z * z))


fits, parts, tiles = {}, {}, {}
OUT = 0.046                             # вылет ручки: глубина сейфа остаётся 0,45


def move(p, name):
    """точку дверцы — на плоскость Y0; ручку заодно прижать по вылету"""
    p.y += Y0 - fits[name](p.x, p.z)
    x0, x1, z0, z1 = PARTS['door'][1]
    if name == 'door' and x0 < p.x < x1 and z0 < p.z < z1 and p.y < Y0:
        p.y = Y0 - (Y0 - p.y) * min(1.0, OUT / 0.059)
for name, rc in rects.items():
    hinge = lambda c, rc=rc: -0.235 < c.x <= rc[0] and rc[2] < c.z < rc[3] and c.y < yd - 0.007
    d = carve(bm, rc, yd + 0.032, also=hinge,
              extra=[((0, yd - 0.007, 0), (0, 1, 0))])
    f = fits[name] = surface_fit(rc, PARTS[name])
    for v in d.verts:                   # дверцу — на ровную плоскость, рельеф деталей сохраняется
        if v.co.y < yd + 0.03:
            move(v.co, name)
    me = bpy.data.meshes.new('_bake')   # плитка плиты: цвет самой дверцы (царапины нарисованы)
    d.to_mesh(me)
    me.materials.append(mat)
    tmp = bpy.data.objects.new('_bake', me)
    bpy.context.scene.collection.objects.link(tmp)
    tiles[name + '_face'] = bake_tile(tmp, mat, rc, Y0, tol=0.007)
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(me)
    # от снятой дверцы остаются только выступающие детали
    for x0, x1, z0, z1 in PARTS[name]:
        near = lambda g: x0 - 0.02 < g.calc_center_median().x < x1 + 0.02 and z0 - 0.02 < g.calc_center_median().z < z1 + 0.02
        cut_faces(d, near, [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))])
    d.normal_update()
    kill = [g for g in d.faces if not (any(a < g.calc_center_median().x < b and c < g.calc_center_median().z < e for a, b, c, e in PARTS[name])
                                       and min(v.co.y for v in g.verts) < Y0 - 0.0035 and g.calc_center_median().y < Y0 + 0.02)]
    bmesh.ops.delete(d, geom=kill, context='FACES')
    print('PARTS', name, len(d.faces), 'out', round(Y0 - min(v.co.y for v in d.verts), 3))
    parts[name] = d
bm.free()

atlas = Atlas('loot_safe_office', {'wall': steel, 'base': base, 'back': [v * 0.85 for v in steel], 'inside': [v * 0.4 for v in steel], **tiles})
doors = {}
for name, rc in rects.items():
    x0, x1, z0, z1 = rc
    d = bmesh.new()
    d.loops.layers.uv.new('UVMap')
    add_box(d, atlas, 'back', (x0, Y0, z0), (x1, Y0 + 0.045, z1), bevel=0.005)
    d.normal_update()
    uvl = d.loops.layers.uv.active
    for g in d.faces:
        if g.normal.y < -0.5:
            for l in g.loops:
                l[uvl].uv = atlas.uv(name + '_face', (l.vert.co.x - x0) / (x1 - x0), (l.vert.co.z - z0) / (z1 - z0))
    add_bm(d, parts[name])
    doors[name] = d

# образец нормалей модели: дверцы тоже на плоскость, а волны самой плоскости убрать из образца
P, T, N, _t = fix56_kit._REF['o']
P = [p.copy() for p in P]
on_door = {}
for i, p in enumerate(P):
    for name, rc in rects.items():
        if -0.235 < p.x < rc[1] and rc[2] < p.z < rc[3] and p.y < yd + 0.03:
            move(p, name)
            on_door[i] = True
keep = [j for j, t in enumerate(T) if not (all(k in on_door for k in t) and all(P[k].y > Y0 - 0.0035 for k in t))]
T, N = [T[j] for j in keep], [N[j] for j in keep]
fix56_kit._REF['o'] = (P, T, N, BVHTree.FromPolygons(P, T))
bm = bmesh.new()
bm.loops.layers.uv.new('UVMap')
framed_box(bm, atlas, (-0.25, front, 0.062), (0.25, 0.225, 1.2), [(a - 0.003, b + 0.003, c - 0.003, d + 0.003) for a, b, c, d in rects.values()],
           0.34, bevel=0.012)
add_box(bm, atlas, 'base', (-0.242, front + 0.012, 0.0), (0.242, 0.217, 0.064), bevel=0.006)
add_box(bm, atlas, 'back', (-HW, front + 0.02, 0.8), (HW, front + 0.34, 0.815))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
for name, rc in rects.items():
    add_part(root, mats, doors[name], name, (-HW, Y0, (rc[2] + rc[3]) / 2))
points(root, use=(0, -0.73, 0), loot=(0, 0.0, 0.8))
done('loot_safe_office')
