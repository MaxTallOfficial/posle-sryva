"""Бортик грядки пересобран (приёмка 56: сетка перекошена, высота ×2,2, голубая краска потеряна):
4 стенки и 4 угловых столбика 1,5 × 1,5 × 0,22 м. Передняя стенка — одна широкая серая доска (fix_ru), остальные — по две
доски. Фактура — грани с картинки: спереди серая, справа две доски, сзади свежая коричневая, слева голубая краска.
art/source/lib/brun.sh art/source/tripo/bed_border_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_build import *

root = begin('bed_border')
mat, R = atlas('bed_border', (1024, 768), {
    'front': ((0, 0, 1024, 160), [(100, 642), (700, 862), (700, 985), (100, 762)], 1.16),
    'right': ((0, 160, 1024, 320), [(724, 842), (1180, 522), (1180, 652), (724, 972)], 1.14),
    'back': ((0, 320, 1024, 480), [(613, 314), (1030, 464), (1030, 576), (613, 440)], 1.08),
    'left': ((0, 480, 1024, 640), [(232, 500), (522, 315), (522, 434), (232, 618)], 1.3),
    'post': ((0, 640, 128, 768), [(538, 322), (588, 326), (588, 452), (538, 448)], 1.1),
    'end': ((128, 640, 256, 768), [(652, 764), (695, 744), (738, 764), (696, 786)], 1.1),
})
bm = new_bm()
T, H, W = 0.045, 0.22, 0.75
# (имя фактуры, lo, hi по длине/толщине, число досок)
walls = [('front', (-W, -W), (W, -W + T), 1), ('back', (-W, W - T), (W, W), 2),
         ('left', (-W, -W + T), (-W + T, W - T), 2), ('right', (W - T, -W + T), (W, W - T), 2)]
for nm, (x0, y0), (x1, y1), n in walls:
    for k in range(n):
        h = (H - 0.006 * (n - 1)) / n
        z0 = k * (h + 0.006)
        b = rbox((x0, y0, z0), (x1, y1, z0 + h), bev=0.009, jitter=0.0025)
        t0, t1 = (0, 1) if n == 1 else ((0.5, 1) if k == 0 else (0, 0.5))
        along = 'front' if x1 - x0 > y1 - y0 else 'right'
        sides = {'front': nm, 'back': nm, 'left': 'post', 'right': 'post', 'top': nm, 'bottom': nm} if along == 'front' else \
                {'left': nm, 'right': nm, 'front': 'post', 'back': 'post', 'top': nm, 'bottom': nm}
        sub = {'all': (0, t0, 1, t1), 'top': (0, t0, 1, t0 + 0.12), 'bottom': (0, t1 - 0.1, 1, t1)}
        for s in ('front', 'back') if along == 'right' else ('left', 'right'):
            sub[s] = (0, 0, 1, 1)
        uv_box(b, R, sides, sub=sub)
        join(bm, b)
for sx in (-1, 1):
    for sy in (-1, 1):
        cx, cy = sx * (W - T - 0.043), sy * (W - T - 0.043)
        b = rbox((cx - 0.045, cy - 0.045, 0), (cx + 0.045, cy + 0.045, H - 0.004), bev=0.011, jitter=0.002)
        uv_box(b, R, {'all': 'post', 'top': 'end'})
        join(bm, b)
mesh(bm, 'Body', mat, root)
finish_build('bed_border', root)
