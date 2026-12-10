"""Кухня: ровный стол и две целые кастрюли (замечание пользователя 2026-12-10: «стол всё равно кривой», «ты деформировал кастрюлю»).
art/source/lib/brun.sh art/source/tripo/kitchen_table.py ВХОД ВЫХОД
ВХОД — результат kitchen_firebox.py. Перед −y, стол справа: ножки x 0,63–1,87, y −1,03…0,41.

1. Старая столешница загнута назад и порвана (наследство kitchen_fix.py), кастрюли на ней смяты. Всё, что в зоне стола
   выше 1,10 м, удалено; ножки и царга ниже не тронуты, полка (y > 0,55) — тоже.
2. Столешница — новая ровная плита-дверь 1,34 × 1,58 × 0,08 м, верх на 1,21 м. Рисунок — door_top.png
   (kitchen_door_tex.py: старая дверь сверху, чистая передняя половина и её отражение; почтовая щель спереди).
   Под плитой — новая царга из четырёх досок, верх ножек дотянут до плиты.
   Обе стойки полки и обрывки у правого края плиты были порваны той же правкой: стойки — новые брусья во всю высоту,
   тёмное дерево полки (post_wood.png — левая доска двери, затемнённая, kitchen_door_tex.py).
   Нижняя доска полки (была наклонена той же старой правкой) положена заново ровно на 1,50–1,58 м.
   Торец печи: у Tripo его нет (на картинке его закрывал стол), правый край фасада и кромка плиты рваные — закрыты
   кирпичной стенкой, накладкой на фасад и чугунной кромкой (kitchen_stove_tex.py: кладка той же печи с тех же высот).
3. Две одинаковые эмалевые кастрюли с крышками и ушками, на задней половине одна за другой, стоят дном на столешнице.
   Серо-голубая тусклая эмаль, чёрные сколотые края (обод, ручка крышки, полоса у дна, ушки).
"""
import bpy, bmesh, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = bpy.data.objects['Body']; root = ob.parent   # корень kitchen в начале координат, Body без сдвига

X0, X1, Y0, Y1 = 0.55, 1.89, -1.10, 0.48
ZT, TH = 1.21, 0.08
ZC = 0.95                                   # ножки режутся здесь, остальное под плитой (старая косая царга) — с ZA
ZA = 0.82
LEGS = [(0.61, 0.88, -1.05, -0.79), (1.62, 1.89, -1.05, -0.79), (0.61, 0.88, 0.17, 0.43), (1.62, 1.89, 0.17, 0.43)]
SB = (0.66, 1.77, 0.76, 1.10, 1.25, 1.75)  # нижняя доска полки: перекошена той же старой правкой
def inleg(c): return any(x0 < c.x < x1 and y0 < c.y < y1 for x0, x1, y0, y1 in LEGS)
def zone(c): return (0.47 < c.x < 2.02 and -1.25 < c.y < 0.76 and c.z > (ZC if inleg(c) else ZA)) or \
    (SB[0] < c.x < SB[1] and SB[2] < c.y < SB[3] and SB[4] < c.z < SB[5])
bm = bmesh.new(); bm.from_mesh(ob.data)
def shard(f):   # обрывки концов старой доски на стойках полки: косые грани, у стоек всё по осям
    c = f.calc_center_median(); n = f.normal
    return (0.40 < c.x < 2.0 and 0.74 < c.y < 1.12 and 1.2 < c.z < 1.8 and not (SB[0] < c.x < SB[1])
            and max(abs(n.x), abs(n.y), abs(n.z)) < 0.85)
def gap(f):     # обрывки между плитой и столом: косые грани у правого края плиты (котёл кончается на x 0,33)
    c = f.calc_center_median(); n = f.normal
    return 0.36 < c.x < 0.47 and -1.2 < c.y < 0.76 and 0.95 < c.z < 1.9 and not 1.38 < c.z < 1.62 \
        and max(abs(n.x), abs(n.y), abs(n.z)) < 0.85   # кромку чугунной плиты (1,38–1,62) не трогать
POSTS = [(0.385, 0.585), (1.78, 1.97)]; PY0, PY1, PZ = 0.866, 1.077, 2.52   # стойки полки по целому низу
def post(f):    # обе стойки порваны в полосе 1,1–1,9 м той же старой правкой — снимаются целиком, ставятся брусками
    c = f.calc_center_median()
    return 0.74 < c.y < 1.13 and any(x0 - 0.03 < c.x < x1 + (0.10 if x0 < 1 else 0.03) for x0, x1 in POSTS) and \
        (abs(c.y - (PY0 + PY1) / 2) < 0.125 or 1.0 < c.z < 2.0)
SX = 0.45                                  # торец печи: у Tripo его нет (на картинке закрыт столом), край рваный
def fringe(f):
    c = f.calc_center_median()
    return abs(c.y) < 0.8 and ((SX - 0.03 < c.x < 0.62 and c.z < 1.62) or (0.36 < c.x < 0.62 and 1.38 < c.z < 1.62))
