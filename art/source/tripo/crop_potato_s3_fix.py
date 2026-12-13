"""crop_potato_s3 (приёмка 13): новый высокий куст из принятой пользователем картинки, стебли и листья как на ней.
Куст был веером (глубина 0,41 при норме 0,6): куст равномерно растянут по Y до 0,6 — передние и
задние стебли расходятся дальше. art/source/lib/brun.sh art/source/tripo/crop_potato_s3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'crop_potato_s3'
root, bm, mat, pts = start(ID)


lo, hi = bounds(bm)
cy = (lo.y + hi.y) / 2
S = 0.6 / (hi.y - lo.y)                    # равномерно по Y: стебли расходятся вперёд и назад, листья без изломов
for v in bm.verts:
    v.co.y = (v.co.y - cy) * S
node(bm, 'Body', [mat], root, (0, 0, 0))
finish13(ID, root)
