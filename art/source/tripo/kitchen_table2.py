"""Кухня: стол целиком заново и кастрюли с текстурой (замечание пользователя 2026-12-10: «Кострюли без текстур.
Стол другого оттенка и недоделан. Опять модель дырявая вся, ножки стола... Граница стола странной формы»).
art/source/lib/brun.sh art/source/tripo/kitchen_table2.py ВХОД ВЫХОД      (ВХОД — результат kitchen_table.py)
Текстуры — python3 art/source/tripo/kitchen_table_tex.py (до запуска).

Что было не так:
- кастрюли (kitchen_table.py) — голый цвет без текстуры, чёрные ободки отдельным однотонным материалом;
- столешница — светлая жёлтая дверь (door_top.png) рядом с тёмными ножками Tripo; на рисунке мятая верхняя перекладина
  и тёмный угол — край столешницы выглядел рваным; торцы — узкая полоска края картинки;
- ножки — родные осколки Tripo, верх растянут той же правкой, рваные края и дыры; под столом обрывки старой царги
  и косой брус к полке.
Что сделано:
- из Body удалено всё в зоне стола ниже 1,25 м (x 0,47–2,02, y −1,25…0,80): ножки, обрывки, брус;
- из table_top удалены старая столешница и царга (полка, её доска и стойки остались);
- стол построен заново: дверь 1,34 × 1,58 × 0,12 м, верх 1,21 м (table_door.png — та же дверь, ровная, цвет подогнан
  к картинке), передний и задний торцы — торец с картинки (table_edge.png), длинные — дерево ножки;
  четыре ножки 0,20 × 0,20 м от земли до столешницы и царга из четырёх досок — дерево ножки с картинки (table_leg.png);
- кастрюли — те же две по профилю, одной сеткой с UV в атлас pot_enamel.png (стенка со сколами, бортик, крышка, тёмный
  металл ручки и ушек).
"""
import bpy, bmesh, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'concept', 'tripo', 'kitchen')
ob = bpy.data.objects['Body']; root = ob.parent
X0, X1, Y0, Y1 = 0.55, 1.89, -1.10, 0.48
ZT, TH = 1.21, 0.12

# 1. Body: зона стола
bm = bmesh.new(); bm.from_mesh(ob.data)
kill = [f for f in bm.faces if (lambda c: 0.47 < c.x < 2.02 and -1.25 < c.y < 0.80 and c.z < 1.25)(f.calc_center_median())]
# осколки у левой стойки полки (остались от старой стойки, kitchen_table.py): за торцом печи (y > 0,74) печи уже нет
kill += [f for f in bm.faces if (lambda c: 0.25 < c.x < 0.66 and 0.74 < c.y < 1.20 and c.z < 2.3)(f.calc_center_median())]
kill += [f for f in bm.faces if (lambda c: 0.25 < c.x < 0.40 and 0.74 < c.y < 1.20)(f.calc_center_median())]   # и над стойкой
# задний правый угол печи: рваный край задней стенки у торца (x > 0,40) — снят, закрыт накладкой из кладки
kill += [f for f in bm.faces if (lambda c: c.x > 0.40 and 0.55 < c.y < 0.80 and c.z < 1.44)(f.calc_center_median())]
# осколок, торчащий сквозь кирпичный торец печи (x 0,45) — всё снаружи торца ниже плиты
kill += [f for f in bm.faces if any(v.co.x > 0.46 and -0.8 < v.co.y < 0.8 and v.co.z < 1.44 for v in f.verts)]
# нижняя доска полки: порвана и перекошена — снята, ставится ровно
low = [f for f in bm.faces if (lambda c: 0.55 < c.x < 1.85 and 0.74 < c.y < 1.20 and c.z < 1.0)(f.calc_center_median())]
hz = [f.calc_center_median().z for f in low if abs(f.normal.z) > 0.8]
LOWZ = (min(hz), max(hz)) if hz else (0.30, 0.38); print('low board z', LOWZ, len(low))
# верхняя доска полки (под банками): наклонная, с рваной задней кромкой у правой стойки — снята, ставится ровно
kill += [f for f in bm.faces if (lambda c: 0.55 < c.x < 1.80 and 0.74 < c.y < 1.15 and
         (1.95 < c.z < 2.215 or (c.y > 1.055 and c.z < 2.27)))(f.calc_center_median())]
