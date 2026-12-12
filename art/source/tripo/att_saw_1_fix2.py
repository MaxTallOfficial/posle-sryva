"""att_saw_1 — приёмка 2026-12-12: толщина 0,5 при 0,2; за диском рваный слой старых зубьев.
Рваные края ступиц вилки срезаны ровно по двум плоскостям и закрыты, между ними — новая ось под диском;
вилка и ступицы сжаты по толщине до 0,2 (хвостовик остаётся круглым), диск — 5 см. Идёт после
att_saw_1_fix.py. art/source/lib/brun.sh art/source/tripo/att_saw_1_fix2.py"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY = 'att_saw_1'
o = N.load(KEY)
body, disc = o['Body'], o['Disc']
dm = disc.matrix_world.copy()
dp = [dm @ v.co for v in disc.data.vertices]
# середина диска: габарит обода
cx = (min(p.x for p in dp) + max(p.x for p in dp)) / 2
cz = (min(p.z for p in dp) + max(p.z for p in dp)) / 2
cy = (min(p.y for p in dp) + max(p.y for p in dp)) / 2
ax = Vector((dm.translation.x, dm.translation.z))          # ось вращения: начало узла Disc
YA, YB, RH = cy - 0.05, cy + 0.085, 0.2                    # между плоскостями у ступиц остаётся только новая ось

mw = body.matrix_world.copy()
bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
uv = bm.loops.layers.uv.active
near = lambda v: math.hypot(v.co.x - ax.x, v.co.z - ax.y) < RH and v.co.z > 0.42
for y in (YA, YB):
    fs = [f for f in bm.faces if any(near(v) for v in f.verts)]
    geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=1e-5)
drop = [f for f in bm.faces
        if YA < f.calc_center_median().y < YB and all(near(v) for v in f.verts)]
bmesh.ops.delete(bm, geom=drop, context='FACES')
print('SAW dropped', len(drop))

# закрыть открытые петли веером от середины
left = {e for e in bm.edges if len(e.link_faces) == 1}
caps = 0
while left:
    e = left.pop(); loop = [e.verts[0], e.verts[1]]
    while True:
        nxt = [x for x in loop[-1].link_edges if x in left]
        if not nxt:
            break
        left.discard(nxt[0]); w = nxt[0].other_vert(loop[-1])
        if w is loop[0]:
            break
        loop.append(w)
    if len(loop) < 3:
        continue
    src = next(iter(loop[0].link_loops))
    mid = bm.verts.new(sum((v.co for v in loop), Vector()) / len(loop))
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        try:
            f = bm.faces.new((b, a, mid))
        except ValueError:
            continue
        caps += 1
        f.material_index = src.face.material_index
        for l in f.loops:
            old = [x for x in (l.vert if l.vert is not mid else a).link_loops if x.face is not f]
            if old:
                l[uv].uv = old[0][uv].uv.copy()
bm.normal_update()
print('SAW caps', caps)

# ось под диском: между ступицами, UV — от крупных граней вилки
big = sorted(bm.faces, key=lambda f: -f.calc_area())[:24]
src = [[l[uv].uv.copy() for l in f.loops] for f in big]
SEG, R = 16, 0.075
rings = [[bm.verts.new((ax.x + R * math.cos(i * math.tau / SEG), y, ax.y + R * math.sin(i * math.tau / SEG)))
          for i in range(SEG)] for y in (YA - 0.01, YB + 0.01)]
made = []
for i in range(SEG):
    j = (i + 1) % SEG
    made.append(bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i])))
made += [bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[1])]
bmesh.ops.recalc_face_normals(bm, faces=made)
for n, f in enumerate(made):
    for i, l in enumerate(f.loops):
        l[uv].uv = src[n % len(src)][i % len(src[n % len(src)])]
bm.transform(mw.inverted()); bm.to_mesh(body.data); bm.free()

# толщина: хвостовик как был, выше — вчетверо тоньше нормы 0,5 → 0,2
ys = [(mw @ v.co).y for v in body.data.vertices if (mw @ v.co).z > 0.3]
mid, k = 0.0, 0.2 / (max(ys) - min(ys))
shift = -(max(ys) + min(ys)) / 2


def thin(p):
    t = min(1.0, max(0.0, (p.z - 0.14) / 0.16))
    p.y = p.y * (1 - t) + ((p.y + shift) * k) * t
    return p


N.deform(body, thin)
newy = (cy + shift) * k
pts = [dm @ v.co for v in disc.data.vertices]
disc.matrix_world.translation.y = newy
inv = disc.matrix_world.inverted()
for v, p in zip(disc.data.vertices, pts):
    v.co = inv @ Vector((p.x, newy + (p.y - cy) * 0.05 / 0.06, p.z))
disc.data.update()
print('SAW k', round(k, 3), 'disc y', round(newy, 3))
N.save(KEY)
