"""tool_pick_stone — приёмка 2026-12-12: камни-головка 0,61 м при 0,4. Оба камня укорочены к середине,
обмотка и ручка не тронуты. art/source/lib/brun.sh art/source/tripo/tool_pick_stone_fix.py"""
import sys, os, math
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY, TOTAL, RS = 'tool_pick_stone', 0.4, 0.06   # ширина головки по записи; полуширина обмотки
o = N.load(KEY)
body = o['Body']
head = [body.matrix_world @ v.co for v in body.data.vertices if (body.matrix_world @ v.co).z > 0.2]
ymin, ymax = min(p.y for p in head), max(p.y for p in head)
k = (TOTAL - 2 * RS) / (-ymin - RS + ymax - RS)


def shorten(p):
    if p.z > 0.2 and abs(p.y) > RS:
        p.y = math.copysign(RS + (abs(p.y) - RS) * k, p.y)
    return p


for ob in o.values():
    N.deform(ob, shorten)
print('PICK k', round(k, 3))
N.save(KEY)