kill = list(set(kill + low))
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(ob.data); bm.free(); print('body removed', len(kill))

def mat(name, img, rough=0.8):
    m = bpy.data.materials.new(name); m.use_backface_culling = False
    b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0.0
    im = bpy.data.images.load(os.path.join(D, img)); im.pack()
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m

# 2. table_top: оставить только полку (материал shelf_wood)
tt = bpy.data.objects['table_top']; me = tt.data
shelf_i = [i for i, m in enumerate(me.materials) if m.name.startswith('shelf_wood')][0]
tb = bmesh.new(); tb.from_mesh(me)
bmesh.ops.delete(tb, geom=[f for f in tb.faces if f.material_index != shelf_i], context='FACES')
bmesh.ops.delete(tb, geom=[v for v in tb.verts if not v.link_faces], context='VERTS')
for f in tb.faces: f.material_index = 0
uv = tb.loops.layers.uv.active or tb.loops.layers.uv.new('UVMap')
old = me.materials[shelf_i]; me.materials.clear(); me.materials.append(old)
me.materials.append(mat('table_door', 'table_door.png')); me.materials.append(mat('table_leg', 'table_leg.png'))
me.materials.append(mat('table_edge', 'table_edge.png'))
DOOR, LEG, EDGE = 1, 2, 3

def box(lo, hi, top_mat=LEG, side_mat=LEG, end_mat=LEG):
    """Коробка с UV: длинная ось грани — v (волокна вдоль). top_mat — грани ±z, end_mat — ±y, side_mat — ±x."""
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(tb, size=1); vv = r['verts']
    bmesh.ops.scale(tb, vec=hi - lo, verts=vv); bmesh.ops.translate(tb, vec=(lo + hi) / 2, verts=vv)
    ext = hi - lo
    for f in {f for v in vv for f in v.link_faces}:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        f.material_index = {2: top_mat, 1: end_mat, 0: side_mat}[ax]
        p, q = [i for i in range(3) if i != ax]
        if f.material_index == DOOR: uax, vax = 0, 1                       # дверь: x → u, y → v
        elif f.material_index == EDGE: uax, vax = 0, 2                     # торец: x → u, z → v
        else: uax, vax = (p, q) if ext[q] >= ext[p] else (q, p)            # дерево: волокна по длинной стороне
        for l in f.loops:
            co = l.vert.co
            l[uv].uv = ((co[uax] - lo[uax]) / ext[uax], (co[vax] - lo[vax]) / ext[vax])
box((X0, Y0, ZT - TH), (X1, Y1, ZT), top_mat=DOOR, end_mat=EDGE)
LW, IN = 0.20, 0.05
LX = [(X0 + IN, X0 + IN + LW), (X1 - IN - LW, X1 - IN)]; LY = [(Y0 + IN, Y0 + IN + LW), (Y1 - IN - LW, Y1 - IN)]
for x0, x1 in LX:
    for y0, y1 in LY: box((x0, y0, 0.0), (x1, y1, ZT - TH))
AH, AT = 0.13, 0.04
zb = ZT - TH - AH
for y0, y1 in LY:   # царга вдоль x — между ножками, по их середине
    ym = (y0 + y1) / 2; box((LX[0][1], ym - AT / 2, zb), (LX[1][0], ym + AT / 2, ZT - TH))
for x0, x1 in LX:
    xm = (x0 + x1) / 2; box((xm - AT / 2, LY[0][1], zb), (xm + AT / 2, LY[1][0], ZT - TH))
z0 = max(0.15, min(LOWZ[0], 0.6)); box((0.57, 0.84, z0), (1.79, 1.06, z0 + 0.08), top_mat=0, side_mat=0, end_mat=0)   # нижняя доска полки
box((0.57, 0.80, 2.09), (1.79, 1.09, 2.215), top_mat=0, side_mat=0, end_mat=0)                              # доска под банками
tb.normal_update(); tb.to_mesh(me); tb.free()
for p in me.polygons: p.use_smooth = False

# 2б. stove_end: торец дотянут до задней стенки (y 0,712), накладка кладки на задний правый угол
se = bpy.data.objects['stove_end']; sb = bmesh.new(); sb.from_mesh(se.data); suv = sb.loops.layers.uv.active
for v in sb.verts:
    if abs(v.co.y - 0.70) < 1e-3 and abs(v.co.x - 0.45) < 1e-3: v.co.y = 0.712
