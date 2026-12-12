"""Гардероб, ур. 2 (wardrobe_2): створки серого шкафчика door_l / door_r и синего door_l2 / door_r2 — узлы на петлях,
вешалки с одеждой — узел hangers; точки use, mirror, rail, rack_1, rack_2, bubble.

Что было (2026-12-11, после finish.py): одна сетка. Серый шкафчик (№ 07): левая створка закрыта, правая приоткрыта на
~57° (внутри полки Tripo); синий шкафчик закрыт, две створки; справа штанга с четырьмя вещами и пустой вешалкой,
под ней ботинки; слева щит с каской, разгрузкой и двумя контурами стволов.
Замеры (лучи спереди по finish-модели):
- серый: лицо y = −0,110 у x = −0,885 (низ), поворот 3°, верх наклонён вперёд 1,7°; левая створка x −0,875…−0,578,
  z 0,20…1,335; правая: ось петли (−0,265; −0,13), угол свободной кромки (−0,43; −0,405), z 0,235…1,335, ширина 0,32;
- синий: лицо y = −0,105 у x = −0,185, поворот −1,3°, наклон вперёд 1,3°; створки x −0,185…0,05…0,305, z 0,24…1,32;
- штанга: ось z 1,30, y ≈ 0,095; одежда x 0,40…1,28, низ ≥ 0,39; ботинки z < 0,34; щит: контуры стволов x −1,27 и −1,12.
Что сделано: как в wardrobe_1_fix.py (створки вырезаны по контуру, полость с тёмными стенками, приоткрытая створка
повёрнута в закрытое положение, поворот узла = приоткрытость с картинки; ось петли сдвинута наружу и вперёд, пока ход
0…100° не станет чистым); синий шкафчик — створки door_l2 и door_r2 (в записи только door_l2 — «створки второго
шкафа», правая створка отдельным узлом door_r2 добавлена, чтобы открывались обе).
Точки: use — 0,6 м перед лицом шкафчиков (по середине двух); mirror — на внутренней стороне door_r; rail — ось штанги;
rack_1/rack_2 — по контурам стволов на щите; bubble — над шкафом.
brun.sh wardrobe_2_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, UVSource, cut, cap, check_open, set_body, node
from fix_kit import point, finish
from wardrobe_kit import purge_openings, Frame, door_closed, door_ajar, door_pair, hangers, door_node, mirror_point, settle_door, trim_body, scale_height, swing_hits, _bvh_body

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'wardrobe_2'); mat = body.data.materials[0]; src = UVSource(bm)
DARK = (-0.5, 0.27, 0.9)
FRONT = 0.07                                   # лицо створок Tripo уходит за 1,5 см — берём слой 7 см

F = Frame((-0.885, -0.110, 0), 3.0, -1.7)
Z0, Z1 = 0.20, 1.335
DL = door_closed(bm, F, 0.01, 0.307, Z0, Z1, src, (-0.75, -0.14, 0.9), DARK, depth=0.38, front=0.045, purge=True)
DR, pivR, angR, WR = door_ajar(bm, F, (-0.265, -0.13), (-0.43, -0.405), 0.235, Z1, src, 'r',
                              edge=0.307 + 0.006)   # свободная кромка закрытой — в 6 мм от левой створки

FB = Frame((-0.185, -0.105, 0), -1.3, -1.3)
ZB0, ZB1 = 0.24, 1.32
DL2, DR2 = door_pair(bm, FB, 0.0, 0.235, 0.49, ZB0, ZB1, src, (0.0, -0.12, 0.9), DARK, depth=0.38, front=FRONT, purge=True)

inb = lambda c: 0.36 < c.z < 1.255 and -0.4 < c.y < 0.5
cut(bm, (0.425, 0, 0), (1, 0, 0), lambda c: inb(c) and abs(c.x - 0.425) < 0.05)
H = hangers(bm, (0.425, 1.30, -0.4, 0.5, 0.36), 1.255)

cap(bm, name='body'); purge_openings(bm); check_open('body', bm); set_body(body, bm)
oL = door_node(DL, 'door_l', F.wld((0.01, 0, Z0)), mat, root)
oR = door_node(DR, 'door_r', pivR, mat, root, angR)
oL2 = door_node(DL2, 'door_l2', FB.wld((0.0, 0, ZB0)), mat, root)
oR2 = door_node(DR2, 'door_r2', FB.wld((0.49, 0, ZB0)), mat, root)
RAIL = Vector((0.86, 0.095, 1.30))
node(H, 'hangers', [mat], root, RAIL); print('PIVOT hangers', list(RAIL))
settle_door(body, oL, -1, F, -1); settle_door(body, oR, 1, F, 1)
settle_door(body, oL2, -1, FB, -1); settle_door(body, oR2, 1, FB, 1)

point('use', root, (-0.29, -0.72, 0))
mirror_point(oR, F, 'r', WR, Z1 - 0.235)
point('rail', root, RAIL)
point('rack_1', root, (-1.27, -0.10, 0.73)); point('rack_2', root, (-1.12, -0.10, 0.73))
point('bubble', root, (0, 0.0, 1.671 + 0.3))
scale_height(root, 2.1)                       # высота по записи 2.1 м, ширина и глубина как есть
for d in [o for o in bpy.data.objects if o.name.startswith('door')]:
    print('SWING after height', d.name, swing_hits(_bvh_body(body), d, -1 if d.name.startswith('door_l') else 1, angles=range(5, 101, 5)) or 'чисто')
trim_body(body)
oR.rotation_euler = (0, 0, 0)  # в файле дверцы закрыты, открывает игра (close_default.py)
finish(OUT)
