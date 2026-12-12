"""Шкафчик: убрать перекос, 0,8 × 0,5 × 1,85, дверцы `door_l`, `door_r` на внешних петлях, внутри темно.

art/source/lib/brun.sh art/source/tripo/loot_locker_fix.py IN.glb OUT.glb   (после finish.py)
Щелей в каждой решётке уже четыре (пятая есть только на картинке) — текстура не правится."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
import loot_kit as k

body, out = k.load()
k.straighten(body, shear=True)
k.ground(body)
lo, hi = k.bounds(body)
sx, sy = 0.8 / (hi.x - lo.x), 0.5 / (hi.y - lo.y)
body.data.transform(Matrix.Diagonal((sx, sy, 1.85 / (hi.z - lo.z), 1)))

front = -0.14 * sy                        # всё перед этой глубиной — фасад
left, mid, right = -0.307 * sx, 0.001 * sx, 0.308 * sx
low, top = 0.121, 1.779
for co, no in (((left, 0, 0), (1, 0, 0)), ((right, 0, 0), (1, 0, 0)), ((mid, 0, 0), (1, 0, 0)),
               ((0, 0, low), (0, 0, 1)), ((0, 0, top), (0, 0, 1))):
    k.bisect(body, co, no, only=lambda f: f.calc_center_median().y < front)

paint = k.Paint('loot_locker', {'inside': (0.07, 0.072, 0.065),
                                'metal': k.sample(body, lambda c, n: abs(n.x) > 0.9 and 0.4 < c.z < 1.4)})
face = -0.2 * sy
doors = []
for name, x0, x1, hinge in (('door_l', left, mid, left), ('door_r', mid, right, right)):
    door = k.take(body, lambda c, n: c.y < front and x0 < c.x < x1 and low < c.z < top, name)
    y = -0.163 * sy                        # изнанка дверцы — за дном щелей
    plate = k.mesh('plate', [k.quad(paint, 'inside', (x1, y, low), (x0, y, low), (x0, y, top), (x1, y, top))], paint.mat)
    plate.data.uv_layers[0].name = door.data.uv_layers[0].name
    door = k.join([door, plate], name)
    doors.append((door, Vector((hinge, face - 0.012, (low + top) / 2))))

hole = k.mesh('hole', k.box(paint, 'inside', (left + 0.004, -0.15 * sy, low + 0.004), (right - 0.004, 0.2 * sy, top - 0.004),
                            skip=('-y',))
              # откосы от фасада в глубину
              + [k.quad(paint, 'inside', *p) for p in (
                  ((left, face, low), (left, -0.15 * sy, low), (left, -0.15 * sy, top), (left, face, top)),
                  ((right, -0.15 * sy, low), (right, face, low), (right, face, top), (right, -0.15 * sy, top)),
                  ((left, face, top), (left, -0.15 * sy, top), (right, -0.15 * sy, top), (right, face, top)),
                  ((left, -0.15 * sy, low), (left, face, low), (right, face, low), (right, -0.15 * sy, low)))],
              paint.mat)
hole.data.uv_layers[0].name = body.data.uv_layers[0].name
body = k.join([body, hole], 'Body')
for door, at in doors:
    k.pivot(door, at)
k.save(out)