kill = [f for f in bm.faces if zone(f.calc_center_median()) or shard(f) or gap(f) or post(f) or fringe(f)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# ножки дотянуть до низа столешницы: верх ножки 0,70…0,95 растянут до 0,70…низ плиты
lv = {v for v in bm.verts if v.co.z > 0.70 and any(x0 < v.co.x < x1 and y0 < v.co.y < y1 for x0, x1, y0, y1 in LEGS)}
for v in lv: v.co.z = 0.70 + (min(v.co.z, ZC) - 0.70) * (ZT - TH - 0.70) / (ZC - 0.70)
bm.to_mesh(ob.data); bm.free(); print('removed', len(kill), 'leg verts', len(lv))

def mat(name, rgb, metal, rough, img=None):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m

# столешница
img = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'concept', 'tripo', 'kitchen', 'door_top.png'))
img.pack()
tb = bmesh.new(); uv = tb.loops.layers.uv.new('UVMap')
u = lambda x: (x - X0) / (X1 - X0); v = lambda y: (y - Y0) / (Y1 - Y0)
c = [Vector((x, y, z)) for z in (ZT - TH, ZT) for y in (Y0, Y1) for x in (X0, X1)]
V = [tb.verts.new(p) for p in c]
E0, E = 0.02, 0.05  # торцы — полоска у края картинки (самый край тёмный)
faces = {  # индексы вершин и uv
    'top': ((4, 5, 7, 6), [(0, 0), (1, 0), (1, 1), (0, 1)]),
    'bot': ((0, 2, 3, 1), [(0, 0), (0, 1), (1, 1), (1, 0)]),
    'front': ((0, 1, 5, 4), [(0.04, E0), (0.96, E0), (0.96, E), (0.04, E)]),
    'back': ((3, 2, 6, 7), [(0.96, 1 - E), (0.04, 1 - E), (0.04, 1 - E0), (0.96, 1 - E0)]),
    'left': ((2, 0, 4, 6), [(E0, 0.96), (E0, 0.04), (E, 0.04), (E, 0.96)]),
    'right': ((1, 3, 7, 5), [(1 - E0, 0.04), (1 - E0, 0.96), (1 - E, 0.96), (1 - E, 0.04)]),   # углы картинки тёмные
}
for idx, uvs in faces.values():
    f = tb.faces.new([V[i] for i in idx])
    for l, t in zip(f.loops, uvs): l[uv].uv = t
# царга: четыре доски под плитой между ножками, дерево — продольная полоса левой доски двери
AH, AT, IN = 0.12, 0.035, 0.08
def board(lo, hi, along, mi=0):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(tb, size=1); vv = r['verts']
    bmesh.ops.scale(tb, vec=hi - lo, verts=vv); bmesh.ops.translate(tb, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}:
        for l in f.loops:
            t = (l.vert.co[along] - lo[along]) / (hi[along] - lo[along]); w = (l.vert.co.z - lo.z) / (hi.z - lo.z)
            l[uv].uv = (0.015 + 0.05 * w, 0.05 + 0.9 * t)
        f.material_index = mi
zb = ZT - TH - AH
for y in (Y0 + IN, Y1 - IN - AT): board((X0 + IN, y, zb), (X1 - IN, y + AT, ZT - TH), 0)
for x in (X0 + IN, X1 - IN - AT): board((x, Y0 + IN, zb), (x + AT, Y1 - IN, ZT - TH), 1)
board((0.57, 0.84, 1.50), (1.79, 1.06, 1.58), 0, 1)   # доска полки ровно, концы заходят в стойки
for x0, x1 in POSTS:                                    # стойки: брус во всю высоту, волокна вдоль
    board((x0, PY0, 0.0), (x1, PY1, PZ), 2, 1)
tm = bpy.data.meshes.new('table_top'); tb.to_mesh(tm); tb.free()
top = bpy.data.objects.new('table_top', tm); bpy.context.scene.collection.objects.link(top); top.parent = root
tm.materials.append(mat('door_top', (1, 1, 1), 0.0, 0.8, img))
pw = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'concept', 'tripo', 'kitchen', 'post_wood.png')); pw.pack()
tm.materials.append(mat('shelf_wood', (1, 1, 1), 0.0, 0.85, pw))

# торец печи: кирпичная стенка, накладка на рваный правый край фасада (кладка с тех же высот), чугунная кромка плиты
def tex(name):
    im = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'concept', 'tripo', 'kitchen', name)); im.pack(); return im
sb = bmesh.new(); suv = sb.loops.layers.uv.new('UVMap')
def quad(pts, uvs, mi):
    f = sb.faces.new([sb.verts.new(p) for p in pts]); f.material_index = mi
    for l, t in zip(f.loops, uvs): l[suv].uv = t
