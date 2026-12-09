"""Кухня: правки по замечанию пользователя 2026-12-09 («стол наклонило. Убрать у чайника второй носик. Убрать у кастрюли лишние 2 ручки из 4-рех»).
art/source/lib/brun.sh art/source/tripo/kitchen_fix.py ВХОД ВЫХОД
- стол: верх лежал с наклоном назад (z 1,22 спереди → 1,35 сзади, ~7°); столешница и всё на ней повёрнуты вокруг переднего края,
  ноги ниже 0,9 м не тронуты, от 0,9 до 1,15 м — плавный переход;
- чайник: левый носик убран (сектор 125…205° от оси, радиус больше корпуса 0,275 м), на картинке носик один — справа;
- кастрюля: передняя и задняя ручки убраны (сектора −95° и 82°, радиус больше корпуса 0,47 м, ниже края 1,875), на картинке ручки только по бокам;
чайник построен заново целиком (корпус с крышкой, дужка, один носик справа), у кастрюли новая оболочка стенки и бортика с ушками по бокам; старое удалено, текстура — с картинки (pots_view.png)."""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted()
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
cen = lambda f: M @ f.calc_center_median()
inb = lambda c, b: b[0] < c.x < b[1] and b[2] < c.y < b[3] and b[4] < c.z < b[5]
# Цельная сетка Tripo при вырезе рвётся осколками, поэтому корпус строится заново оболочкой вращения по замеренному профилю
# (на 4–6 мм больше старого корпуса), а всё старое, что торчит за оболочку в лишних секторах, удаляется — обрывы прячутся под ней.
# Текстура оболочки — pots_view.png (вырезка фронта картинки, 1100 × 500); на самой картинке у чайника тоже два носика,
# а у кастрюли ручка спереди, поэтому берутся только чистые места стенки (переназначение по ширине — remap).
import os
img = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(a[0])), 'pots_view.png')); img.pack()
KC = (-1.373, -0.239); PC = (-0.171, -0.058)
# профиль: (z, r, y на картинке, полоса remap по ширине)
KPROF = [(1.522, 0.258, 410, 0.70), (1.60, 0.252, 371, 0.70), (1.66, 0.254, 341, 0.70), (1.70, 0.240, 321, 0.70), (1.725, 0.227, 308, 0.68),
         (1.745, 0.196, 298, 0.62), (1.758, 0.182, 292, 0.58), (1.765, 0.192, 288, 0.55), (1.778, 0.192, 282, 0.55), (1.79, 0.17, 275, 0.5),
         (1.81, 0.12, 266, 0.4), (1.822, 0.05, 262, 0.15), (1.825, 0.03, 260, 0.12), (1.845, 0.03, 252, 0.12), (1.85, 0.045, 247, 0.15),
         (1.875, 0.04, 239, 0.12), (1.882, 0.0, 236, 0.0)]
PPROF = [(1.562, 0.433, 398, 0.72), (1.60, 0.442, 385, 0.74), (1.70, 0.456, 335, 0.76), (1.76, 0.463, 297, 0.78), (1.788, 0.474, 272, 0.8),
         (1.798, 0.50, 262, 0.8), (1.866, 0.502, 240, 0.8), (1.882, 0.482, 234, 0.8)]
PARTS = [dict(name='чайник', c=KC, prof=KPROF, pic=(157, 110), lo=0.08),
         dict(name='кастрюля', c=PC, prof=PPROF, pic=(698, 204), lo=0.36)]
SEG = 48
def shell_r(prof, z):
    for (z0, r0, *_), (z1, r1, *_) in zip(prof, prof[1:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return None
# старое: чайник целиком (ниже трубы — y < 0,10), у кастрюли — всё, что торчит за оболочку спереди и сзади
def old_kettle(c):
    return math.hypot(c.x - KC[0], c.y - KC[1]) < 0.42 and 1.53 < c.z < 2.06 and c.y < 0.10
def old_pot(c):
    r = math.hypot(c.x - PC[0], c.y - PC[1]); ang = math.degrees(math.atan2(c.y - PC[1], c.x - PC[0])); sr = shell_r(PPROF, c.z)
    return sr is not None and r < 0.7 and r > sr + 0.002 and any(abs((ang - a0 + 180) % 360 - 180) < 35 for a0 in (-95, 82))
kill = [f for f in bm.faces if old_kettle(cen(f)) or old_pot(cen(f))]; bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); print('old removed', len(kill))
nb = bmesh.new(); uvn = nb.loops.layers.uv.new('UVMap')
def uvpx(px, py): return (px / 1100, 1 - py / 500)
for P in PARTS:
    cx, cy = P['c']; prof = P['prof']; pxc, half = P['pic']
    rings = [[nb.verts.new((cx + math.cos(2 * math.pi * k / SEG) * r, cy + math.sin(2 * math.pi * k / SEG) * r, z)) for k in range(SEG)] for z, r, *_ in prof]
    for i in range(len(rings) - 1):
        for k in range(SEG):
            j = (k + 1) % SEG; f = nb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                t = kk / SEG * 6; d = 1 - abs(t % 2 - 1)   # «пила» без шва: три прохода по полосе стенки
                hi = prof[ii][3]; lo = min(P['lo'], hi)
                l[uvn].uv = uvpx(pxc + (lo + (hi - lo) * d) * half, prof[ii][2])
def tube(path, rads, sides, uvf):
    rings = []; n = len(path)
    for i, p in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)); u = t.cross(a).normalized(); v = t.cross(u)
        rings.append([nb.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides)) * rads[i]) for k in range(sides)])
    for i in range(n - 1):
        for k in range(sides):
            j = (k + 1) % sides; f = nb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uvn].uv = uvpx(*uvf(ii / (n - 1), kk / sides))
    for rg in (rings[0], rings[-1]):
        f = nb.faces.new(rg)
        for l in f.loops: l[uvn].uv = uvpx(*uvf(0.5, 0.5))
