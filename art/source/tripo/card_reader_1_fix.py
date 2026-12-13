"""card_reader_1 (приёмка 13 и fix_ru): ящик построен заново ровным, фактура вырезками с картинки.
Сырой ящик сужался кверху и заваливался назад. Здесь: спина вертикальная и плоская (встаёт к стене), ширина 0,4,
фонарь Ø0,08 с ободом 0,1 (узел lamp), щель 0,27 на середине ящика, труба Ø0,05 вровень со спиной без хомута и
колпака, общая высота 0,6. art/source/lib/brun.sh art/source/tripo/card_reader_1_fix.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'card_reader_1'
root, old, mat, pts = start(ID)
old.free()

ci = bpy.data.images.load(f'{ART}/concept/tripo/{ID}/concept.png')
W, Hc = ci.size
C = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, W, 4)[::-1, :, :3]


def paint_tile(w, h):
    """краска ящика: полосы боковой грани картинки, уложенные рядом зеркально (без вытягивания)"""
    strip = C[600:1070, 834:926]
    row = np.concatenate([strip, strip[:, ::-1], strip, strip[::-1]], axis=1)
    ys = (np.linspace(0, 1, h) * (row.shape[0] - 1)).astype(int)
    xs = (np.linspace(0, 1, w) * (row.shape[1] - 1)).astype(int)
    return row[ys][:, xs]


mr, R = concept(ID, {'stripes': [(345, 956), (784, 1004), (783, 1146), (345, 1090)],
                     'edge': (322, 520, 338, 900), 'metal': (600, 270, 700, 388),
                     'frame': [(362, 753), (756, 805), (752, 822), (358, 770)],
                     'glass': (482, 575, 615, 720), 'dark': (400, 822, 560, 845)},
                painted={'paint': paint_tile}, rough=0.62)

bm = new_bm()


def body_box(lo, hi, ch, face='paint', edge='edge'):
    p = prism(lo, hi, ch)
    uv_box(p, R, {'all': face})
    p.normal_update()
    uv_one(p, R, edge, faces=[f for f in p.faces if max(abs(c) for c in f.normal) < 0.93])
    join(bm, p)


def part(p, name, project=True):
    bmesh.ops.recalc_face_normals(p, faces=p.faces[:])
    p.normal_update()
    if project:
        uv_box(p, R, {'all': name})
    join(bm, p)


FY, BY = -0.082, 0.1                              # передняя стенка и плоская спина
body_box((-0.2, FY, 0.0), (0.2, BY, 0.45), 0.018)
# щель: рамка 0,27 × 0,08 из четырёх брусков, внутри тёмное дно
for lo, hi in (((-0.135, FY - 0.026, 0.247), (0.135, FY, 0.268)), ((-0.135, FY - 0.026, 0.188), (0.135, FY, 0.209)),
               ((-0.135, FY - 0.026, 0.207), (-0.111, FY, 0.249)), ((0.111, FY - 0.026, 0.207), (0.135, FY, 0.249))):
    body_box(lo, hi, 0.004, face='frame', edge='frame')
part(prism((-0.113, FY - 0.003, 0.207), (0.113, FY + 0.002, 0.249)), 'dark')
# планка с косыми полосами
part(prism((-0.17, FY - 0.01, 0.036), (0.17, FY + 0.002, 0.135), 0.004), 'stripes')
# обод фонаря (стекло — отдельный узел)
LZ = 0.45 - 0.06
part(lathe((0, FY, LZ), [(0.05, 0.002), (0.05, -0.016), (0.047, -0.02), (0.042, -0.02), (0.039, -0.008)],
           24, R, 'metal', caps=False, axis='y'), 'metal')
# труба на крышке
PY = BY - 0.03
part(lathe((0, PY, 0.447), [(0.03, 0.0), (0.03, 0.022), (0.025, 0.025)], 16, R, 'metal', axis='z'), 'metal')
part(lathe((0, PY, 0.465), [(0.025, 0.0), (0.025, 0.135)], 16, R, 'metal', axis='z'), 'metal')
node(bm, 'Body', [mr], root, (0, 0, 0))

glass = lathe((0, FY, LZ), [(0.041, -0.008), (0.04, -0.019), (0.034, -0.028), (0.024, -0.035), (0.012, -0.0385),
                            (0.001, -0.0395)], 20, R, 'glass', axis='y')
bmesh.ops.recalc_face_normals(glass, faces=glass.faces[:])
glass.normal_update()
uv_box(glass, R, {'all': 'glass'})
node(glass, 'lamp', [mr], root, (0, FY - 0.02, LZ))

empty('card_slot', root, (0, FY - 0.028, 0.228))
empty('use', root, (0, -0.6, 0))                  # где стоит герой: на земле перед приёмником
finish13(ID, root)
