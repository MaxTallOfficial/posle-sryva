"""Рыбак ур. 1: удочка повернута вперёд-вверх, узлы, точки; отражён по X (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_fisher_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import fisher
fisher('worker_fisher_1', pivot=(-0.45, 0.31, 1.035), tip=(-0.70, -0.78, 1.96), reel=(-0.53, -0.04, 1.13), reel_r=0.17,
       slot=(0.3, 0.70, 1.03), neck_z=1.45, arm=(0.43, 0.40, 0.25))
