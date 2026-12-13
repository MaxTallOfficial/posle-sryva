"""Рыбак ур. 3: удочка повернута вперёд-вверх, узлы, точки; отражён по X (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_fisher_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import fisher
fisher('worker_fisher_3', pivot=(-0.37, 0.25, 1.05), tip=(-0.72, -0.84, 1.95), reel=(-0.49, -0.10, 1.11), reel_r=0.17,
       slot=(0.02, 0.40, 1.22), neck_z=1.44, arm=(0.43, 0.35, 0.20), t_cut=0.16)
