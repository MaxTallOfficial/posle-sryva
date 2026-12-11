"""Ворота на дорогу gate_junk_road: собраны заново из простых тел, фактуры — с картинки (concept.png);
узел leaf (створка, ось — по оси петель на левом столбе); точки use, snap_l, snap_r.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «Привязка», решение q-014): 4,5 × 0,50 × 2,62 м, 418 тр.:
столбы выше и толще нужного, створка слита со столбами, петель как узла нет.
Что сделано (всё заново, сетка Tripo не используется):
- столбы 0,25 × 0,25 × 1,8 м с фаской, оси на ±2,125 м (0,125 м от торцов), проём 4,0 м — как у fence_junkyard;
  фактура бетона — с лицевой грани левого столба картинки, верх — с его торца;
- створка 3,97 м (от оси петель −1,985 до +1,985: у правого столба зазор 1,5 см) из гнутой трубы Ø 9 см
  со скруглёнными углами, от 0,15 до 1,6 м, пустая внутри; фактура трубы — с верхней трубы картинки;
- две петли на левом столбе (0,45 и 1,35 м): штыри со стаканами — в Body, хомуты на створке — в leaf;
  ось leaf — по оси петель (x −1,985, середина глубины), поворот вокруг Z, дуга радиусом 3,97 м свободна;
- точка use — перед серединой створки на земле (1 м), snap_l/snap_r — на осях столбов на земле.
brun.sh finish.py gate_junk_road → brun.sh gate_junk_road_fix.py IN.glb OUT.glb (IN — ради корня и материала)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b6_kit import *
from fix_kit import cbox, cyl, box, tube

ID = 'gate_junk_road'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)
PX, PW, H = 2.125, 0.125, 1.8                                  # ось столба, полуширина столба, высота
XI = PX - PW                                                    # внутренняя грань столба (проём 4,0 м)
XH, Z0, Z1, R = -1.985, 0.15, 1.60, 0.045                        # ось петель, створка: низ, верх, радиус трубы

A = Atlas(1024)
A.put('post', (0, 0, 256, 1024), crop(C, 60, 300, 160, 800, 256, 1024))
A.put('ptop', (256, 0, 512, 256), crop(C, 60, 240, 160, 280, 256, 256))
A.put('bar', (256, 256, 1024, 320), rect(C, (200, 320), (1050, 478), (200, 334), (1050, 492), 768, 64))
A.fill('hinge', (512, 320, 544, 352), np.median(crop(C, 122, 370, 178, 450, 8, 8).reshape(-1, 3), 0))

def post(x):
    b = newbm(); F = cbox(b, (x - PW, -PW, 0), (x + PW, PW, H), 0.015)
    for f in F:
        ax = axis_of(f)
        if ax == 'z+': A.proj(b, [f], 'ptop', lambda p: ((p.x - x + PW) / (2 * PW), (p.y + PW) / (2 * PW)))
        elif ax[0] == 'y': A.proj(b, [f], 'post', lambda p: ((p.x - x + PW) / (2 * PW), 1 - p.z / H))
        else: A.proj(b, [f], 'post', lambda p: ((p.y + PW) / (2 * PW), 1 - p.z / H))
    return b

B = post(-PX); P2 = post(PX)
bm2 = bpy.data.meshes.new('tmp'); P2.to_mesh(bm2); B.from_mesh(bm2); bpy.data.meshes.remove(bm2)
# петли: штырь со стаканом на внутренней грани левого столба
for zh in (0.45, 1.35):
    r = cyl(B, (XH, 0, zh - 0.07), (XH, 0, zh + 0.07), 0.022, 8); A.proj(B, list(r[0]) + list(r[1]), 'hinge', lambda p: (0.5, 0.5))
    F = box(B, (-XI - 0.001, -0.012, zh - 0.05), (XH, 0.012, zh + 0.05)); A.proj(B, F, 'hinge', lambda p: (0.5, 0.5))

# створка: гнутая труба
L = newbm(); x0, x1, rc = XH + 0.05, -XH - R, 0.12
path = []
corners = [(x1, Z0, -math.pi / 2), (x1, Z1, 0), (x0, Z1, math.pi / 2), (x0, Z0, math.pi)]
for cx, cz, a0 in corners:
    ccx = cx - math.copysign(rc, cx - (x0 + x1) / 2); ccz = cz - math.copysign(rc, cz - (Z0 + Z1) / 2)
    for k in range(4): t = a0 + k * (math.pi / 2) / 3; path.append(Vector((ccx + rc * math.cos(t), 0, ccz + rc * math.sin(t))))
M = Vector(((x0 + x1) / 2, 0, Z0)); path = [M] + path + [M.copy()]   # шов в середине низа: касательные совпадают
r = tube(L, path, R, 6, False)
LL = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))
A.proj(L, list(r[0]), 'bar', lambda p: ((p.x - x0) / (x1 - x0) if abs(p.z - Z0) < 0.2 or abs(p.z - Z1) < 0.2 else (p.z - Z0) / (Z1 - Z0), 0.5 + p.y / 0.1))
bmesh.ops.remove_doubles(L, verts=L.verts, dist=1e-4)
for zh in (0.45, 1.35):                                         # хомуты петель: от стакана к трубе
    F = box(L, (XH + 0.02, -0.015, zh - 0.03), (x0 + 0.01, 0.015, zh + 0.03)); A.proj(L, F, 'hinge', lambda p: (0.5, 0.5))
A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, {'Body': (B, (0, 0, 0)), 'leaf': (L, (XH, 0, 0))},
      {'use': (0, -1.0, 0), 'snap_l': (-PX, 0, 0), 'snap_r': (PX, 0, 0)}, OUT)