FY, BY, Z0, Z1 = -0.656, 0.70, 0.12, 1.45
quad([(-0.30, FY, Z0), (SX, FY, Z0), (SX, FY, Z1), (-0.30, FY, Z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0)          # фасад
quad([(SX, FY, 0.0), (SX, BY, 0.0), (SX, BY, Z1), (SX, FY, Z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], 1)             # торец
quad([(-0.30, FY, 0.0), (SX, FY, 0.0), (SX, FY, Z0), (-0.30, FY, Z0)], [(0, 0), (1, 0), (1, 0.06), (0, 0.06)], 0)  # цоколь
r = bmesh.ops.create_cube(sb, size=1); vv = r['verts']                                                              # кромка плиты
lo, hi = Vector((0.34, FY - 0.06, 1.44)), Vector((SX + 0.03, BY + 0.02, 1.555))
bmesh.ops.scale(sb, vec=hi - lo, verts=vv); bmesh.ops.translate(sb, vec=(lo + hi) / 2, verts=vv)
for f in {f for v in vv for f in v.link_faces}:
    f.material_index = 2
    for l in f.loops: l[suv].uv = ((l.vert.co.y - lo.y) / (hi.y - lo.y), (l.vert.co.z - lo.z) / (hi.z - lo.z) * 0.8 + 0.1)
sm = bpy.data.meshes.new('stove_end'); sb.to_mesh(sm); sb.free()
se = bpy.data.objects.new('stove_end', sm); bpy.context.scene.collection.objects.link(se); se.parent = root
for n in ('stove_front.png', 'stove_side.png', 'cooktop_end.png'): sm.materials.append(mat(n[:-4], (1, 1, 1), 0.0, 0.9, tex(n)))
for p in sm.polygons: p.use_smooth = False

# кастрюли: тело вращения по профилю (r, z, материал: 0 эмаль, 1 чёрный скол)
R = 0.17
PROF = [(0.0, 0.0, 1), (0.145, 0.0, 1), (0.165, 0.015, 1), (0.170, 0.04, 0), (0.170, 0.235, 0), (0.178, 0.255, 1), (0.180, 0.268, 1),
        (0.172, 0.272, 1), (0.165, 0.272, 0), (0.150, 0.29, 0), (0.105, 0.31, 0), (0.04, 0.318, 0), (0.035, 0.318, 1),
        (0.035, 0.335, 1), (0.045, 0.34, 1), (0.045, 0.352, 1), (0.0, 0.352, 1)]
SEG = 28
pb = bmesh.new()
def pot(cx, cy, z0):
    rings = [[pb.verts.new((cx + math.cos(2 * math.pi * k / SEG) * r, cy + math.sin(2 * math.pi * k / SEG) * r, z0 + z)) for k in range(SEG)]
             for r, z, _ in PROF]
    for i in range(len(rings) - 1):
        for k in range(SEG):
            j = (k + 1) % SEG
            try: f = pb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            except ValueError: continue
            f.material_index = max(PROF[i][2], PROF[i + 1][2]) if PROF[i][2] == PROF[i + 1][2] else PROF[i + 1][2]
    # ушки по бокам: скобы из трёх брусков
    for s in (-1, 1):
        for lo, hi in (((0.165, -0.035, 0.205), (0.215, -0.022, 0.225)), ((0.165, 0.022, 0.205), (0.215, 0.035, 0.225)),
                       ((0.200, -0.035, 0.205), (0.215, 0.035, 0.225))):
            lo = Vector((cx + s * lo[0], cy + lo[1], z0 + lo[2])); hi = Vector((cx + s * hi[0], cy + hi[1], z0 + hi[2]))
            lo, hi = Vector([min(lo[i], hi[i]) for i in range(3)]), Vector([max(lo[i], hi[i]) for i in range(3)])
            r = bmesh.ops.create_cube(pb, size=1); vv = r['verts']
            bmesh.ops.scale(pb, vec=hi - lo, verts=vv); bmesh.ops.translate(pb, vec=(lo + hi) / 2, verts=vv)
            for f in {f for v in vv for f in v.link_faces}: f.material_index = 1
CX = (X0 + X1) / 2
for cy in (-0.10, 0.27):
    pot(CX, cy, ZT)
bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
pm = bpy.data.meshes.new('pots_table'); pb.to_mesh(pm); pb.free()
pots = bpy.data.objects.new('pots_table', pm); bpy.context.scene.collection.objects.link(pots); pots.parent = root
pm.materials.append(mat('enamel', (0.34, 0.42, 0.48), 0.0, 0.55)); pm.materials.append(mat('enamel_chip', (0.03, 0.03, 0.035), 0.2, 0.6))
for m in (tm, pm):
    for p in m.polygons: p.use_smooth = m is pm
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
allm = [o for o in bpy.data.objects if o.type == 'MESH']
print('KTABLE', {o.name: tri(o) for o in allm}, 'total', sum(tri(o) for o in allm))
