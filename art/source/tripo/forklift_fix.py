"""Погрузчик: модель Tripo → узлы Forks, Wheel_*, Camera и достройки по разбору 2026-12-13.
Вход art/concept/tripo/forklift/forklift.glb (finish.py); повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/forklift_fix.py
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, fit
from station_parts import steel, add_object, origin, take, bisect, flatten, islands

K = 'forklift'
objs = []


def adopt(o, parent):
    bpy.context.view_layer.update()
    w = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse = Matrix()
    o.matrix_basis = parent.matrix_world.inverted() @ w
    bpy.context.view_layer.update()


loaded = N.load(K)
iron = steel('forklift_iron', (0.33, 0.28, 0.25))
chain = steel('forklift_chain', (0.40, 0.34, 0.30))
hose = steel('forklift_hose', (0.18, 0.16, 0.15))
dark = steel('forklift_dark', (0.13, 0.11, 0.10))
slat = steel('forklift_slat', (0.36, 0.29, 0.24))
paint = steel('forklift_stencil', (0.20, 0.17, 0.14))

body = max((o for o in loaded.values() if o.type == 'MESH'), key=N.tris)
world = body.matrix_world.copy()
body.parent = None
body.matrix_world = world
flatten(body)
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o)
body.name = body.data.name = f'{K}.base'
bpy.context.view_layer.update()


def hit(frm, d):
    ok, p, _, _ = body.ray_cast(Vector(frm), Vector(d))
    return p if ok else None


# опорные точки по целой модели, до разборки
back_y = max(hit((x, 6, z), (0, -1, 0)).y for x in (-0.3, 0, 0.3) for z in (1.0, 1.2, 1.4))
CHAINS = (-0.355, 0.21)
roller = []
for x in CHAINS:
    f, b = hit((x, -6, 2.72), (0, 1, 0)), hit((x, 0.1, 2.72), (0, -1, 0))
    roller.append((x, f.y if f else -1.0, b.y if b else -0.72))
side = {s: hit((s * 3, 0.45, 1.2), (-s, 0, 0)) for s in (-1, 1)}
print('ANCHORS', round(back_y, 3), [[round(v, 3) for v in r] for r in roller], {s: round(p.x, 3) for s, p in side.items()})

# --- колёса ------------------------------------------------------------------
W = {'FL': (-1, -0.55, 0.515, 0.475, 0.70), 'FR': (1, -0.55, 0.515, 0.475, 0.58),
     'RL': (-1, 1.37, 0.355, 0.385, 0.54), 'RR': (1, 1.37, 0.355, 0.385, 0.58)}
wheels = {}
for key, (s, y, z, r, lim) in W.items():
    w = take(objs, body, f'{K}.Wheel_{key}',
             lambda f, s=s, y=y, z=z, r=r, lim=lim: (lambda c: c.x * s > lim and math.hypot(c.y - y, c.z - z) < r)(f.calc_center_median()))
    xs = [v.co.x * s for v in w.data.vertices]
    mid = (min(xs) + max(xs)) / 2
    p = Part()
    p.revolve((s * (min(xs) - 0.015), y, z), (s, 0, 0), [(0, r * 0.62), (0.03, r * 0.62), (0.05, r * 0.3), (0.05, 0)], iron, 16, smooth=False)
    cap_o = p.build(objs, f'{K}.hubcap_{key}')
    bpy.ops.object.select_all(action='DESELECT')
    cap_o.select_set(True)
    w.select_set(True)
    bpy.context.view_layer.objects.active = w
    bpy.ops.object.join()
    objs.remove(cap_o)
    origin(w, (s * mid, y, z))
    wheels[key] = w

# крошки от шин у земли
scraps = islands(body, (-1.2, 1.2, -1.5, 2.0, -0.1, 0.72))
bm = bmesh.new()
bm.from_mesh(body.data)
bm.faces.ensure_lookup_table()
if 0 < len(scraps) < 900:
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in scraps], context='FACES')
bm.to_mesh(body.data)
bm.free()
print('SCRAPS', len(scraps))

# --- каретка с вилами ----------------------------------------------------------
for axis, at in ((2, 0.975), (1, -0.945)):
    bisect(body, axis, at, (-0.75, 0.62, -2.3, -0.85, 0.0, 1.05))
forks = take(objs, body, f'{K}.Forks',
             lambda f: (lambda c: c.y < -0.945 and c.z < 0.975 and -0.72 < c.x < 0.58)(f.calc_center_median()))
p = Part()
p.box((-0.06, -0.955, 0.59), (1.14, 0.03, 0.54), iron)           # задняя стенка каретки
p.box((-0.06, -0.93, 0.59), (0.5, 0.06, 0.3), dark, bevel=0.012)  # ползун между стойками
back = p.build(objs, f'{K}.carriage_back')
bpy.ops.object.select_all(action='DESELECT')
back.select_set(True)
forks.select_set(True)
bpy.context.view_layer.objects.active = forks
bpy.ops.object.join()
objs.remove(back)
origin(forks, (-0.07, -1.02, 0.25))

# --- камера ----------------------------------------------------------------------
bisect(body, 2, 2.365, (0.25, 0.8, 0.55, 1.05, 2.3, 2.45))
cam = take(objs, body, f'{K}.Camera',
           lambda f: (lambda c: 0.25 < c.x < 0.8 and 0.55 < c.y < 1.05 and c.z > 2.365)(f.calc_center_median()))
lo = [v.co for v in body.data.vertices if 0.25 < v.co.x < 0.8 and 0.55 < v.co.y < 1.05 and abs(v.co.z - 2.365) < 2e-3]
joint = sum(lo, Vector()) / len(lo) if lo else Vector((0.53, 0.86, 2.365))
p = Part()
p.cyl(joint + Vector((0, 0, -0.012)), joint + Vector((0, 0, 0.02)), 0.075, iron, 14)
base_cap = p.build(objs, f'{K}.cam_cap')
bpy.ops.object.select_all(action='DESELECT')
base_cap.select_set(True)
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
bpy.ops.object.join()
objs.remove(base_cap)
origin(cam, joint)

# --- достройки ---------------------------------------------------------------------
# решётка двигателя на задней грани противовеса, по изгибу грани
g, gz = Part(), 1.18
g.box((0, -0.01, gz), (0.88, 0.07, 0.5), iron, bevel=0.025)
g.box((0, 0.028, gz), (0.76, 0.012, 0.39), dark)
for i in range(6):
    g.box((0, 0.045, gz - 0.16 + i * 0.064), (0.76, 0.022, 0.03), slat, Matrix.Rotation(math.radians(-22), 4, 'X'))
for x in (-0.405, 0.405):
    for z in (-0.215, 0.215):
        g.revolve((x, 0.02, gz + z), (0, 1, 0), [(0, 0.022), (0.016, 0.014)], slat, 8)
bmesh.ops.subdivide_edges(g.bm, edges=[e for e in g.bm.edges if e.calc_length() > 0.3], cuts=4, use_grid_fill=True)
for v in g.bm.verts:
    on = hit((v.co.x, 6, v.co.z), (0, -1, 0))
    v.co.y += on.y if on else back_y
grille = g.build(objs, f'{K}.grille')
p = Part()
# задние ветви цепей: от верха роликов вниз к поперечине мачты
BOTTOM = 1.06
for x, fy, by in roller:
    y = by - 0.015
    mid = (fy + y) / 2
    path = [Vector((x, mid + (y - mid) * math.sin(a), 2.74 + (y - mid) * math.cos(a))) for a in (math.radians(v) for v in (20, 55, 90))]
    path.append(Vector((x, y, BOTTOM)))
    pts, step, carry = [path[0]], 0.062, 0.0
    for a, b in zip(path, path[1:]):
        d = (b - a).length
        t = step - carry
        while t <= d:
            pts.append(a.lerp(b, t / d))
            t += step
        carry = d - (t - step)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        e = (b - a) * 0.14
        if i % 2:
            p.bar(a - e, b + e, 0.03, 0.075, chain, up=(1, 0, 0))
        else:
            p.bar(a - e, b + e, 0.075, 0.03, chain, up=(1, 0, 0))
    p.box((x, y, BOTTOM - 0.02), (0.13, 0.1, 0.1), iron, bevel=0.015)
yb = sum(r[2] for r in roller) / 2 - 0.015
p.box((-0.07, yb, BOTTOM - 0.09), (0.95, 0.12, 0.09), iron, bevel=0.015)
# шланги цилиндров от петли до корпуса
p.tube([(-0.66, -0.95, 1.14), (-0.72, -0.82, 0.98), (-0.66, -0.62, 1.04), (-0.5, -0.4, 1.12)], 0.036, hose, 9, steps=5)
p.tube([(0.6, -0.95, 1.14), (0.66, -0.82, 0.98), (0.6, -0.62, 1.04), (0.44, -0.4, 1.12)], 0.036, hose, 9, steps=5)
for x in (-0.5, 0.44):
    p.cyl((x, -0.47, 1.11), (x, -0.36, 1.13), 0.055, iron, 10)
extra = p.build(objs, f'{K}.Details')
bpy.ops.object.select_all(action='DESELECT')
grille.select_set(True)
extra.select_set(True)
bpy.context.view_layer.objects.active = extra
bpy.ops.object.join()
objs.remove(grille)

# трафаретный номер на боковых бронелистах
for s, pt in side.items():
    cu = bpy.data.curves.new('n', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y = '07', 0.26, 'CENTER', 'CENTER'
    cu.resolution_u = 2
    t = bpy.data.objects.new('n', cu)
    bpy.context.scene.collection.objects.link(t)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t)
    R = Matrix.Rotation(math.radians(90 * s), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X')
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0))
    for v in bm.verts:
        q = R @ v.co + Vector((pt.x, 0.45, 1.19))
        on = hit((s * 3, q.y, q.z), (-s, 0, 0))
        v.co = Vector(((on.x if on else pt.x) + s * 0.004, q.y, q.z))
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(paint)
    o = bpy.data.objects.new(f'{K}.decal_number_{"l" if s < 0 else "r"}', me)
    bpy.context.scene.collection.objects.link(o)
    objs.append(o)

# --- корень ---------------------------------------------------------------------------
root = add_object(objs, K)
bpy.context.view_layer.update()
body.parent = root
bpy.context.view_layer.update()
for o in [*wheels.values(), forks, cam, extra] + [o for o in objs if '.decal_' in o.name]:
    adopt(o, body)

bpy.context.view_layer.update()
print('NODES', {o.name.split('.', 1)[-1]: N.tris(o) for o in bpy.context.scene.objects if o.type == 'MESH'})
fit(10000)   # лимит faces.py для machine
N.save(K)
