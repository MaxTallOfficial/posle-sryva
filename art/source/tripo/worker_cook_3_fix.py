"""Повар ур. 3: узлы колёс, руки, головы, точки; отражён по X (fix_ru).
art/source/lib/brun.sh art/source/tripo/worker_cook_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_workers import cook
cook('worker_cook_3', shoulder=(-0.11, -0.135, 0.955), elbow=(-0.262, -0.235, 0.865), wrist_from_elbow=0.09, neck_z=1.075, wheel_top=0.172,
     slot=(0.25, 0.29, 0.78), seed=(-0.34, -0.40, 1.01), hand_x=-0.34)
