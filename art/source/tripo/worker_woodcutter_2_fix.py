"""Дровосек ур. 2: колёса, рука Arm_1-Arm_2-Coupling, голова; гнездо батареи сзади по центру (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_woodcutter_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import woodcutter
woodcutter('worker_woodcutter_2', {'Wheel_FL': (-0.25, -0.05, 0.15, 0.145), 'Wheel_FR': (0.245, -0.05, 0.15, 0.145),
        'Wheel_RL': (-0.315, 0.67, 0.205, 0.20), 'Wheel_RR': (0.315, 0.67, 0.205, 0.20)},
        neck_z=1.215, sh_y=0.07, el_y=-0.54, cp_y=-0.72, cp_z=0.875, el_z=1.03, back_y=0.66, new_slot=True)
