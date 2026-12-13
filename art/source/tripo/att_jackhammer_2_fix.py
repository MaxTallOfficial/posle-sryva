"""Отбойный молоток, тир 2: долото — узел Chisel (выше болтов фланца), хвост долота уходит в корпус.
art/source/lib/brun.sh art/source/tripo/att_jackhammer_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_jackhammer_2', 0.563, 'Chisel', down=0.09, rmax=0.085)
