"""Строитель ур. 1: гусеницы, стрела-рукоять-ковш, голова; добавлены цилиндр подъёма и тяга ковша (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_builder_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import builder
builder('worker_builder_1', track_x=0.365, track_z=0.565, B=(0, 0.07, 0.80), E=(0, -0.19, 1.20), K=(0, -0.70, 0.66),
        arm_box=(-0.45, -0.20, 0.62, 0.20, 0.82, 0.22), head_lo=(-0.28, 0.05, 1.575), head_hi=(0.28, 0.68, 2.1),
        slot=(0, 0.92, 0.9), tip=(0, -1.19, 0.05), links=True)
