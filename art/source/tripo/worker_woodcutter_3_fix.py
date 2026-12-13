"""Дровосек ур. 3: колёса, рука Arm_1-Arm_2-Coupling, голова; точки.
art/source/lib/brun.sh art/source/tripo/worker_woodcutter_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import woodcutter
woodcutter('worker_woodcutter_3', {'Wheel_FL': (-0.265, -0.05, 0.14, 0.14), 'Wheel_FR': (0.24, -0.05, 0.14, 0.14),
        'Wheel_RL': (-0.315, 0.62, 0.20, 0.195), 'Wheel_RR': (0.315, 0.62, 0.20, 0.195)},
        neck_z=1.22, sh_y=0.07, el_y=-0.51, cp_y=-0.68, cp_z=0.82, el_z=0.99, back_y=0.62, new_slot=False)