def arc(c, r, a0, a1, n): return [Vector((c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 0, c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)]
# дужка чайника — в плоскости xz через ось, как на картинке; текстура — тёмная дужка на картинке (около 232, 240)
Y = KC[1]; xl, xr = KC[0] - 0.19, KC[0] + 0.19
hp = [Vector((xl, 0, 1.772)), Vector((xl - 0.004, 0, 1.86))] + arc((xl + 0.06, 1.905), 0.064, 180, 90, 5) + arc((xr - 0.06, 1.905), 0.064, 90, 0, 5) + [Vector((xr + 0.004, 0, 1.86)), Vector((xr, 0, 1.772))]
hp = [Vector((p.x, Y, p.z)) for p in hp]
tube(hp, [0.016] * len(hp), 8, lambda t, a: (226 + 10 * a, 236 + 10 * t))
# носик справа: от корпуса к кончику, сужается; текстура — носик на картинке (250…300, 330…280)
ang = math.radians(-14); dirv = Vector((math.cos(ang), math.sin(ang), 0))
b0 = Vector((KC[0], KC[1], 1.635)) + dirv * 0.17; b1 = Vector((KC[0], KC[1], 1.80)) + dirv * 0.355
sp = [b0.lerp(b1, i / 6) + Vector((0, 0, 0.012 * math.sin(math.pi * i / 6))) for i in range(7)]
tube(sp, [0.048 - 0.026 * i / 6 for i in range(7)], 10, lambda t, a: (255 + 40 * t + 6 * math.cos(2 * math.pi * a), 328 - 45 * t))
# ушки кастрюли по бокам, под бортиком, как на картинке; текстура — тёмная стенка (около 600, 350)
for A in (0, 180):
    pts = []
    for aa, rr in ((-16, 0.44), (-14, 0.49), (-10, 0.535), (0, 0.552), (10, 0.535), (14, 0.49), (16, 0.44)):
        q = math.radians(A + aa); pts.append(Vector((PC[0] + rr * math.cos(q), PC[1] + rr * math.sin(q), 1.79)))
    tube(pts, [0.014] * len(pts), 8, lambda t, a: (590 + 20 * t, 345 + 10 * a))
bmesh.ops.recalc_face_normals(nb, faces=nb.faces[:])
for f in nb.faces: f.smooth = True
me = bpy.data.meshes.new('pots'); nb.to_mesh(me); sh = bpy.data.objects.new('pots', me); bpy.context.scene.collection.objects.link(sh)
m2 = bpy.data.materials.new('pots'); m2.use_nodes = True; me.materials.append(m2); t2 = m2.node_tree.nodes.new('ShaderNodeTexImage'); t2.image = img
b2 = m2.node_tree.nodes['Principled BSDF']; m2.node_tree.links.new(t2.outputs['Color'], b2.inputs['Base Color']); b2.inputs['Roughness'].default_value = 0.6
# стол
ang = math.atan2(1.35 - 1.22, 1.0); piv = Vector((0, -1.0, 1.22)); R = Matrix.Rotation(-ang, 3, 'X'); n = 0
for v in bm.verts:
    w = M @ v.co
    if not (0.33 < w.x < 2.0 and -1.15 < w.y < 0.40 and w.z > 0.9): continue
    if w.x < 0.45 and w.z > 1.38: continue
    t = min(1, (w.z - 0.9) / 0.25); t = t * t * (3 - 2 * t)
    r = piv + R @ (w - piv); v.co = Mi @ (w.lerp(r, t)); n += 1
print('table verts', n, 'angle', round(math.degrees(ang), 1))
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bm.to_mesh(ob.data); ob.data.update()
sh.matrix_world = M.copy(); me.transform(Mi)
for o in bpy.context.scene.objects: o.select_set(False)
sh.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join(); bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)
