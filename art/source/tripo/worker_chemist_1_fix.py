"""Химик, уровень 1 (worker_chemist_1): узлы Arm_L/R, Leg_L/R → Knee_L/R, HeadPivot; точки BatterySlot, SteamOut.

Что было не так (приёмка 2026-12-13): сетка цельная; гнезда батареи нет — в спине бака над змеевиком вырезана ниша
с тёмным металлом внутри и стальной рамкой с заклёпками; колбы были непрозрачными — стекло (FlaskGlass).
brun.sh worker_chemist_1_fix.py   (сам гоняет finish.py из raw.glb → art/export и concept <id>.glb)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *

ident = 'worker_chemist_1'
root, body, bm, mat, src = start(ident)
mats = [mat, dark_mat(), glass_mat('FlaskGlass', (0.74, 0.84, 0.88, 0.38))]
recess(bm, mats, (-0.11, 0.47, 1.16), (0.11, 0.72, 1.30))
rim(bm, -0.11, 0.11, 1.16, 1.30, 0.03, 0.50, 0.595, src.at((0.39, 0.2, 1.3)), src.at((0.0, 0.57, 1.35)))
chemist_parts(ident, root, body, bm, mats)
empty('BatterySlot', root, (0, 0.54, 1.23))
done(ident, root, body, bm, mats)
