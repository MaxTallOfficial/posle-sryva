"""Бур для руды, тир 1: конус с диском — узел Bit, хвостовик остаётся.
art/source/lib/brun.sh art/source/tripo/att_oredrill_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_oredrill_1', 0.127, 'Bit', axis_z=0.06)
