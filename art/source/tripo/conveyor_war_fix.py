"""conveyor_war — военный конвейер 6 × 3 × 2,4 м. Лента опущена до 0,6 м; руки уменьшены (×0,7, цоколи ×0,85 в
плане) и поставлены на землю вплотную к ленте, глубина 3 м. Узлы: belt, arm_l и arm_r (ось — в поворотном круге
на цоколе; сам цоколь остаётся в Body)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

root, bm, mat, pts = start('conveyor_war')
BASE = 1.13        # верх цоколя в исходной сетке
ZB = 0.6 / 0.985   # лента: верх пластин на 0,6 м


def islands(bm):
    seen = set()
    for f in bm.faces:
        if f in seen:
            continue
        st, isl = [f], []
        seen.add(f)
        while st:
            g = st.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen:
                        seen.add(h)
                        st.append(h)
        yield isl


arms = {}
for isl in list(islands(bm)):
    V = {v for f in isl for v in f.verts}
    if max(v.co.z for v in V) > 2:
        cx = sum(v.co.x for v in V) / len(V)
        arms['arm_l' if cx < 0 else 'arm_r'] = {f.index for f in isl} if False else set(isl)
parts = {}
bm.faces.index_update()
for name, faces in arms.items():
    ids = {f.index for f in faces}
    parts[name] = ids
allids = set().union(*parts.values())
A = {name: bm.copy() for name in parts}
for name, D in A.items():
    D.faces.ensure_lookup_table()
    bmesh.ops.delete(D, geom=[f for f in D.faces if f.index not in parts[name]], context='FACES')
    bmesh.ops.delete(D, geom=[v for v in D.verts if not v.link_faces], context='VERTS')
bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in allids], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

out, pivots = {}, {}
for name, D in A.items():
    # центр цоколя в плане
    P = [v.co for v in D.verts if v.co.z < 0.9]
    cx = (min(p.x for p in P) + max(p.x for p in P)) / 2
    cy = (min(p.y for p in P) + max(p.y for p in P)) / 2
    zlo = min(p.z for p in P)
    hy = (max(p.y for p in P) - min(p.y for p in P)) / 2
    # поворотный круг — над цоколем
    Q = [v.co for v in D.verts if BASE + 0.02 < v.co.z < BASE + 0.35]
    tx = (min(p.x for p in Q) + max(p.x for p in Q)) / 2
    ty = (min(p.y for p in Q) + max(p.y for p in Q)) / 2
    cut(D, (0, 0, BASE), (0, 0, 1))
    top = take(D, lambda c, f: c.z > BASE)
    cap(D, name=name + ' base')
    cap(top, name=name)
    newcy = 1.4 - hy * 0.85

    def place(co, k):
        return Vector((cx + (co.x - cx) * k, newcy + (co.y - cy) * k, (min(co.z, BASE) - zlo) * 0.7 + max(co.z - BASE, 0) * 0.7))
    warp(D, lambda co: place(co, 0.85))
    warp(top, lambda co: place(co, 0.7) if True else co)
    pivots[name] = (cx + (tx - cx) * 0.7, newcy + (ty - cy) * 0.7, (BASE - zlo) * 0.7)
    out[name] = (top, D)

# лента — пластины и верхнее полотно
belt = take(bm, lambda c, f: c.z > 0.855 and -1.36 < c.y < 0.28)
for part in (bm, belt):
    warp(part, lambda co: Vector((co.x, co.y, co.z * ZB)))
for name, (top, base) in out.items():
    me = bpy.data.meshes.new('_b')
    base.to_mesh(me)
    base.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)

allp = [bm, belt] + [t for t, _ in out.values()]
ys = [v.co.y for p in allp for v in p.verts]
dy = -(min(ys) + max(ys)) / 2
for p in allp:
    warp(p, lambda co: co + Vector((0, dy, 0)))
nodes = {'Body': (bm, (0, 0, 0)), 'belt': (belt, (0, -0.55 + dy, 0.6))}
for name, (top, _) in out.items():
    p = pivots[name]
    nodes[name] = (top, (p[0], p[1] + dy, p[2]))
tripo_export('conveyor_war', root, nodes, [mat], pts, angle=38)
