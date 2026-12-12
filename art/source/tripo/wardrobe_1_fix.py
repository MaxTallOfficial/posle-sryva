"""Гардероб, ур. 1 (wardrobe_1): створки шкафчика door_l / door_r — узлы на петлях, вешалки с одеждой — узел hangers,
точки use, mirror, rail, bubble.

Что было (2026-12-11, после finish.py): одна сетка — створки и вешалки не отделить. Шкафчик у Tripo повёрнут на ~4°
вокруг Z; левая створка закрыта, правая приоткрыта на ~51° (внутри полки Tripo), вешалки на штанге справа.
Замеры (лучи спереди по finish-модели):
- лицо шкафчика y = −0,333 у x = −1,19, поворот 4°; левая створка x −1,175…−0,705, z 0,455…1,935;
- правая створка: ось петли (−0,245; −0,271), лицевой угол свободной кромки (−0,50; −0,582), z 0,455…1,935,
  ширина у Tripo 0,40 при проёме 0,46;
- штанга: ось z 1,557, y ≈ 0,26, x −0,08…1,36; одежда x 0,075…1,22, низ ≥ 0,5; ботинки z < 0,38.
Что сделано:
- левая створка вырезана по контуру (рез в слое у лица), сзади толщина 3 см; в корпусе за ней — полость 0,5 м
  с тёмными стенками (цвет полости Tripo);
- правая створка отрезана у петли, повёрнута в закрытое положение и растянута до ширины проёма (×1,14);
  поворот узла door_r = приоткрытость с картинки (51°), закрытая — поворот 0;
- вешалки с одеждой отрезаны под штангой (крючки остаются на штанге), узел hangers с началом на оси штанги;
- точки: use — 0,6 м перед лицом шкафчика; mirror — на внутренней стороне правой створки (ТЗ §7), дочерняя door_r;
  rail — ось штанги посередине; bubble — над шкафом. Точки door_l/door_r — это начала узлов-створок (оси петель).
brun.sh wardrobe_1_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, UVSource, cut, cap, check_open, set_body, node
from fix_kit import point, finish
from wardrobe_kit import Frame, door_closed, door_ajar, hangers, door_node, mirror_point, settle_door, trim_body, scale_height, swing_hits, _bvh_body

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'wardrobe_1'); mat = body.data.materials[0]; src = UVSource(bm)

F = Frame((-1.19, -0.333, 0), 4.0)
Z0, Z1 = 0.455, 1.935
DL = door_closed(bm, F, -1.175 + 1.19, -0.705 + 1.19, Z0, Z1, src, (-0.95, -0.33, 1.2), (-0.6, 0.28, 1.2), depth=0.5)
DR, pivR, angR, WR = door_ajar(bm, F, (-0.245, -0.271), (-0.50, -0.582), Z0 - 0.01, Z1 + 0.005, src, 'r', fit=0.46)
H = hangers(bm, (0.075, 1.22, -0.4, 0.7, 0.45), 1.505)

cap(bm, name='body'); check_open('body', bm); set_body(body, bm)
pivL = F.wld((-1.175 + 1.19, 0, Z0))
oL = door_node(DL, 'door_l', pivL, mat, root)
oR = door_node(DR, 'door_r', pivR, mat, root, angR)
RAIL = Vector((0.67, 0.26, 1.557))
node(H, 'hangers', [mat], root, RAIL); print('PIVOT hangers', list(RAIL))

front = F.wld((0.47, 0, 0))                                   # середина лица шкафчика
point('use', root, (round(front.x, 3), round(front.y - 0.6, 3), 0))
point('rail', root, RAIL)
point('bubble', root, (0, 0.05, 2.354 + 0.3))
bpy.context.view_layer.update()
settle_door(body, oL, -1, F, -1); settle_door(body, oR, 1, F, 1)
mirror_point(oR, F, 'r', WR, Z1 - Z0)
scale_height(root, 2.0)                       # высота по записи 2.0 м, ширина и глубина как есть
for d in [o for o in bpy.data.objects if o.name.startswith('door')]:
    print('SWING after height', d.name, swing_hits(_bvh_body(body), d, -1 if d.name.startswith('door_l') else 1, angles=range(5, 101, 5)) or 'чисто')
trim_body(body)
oR.rotation_euler = (0, 0, 0)  # в файле дверцы закрыты, открывает игра (close_default.py)
finish(OUT)