BYk, XB0 = 0.714, 0.28
f = sb.faces.new([sb.verts.new(p) for p in ((0.452, BYk, 0.0), (XB0, BYk, 0.0), (XB0, BYk, 1.45), (0.452, BYk, 1.45))])
f.material_index = [i for i, m in enumerate(se.data.materials) if m.name.startswith('stove_side')][0]
for l, t in zip(f.loops, ((0.0, 0.0), (0.12, 0.0), (0.12, 1.0), (0.0, 1.0))): l[suv].uv = t
sb.normal_update(); sb.to_mesh(se.data); sb.free()

# 3. кастрюли с UV
po = bpy.data.objects['pots_table']; pm = po.data
R = 0.17
PROF = [(0.0, 0.0), (0.145, 0.0), (0.165, 0.015), (0.170, 0.04), (0.170, 0.235), (0.178, 0.255), (0.180, 0.268),
        (0.172, 0.272), (0.165, 0.272), (0.150, 0.29), (0.105, 0.31), (0.04, 0.318), (0.035, 0.318),
        (0.035, 0.335), (0.045, 0.34), (0.045, 0.352), (0.0, 0.352)]
BODY_END, LID_END = 7, 11          # кольца 0–7 — стенка и бортик, 7–11 — крышка, дальше — ручка крышки
def vband(i, reg):
    r, z = PROF[i]
    if reg == 'body': return 0.5 + 0.495 * min(z, 0.272) / 0.272 if i else 0.5
    if reg == 'lid': return 0.255 + 0.24 * max(0.0, min(1.0, (0.172 - r) / 0.132))
    return 0.03 + 0.2 * (i - LID_END) / (len(PROF) - 1 - LID_END)
SEG = 28
pb = bmesh.new(); puv = pb.loops.layers.uv.new('UVMap')
def pot(cx, cy, z0):
    rings = [[pb.verts.new((cx + math.cos(2 * math.pi * k / SEG) * r, cy + math.sin(2 * math.pi * k / SEG) * r, z0 + z)) for k in range(SEG)]
             for r, z in PROF]
    for i in range(len(rings) - 1):
        reg = 'body' if i < BODY_END else 'lid' if i < LID_END else 'dark'
        if i == 0: reg = 'dark'
        for k in range(SEG):
            j = (k + 1) % SEG
            try: f = pb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            except ValueError: continue
            us = (k / SEG, (k + 1) / SEG, (k + 1) / SEG, k / SEG)
            for l, u, ii in zip(f.loops, us, (i, i, i + 1, i + 1)):
                v = vband(ii, reg) if reg != 'dark' or i else 0.12
                l[puv].uv = (u, v)
    for s in (-1, 1):   # ушки по бокам: скоба из трёх брусков, тёмный металл
        for lo, hi in (((0.165, -0.035, 0.205), (0.215, -0.022, 0.225)), ((0.165, 0.022, 0.205), (0.215, 0.035, 0.225)),
                       ((0.200, -0.035, 0.205), (0.215, 0.035, 0.225))):
            lo = Vector((cx + s * lo[0], cy + lo[1], z0 + lo[2])); hi = Vector((cx + s * hi[0], cy + hi[1], z0 + hi[2]))
            lo, hi = Vector([min(lo[i], hi[i]) for i in range(3)]), Vector([max(lo[i], hi[i]) for i in range(3)])
            r = bmesh.ops.create_cube(pb, size=1); vv = r['verts']
            bmesh.ops.scale(pb, vec=hi - lo, verts=vv); bmesh.ops.translate(pb, vec=(lo + hi) / 2, verts=vv)
            for f in {f for v in vv for f in v.link_faces}:
                for n, l in enumerate(f.loops): l[puv].uv = (0.2 + 0.6 * (n in (1, 2)), 0.05 + 0.15 * (n >= 2))
CX = (X0 + X1) / 2
for cy in (-0.10, 0.27): pot(CX, cy, ZT)
bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
pm.clear_geometry(); pb.to_mesh(pm); pb.free()
pm.materials.clear(); pm.materials.append(mat('pot_enamel', 'pot_enamel.png', 0.55))
for p in pm.polygons: p.use_smooth = True
for m in bpy.data.materials: m.use_backface_culling = False
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
allm = [o for o in bpy.data.objects if o.type == 'MESH']
print('KTABLE2', {o.name: tri(o) for o in allm}, 'total', sum(tri(o) for o in allm))
