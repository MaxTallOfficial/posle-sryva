"""Носильщик ур. 3: колёса и голова-камера отдельными узлами, точки BatterySlot, CargoTop.
art/source/lib/brun.sh art/source/tripo/worker_porter_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import porter
porter('worker_porter_3', {'Wheel_FL': (-0.49, -0.72, 0.24, 0.245), 'Wheel_FR': (0.43, -0.70, 0.24, 0.245),
        'Wheel_RL': (-0.43, 0.66, 0.23, 0.235), 'Wheel_RR': (0.46, 0.73, 0.23, 0.235)},
       head_lo=(-0.32, -1.1, 1.04), head_hi=(0.12, -0.735, 1.335), slot=(0.25, 0.62, 0.72), cargo=(-0.02, 0.0, 1.55))
