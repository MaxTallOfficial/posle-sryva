"""smelter_3 — приёмка 2026-12-12: 5,6 × 3,7 м при месте 2,7 × 2,7.

Скип (скат с тележкой) развёрнут от шкива вперёд, вдоль правой опоры; лебёдка убрана под скат, канат к ней
протянут заново (UV — от старого каната); полочка и изложница придвинуты к плите. Повторный запуск ничего
не меняет. Цепочка: finish.py smelter_3 → smelter3_fix.py → smelter_3_fix.py → export_stations.py smelter_3.
art/source/lib/brun.sh art/source/tripo/smelter_3_fix.py [IN.glb OUT.glb]"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix

F = '/Users/maxtall/Farm/art/concept/tripo/smelter_3/smelter_3.glb'
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SRC, OUT = (a[0], a[1]) if a else (F, F)
PIVOT = Vector((1.35, -0.12, 0.0))     # ось шкива: вокруг неё разворачивается скип
AIM = -90.0                            # куда смотрит низ ската, градусы от оси X (−90 — прямо вперёд)
FRONT = -0.76                          # передняя кромка плиты: дальше неё полочка и изложница не стоят
WINCH = (1.28, -0.45)                  # центр лебёдки под скатом

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mw = o.matrix_world.copy()
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)
uv = bm.loops.layers.uv.active

# куски по совпадающим положениям вершин (сетку не свариваем)
par = {}
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
key = lambda v: (round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3))
for v in bm.verts:
    par[key(v)] = key(v)
for e in bm.edges:
    par[find(key(e.verts[0]))] = find(key(e.verts[1]))
parts = {}
for v in bm.verts:
    parts.setdefault(find(key(v)), []).append(v)
comps = []
for vs in parts.values():
    lo = Vector(min(v.co[i] for v in vs) for i in range(3))
    hi = Vector(max(v.co[i] for v in vs) for i in range(3))
    comps.append((vs, lo, hi, len({f for v in vs for f in v.link_faces})))

skip, winch, rope, stool, mould = [], None, None, None, None
for c in comps:
    vs, lo, hi, n = c
    if n > 5000 or n < 2:
        continue
    if lo.x > 2.0 and hi.z < 0.8 and n > 400:
        winch = c
    elif hi.x > 2.2 and hi.z > 2.6 and lo.z < 0.6 and n < 150:
        rope = c
    elif hi.x < -1.4 and hi.y < -1.1 and hi.z < 0.8 and n > 300:
        stool = c
    elif -1.0 < lo.x and hi.x < 0.5 and hi.y < -0.9 and hi.z < 0.6 and n > 150:
        mould = c
    elif lo.x > 0.95 and lo.y < 0.1:
        skip.append(c)
if not (winch and rope):
    print('SKIP уже применено'); sys.exit()
assert stool and mould and skip, (bool(stool), bool(mould), len(skip))

ladder = max(skip, key=lambda c: c[3])
foot = [v.co for v in ladder[0] if v.co.z < 0.15]
m = sum(foot, Vector()) / len(foot)
now = math.degrees(math.atan2(m.y - PIVOT.y, m.x - PIVOT.x))
R = Matrix.Translation(PIVOT) @ Matrix.Rotation(math.radians(AIM - now), 4, 'Z') @ Matrix.Translation(-PIVOT)
print('SKIP kuskov', len(skip), 'bylo', round(now, 1), 'gradusov')

# старый канат лебёдки: концы, толщина и UV — потом сам кусок удаляется
rv, rlo, rhi, _ = rope
top = [v.co for v in rv if v.co.z > rhi.z - 0.06]; bot = [v.co for v in rv if v.co.z < rlo.z + 0.06]
top = sum(top, Vector()) / len(top); bot = sum(bot, Vector()) / len(bot)
radius = max(0.025, (rhi.y - rlo.y) * 0.4)
faces = {f for v in rv for f in v.link_faces}
uvs = [[l[uv].uv.copy() for l in f.loops] for f in faces]
mat = next(iter(faces)).material_index

for vs, *_ in skip:
    for v in vs:
        v.co = R @ v.co

wv, wlo, whi, _ = winch
shift = Vector((WINCH[0] - (wlo.x + whi.x) / 2, WINCH[1] - (wlo.y + whi.y) / 2, -wlo.z))
for v in wv:
    v.co += shift
for vs, lo, hi, _ in (stool, mould):
    for v in vs:
        v.co.y += max(0.0, FRONT - hi.y)
        v.co.z -= lo.z                # на картинке стояли в воздухе на 3–5 см

bmesh.ops.delete(bm, geom=rv, context='VERTS')
A, B = R @ top, bot + shift
d = (B - A).normalized()
s = d.orthogonal().normalized(); t = d.cross(s)
ring = lambda p: [bm.verts.new(p + (s * math.cos(i * math.pi / 4) + t * math.sin(i * math.pi / 4)) * radius) for i in range(8)]
r0, r1 = ring(A), ring(B)
k = 0
for i in range(8):
    j = (i + 1) % 8
    for tri in ((r0[i], r0[j], r1[j]), (r0[i], r1[j], r1[i])):
        f = bm.faces.new(tri); f.material_index = mat; f.smooth = True
        src = uvs[k % len(uvs)]; k += 1
        for n, l in enumerate(f.loops):
            l[uv].uv = src[n % len(src)]
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - (A + d * d.dot(f.calc_center_median() - A))) < 0:
            f.normal_flip()

vs = [v for v in ladder[0]]
low = [v.co for v in vs if v.co.z < 0.15]
print('FOOT', [round(x, 2) for x in sum(low, Vector()) / len(low)], 'ROPE', [round(x, 2) for x in A], [round(x, 2) for x in B])
lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
print('SIZE', [round(hi[i] - lo[i], 2) for i in range(3)], 'x', round(lo[0], 2), round(hi[0], 2), 'y', round(lo[1], 2), round(hi[1], 2))
bm.transform(mw.inverted()); bm.to_mesh(o.data); bm.free()
print('TRIS', sum(len(p.vertices) - 2 for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
