"""Повар ур. 2: узлы колёс, руки, головы, точки; отражён по X (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_cook_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import cook
cook('worker_cook_2', shoulder=(-0.1, -0.11, 0.915), elbow=(-0.228, -0.2, 0.825), wrist_from_elbow=0.085, neck_z=1.04, wheel_top=0.172,
     slot=(0.25, 0.23, 0.77), seed=(-0.32, -0.34, 0.98), hand_x=-0.30)
