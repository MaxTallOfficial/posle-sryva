"""Строитель ур. 2: гусеницы, стрела-рукоять-ковш, голова; вылет стрелы по приёмке (Y ×0,85).
art/source/lib/brun.sh art/source/tripo/worker_builder_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import builder
builder('worker_builder_2', track_x=0.335, track_z=0.59, B=(0, 0.15, 0.85), E=(0, 0.01, 1.52), K=(0, -0.93, 0.70),
        arm_box=(-0.45, -0.06, 0.66, 0.30, 0.86, 0.30), head_lo=(-0.45, 0.33, 1.535), head_hi=(0.45, 1.15, 2.1),
        slot=(0, 1.17, 1.1), tip=(0, -1.39, 0.05), sy=0.85)
