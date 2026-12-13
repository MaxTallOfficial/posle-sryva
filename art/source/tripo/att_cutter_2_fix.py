"""Насадка-лазер, тир 2: свободный хвост кабеля срезан, кабель прижат к задней грани и заведён в муфту; металл —
светло-серая сталь (fix_ru); ширина к записи 0,18.
art/source/lib/brun.sh art/source/tripo/att_cutter_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from batch1_kit import Tex, rod, box
from fix_kit import uvr

root, body, bm, mat = start('att_cutter_2')
C = face_rgb(bm, mat)
bm.normal_update()
dark = {f for f in bm.faces if C[f.index].mean() < 0.33 and C[f.index].max() - C[f.index].min() < 0.09 and f.calc_center_median().y > -0.04}
seen, cable = set(), []
for f in bm.faces:
    if f not in dark or f in seen:
        continue
    comp, st = [], [f]
    seen.add(f)
    while st:
        g = st.pop()
        comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h in dark and h not in seen:
                    seen.add(h)
                    st.append(h)
    if sum(g.calc_area() for g in comp) > 0.0015:
        P = [v.co for g in comp for v in g.verts]
        print('CABLE comp', len(comp), [round(min(p[i] for p in P), 3) for i in range(3)], [round(max(p[i] for p in P), 3) for i in range(3)])
        cable += comp
bmesh.ops.delete(bm, geom=cable, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# остатки кабеля, слитые с корпусом, — всё, что выпирает за заднюю грань
rest = [f for f in bm.faces if 0.11 < f.calc_center_median().z < 0.5 and f.calc_center_median().y > 0.097 and f.calc_center_median().x < 0.075]
print('REST', len(rest))
bmesh.ops.delete(bm, geom=rest, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
cap(bm, name='body')
# задняя грань корпуса на уровне середины — по ней кладём новый кабель
P = [v.co for v in bm.verts if 0.2 < v.co.z < 0.42 and abs(v.co.x) < 0.04]
yb = max(p.y for p in P)
print('BACK y', round(yb, 3))
set_body(body, bm)
retone(mat, sat=0.4, gain=1.08)

tx = Tex('att_cutter_2')
tx.solid('rubber', (0.20, 0.20, 0.20), noise=0.03, seed=3)
tx.solid('steel', (0.55, 0.53, 0.50), noise=0.07, seed=4)
m2, R = tx.build(rough=0.6, width=256)
body.data.materials.append(m2)
new = bmesh.new()


def part(b, name):
    lay = b.loops.layers.uv.active
    for f in b.faces:
        f.material_index = 1
        for l in f.loops:
            l[lay].uv = uvr(R, name, 0.5 + l.vert.co.x * 3, 0.5 + l.vert.co.y * 3)
    me = bpy.data.meshes.new('_t')
    b.to_mesh(me)
    b.free()
    new.from_mesh(me)


x, r = 0.022, 0.012
# задняя крышка корпуса: закрывает следы срезанного кабеля
part(box((-0.066, 0.06, 0.122), (0.07, yb - 0.001, 0.472), 0.012), 'steel')
part(box((0.0, 0.035, 0.515), (0.046, yb + 0.012, 0.563), 0.008), 'steel')               # муфта на выходе из воротника
# из верхнего воротника дугой на заднюю грань и вниз, конец — в муфте над нижним воротником
part(rod([(x, 0.045, 0.548), (x, yb + 0.004, 0.548), (x, yb + 0.016, 0.525), (x, yb + 0.012, 0.47), (x, yb + 0.008, 0.40),
          (x, yb + 0.008, 0.19)], r, 8), 'rubber')
part(rod([(x, yb + 0.008, 0.20), (x, yb + 0.008, 0.155)], 0.019, 8), 'steel')
new.to_mesh(me := bpy.data.meshes.new('_c'))
new.free()
full = bmesh.new()
full.from_mesh(body.data)
full.from_mesh(me)
full.to_mesh(body.data)
full.free()
lo = [min(v.co[i] for v in body.data.vertices) for i in range(3)]
hi = [max(v.co[i] for v in body.data.vertices) for i in range(3)]
scale_all(sx=0.18 / (hi[0] - lo[0]))
done('att_cutter_2')
