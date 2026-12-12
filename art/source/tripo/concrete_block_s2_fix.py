"""concrete_block_s2 — приёмка 2026-12-12: глубина 0,37 при 0,8; концы каркаса не лежат на земле.
Второго куска бетона справа в модели нет (только слева) — удалять нечего. Бетон растянут по глубине до 0,8;
прутья и петли построены заново: каркас 0,8 м провисает вправо, все четыре конца на земле; UV — от старых
прутьев. 2026-12-13: бетон светлее (concrete_tone) и точка hit. art/source/lib/brun.sh art/source/tripo/concrete_block_s2_fix.py"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from concrete_tone import lighten
from station_parts import steel

KEY, RR, HR = 'concrete_block_s2', 0.037, 0.028
o = N.load(KEY)
body = next(ob for ob in o.values() if ob.type == 'MESH')
mw = body.matrix_world.copy()
bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
uv = bm.loops.layers.uv.active

seen, comps = set(), []
for v in bm.verts:
    if v in seen:
        continue
    seen.add(v); st = [v]; g = []
    while st:
        a = st.pop(); g.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b not in seen:
                seen.add(b); st.append(b)
    lo = [min(x.co[i] for x in g) for i in range(3)]; hi = [max(x.co[i] for x in g) for i in range(3)]
    comps.append((g, lo, hi))
concrete = next(g for g, lo, hi in comps if lo[0] < -0.75)
cage = [(g, lo, hi) for g, lo, hi in comps if hi[0] > 0.2 or (lo[2] > 0.0 and hi[1] - lo[1] > 0.3 and lo[0] > -0.1)]
assert len(cage) == 7, len(cage)

# UV новых прутьев — по граням самого длинного старого прута
rod = max((c for c in cage if c[2][0] - c[1][0] > 1.0), key=lambda c: c[2][0] - c[1][0])[0]
faces = {f for v in rod for f in v.link_faces}
uvs = [[l[uv].uv.copy() for l in f.loops] for f in sorted(faces, key=lambda f: -f.calc_area())]
body.data.materials.append(steel('rebar_rust', (0.62, 0.35, 0.19)))   # прутья того же цвета, что у целого блока
mat = len(body.data.materials) - 1
bmesh.ops.delete(bm, geom=[v for g, _, _ in cage for v in g], context='VERTS')

half = max(abs(v.co.y) for v in concrete)
for v in concrete:
    v.co.y *= 0.4 / half

count = [0]


def face(vs):
    f = bm.faces.new(vs); f.material_index = mat; f.smooth = True
    src = uvs[count[0] % max(1, len(uvs) // 2)]; count[0] += 1
    for i, l in enumerate(f.loops):
        l[uv].uv = src[i % len(src)]
    return f


def tube(path, r, sides, closed=False):
    rings = []
    n = len(path)
    for i, p in enumerate(path):
        a = path[(i - 1) % n] if closed or i > 0 else p
        b = path[(i + 1) % n] if closed or i < n - 1 else p
        d = (b - a).normalized()
        s = d.orthogonal().normalized() if not closed else Vector((1, 0, 0))
        t = d.cross(s).normalized()
        rings.append([bm.verts.new(p + (s * math.cos((k + 0.5) * math.tau / sides) + t * math.sin((k + 0.5) * math.tau / sides)) * r)
                      for k in range(sides)])
    made = []
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            j = (k + 1) % sides
            made.append(face((a[k], a[j], b[j])))
            made.append(face((a[k], b[j], b[k])))
    if not closed:
        for ring in (list(reversed(rings[0])), rings[-1]):
            for k in range(1, sides - 1):
                made.append(face((ring[0], ring[k], ring[k + 1])))
    bmesh.ops.recalc_face_normals(bm, faces=made)


def at(x, sy, top):
    d = min(1.0, max(0.0, (x + 0.05) / 0.85)) ** 2
    if top:
        return Vector((x, sy * (0.30 + 0.06 * d), 0.37 - (0.37 - RR) * d))
    return Vector((x, sy * (0.30 - 0.05 * d), 0.09 - (0.09 - RR) * d))


XS = [-0.45, -0.05, 0.27, 0.45, 0.58, 0.8]
for sy in (-1, 1):
    for top in (True, False):
        tube([at(x, sy, top) for x in XS], RR, 5)
for x in (-0.05, 0.27, 0.58):
    tl, tr, bl, br = at(x, -1, True), at(x, 1, True), at(x, -1, False), at(x, 1, False)
    c = min(0.04, (tl.z - bl.z) * 0.3)
    V = lambda p, dy, dz: p + Vector((0, dy, dz))
    tube([V(tl, c, 0), V(tr, -c, 0), V(tr, 0, -c), V(br, 0, c), V(br, -c, 0), V(bl, c, 0), V(bl, 0, c), V(tl, 0, -c)],
         HR, 4, closed=True)
bm.faces.index_update()
stone = sorted({f.index for v in concrete for f in v.link_faces})
bm.transform(mw.inverted()); bm.to_mesh(body.data); bm.free()
lighten(body, stone)
hit = bpy.data.objects.new('hit', None)
bpy.context.scene.collection.objects.link(hit)
hit.parent = body.parent
top = max(v.co.z for v in body.data.vertices if (mw @ v.co).x < -0.45)
hit.location = (-0.62, -0.34, top)
N.save(KEY)
