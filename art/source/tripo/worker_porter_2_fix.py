"""Носильщик ур. 2: колёса и голова-камера отдельными узлами, точки BatterySlot, CargoTop.
art/source/lib/brun.sh art/source/tripo/worker_porter_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import porter
porter('worker_porter_2', {'Wheel_FL': (-0.385, -0.59, 0.22, 0.225), 'Wheel_FR': (0.38, -0.535, 0.22, 0.225),
        'Wheel_RL': (-0.38, 0.52, 0.22, 0.225), 'Wheel_RR': (0.40, 0.56, 0.22, 0.225)},
       head_lo=(-0.27, -0.95, 0.83), head_hi=(0.1, -0.52, 1.15), slot=(0.15, 0.6, 0.5), cargo=(0.0, 0.05, 1.27))
