"""Рыбак ур. 2: удочка повернута вперёд-вверх, узлы, точки; отражён по X (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_fisher_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import fisher
fisher('worker_fisher_2', pivot=(-0.40, 0.29, 1.03), tip=(-0.745, -0.78, 1.945), reel=(-0.50, -0.07, 1.12), reel_r=0.17,
       slot=(0.02, 0.45, 1.22), neck_z=1.44, arm=(0.43, 0.40, 0.25))
