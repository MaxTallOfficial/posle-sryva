"""Носильщик ур. 1: колёса и голова-камера отдельными узлами, точки BatterySlot, CargoTop.
art/source/lib/brun.sh art/source/tripo/worker_porter_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import porter
porter('worker_porter_1', {'Wheel_FL': (-0.385, -0.55, 0.22, 0.23), 'Wheel_FR': (0.385, -0.515, 0.22, 0.23),
        'Wheel_RL': (-0.33, 0.58, 0.22, 0.23), 'Wheel_RR': (0.40, 0.595, 0.22, 0.23)},
       head_lo=(-0.2, -0.95, 0.895), head_hi=(0.25, -0.55, 1.25), slot=(0.17, 0.57, 0.5), cargo=(0.02, 0.05, 1.27))
